"""Checkpoint parent snapshots, full-suite replays, and individual attempts."""
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import tempfile
import time

from failfirst.diff import changed_lines
from spike import common
from spike.common import Blocked, Checkout, FLAKY, PASS, RESULTS, WORK, git, mirror, read, record, save
from spike.harness import evidence, run_suite
from spike.metrics import METHODS, rank, score
from spike.mutator import sample, sites
from spike.round3 import attempt, make_candidate
from spike.round4_changes import buckets, fix_aware, mine
from spike.round4_screen import environment, key, labels
from spike.round4_sources import PROJECTS


def capture(tree, env, extra, roots, opts, base, ordinary):
    """Coverage shards keep tracing overhead inside the per-command deadline."""
    manifest = labels(ordinary)
    nodes = list(manifest)
    width = min(len(nodes), 3000)
    pending = [nodes[i:i + width] for i in range(0, len(nodes), width)]
    coverage = {}
    timed = {}
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        path = Path(tmp) / "exclude.json"
        while pending:
            chunk = pending.pop(0)
            path.write_text(json.dumps(sorted(manifest.keys() - set(chunk))))
            try:
                observed, part, _ = run_suite(tree, env, roots, 3 * base, pytest_args=opts,
                                              extra_env=dict(extra, FAILFIRST_EXCLUSIONS=str(path)), allow_empty_coverage=True)
            except Blocked as exc:
                if exc.reason != "timeout" or len(chunk) < 100:
                    raise
                mid = len(chunk) // 2
                pending[:0] = [chunk[:mid], chunk[mid:]]
                continue
            if labels(observed) != {n: manifest[n] for n in chunk}:
                raise Blocked("coverage_manifest_mismatch", "Coverage shard differs from the ordinary parent run")
            coverage.update(part)
            timed.update({r[0]: r for r in observed})
    if not any(coverage.values()):
        raise Blocked("coverage_error", "No parent test exercised a production path")
    return [timed[n] for n in nodes], coverage


def snapshot(tree, env, extra, screen, sha, opts, release):
    repo = screen["repo"]
    path = RESULTS / "round4/parents" / (key(repo) + "-" + sha + ".json.gz")
    if path.exists():
        with gzip.open(path, "rt") as f:
            cached = json.load(f)
        if cached["opts"] == opts:
            rows = cached["rows"]
            if not rows or any(r["repo"] != repo or r["commit_sha"] != sha or r["snapshot_size"] != len(rows)
                               for r in rows) or len({r["test_id"] for r in rows}) != len(rows):
                raise Blocked("invalid_parent", str(path))
            return rows, cached["wall"]
    base = screen["wall_s"]
    # A different fixed revision can have a substantially different suite.
    first_limit = 3 * base if release else 270
    cases, _, wall = run_suite(tree, env, (), first_limit, cov=False, pytest_args=opts, extra_env=extra)
    if FLAKY in labels(cases).values():
        raise Blocked("fixed_baseline_failed", sha)
    base = base if release else wall
    cases, cov = capture(tree, env, extra, PROJECTS[repo][1], opts, base, cases)
    rows = list(evidence(dict(repo=repo, commit_sha=sha, source="historical", run_id="prior"),
                         cases, cov, base))[1:]
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    with gzip.open(tmp, "wt", compresslevel=3) as f:
        json.dump(dict(rows=rows, wall=base, opts=opts), f, separators=(",", ":"))
    tmp.replace(path)
    return rows, base


def mutant_jobs(tree, sha, prior):
    files = sorted({f for row in prior for f in row["files"] if f.endswith(".py")})
    candidates = (site for f in files for site in sites(f, (tree / f).read_text()))
    return [dict(parent_sha=sha, files=[s["file"]], site=s, defect_group_id="mut-" + s["site_id"])
            for s in sample(candidates, limit=600)]


def plans(prior, points, excluded):
    pool = [r for r in prior if r["test_id"] not in excluded]
    return {m: rank(m, pool, points) for m in METHODS}


def replay(tree, env, extra, opts, base, orders, passed, known=None):
    scores = []
    golden = None
    measured = {}
    physical_runs = 0
    for method, order in orders.items():
        signature = tuple(order)
        # A second independent execution is required even if every order ties.
        if signature in measured and physical_runs >= 2:
            scores.append(dict(measured[signature], method=method, timing_from=measured[signature]["method"]))
            continue
        times = {}
        cases, _, wall = run_suite(tree, env, (), 3 * base, cov=False, pytest_args=[*opts, "--tb=no"], extra_env=extra,
                                   frozen_order=order, timings=times)
        observed = labels(cases)
        failures = {n for n, out in observed.items() if out == FLAKY}
        if list(observed) != order:
            raise Blocked("order_mismatch", method)
        if not failures:
            raise Blocked("no_detected_failure", method)
        if failures - passed or failures != times.keys():
            raise Blocked("unconfirmed_failure", method)
        if (known is not None and known != failures) or (golden is not None and observed != golden):
            raise Blocked("order_dependent_outcomes", method)
        golden = observed
        first = min(times, key=times.get)
        scores.append(dict(method=method, first_failure_s=times[first], first_failure_id=first,
                           wall_s=wall, **score(order, failures)))
        measured[signature] = scores[-1]
        physical_runs += 1
    return scores, failures


def evaluate(tree, bare, env, extra, opts, base, prior, job):
    parent = job["parent_sha"]
    sha = make_candidate(bare, job)
    points = changed_lines(bare, parent, sha)
    numstat = git(["diff", "--no-renames", "--numstat", parent, sha], bare)
    size = sum(int(n) for line in numstat.splitlines() for n in line.split("\t")[:2] if n.isdecimal())
    seen = {p for r in prior for p in r["files"]}
    orders = plans(prior, points, set())
    aware = fix_aware(bare, job, orders["original"]) if "test_files" in job else set()
    filtered = plans(prior, points, aware) if "test_files" in job else None
    passed = {r["test_id"] for r in prior if r["outcome"] == PASS}
    git(["checkout", "--detach", "-f", sha], tree)
    # Each child invocation sees the editable checkout at this same path.
    scores, failures = replay(tree, env, extra, opts, base, orders, passed)
    result = dict(reason="kept", commit_sha=sha, failing_ids=sorted(failures), fix_aware_ids=sorted(aware),
                  buckets=buckets(job["files"], size, seen), diff_lines=size, changed_lines={p: sorted(lines) for p, lines in points.items()}, scores=scores)
    if filtered is not None:
        remaining = failures - aware
        if not remaining:
            result["variant_b"] = "only_fix_aware"
        elif not aware:
            result.update(variant_b="kept", b_scores=scores)
        else:
            with tempfile.TemporaryDirectory(dir=WORK) as tmp:
                path = Path(tmp) / "exclude.json"
                path.write_text(json.dumps(sorted(aware)))
                try:
                    b, _ = replay(tree, env, dict(extra, FAILFIRST_EXCLUSIONS=str(path)), opts,
                                  base, filtered, passed, remaining)
                    result.update(variant_b="kept", b_scores=b)
                except Blocked as exc:
                    result.update(variant_b=exc.reason, b_detail=exc.detail)
    return result


def run_cohort(screen, cohort, retry, deadline):
    repo = screen["repo"]
    bare = mirror(repo)
    release = screen["commit_sha"]
    ledger = "round4/" + cohort + "/" + key(repo)
    old = {r["defect_group_id"]: r for r in read(ledger)}
    goal = 60 if cohort == "mutants" else 5
    def retained():
        return sum(r["reason"] == "kept" for r in old.values())
    def needs_b(row):
        return bool(row and retry and row["reason"] == "kept" and cohort == "reconstructed"
                    and row.get("variant_b") not in {"kept", "only_fix_aware"})

    def pending(job):
        row = old.get(job["defect_group_id"])
        if retained() >= goal:
            return needs_b(row)
        return row is None or needs_b(row) or (retry and row["reason"] != "kept") or row["reason"] == "timebox"
    def batch(tree, parent, jobs):
        opts = ["--deselect=" + n for n in screen["deselected"]]
        env, extra = environment(tree, repo)
        prior, base = snapshot(tree, env, extra, screen, parent, opts, parent == release)
        if jobs is None:
            jobs = mutant_jobs(tree, parent, prior)
        for job in jobs:
            if not pending(job):
                continue
            if time.monotonic() >= deadline:
                raise Blocked("timebox", "resume remaining cases")
            job = dict(job, repo=repo, cohort=cohort, source="mutation" if cohort == "mutants" else "reconstructed")
            result = attempt(evaluate, tree, bare, env, extra, opts, base, prior, job)
            if time.monotonic() >= deadline and result["reason"] == "timeout":
                result["reason"] = "timebox"
            previous = old.get(job["defect_group_id"])
            if needs_b(previous):
                if (result.get("reason") == "kept" and result["failing_ids"] == previous["failing_ids"]
                        and result["fix_aware_ids"] == previous["fix_aware_ids"]):
                    for field in ("variant_b", "b_scores", "b_detail"):
                        if field in result:
                            previous[field] = result[field]
                else:
                    previous["b_retry_detail"] = result.get("detail", result["reason"])
            else:
                old[job["defect_group_id"]] = record("attempt", **job, **result)
            save(ledger, old.values())
            print(repo, cohort, job["defect_group_id"][:20], result["reason"], retained(), flush=True)
    if retained() < goal or any(needs_b(r) for r in old.values()):
        if cohort == "mutants":
            with Checkout(bare, release) as tree:
                batch(tree, release, None)
        else:
            for job in mine(bare, repo, release):
                if not pending(job):
                    continue
                if time.monotonic() >= deadline:
                    raise Blocked("timebox", "resume remaining fixes")
                def fixed_parent():
                    with Checkout(bare, job["parent_sha"]) as tree:
                        batch(tree, job["parent_sha"], [job])
                result = attempt(fixed_parent)
                if isinstance(result, dict):
                    previous = old.get(job["defect_group_id"])
                    if needs_b(previous):
                        previous["b_retry_detail"] = result.get("detail", result["reason"])
                    else:
                        old[job["defect_group_id"]] = record("attempt", repo=repo, cohort=cohort, **job, **result)
                    save(ledger, old.values())
    return dict(reason="target_met" if retained() >= goal else "candidates_exhausted",
                retained=retained(), attempted=len(old), target=goal)


def part(screen, cohort, retry, deadline):
    ledger = "round4/parts/" + key(screen["repo"]) + "-" + cohort
    old = read(ledger)
    if old and ((old[0]["reason"] == "target_met" and (cohort == "mutants" or not retry))
                or (not retry and old[0]["reason"] not in ("timeout", "timebox"))):
        return
    common.DEADLINE = deadline
    try:
        status = attempt(run_cohort, screen, cohort, retry, deadline)
        if time.monotonic() >= deadline and status["reason"] != "target_met":
            status["reason"] = "timebox"
        save(ledger, [record("checkpoint", repo=screen["repo"], cohort=cohort, **status)])
        print(screen["repo"], cohort, status, flush=True)
    finally:
        common.DEADLINE = None


def study(screens, retry, deadline, cohorts=("reconstructed", "mutants"), workers=3):
    eligible = [r for r in screens if r["eligible"]]
    # Fast suites first. Each repo owns its venv and writer during a wave.
    eligible.sort(key=lambda r: r["wall_s"])
    with ProcessPoolExecutor(max_workers=min(3, workers)) as pool:
        for cohort in cohorts:
            jobs = []
            for screen in eligible:
                jobs.append(pool.submit(part_for_worker, screen, cohort, retry, deadline))
            for job in jobs:
                job.result()


def part_for_worker(screen, cohort, retry, deadline):
    limit = 900 if cohort == "reconstructed" else 3600
    part(screen, cohort, retry, min(deadline, time.monotonic() + limit))
