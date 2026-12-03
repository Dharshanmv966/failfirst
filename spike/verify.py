"""Check durable rows and the gate, then record the offline engineering test result."""
import unittest
from spike.common import FIELDS, RESULTS, ROOT, read, record, save
from spike.round3 import METHODS, PREFIX, aggregates
from spike.stage4 import gate, unique_changes


def verify_round3():
    if not read(PREFIX + "parts") and not read(PREFIX + "cases"):
        return
    expected = []
    for case in read(PREFIX + "cases"):
        if case["reason"] != "completed":
            continue
        rows = case["scores"]
        if [row["method"] for row in rows] != list(METHODS):
            raise ValueError("Incomplete Round 3 comparison")
        for row in rows:
            if not 0 < row["first_failure_s"] <= row["wall_s"] or row["first_failure_id"] not in case["failing_ids"]:
                raise ValueError("Invalid Round 3 failure timing")
            if any(row[k] != case[k] for k in ("repo", "commit_sha", "parent_sha", "defect_group_id", "cohort")):
                raise ValueError("Round 3 score provenance differs from its case")
        expected.extend(rows)
    if read(PREFIX + "scores") != expected or read(PREFIX + "metrics") != aggregates(expected):
        raise ValueError("Round 3 derived ledgers differ from cases. Resume python3.12 -m spike.round3")


def verify_round4():
    import gzip
    import json
    from functools import lru_cache
    from spike.metrics import score
    from spike.round4_cases import plans
    from spike.round4_report import ledger, summaries
    from spike.round4_screen import key

    @lru_cache(maxsize=2)
    def parent(repo, sha):
        path = RESULTS / "round4/parents" / (key(repo) + "-" + sha + ".json.gz")
        with gzip.open(path, "rt") as f:
            prior = json.load(f)["rows"]
        if not prior or any(r["commit_sha"] != sha or r["repo"] != repo or r["snapshot_size"] != len(prior)
                            for r in prior):
            raise ValueError("Invalid Round 4 parent snapshot")
        return prior

    all_cases = ledger("mutants") + ledger("reconstructed")
    for case in all_cases:
        if case["reason"] != "kept":
            continue
        prior = parent(case["repo"], case["parent_sha"])
        passed = {r["test_id"] for r in prior if r["outcome"] == "Pass"}
        failures = set(case["failing_ids"])
        if not failures or failures - passed:
            raise ValueError("Failure absent from the passing parent observations")
        aware = set(case["fix_aware_ids"])
        variants = [(case["scores"], set())]
        if case.get("variant_b") == "kept":
            variants.append((case["b_scores"], aware))
        if case.get("variant_b") == "only_fix_aware" and failures - aware:
            raise ValueError("Dropped a detectable B case")
        for rows, excluded in variants:
            if [r["method"] for r in rows] != list(METHODS):
                raise ValueError("Incomplete Round 4 ranking set")
            orders = plans(prior, case["changed_lines"], excluded)
            for r in rows:
                order = orders[r["method"]]
                gold = failures - excluded
                expected = score(order, gold)
                if any(r[k] != v for k, v in expected.items()):
                    raise ValueError("Round 4 score differs from frozen parent ranking")
                if r.get("timing_exclusion") == "upstream_frozen_clock" and case["repo"] == "pallets/itsdangerous":
                    if r["first_failure_id"] not in gold:
                        raise ValueError("Unknown clock-reported failure")
                    continue
                if not 0 < r["first_failure_s"] <= r["wall_s"] or order[r["first_position"]-1] != r["first_failure_id"]:
                    raise ValueError("Inconsistent Round 4 timing or failure ID")
    if summaries(all_cases) != read("round4/metrics"):
        raise ValueError("Stale Round 4 metrics. Run python3.12 -m spike.round4_report")


def validate():
    for path in RESULTS.rglob("*.jsonl"):
        name = str(path.relative_to(RESULTS).with_suffix(""))
        for r in read(name):
            if not set(FIELDS) <= r.keys():
                raise ValueError(f"Missing schema fields in {name}")
            if r["record_type"] == "test":
                if not all(r[k] for k in ("repo", "commit_sha", "test_id", "outcome", "source", "run_id")):
                    raise ValueError(f"Incomplete test observation in {name}")
                if r["duration_s"] is None or r["duration_s"] < 0:
                    raise ValueError(f"Invalid duration in {name}")
    verify_round3()
    verify_round4()
    decision, = read("decision")
    real = unique_changes(read("real_attempts"))
    mutants = unique_changes(read("mutants"))
    expected = gate(len(real), len({r["repo"] for r in real}), decision["replay_rate"], len(mutants))
    if decision["decision"] != expected or (len(real), len(mutants)) != (decision["real"], decision["mutants"]):
        raise ValueError("Reported gate does not match the change ledgers")


def main():
    validate()
    suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    save("verification", [record("verification", run_id="verify", tests_run=result.testsRun,
                                 failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped),
                                 schema_and_gate="verified", passed=result.wasSuccessful())])
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
