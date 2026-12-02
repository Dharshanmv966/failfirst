"""Format the measured baseline tables, caveats and gate for the stage checkpoint."""
from spike.common import read
from spike.metrics import METHODS


def fraction(hit, total, bounds):
    if not total:
        return "—"
    return f"{hit}/{total} [{bounds[0]:.1%}, {bounds[1]:.1%}]"


def section4():
    d, = read("decision")
    rows = read("metrics")
    lines = ["## Stage 4 · Baselines and decision", "",
             f"**{d['decision']}** under the owner's judgment thresholds. "
             f"Eligible real faulty changes: {d['real']}, contributing repositories: {d['repos']}, kept mutants: {d['mutants']}. "
             f"End-to-end real replay success (two-sided exact interval): "
             + fraction(d['replay_complete'], d['enumerated'], d['replay_ci']) + ".", ""]
    if not d["real"] and not d["mutants"] and any(r["reason"] == "source_unavailable" for r in read("screen")):
        lines += ["GitHub source acquisition failed during DNS resolution. "
                  "The named benchmark cases share that infrastructure failure. "
                  "Their replay fraction measures this batch only. No upstream test duration, coverage or recall was observed.", ""]
    if any(r["method"] == "coverage_lines" and not r.get("line_evidence") for r in read("rankings")):
        lines += ["Rows with missing parent ranges or diff hunks use the file fallback for coverage_lines. "
                  "Round 3 collects new line snapshots for a paired comparison.", ""]
    for cohort, title in (("mutation", "Controlled mutations"), ("real", "Real changes")):
        lines += [f"### {title}", "",
                  "Each budget cell shows faulty-change recall followed by failing-test recall. "
                  "Fractions give hits/eligible units, with two-sided exact intervals. A dash indicates an empty denominator.", "",
                  "| Ranking | Changes | Median first position | Median suite % to first | 10% | 25% | 50% |",
                  "|---|---:|---:|---:|---|---|---|"]
        for method in METHODS:
            group = [r for r in rows if r["cohort"] == cohort and r["method"] == method]
            if not group:
                continue
            r = group[0]
            cells = []
            for g in group:
                cells.append(" / ".join([fraction(g["changes_hit"], g["changes_total"], g["changes_ci"]),
                                         fraction(g["tests_hit"], g["tests_total"], g["tests_ci"])]))
            pos, pct = r["median_first_position"], r["median_percent_to_first"]
            lines.append("| " + " | ".join([method.replace("_", " "), str(r["changes_total"]),
                         str(pos) if pos is not None else "—", f"{pct:.1f}%" if pct is not None else "—", *cells]) + " |")
        lines.append("")
    lines += ["### Interpretation", "",
              f"The full gate requires at least {d['full_min_real']} independent real faulty changes from "
              f"{d['full_min_repos']} repositories and {d['full_min_rate']:.0%} replay success. "
              f"The adjusted gate requires {d['adjusted_real'][0]}–{d['adjusted_real'][1]} real changes and "
              f"at least {d['adjusted_min_mutants']} mutants. All other outcomes lead to PIVOT.", "",
              ("The gate selects the non-ML prioritizer. "
               "Ranking performance on naturally failing CI changes remains unmeasured."
               if d['decision'] == "PIVOT" and not d["real"] else
               "Interpret comparisons within the measured cohort and the gate's sample limits."), "",
              "Orders use the parent collection, timing, outcomes and coverage together with the Git diff. "
              "The legacy file baseline preserves parent order on equal file scores. The line experiment also "
              "uses preceding failures and durations as tie breakers before parent order. "
              "Each budget uses the floor of its fraction of the suite. Skips occupy budget slots and count as unknown. "
              "Missing or changed manifests are excluded and logged. First position is one-based.", "",
              "Coverage overlap can look strong when a mutant changes one already-covered file. Mutants share code and tests. "
              "Related commits and multiple failing tests on a single change also violate simple independence assumptions. "
              "The requested binomial intervals are descriptive under those dependencies.", "",
              f"Precision illustration, separate from observations: with {d['example_hits']}/{d['example_trials']} detections, "
              f"the {d['confidence']:.0%} *one-sided* exact lower bound is {d['example_one_sided_lower']:.2%}. "
              f"The lower endpoint of the *two-sided* interval used in the tables is {d['example_two_sided'][0]:.2%}.", "",
              "Machine-readable sources: `rankings.jsonl` (per change), `metrics.jsonl` (aggregates), "
              "and `decision.jsonl` (gate, thresholds and precision illustration)."]
    for v in read("verification"):
        lines += ["", f"Offline engineering checks: {v['tests_run']} run, {v['failures']} failures, "
                  f"{v['errors']} errors, {v['skips']} skipped. Schema and gate checks: {v['schema_and_gate']}. "
                  "These checks use local fixtures and contribute no experiment samples. See `verification.jsonl`."]
    return "\n".join(lines)
