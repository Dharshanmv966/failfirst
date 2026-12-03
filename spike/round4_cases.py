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
                                              extra_env=dict(extra, FAILFIRST_EXCLUSIONS=str(path)))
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
    return [timed[n] for n in nodes], coverage


def snapshot(tree, env, extra, screen, sha, opts, release):
    repo = screen["repo"]
    path = RESULTS / "round4/parents" / (key(repo) + "-" + sha + ".json.gz")
    if path.exists():
        with gzip.open(path, "rt") as f:
            cached = json.load(f)
        if cached["opts"] == opts:
            return cached["rows"], cached["wall"]
    base = screen["wall_s"]
    cases, _, wall = run_suite(tree, env, (), 3 * base, cov=False, pytest_args=opts, extra_env=extra)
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
    for method, order in orders.items():
        times = {}
        cases, _, wall = run_suite(tree, env, (), 3 * base, cov=False, pytest_args=opts, extra_env=extra,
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
    def pending(job):
        row = old.get(job["defect_group_id"])
        return row is None or (retry and row["reason"] != "kept") or (row["reason"] == "timebox")
    def batch(tree, parent, jobs):
        opts = ["--deselect=" + n for n in screen["deselected"]]
        env, extra = environment(tree, repo)
        prior, base = snapshot(tree, env, extra, screen, parent, opts, parent == release)
        if jobs is None:
            jobs = mutant_jobs(tree, parent, prior)
        for job in jobs:
            if retained() >= goal:
                break
            if not pending(job):
                continue
            if time.monotonic() >= deadline:
                raise Blocked("timebox", "resume remaining cases")
            job = dict(job, repo=repo, cohort=cohort)
            result = attempt(evaluate, tree, bare, env, extra, opts, base, prior, job)
            if time.monotonic() >= deadline and result["reason"] == "timeout":
                result["reason"] = "timebox"
            old[job["defect_group_id"]] = record("attempt", **job, **result)
            save(ledger, old.values())
            print(repo, cohort, job["defect_group_id"][:20], result["reason"], retained(), flush=True)
    if retained() < goal:
        if cohort == "mutants":
            with Checkout(bare, release) as tree:
                batch(tree, release, None)
        else:
            for job in mine(bare, repo, release):
                if retained() >= goal:
                    break
                if not pending(job):
                    continue
                if time.monotonic() >= deadline:
                    raise Blocked("timebox", "resume remaining fixes")
                with Checkout(bare, job["parent_sha"]) as tree:
                    result = attempt(batch, tree, job["parent_sha"], [job])
                if isinstance(result, dict):
                    old[job["defect_group_id"]] = record("attempt", repo=repo, cohort=cohort, **job, **result)
                    save(ledger, old.values())
    return dict(reason="target_met" if retained() >= goal else "candidates_exhausted",
                retained=retained(), attempted=len(old), target=goal)


def part(screen, cohort, retry, deadline):
    ledger = "round4/parts/" + key(screen["repo"]) + "-" + cohort
    old = read(ledger)
    if old and (old[0]["reason"] == "target_met" or (not retry and old[0]["reason"] not in ("timeout", "timebox"))):
        return
    common.DEADLINE = deadline
    try:
        status = attempt(run_cohort, screen, cohort, retry, deadline)
        save(ledger, [record("checkpoint", repo=screen["repo"], cohort=cohort, **status)])
        print(screen["repo"], cohort, status, flush=True)
    finally:
        common.DEADLINE = None


def study(screens, retry, deadline):
    eligible = [r for r in screens if r["eligible"]]
    # Fast suites first. Each repo owns its venv and writer during a wave.
    eligible.sort(key=lambda r: r["wall_s"])
    with ProcessPoolExecutor(max_workers=3) as pool:
        for cohort in ("reconstructed", "mutants"):
            jobs = []
            for screen in eligible:
                jobs.append(pool.submit(part_for_worker, screen, cohort, retry, deadline))
            for job in jobs:
                job.result()


def part_for_worker(screen, cohort, retry, deadline):
    limit = 900 if cohort == "reconstructed" else 3600
    part(screen, cohort, retry, min(deadline, time.monotonic() + limit))
