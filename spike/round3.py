"""Replay complete suites for six frozen rankings. Run on a networked Mac."""
import argparse
import fcntl
import time
from statistics import median

from failfirst.diff import changed_lines
from spike import common
from spike.common import Blocked, CANDIDATES, Checkout, command, git, mirror, read, record, save
from spike.harness import evidence, prepare, run_suite
from spike.metrics import METHODS, rank, score
from spike.mutator import apply, sample, sites
from spike.stage4 import summarize, unique_changes

PREFIX = "round3/"
BLACK = "psf/black"
RELEASE = "24.8.0"
BLACK_ROOTS = ("src/black", "src/blib2to3", "src/blackd")
# Predeclared fixes that changed production code and tests before the release.
BLACK_FIXES = ("14b6e619704e6d81749f0a23060750ee0a5fcc40", "b1c4dd96d769cb3ac3c8fc057e8dc60907b84c17")
PART_MINUTES = {"mutants": 60, "reconstructed_fixes": 30, "native_real": 30,
                "black_screen": 15, "black_mutants": 60, "black_reconstructed_fixes": 60}
COHORTS = tuple(name for name in PART_MINUTES if name != "black_screen")


def environment(tree, repo):
    if repo != BLACK:
        return prepare(tree)
    py = common.python_env(tree)
    target = tree / ".failfirst-installed"
    command([py, "-m", "pip", "install", "--target", target, "--retries", "1", "--timeout", "10",
             ".[d,jupyter]", "click<8.2", "aiohttp<3.11", "ipython<9"], tree, 180, "install_error")
    return py, target


def parent_run(bare, repo, sha):
    key = PREFIX + "parents/" + repo.replace("/", "_") + "-" + sha
    rows = read(key)
    if not rows:
        roots = BLACK_ROOTS if repo == BLACK else CANDIDATES[repo][1]
        with Checkout(bare, sha) as tree:
            cases, coverage, wall = run_suite(tree, environment(tree, repo), roots, 300)
        rows = list(evidence(dict(repo=repo, commit_sha=sha, parent_sha=None, source="historical",
                                  run_id="prior"), cases, coverage, wall))
        save(key, rows)
    prior = [r for r in rows if r["record_type"] == "test"]
    if not prior or any(r["commit_sha"] != sha or r["repo"] != repo or r.get("schema_version") != 2
                        or r["snapshot_size"] != len(prior) for r in prior):
        raise Blocked("invalid_parent", key)
    return rows[0], prior


def make_candidate(bare, case):
    """Synthetic commits need not exist on origin. Rebuild from an immutable parent."""
    parent = case["parent_sha"]
    if case["cohort"] == "native_real":
        return case["commit_sha"]
    with Checkout(bare, parent) as tree:
        if "site" in case:
            site = case["site"]
            path = tree / site["file"]
            path.write_bytes(apply(path.read_bytes().decode(), site).encode())
            git(["add", "--", site["file"]], tree)
        else:
            before = git(["rev-parse", parent + "^1"], tree)
            if case.get("pre_fix_sha", before) != before:
                raise Blocked("invalid_reversal", "pre-fix SHA differs from first parent")
            git(["restore", "--source=" + before, "--staged", "--worktree", "--", *case["files"]], tree)
        date = git(["show", "-s", "--format=%cI", parent], tree)
        command(["git", "-c", "user.name=FailFirst", "-c", "user.email=spike@localhost",
                 "commit", "-qm", case["defect_group_id"]], tree, 20, "candidate_error",
                extra={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
        return git(["rev-parse", "HEAD"], tree)


def measure(case):
    repo, parent = case["repo"], case["parent_sha"]
    bare = mirror(repo)
    _, prior = parent_run(bare, repo, parent)
    sha = make_candidate(bare, case)
    if git(["rev-parse", sha + "^1"], bare) != parent:
        raise Blocked("invalid_parent", "Candidate first parent does not match snapshot")
    points = changed_lines(bare, parent, sha)
    orders = {method: rank(method, prior, points) for method in METHODS}
    # First access to child outcomes is below. Each order executes in a clean checkout.
    golden = None
    results = []
    passed = {r["test_id"] for r in prior if r["outcome"] == common.PASS}
    for method, order in orders.items():
        with Checkout(bare, sha) as tree:
            times = {}
            cases, _, wall = run_suite(tree, environment(tree, repo), (), 300, cov=False,
                                       frozen_order=order, timings=times)
        if [node for node, _, _ in cases] != order:
            raise Blocked("order_mismatch", method)
        labels = {node: label for node, label, _ in cases}
        failures = {node for node, label in labels.items() if label == common.FLAKY}
        if not failures:
            raise Blocked("no_detected_failure", method)
        if failures - passed:
            raise Blocked("unknown_or_preexisting_failure", method)
        if golden is None:
            golden = labels
            if "failing_ids" in case and failures != set(case["failing_ids"]):
                raise Blocked("different_failure_set", method)
        elif labels != golden:
            raise Blocked("order_dependent_outcomes", method)
        if set(times) != failures:
            raise Blocked("clock_mismatch", method)
        first_id = min(times, key=times.get)
        results.append(record("score", repo=repo, commit_sha=sha, parent_sha=parent,
                              source=case["source"], defect_group_id=case["defect_group_id"],
                              cohort=case["cohort"], run_id=method, method=method, wall_s=wall,
                              first_failure_id=first_id, first_failure_s=times[first_id], **score(order, failures)))
    return dict(reason="completed", commit_sha=sha, scores=results, failing_ids=sorted(failures),
                changed_lines={path: sorted(lines) for path, lines in points.items()})


def existing_cases(part):
    if part == "mutants":
        rows = read("mutants")
    elif part == "reconstructed_fixes":
        rows = [r for r in read("round2/changes") if r["cohort"] == "reverted_fix"]
    else:
        rows = read("real_attempts") + read("round2/benchmarks")
        rows += [r for r in read("round2/pr") if r["record_type"] == "change"]
        rows += [r for r in read("round2/changes") if r["cohort"] == "targeted_history"]
    return [dict(r, cohort=part) for r in unique_changes(rows)]


def black_screen():
    bare = mirror(BLACK)
    sha = git(["rev-parse", RELEASE + "^{commit}"], bare)
    # Time an ordinary serial suite separately from coverage capture overhead.
    with Checkout(bare, sha) as tree:
        env = environment(tree, BLACK)
        try:
            cases, _, wall = run_suite(tree, env, (), 300, cov=False)
        except Blocked as exc:
            return dict(commit_sha=sha, installed=True, reason=exc.reason, detail=exc.detail)
    green = all(label in (common.PASS, common.SKIP) for _, label, _ in cases)
    return dict(commit_sha=sha, installed=True, reason="completed" if green else "baseline_failed",
                test_count=len(cases), minutes=wall / 60, wall_s=wall)


def black_cases(part, sha):
    bare = mirror(BLACK)
    meta = dict(repo=BLACK, source="mutation", cohort=part)
    if part == "black_reconstructed_fixes":
        return [dict(meta, parent_sha=fix, defect_group_id="black-reverse-" + fix,
                     files=list(BLACK_ROOTS))
                for fix in BLACK_FIXES]
    _, prior = parent_run(bare, BLACK, sha)
    files = sorted({path for r in prior for path in r["files"]})
    with Checkout(bare, sha) as tree:
        candidates = (site for path in files for site in sites(path, (tree / path).read_text()))
        return [dict(meta, parent_sha=sha, defect_group_id="black-mut-" + site["site_id"], site=site)
                for site in sample(candidates, limit=3)]


def attempt(function, *args):
    try:
        return function(*args)
    except Blocked as exc:
        return dict(reason=exc.reason, detail=exc.detail)
    except Exception as exc:
        # The batch boundary records an unexpected failure and continues other cases.
        return dict(reason="item_error", detail=f"{type(exc).__name__}: {exc}"[-650:])


def aggregates(scores):
    rows = []
    for cohort in COHORTS:
        for method in METHODS:
            times = [s["first_failure_s"] for s in scores if s["method"] == method and s["cohort"] == cohort]
            for row in summarize(scores, cohort, method):
                rows.append(dict(row, median_first_failure_s=median(times) if times else None))
    return rows


def aggregate():
    scores = [s for case in read(PREFIX + "cases") if case["reason"] == "completed" for s in case["scores"]]
    save(PREFIX + "scores", scores)
    save(PREFIX + "metrics", aggregates(scores))


def run_part(part, retry):
    if part == "black_screen":
        old = read(PREFIX + "screen")
        if not old or (retry and old[0]["reason"] != "completed"):
            save(PREFIX + "screen", [record("screen", repo=BLACK, ref=RELEASE, run_id=part, **attempt(black_screen))])
        return
    if part.startswith("black_"):
        screen, = read(PREFIX + "screen")
        if not screen.get("installed", False):
            raise Blocked("screen_unavailable", screen["reason"])
        jobs = black_cases(part, screen["commit_sha"])
    else:
        jobs = existing_cases(part)
    previous = {(r["cohort"], r["defect_group_id"]): r for r in read(PREFIX + "cases")}
    for job in jobs:
        group = job["defect_group_id"]
        key = (part, group)
        if key in previous and (previous[key]["reason"] == "completed" or
                                (not retry and previous[key]["reason"] != "timebox")):
            continue
        if time.monotonic() >= common.DEADLINE:
            raise Blocked("timebox", "Resume with the same command")
        result = attempt(measure, job)
        if result["reason"] == "timeout" and time.monotonic() >= common.DEADLINE:
            result["reason"] = "timebox"
        previous[key] = record("attempt", cohort=part, run_id=group, repo=job["repo"], source=job["source"],
                               parent_sha=job["parent_sha"], original_commit_sha=job.get("commit_sha"),
                               defect_group_id=group, recipe={k: job[k] for k in ("site", "files", "pre_fix_sha")
                                                             if k in job}, **result)
        save(PREFIX + "cases", previous.values())
        print(part, group, result["reason"], flush=True)
    return len(jobs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry-excluded", action="store_true", help="retry excluded cases and a failed screen")
    args = parser.parse_args(argv)
    common.WORK.mkdir(exist_ok=True)
    with (common.WORK / "round3.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.exit(1, "Round 3 already has an active writer in this checkout.\n")
        run_parts(args.retry_excluded)


def run_parts(retry):
    stages = {r["run_id"]: r for r in read(PREFIX + "parts")}
    try:
        for part, minutes in PART_MINUTES.items():
            common.DEADLINE = time.monotonic() + minutes * 60
            result = attempt(run_part, part, retry)
            status = result if isinstance(result, dict) else dict(reason="processed", scheduled=result)
            stages[part] = record("checkpoint", run_id=part, timebox_minutes=minutes, **status)
            save(PREFIX + "parts", stages.values())
            aggregate()
            print(part, status, flush=True)
    finally:
        common.DEADLINE = None


if __name__ == "__main__":
    main()
