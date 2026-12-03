"""Check that the published laptop table stays reproducible from the saved exports."""
import json

from benchmarks.summarize import DIR, report


def test_saved_benchmark_evidence():
    assert (DIR.parent / "docs/benchmarks.md").read_text() == report()
    for path in sorted((DIR / "raw").glob("*.json")):
        metrics = json.loads(path.read_text())["metrics"]
        assert metrics["checks"]["fails"] == 0
        assert metrics["checks"]["passes"] == metrics["http_reqs"]["count"]
        assert metrics["dropped_iterations"]["count"] == 0 if "dropped_iterations" in metrics else True
