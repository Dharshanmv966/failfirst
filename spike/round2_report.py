"""Build the follow-up section using its own ledgers."""
from collections import Counter

from spike.common import read
from spike.final_report import fraction
from spike.metrics import METHODS


def section():
    decision = read("round2/decision")
    if not decision:
        return ""
    d, = decision
    changes = read("round2/changes")
    native = [r for r in changes if r["cohort"] == "targeted_history"]
    reverted = [r for r in changes if r["cohort"] == "reverted_fix"]
    lines = ["## Targeted follow-up", "",
             f"**{d['decision']} to the non-ML prioritizer.** Across both rounds there are {d['real']} eligible "
             f"real faulty changes and {d['mutants']} controlled mutants. The follow-up reproduced "
             f"{d['reverted']}/{len(reverted)} reconstructed fixes. These form a separate, semi-real cohort.", "",
             f"The execution time limit was {d['timebox_s'] // 60} minutes. Selected actual commits immediately preceding "
             "named fixes, using fix subjects before replay. Reconstructed candidates restore the pre-fix production "
             "file on the fixed commit and retain its tests. Their passing fixed snapshot supplies ranking features.", "",
             "| Source | Outcome |", "|---|---|",
             f"| Targeted native history | {len(native)} attempted. "
             + ", ".join(f"{n} {k}" for k, n in sorted(Counter(r["reason"] for r in native).items())) + " |"]
    for r in read("round2/benchmarks"):
        lines.append(f'| BugsInPy {r["run_id"]} | CPython {r.get("required_python", "unknown")}, {r["reason"]} |')
    for r in read("round2/screen"):
        lines.append(f'| Larger suite, {r["repo"]} {r["ref"]} | {r["reason"]}. '
                     + (f'{r["test_count"]} tests in {r["wall_s"]:.2f}s.' if "wall_s" in r else "Runtime unmeasured.") + " |")
    for r in read("round2/pr"):
        if r["record_type"] == "scope":
            lines.append(f'| PR heads | {r["enumerated"]} identified, {r["reason"]} |')
    if any("pypi.org" in (r.get("detail") or "") and "hatchling" in (r.get("detail") or "") for r in read("round2/screen")):
        lines += ["", "Black's modern release was already in the Git cache. Its build stopped when pip "
                  "could not resolve PyPI to download hatchling. The original BugsInPy Black failures "
                  "were different: their cryptography build could not import pkg_resources on the fallback interpreter."]
    lines += ["", f"Combined completion is {d['completed_unique']}/{d['enumerated_unique']} unique real attempts "
              f"({d['replay_rate']:.1%}). A retried benchmark case contributes once, with its latest result. "
              "A complete suite with a changed manifest can count as a completed replay and still be excluded from rankings.", "",
              "### Reconstructed fixes", "",
              "Budget cells show change-level hits/total and two-sided 95% exact intervals. "
              "The per-test denominators and intervals are in `round2/metrics.jsonl`.", "",
              "| Ranking | Median first failing position | 10% | 25% | 50% |", "|---|---:|---|---|---|"]
    rows = read("round2/metrics")
    for m in METHODS:
        group = [r for r in rows if r["cohort"] == "reverted_fix" and r["method"] == m]
        if not group:
            continue
        pos = group[0]["median_first_position"]
        cells = [fraction(r["changes_hit"], r["changes_total"], r["changes_ci"]) for r in group]
        lines.append("| " + " | ".join([m.replace("_", " "), str(pos) if pos is not None else "—", *cells]) + " |")
    lines += ["", "These fixes come from one project and touch the same production file. "
              "File coverage gives many tests equal priority. The sample cannot establish CI time savings.", ""]
    for r in read("round2/demo"):
        if r["reason"] == "completed":
            lines.append(f'- Live pytest, {r["run_id"]}: first failure at {r["first_position"]}/{r["total_tests"]}, '
                         f'full suite {r["wall_s"]:.2f}s. Outcomes match original: {r["same_outcomes_as_original"]}.')
        else:
            lines.append(f'- Live pytest, {r["run_id"]}: {r["reason"]}.')
    lines += ["", "Sources: `round2/changes.jsonl`, `benchmarks.jsonl`, `screen.jsonl`, `pr.jsonl`, "
              "`scores.jsonl`, `metrics.jsonl`, `demo.jsonl` and `decision.jsonl`, all under `results/round2/`."]
    return "\n".join(lines)
