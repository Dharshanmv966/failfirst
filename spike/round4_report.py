"""Derive the report, exact intervals and ML decision from saved Round 4 cases."""
from collections import Counter
from functools import lru_cache
import math
import random
from statistics import median

from spike.common import RESULTS, ROOT, read, record, save
from spike.final_report import fraction
from spike.metrics import BUDGETS, METHODS, interval
from spike.round4_screen import key
from spike.round4_sources import PROJECTS

CI = lru_cache(maxsize=8192)(interval)
COHORTS = ("mutants", "reconstructed A", "reconstructed B")
HEADER = "## Round 4"
BUCKETS = ("small", "large", "multi-file", "absent-file")


def ledger(part):
    return [row for repo in PROJECTS for row in read("round4/" + part + "/" + key(repo))]


def median_stats(values):
    """Invert the two-sided sign test. Unbounded endpoints when n is too small."""
    ordered = sorted(values)
    n = len(ordered)
    k = 0
    tail = 0
    while k < n // 2:
        tail += math.comb(n, k)
        if 40 * tail > 2 ** n:
            break
        k += 1
    return [median(ordered), [ordered[k - 1], ordered[-k]] if k else None]


def summaries(cases):
    groups = {}
    for case in cases:
        if case["reason"] != "kept":
            continue
        variants = [(COHORTS[0] if case["cohort"] == "mutants" else COHORTS[1], case["scores"])]
        if case.get("variant_b") == "kept":
            variants.append((COHORTS[2], case["b_scores"]))
        for variant, scores in variants:
            for score in scores:
                for repo, bucket in [(case["repo"], "all"), ("pooled", "all"),
                                     *(("pooled", b) for b in case["buckets"])]:
                    groups.setdefault((variant, repo, bucket, score["method"]), []).append(score)
    rows = []
    for (variant, repo, bucket, method), scores in sorted(groups.items()):
        row = record("aggregate", cohort=variant, repo=repo, bucket=bucket, method=method)
        row["position"] = median_stats([s["first_position"] for s in scores])
        timed = [s for s in scores if not s.get("timing_exclusion")]
        row["timed_n"] = len(timed)
        row["seconds"] = median_stats([s["first_failure_s"] for s in timed]) if timed else None
        row["duration_pct"] = median_stats([100 * s["first_failure_s"] / s["wall_s"] for s in timed]) if timed else None
        row["budget"] = {}
        for b in BUDGETS:
            hits = [s["hits"][str(b)] for s in scores]
            pairs = [(sum(h > 0 for h in hits), len(scores)), (sum(hits), sum(s["failing_tests"] for s in scores))]
            row["budget"][str(b)] = [[h, n, CI(h, n)] for h, n in pairs]
        rows.append(row)
    return rows


def ml_rule(line, original):
    if not line[1]:
        return "unmeasured"
    rate, base = line[0] / line[1], original[0] / original[1]
    if rate < .8:
        return "yes"
    if rate >= .9 and rate - base >= .1 - 1e-12:
        return "no"
    return "undetermined"


def decision(rows):
    lookup = {(r["cohort"], r["repo"], r["method"]): r["budget"]["25"][0] for r in rows if r["bucket"] == "all"}
    out = []
    for cohort in COHORTS:
        for repo in (*PROJECTS, "pooled"):
            line = lookup.get((cohort, repo, "coverage_lines"))
            if line:
                original = lookup[cohort, repo, "original"]
                out.append(dict(cohort=cohort, repo=repo, line=line[:2], original=original[:2],
                                verdict=ml_rule(line, original)))
    primary = next((r for r in reversed(out) if r["repo"] == "pooled"), None)
    if not primary:
        return out, "ML experiment justified: unmeasured (no retained Round 4 changes)."
    def pair(name):
        h, n = primary[name]
        return f"{h}/{n} ({h/n:.1%})"
    baselines = [r for r in rows if r["repo"] == "pooled" and r["bucket"] == "all"
                 and r["cohort"] == primary["cohort"] and r["method"] != "coverage_lines"]
    best = max(baselines, key=lambda r: r["budget"]["25"][0][0])
    h, n = best["budget"]["25"][0][:2]
    verdict = ml_rule(primary["line"], (h, n))
    if verdict == "undetermined":
        verdict = "borderline"
    return out, (f"ML experiment justified: {verdict} ({primary['cohort']}, 25% budget, "
                 f"line {pair('line')}, strongest baseline {best['method']} {h}/{n}, original {pair('original')}).")


def med_cell(stat):
    if stat is None:
        return "—"
    value, bounds = stat
    bounds = f"{bounds[0]:.3g}–{bounds[1]:.3g}" if bounds else "unbounded"
    return f"{value:.3g} [{bounds}]"


def render_details(rows):
    parts = ["# Round 4 paired replays", "",
             "Budget cells give detected changes / eligible changes, then detected failing tests / failing tests. "
             "Brackets give exact 95% Clopper–Pearson intervals. The median columns use two-sided, distribution-free "
             "order-statistic intervals with at least 95% coverage under independent sampling. Small samples have "
             "unbounded intervals. Related tests and changes violate independence. Wall time includes pytest startup. Identical orders may share a measured replay. Each kept case has at least two independent executions.", ""]
    last = None
    for r in rows:
        group = r["cohort"], r["repo"], r["bucket"]
        if group != last:
            last = group
            parts += ["", "## " + " · ".join(group), "",
                      "| Ranking | Timed n | First position | Seconds | % suite time | 10% | 25% | 50% |",
                      "|---|---:|---:|---:|---:|---|---|---|"]
        cells = [" / ".join(fraction(*p) for p in r["budget"][str(b)]) for b in BUDGETS]
        parts.append("| " + " | ".join([r["method"], str(r["timed_n"]), *(med_cell(r[n]) for n in ("position", "seconds", "duration_pct")), *cells]) + " |")
    return "\n".join(parts) + "\n"


def section(screens, cases, rows):
    decisions, verdict = decision(rows)
    lines = [HEADER + " · Generalization and leakage", "",
             "| Cohort at 25% | Line ranking | Original order |", "|---|---:|---:|"]
    for c in COHORTS:
        r = next((v for v in decisions if v["repo"] == "pooled" and v["cohort"] == c), None)
        counts = ["{}/{}".format(*r[m]) for m in ("line", "original")] if r else ["—", "—"]
        lines.append(f"| {c} | {counts[0]} | {counts[1]} |")
    lines += ["", "Use reconstructed B first, then A, then mutants when a more direct cohort is empty. "
              "A clear lead means at least ten percentage points. The owner's rule leaves intermediate results undecided.",
              "", "### Screening", "", "| Release | Resolved commit | Suite | Mean minutes | Result |",
              "|---|---|---:|---:|---|"]
    for s in screens:
        mins = f"{s['minutes']:.3f}" if "minutes" in s else "—"
        lines.append(f"| {s['repo']} {s['ref']} | {str(s['commit_sha'])[:12]} | {s.get('test_count', '—')} | {mins} | {s['reason']} |")
    lines += ["", "Baseline skips retain pytest's unknown outcome. Failure IDs, exceptions, dependency declarations, "
              "license evidence, deselections and individual run times are in the screen ledgers. Failed screens can "
              "show the diagnostic run time in place of a two-run mean.", "", "### Cohort accounting", "",
              "| Eligible repository | Mutants kept / attempted | Reconstructed A kept / attempted | B kept | Only fix-aware |",
              "|---|---:|---:|---:|---:|"]
    for s in screens:
        if s["eligible"]:
            repo = s["repo"]
            m, a = ([c for c in cases if c["repo"] == repo and c["cohort"] == kind] for kind in ("mutants", "reconstructed"))
            keep = lambda group: sum(c["reason"] == "kept" for c in group)
            b = Counter(c.get("variant_b") for c in a)
            lines.append(f"| {repo} | {keep(m)}/{len(m)} | {keep(a)}/{len(a)} | {b['kept']} | {b['only_fix_aware']} |")
    lines += ["", "#### Exclusions and time boxes", ""]
    for s in screens:
        if not s["eligible"]:
            explain = s.get("detail", s["reason"]).splitlines()[0]
            lines.append(f"- {s['repo']} · {s['reason']}. {len(s.get('failures', {}))} baseline failures. {explain}")
            continue
        items = []
        for part in ("mutants", "reconstructed"):
            checkpoints = read("round4/parts/" + key(s["repo"]) + "-" + part)
            status = checkpoints[0]["reason"] if checkpoints else "pending"
            drops = Counter(c["reason"] for c in cases if c["repo"] == s["repo"] and c["cohort"] == part
                            and c["reason"] != "kept")
            details = ", ".join(f"{n} {reason}" for reason, n in sorted(drops.items()))
            items.append(f"{part} {status}" + (f" ({details})" if details else ""))
        lines.append(f"- {s['repo']} · " + ". ".join(items) + ".")
    lines += ["", "A retains the fixed revision's tests. B removes changed test definitions and their parameters from "
              "the parent ranking pool and child failure set. B times come from a filtered replay when the pool changes. "
              "Dropped B replays and empty parts retain their reason in the case and part ledgers. "
              "Reconstructed fixes and mutants are separate from native real faults.",
              "", "### Stress buckets", "", "| Cohort | Small | Large | Multi-file | Absent-file |", "|---|---:|---:|---:|---:|"]
    for c in COHORTS:
        counts = {r["bucket"]: r["budget"]["25"][0][1] for r in rows if r["repo"] == "pooled" and r["method"] == "original" and r["cohort"] == c}
        lines.append("| " + " | ".join([c, *(str(counts.get(b, 0)) for b in BUCKETS)]) + " |")
    lines += ["", "Small means at most ten added plus deleted production lines. Multi-file and absent-file buckets "
              "overlap the size buckets. Absent means at least one changed production path lacks parent coverage. "
              "When all changed paths lack coverage, the plugin preserves the entire ordinary order.", "",
              "[Every ranking, budget, exact interval and time by repository, cohort and pooled stress bucket](round4/details.md). "
              "Historical itsdangerous runs used a test-controlled clock and are excluded from wall-time summaries. Timed n is shown per row. Intervals assume independence. Changes from the same codebase and failures from one change are related.",
              "", "### Line recall at 25% by repository", "", "| Cohort | Repository | Line | Original |", "|---|---|---:|---:|"]
    for r in decisions:
        lines.append(f"| {r['cohort']} | {r['repo']} | {'{}/{}'.format(*r['line'])} | {'{}/{}'.format(*r['original'])} |")
    fixes = sorted((c for c in cases if c["cohort"] == "reconstructed" and c["reason"] == "kept"),
                   key=lambda c: (c["repo"], c["parent_sha"]))
    lines += ["", "### Human-check sample", "", "Simple random sample without replacement, seed 2018, from retained A cases.", ""]
    for c in random.Random(2018).sample(fixes, min(3, len(fixes))):
        lines += [f"- {c['repo']} `{c['parent_sha']}`. Changed " + ", ".join(f"`{f}`" for f in c["changed_files"]) +
                  ". Failed " + ", ".join(f"`{n}`" for n in c["failing_ids"]) + ". First positions " +
                  ", ".join(f"{s['method']} {s['first_position']}" for s in c["scores"]) + "."]
    if not fixes:
        lines.append("No retained reconstructed fix is available to sample.")
    lines += ["", "Selection favors runnable pure-Python projects, detected mutants and reproducible failures. "
              "Screening and replay timeouts can select against larger suites. All ranking inputs precede the candidate run. "
              "This experiment supplies no native real faults."]
    return "\n".join([*lines, "", verdict])


def update_readme(rows):
    path = ROOT / "README.md"
    old = path.read_text()
    start = old.index("## Measured evidence")
    end = old.index("AI tools assisted", start)
    lines = ["## Measured evidence", "",
             "| Cohort and test budget | Ordinary pytest | File overlap | Line overlap |",
             "|---|---:|---:|---:|"]
    history = read("round3/metrics")
    for cohort in ("mutants", "reconstructed_fixes"):
        cells = []
        for m in ("original", "coverage_overlap", "coverage_lines"):
            r = next(r for r in history if r["method"] == m and r["budget"] == 10 and r["cohort"] == cohort)
            cells.append(f"{r['changes_hit']}/{r['changes_total']}")
        lines.append("| Round 3 " + cohort.replace("_", " ") + ", 10% | " + " | ".join(cells) + " |")
    for c in COHORTS:
        methods = {r["method"]: r["budget"]["25"][0] for r in rows
                   if r["repo"] == "pooled" and r["bucket"] == "all" and r["cohort"] == c}
        cells = ["{}/{}".format(*methods[m][:2]) if m in methods else "—"
                 for m in ("original", "coverage_overlap", "coverage_lines")]
        lines.append("| Round 4 " + c + ", 25% | " + " | ".join(cells) + " |")
    lines += ["", "Cells count faulty changes detected within the stated fraction of tests. "
              "Round 3 line ranking had median first-failure position 1 in both cohorts. Its mutants were easy "
              "by construction. All four reconstructed fixes came from one project and one production file, "
              "retained the tests introduced with the fix, and used suites lasting seconds. Black failed baseline. "
              "Native real faults remain at zero. Round 4 B removes fix-aware tests; a dash means no denominator.",
              "", decision(rows)[1], "",
              "See the [Round 3 ledger](results/round3/metrics.jsonl), [Round 4 ledger](results/round4/metrics.jsonl), "
              "[feasibility report](results/feasibility_report.md) and [resume commands](STATUS.md).", "", ""]
    path.write_text(old[:start] + "\n".join(lines) + old[end:])


def status(screens, cases, rows):
    parts = [p for repo in PROJECTS for c in ("mutants", "reconstructed")
             for p in read("round4/parts/" + key(repo) + "-" + c)]
    eligible = sum(s["eligible"] for s in screens)
    counts = Counter(c["cohort"] for c in cases if c["reason"] == "kept")
    states = Counter(p["reason"] for p in parts)
    return "\n".join(["# FailFirst status", "", "## Done", "",
        f"Round 4 screened {len(screens)} releases. {eligible} were eligible. Retained {counts['mutants']} mutants and "
        f"{counts['reconstructed']} reconstructed fixes. See the feasibility report and per-repository checkpoints.",
        "", decision(rows)[1], "", "## Next and blockers", "",
        f"Saved {len(parts)} of {2 * eligible} eligible repository/cohort checkpoints. Dispositions: " +
        (", ".join(f"{n} {s}" for s, n in sorted(states.items())) or "pending") + ".",
        "Normal resume keeps completed cases and continues time-boxed parts. Use `--retry-excluded` for failed "
        "installs, screens or replays. Limit a retry with `--repo pallets/click --cohort reconstructed`. "
        "A repository may exhaust its matching fixes before reaching the target. The original gate remains PIVOT.",
        "", "## Exact Mac Terminal commands", "", "Run from the checkout, then wait for the background job before verifying.", "",
        "```sh", 'cd "$HOME/Documents/ChatGPT/failfirst 2/FailFirst"', "source .venv/bin/activate", "mkdir -p .work/unit-tmp",
        'export TMPDIR="$PWD/.work/unit-tmp"', "unsetopt BG_NICE", "nohup caffeinate -i python3.12 -m spike.round4 --cohort mutants --repo pypa/packaging --repo pallets/jinja --repo python-attrs/attrs --minutes 25 > .work/round4.log 2>&1 &",
        "round4_pid=$!", 'wait "$round4_pid"', "tail -n 30 .work/round4.log",
        "python3.12 -m spike.round4_report && python3.12 -m spike.verify && python3.12 -m spike.checkpoint 4",
        "git diff --stat", "git add results/round4 results/verification.jsonl results/feasibility_report.md README.md STATUS.md",
        'git diff --cached --quiet || git commit -m "Refresh measured Round 4 cohorts"', "```", "",
        "If you choose to publish the local commits, run `git push origin main` yourself.", ""])


def write():
    cases = ledger("mutants") + ledger("reconstructed")
    screens = ledger("screens")
    rows = summaries(cases)
    from spike.round4_crosscheck import check
    body = section(screens, cases, rows)
    check(rows, body)
    save("round4/metrics", rows)
    path = RESULTS / "round4/details.md"
    path.write_text(render_details(rows))
    path = RESULTS / "feasibility_report.md"
    history = path.read_text().split("\n" + HEADER + " ·")[0]
    history = history[history.index("## Stage 1"):].rstrip()
    key_table = body.split("\n\n")[1]
    path.write_text("# FailFirst feasibility report\n\n### Round 4 change recall at 25%\n\n" +
                    key_table + "\n\n" + history + "\n\n" + body + "\n")
    update_readme(rows)
    (ROOT / "STATUS.md").write_text(status(screens, cases, rows))
    print(decision(rows)[1], flush=True)


if __name__ == "__main__":
    write()
