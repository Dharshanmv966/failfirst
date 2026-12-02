"""Render stage sections and status from the durable JSONL ledger."""
import argparse
from spike.common import ROOT, RESULTS, read


def section1():
    rows = read("screen")
    out = ["## Stage 1 · Repository screening", "",
           "| Repository | Release | Result | Mean full-suite minutes |",
           "|---|---|---|---:|"]
    for r in rows:
        minutes = f'{r["mean_s"] / 60:.3f}' if "mean_s" in r else "—"
        out.append(f'| {r["repo"]} | {r["ref"]} | {r["reason"]} | {minutes} |')
    out += ["", f"Selected {sum(r['selected'] for r in rows)} of {len(rows)} candidates. "
            "A dash means no timing was measured. See `screen.jsonl` and `baseline/`."]
    return "\n".join(out)


def section2():
    r, = read("mutation_summary")
    lines = ["## Stage 2 · Controlled defects", "",
             f"Target {r['requested']}. Generated {r['generated']}, retained {r['kept']}. Status: {r['reason']}.",
             "", "| Disposition | Count |", "|---|---:|"]
    counts = {"timeout": r["timeout"], "install_error": r["install_error"],
              "no_detected_failure": r["survived"], **r["drops"]}
    lines.extend(f"| {k} | {v} |" for k, v in counts.items())
    lines += ["| Proven equivalent | Unmeasured |", "",
              "A surviving mutant can expose a gap in the tests or preserve behavior. "
              "A passing suite alone cannot distinguish those cases. Source: `mutation_summary.jsonl`."]
    return "\n".join(lines)


def section3():
    from collections import Counter
    attempts, scopes = read("real_attempts"), read("real_scope")
    done = sum(r["replay_complete"] for r in attempts)
    lines = ["## Stage 3 · Real changes", "",
             f"Completed {done}/{len(attempts)} enumerated real-case replays. "
             + (f"Replay success {done / len(attempts):.1%}." if attempts else "Replay success undefined."),
             "The denominator includes named cases blocked during acquisition. "
             "The historical window contributes only identifiable commits.", "",
             "| Source | Attempted unit | Disposition |", "|---|---|---|"]
    for r in attempts:
        lines.append(f'| {r["source"]} | {r["defect_group_id"]} | {r["reason"]} |')
    for r in scopes:
        if r["source"] != "bugsinpy":
            lines.append(f'| {r["source"]} | {r["enumerated"]} identified | {r["reason"]} |')
    lines += ["", "Replay success requires complete parent and candidate suites plus a repeat when needed. "
              "A green replay can succeed without discovering a fault. See `real_attempts.jsonl` and `real_scope.jsonl`."]
    return "\n".join(lines)


SECTIONS = [section1, section2, section3]


def checkpoint(stage):
    sections = [fn() for fn in SECTIONS[:stage]]
    path = RESULTS / "feasibility_report.md"
    tmp = path.with_suffix(".tmp")
    tmp.write_text("# FailFirst feasibility report\n\n" + "\n\n".join(sections) + "\n")
    tmp.replace(path)
    blocked = not any(r["selected"] for r in read("screen"))
    status = ["# FailFirst status", "", f"Checkpoint through stage {stage}.", "",
              "## Done", "", "See results/feasibility_report.md for measured outcomes.", "",
              "## In progress", "", "No background runs at this checkpoint.", "", "## Next", "",
              "Rerun the stages after restoring source and wheel access." if blocked else
              "Continue from the last completed stage.", "", "## Blockers", "",
              "No qualifying baseline. See results/screen.jsonl for each acquisition or test failure."
              if blocked else "See the stage ledgers for individual exclusions.", "", "## Resume", "",
              "From the repository root, with outbound DNS and HTTPS to github.com, pypi.org and files.pythonhosted.org:", "",
              "```sh", 'PYTHON="$(command -v python3.12 || echo "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3.12")"',
              '"$PYTHON" -m unittest discover -v']
    for n in range(1, stage + 1):
        status += [f'"$PYTHON" -m spike.stage{n}', f'"$PYTHON" -m spike.checkpoint {n}']
    (ROOT / "STATUS.md").write_text("\n".join(status + ["```", ""]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", type=int, choices=range(1, len(SECTIONS) + 1))
    checkpoint(p.parse_args().stage)
