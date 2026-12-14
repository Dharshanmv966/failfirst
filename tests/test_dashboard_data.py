import json

from dashboard.build_data import BENCH, OUTPUT, ROUND, render, rows


def test_reproducible():
    assert OUTPUT.read_bytes() == render().encode() == render().encode()


def test_curves_and_intervals():
    data = json.loads(OUTPUT.read_text())
    cases = data["cases"]
    assert len({c["commit"] for c in cases}) == len(cases)
    assert data["budgets"] == [10, 25, 50]
    assert {c["cohort"] for c in cases} == {"mutants", "reconstructed A"}
    expected = {(r["cohort"], r["repo"], r["method"]): r["budget"]
                for r in rows(ROUND / "metrics.jsonl") if r["bucket"] == "all"}
    assert expected == {(m["cohort"], m["repo"], m["method"]): m["budget"]
                        for m in data["metrics"]}
    assert expected.keys() == {(c["cohort"], repo, method) for c in cases
                               for repo in (c["repo"], "pooled") for method in c["scores"]}
    for (cohort, repo, method), budgets in expected.items():
        group = [c for c in cases if c["cohort"] == cohort and repo in ("pooled", c["repo"])]
        for pct, (changes, tests) in budgets.items():
            hits = [c["scores"][method]["hits"][pct] for c in group]
            assert [bool(h) for h in hits] == [
                c["scores"][method]["position"] <= c["total"] * int(pct) // 100 for c in group]
            assert [sum(map(bool, hits)), len(group)] == changes[:2]
            assert [sum(hits), sum(c["failing"] for c in group)] == tests[:2]


def test_laptop_runs():
    data = json.loads(OUTPUT.read_text())
    assert len(data["runs"]) == len(list((BENCH / "raw").glob("*.json")))
    for run in data["runs"]:
        path = BENCH / "raw" / f"{run['workers']}w-{run['scenario']}.json"
        metrics = json.loads(path.read_text())["metrics"]
        assert run["n"] == metrics["http_reqs"]["count"]
        assert run["p95"] == metrics["http_req_duration"]["p(95)"]
