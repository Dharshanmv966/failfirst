"""Render actual paired Round 3 results, including exclusions and empty cohorts."""
from collections import Counter
from spike.common import read
from spike.final_report import fraction
from spike.round3 import COHORTS, PREFIX, aggregates
from spike.metrics import METHODS


def section():
    lines = ["## Round 3", ""]
    parts = read(PREFIX + "parts")
    cases, screen = read(PREFIX + "cases"), read(PREFIX + "screen")
    if not (parts or cases or screen):
        return "\n".join([*lines, "not yet run"])
    for row in screen:
        summary = (f'{row["test_count"]} tests in {row["minutes"]:.2f} minutes'
                   if "minutes" in row else "runtime unmeasured")
        lines.append(f'Black {row["ref"]} ordinary suite — {row["reason"]}, {summary}.')
    lines += ["", "Each included change completed all six full-suite orders with matching outcomes. "
              "Seconds run from pytest process launch to its first failure report, including collection. "
              "Budget cells show change recall and failing-test recall, each with a two-sided 95% exact "
              "binomial interval. Related tests and changes limit the independence assumption."]
    # Per-case commits can be newer than the last completed part after interruption.
    metrics = aggregates([s for c in cases if c["reason"] == "completed" for s in c["scores"]])
    for cohort in COHORTS:
        lines += ["", "### " + cohort.replace("_", " ").capitalize(), ""]
        part = next((p for p in parts if p["run_id"] == cohort), {})
        counts = Counter(c["reason"] for c in cases if c["cohort"] == cohort)
        lines.append("Checkpoint — " + part.get("reason", "pending") + ". "
                     + (", ".join(f"{k} {v}" for k, v in sorted(counts.items())) or "No cases measured."))
        if not counts["completed"]:
            continue
        lines += ["", "| Ranking | Median position | Median seconds | 10% | 25% | 50% |",
                  "|---|---:|---:|---|---|---|"]
        for method in METHODS:
            group = [r for r in metrics if r["cohort"] == cohort and r["method"] == method]
            if not group or not group[0]["changes_total"]:
                continue
            row = group[0]
            cells = [" / ".join(fraction(r[k + "_hit"], r[k + "_total"], r[k + "_ci"])
                                for k in ("changes", "tests")) for r in group]
            lines.append("| " + " | ".join([method, str(row["median_first_position"]),
                         f'{row["median_first_failure_s"]:.3f}', *cells]) + " |")
    lines += ["", "Sources are the parent snapshots and the screen, cases, parts, scores and metrics "
              "ledgers under `results/round3/`."]
    return "\n".join(lines)
