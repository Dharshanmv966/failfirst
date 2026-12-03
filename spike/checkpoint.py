"""Render stage sections and status from the durable JSONL ledger."""
import argparse
from spike.common import ROOT, RESULTS, read
from spike.final_report import section4
from spike.round3_report import section as round3_section
from spike.round2_report import section as followup_section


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
    tools = read("toolchain")
    if tools:
        t = tools[0]
        out += ["", f"Independent toolchain preflight on Python {t['python_version']}: {t['reason']}. "
                "See `toolchain.jsonl`. Source acquisition and tool installation are separate observations."]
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


SECTIONS = [section1, section2, section3, section4]


def checkpoint(stage):
    sections = [fn() for fn in SECTIONS[:stage]]
    followup = stage == 4 and read("round2/decision")
    if followup:
        sections.append(followup_section())
    if stage == 4:
        sections.append(round3_section())
    path = RESULTS / "feasibility_report.md"
    tmp = path.with_suffix(".tmp")
    tmp.write_text("# FailFirst feasibility report\n\n" + "\n\n".join(sections) + "\n")
    tmp.replace(path)
    blocked = not any(r["selected"] for r in read("screen"))
    status = ["# FailFirst status", "", f"Checkpoint through stage {stage}.", "", "## Done", "",
              "The repository screen and pinned-environment harness are implemented. "
              "See results/feasibility_report.md for the measured dispositions."]
    if stage == 4:
        d, = read("decision")
        status += ["", f"Gate: **{d['decision']}**. Qualified real changes: {d['real']}. Retained mutants: {d['mutants']}. "
                   "Per-stage ledgers and the walkthrough are available."]
    status += ["", "## In progress", "", "No jobs running at this checkpoint.", "", "## Next", "",
               "Restore upstream access and repeat the full batch." if blocked else
               "Review the report, exclusions and decision against the gate.", "", "## Blockers", "",
               "No qualifying baseline. See results/screen.jsonl for the exact checkout, installation or suite error."
               if blocked else "See each source ledger for exclusions.", "", "## Resume", "",
               "From this repository root, enable outbound DNS and HTTPS for github.com, pypi.org and files.pythonhosted.org. "
               "The batch checkpoints each stage in a local commit when its outputs change.",
               "", "```sh", 'PYTHON="$(command -v python3.12 || echo "$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3.12")"',
               'mkdir -p .work', 'nohup "$PYTHON" -m spike.run > .work/batch.log 2>&1 &',
               'tail -n 30 .work/batch.log', "```", ""]
    if followup:
        d = followup[0]
        state = "Round 3 has checkpoints. See results/round3/parts.jsonl for each part." if read("round3/parts") else "Round 3 upstream measurements and Black experiments are **not yet run**."
        status = ["# FailFirst status", "", "## Done", "",
                  "The editable pytest plugin captures parent-line ranges, ranks the complete serial suite "
                  "and preserves collection order on a snapshot error. Round 3 measures six full-suite orders.",
                  "", f"Existing evidence includes {d['mutants']} retained mutants, {d['reverted']} reconstructed fixes "
                  f"and {d['real']} eligible native faults. Combined gate **{d['decision']}**.",
                  "", "## Next", "", state, "",
                  "Run these commands in the updated checkout on a networked Mac. The runner saves each case "
                  "and each part. Repeat its command after an interruption. Use `--retry-excluded` to retry "
                  "failed installations or other exclusions.", "", "## Mac commands", "",
                  "```sh", 'cd "$HOME/Documents/ChatGPT/failfirst 2/FailFirst"',
                  "python3.12 -m venv .venv", "source .venv/bin/activate",
                  "python -m pip install -c spike/toolchain.txt -e .", "mkdir -p .work", "caffeinate -i python3.12 -m spike.round3 > .work/round3.log 2>&1",
                  "tail -n 30 .work/round3.log", "python3.12 -m spike.verify && python3.12 -m spike.checkpoint 4",
                  "git diff --stat", "git add results/round3 results/verification.jsonl results/feasibility_report.md STATUS.md",
                  'git commit -m "Record measured Round 3 cohorts and verification"', "git push origin main",
                  "```", "", "Inspect the report and exclusions before committing or pushing. "
                  "The fixture demo and capture/rank commands are in README.md.", ""]
    (ROOT / "STATUS.md").write_text("\n".join(status))
    if stage == 4 and read("round4/sources"):
        from spike.round4_report import write
        write()



if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", type=int, choices=range(1, len(SECTIONS) + 1))
    checkpoint(p.parse_args().stage)
