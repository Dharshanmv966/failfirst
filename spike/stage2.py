"""Generate deterministic mutants and validate each with complete pytest executions."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from failfirst.diff import changed_lines
from spike.common import (Blocked, CANDIDATES, COLLECT, Checkout, FLAKY, INSTALL,
                          WORK, git, mirror, read, record, save, workers)
from spike.comparison import classify
from spike.harness import evidence, prepare, run_suite
from spike.mutator import apply, sample, sites


def run_rows(tree, env, roots, timeout, meta, name, cov=False):
    cases, coverage, wall = run_suite(tree, env, roots, timeout, cov=cov)
    return list(evidence({**meta, "run_id": name}, cases, coverage, wall))


def execute(bare, parent, roots, baseline, timeout, site):
    group = "mut-" + parent["commit_sha"][:12] + "-" + site["site_id"]
    meta = dict(repo=parent["repo"], source="mutation", commit_sha=None,
                parent_sha=parent["commit_sha"], defect_group_id=group)
    first, repeat = [], []
    points = {}
    detail, failures, changed = None, [], []
    try:
        with Checkout(bare, parent["commit_sha"]) as tree:
            path = tree / site["file"]
            path.write_bytes(apply(path.read_bytes().decode(), site).encode())
            git(["-c", "user.name=FailFirst", "-c", "user.email=spike@localhost",
                 "commit", "-qm", group, "--", site["file"]], tree)
            meta["commit_sha"] = git(["rev-parse", "HEAD"], tree)
            changed = git(["diff", "--name-only", "HEAD^", "HEAD"], tree).splitlines()
            points = changed_lines(tree, parent["commit_sha"], "HEAD")
            env = prepare(tree)
            first = run_rows(tree, env, roots, timeout, meta, "first")
            if any(r["outcome"] == FLAKY for r in first):
                repeat = run_rows(tree, env, roots, timeout, meta, "repeat")
            reason, failures = classify(baseline, first, repeat)
    except Blocked as exc:
        reason, detail = exc.reason, exc.detail
    save("mutation/" + group, first + repeat)
    return record("change", **meta, run_id=group, site=site, reason=reason, detail=detail,
                  files=changed, changed_lines={p: sorted(v) for p, v in points.items()}, failing_ids=failures, prior="baseline/" + parent["repo"].replace("/", "_"),
                  prior_run="base2", evidence="mutation/" + group,
                  outcome={"install_error": INSTALL, "collection_error": COLLECT}.get(reason))


def main():
    primary = next((r for r in read("screen") if r["primary"]), None)
    changes = []
    if primary:
        repo = primary["repo"]
        base = [r for r in read("baseline/" + repo.replace("/", "_")) if r["run_id"] == "base2"]
        timeout = 3 * next(r["wall_s"] for r in base if r["record_type"] == "suite")
        covered = sorted({f for r in base for f in r.get("files", [])})
        roots = CANDIDATES[repo][1]
        bare = mirror(repo)
        with Checkout(bare, primary["commit_sha"]) as tree:
            candidates = []
            for f in covered:
                if Path(f).suffix != ".py" or "tests" in Path(f).parts or Path(f).name.startswith("test_"):
                    continue
                candidates.extend(sites(f, (tree / f).read_bytes().decode()))
        batch = sample(candidates)
        def one(site):
            return execute(bare, primary, roots, base, timeout, site)
        with ThreadPoolExecutor(max_workers=workers()) as pool:
            changes = list(pool.map(one, batch))
    counts = Counter(r["reason"] for r in changes)
    save("mutants", changes)
    save("mutation_summary", [record("summary", source="mutation", run_id="stage2",
         requested=60, generated=len(changes), kept=counts["kept"], drops=dict(counts - Counter(kept=counts["kept"])),
         reason="completed" if primary else "no_verified_baseline",
         timeout=counts["timeout"], install_error=counts["install_error"],
         survived=counts["no_detected_failure"], proven_equivalent=None)])


if __name__ == "__main__":
    main()
