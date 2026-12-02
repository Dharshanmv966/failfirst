"""Adjudicate completed runs against the parent, using exact pytest node IDs."""
from spike.common import FAIL, FLAKY, PASS, PRE, SKIP


def test_rows(rows):
    return {r["test_id"]: r for r in rows if r["record_type"] == "test"}


def classify(parent, first, repeat):
    baseline, a, b = map(test_rows, (parent, first, repeat))
    for node, row in a.items():
        other = b.get(node)
        prior = baseline.get(node)
        if row["outcome"] == FLAKY:
            if prior and prior["outcome"] in (FLAKY, FAIL, PRE):
                row["outcome"] = PRE
            elif prior and prior["outcome"] == PASS and other and other["outcome"] == FLAKY:
                row["outcome"] = FAIL
        if other and other["outcome"] == FLAKY:
            other["outcome"] = row["outcome"] if row["outcome"] in (PRE, FAIL) else FLAKY
    stable = [node for node, r in a.items() if r["outcome"] == FAIL]
    if set(baseline) != set(a) or (repeat and set(a) != set(b)):
        return "manifest_changed", stable
    if stable:
        return "kept", stable
    labels = {r["outcome"] for r in [*a.values(), *b.values()]}
    if PRE in labels:
        return "pre_existing", []
    if FLAKY in labels:
        return "flaky_or_unknown_parent", []
    return "no_detected_failure", []
