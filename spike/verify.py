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
