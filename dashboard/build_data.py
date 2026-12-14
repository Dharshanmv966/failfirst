"""Generate the browser's offline evidence from tracked ledgers."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUND = ROOT / "results/round4"
BENCH = ROOT / "benchmarks"
OUTPUT = ROOT / "dashboard/src/data.json"


def rows(path):
    with path.open(encoding="utf8") as stream:
        yield from map(json.loads, stream)


def cases():
    for folder, cohort in (("mutants", "mutants"), ("reconstructed", "reconstructed A")):
        for path in sorted((ROUND / folder).glob("*.jsonl")):
            for row in rows(path):
                if row["reason"] != "kept":
                    continue
                if folder == "reconstructed" and row["variant_b"] != "only_fix_aware":
                    raise ValueError("Revisit B exclusion and empty state")
                scores = row["scores"]
                yield dict(
                    repo=row["repo"], cohort=cohort, commit=row["commit_sha"][:12],
                    total=scores[0]["total_tests"], failing=scores[0]["failing_tests"],
                    scores={s["method"]: dict(position=s["first_position"],
                                              id=s["first_failure_id"], hits=s["hits"])
                            for s in scores},
                )


def build():
    metrics = [{k: r[k] for k in ("repo", "cohort", "method", "budget")}
               for r in rows(ROUND / "metrics.jsonl") if r["bucket"] == "all"]
    config = json.loads((BENCH / "config.json").read_text())
    runs = []
    for path in sorted((BENCH / "raw").glob("*.json")):
        worker, scenario = path.stem.split("w-")
        m = json.loads(path.read_text())["metrics"]
        latency = m["http_req_duration"]
        runs.append(dict(workers=int(worker), scenario=scenario, n=m["http_reqs"]["count"],
                         median=latency["med"], p95=latency["p(95)"], p99=latency["p(99)"]))
    confidence = re.search(r"(\d+)% Clopper", (ROUND / "details.md").read_text())[1]
    return dict(cases=list(cases()), metrics=metrics, runs=runs, round=int(ROUND.name[5:]),
                confidence=int(confidence), budgets=list(map(int, metrics[0]["budget"])),
                peak=max(s["target"] for s in config["ingest"]["stages"]))


def render():
    return json.dumps(build(), separators=(",", ":"), sort_keys=True) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf8")
