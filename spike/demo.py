"""Run ordinary and prioritized pytest against the same reconstructed fault."""
from pathlib import Path
from tempfile import TemporaryDirectory
from spike.common import WORK, Blocked, CANDIDATES, Checkout, FLAKY, RESULTS, mirror, read, record, save
from spike.harness import prepare, run_suite


def main():
    kept = [r for r in read("round2/changes") if r["cohort"] == "reverted_fix" and r["reason"] == "kept"]
    if not kept:
        save("round2/demo", [record("demo", reason="no_eligible_reconstruction", run_id="demo")])
        return
    change = kept[0]  # Predeclared ordering. No inspection of ranking scores.
    bare = mirror(change["repo"])
    prior = RESULTS / (change["prior"] + ".jsonl")
    timeout = 3 * next(r["wall_s"] for r in read(change["prior"])
                       if r["record_type"] == "suite" and r["run_id"] == "prior")
    with TemporaryDirectory(dir=WORK) as tmp:
        captured = Path(tmp).resolve() / "parent.jsonl"
        with Checkout(bare, change["parent_sha"]) as tree:
            run_suite(tree, prepare(tree), CANDIDATES[change["repo"]][1], 120,
                      pytest_args=("-p", "spike.prioritize", f"--failfirst-save={captured}"))
        compare_modes(change, bare, captured, timeout)


def compare_modes(change, bare, prior, timeout):
    plugin = ("-p", "spike.prioritize", f"--failfirst-parent={prior}", "--failfirst-run", "capture")
    rows, golden = [], None
    for mode, args in (("original", ()), ("prioritized", plugin)):
        row = record("demo", **{k: change[k] for k in ("repo", "commit_sha", "parent_sha", "defect_group_id", "source")},
                     cohort="reverted_fix", run_id=mode)
        try:
            with Checkout(bare, change["commit_sha"]) as tree:
                cases, _, wall = run_suite(tree, prepare(tree), CANDIDATES[change["repo"]][1],
                                          timeout, cov=False, pytest_args=args)
            ids = [node for node, label, _ in cases if label == FLAKY]
            labels = {node: label for node, label, _ in cases}
            if mode == "original":
                golden = labels
            row.update(reason="completed", total_tests=len(labels), failing_ids=ids, wall_s=wall,
                       same_outcomes_as_original=labels == golden,
                       first_position=next((i for i, (n, _, _) in enumerate(cases, 1) if n in ids), None))
        except Blocked as exc:
            row.update(reason=exc.reason, detail=exc.detail)
        rows.append(row)
    save("round2/demo", rows)


if __name__ == "__main__":
    main()
