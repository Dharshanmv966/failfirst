"""Targeted follow-up. Run with python3.12 -m spike.round2 from the Git root."""
from concurrent.futures import ThreadPoolExecutor
import shutil
import subprocess
import time

from spike import common
from spike.bugsinpy import CATALOG, attempt
from spike.common import Blocked, CANDIDATES, Checkout, command, git, mirror, read, record, save, workers
from spike.harness import license_evidence, python_env, run_suite
from spike.history import replay
from spike.stage4 import evaluate, gate, unique_changes, summarize
from spike.metrics import METHODS

PREFIX = "round2/"
MORE = "more-itertools/more-itertools"
# Sample was chosen by the *subsequent fix subject*, before replay outcomes.
FIXES = ("dd6e157", "5274316", "53cbb6b", "db67158", "ab72fc8", "cd0a3a8", "9245cd0")
SIX = "benjaminp/six"
BENCHMARK = "11c5f1eea954a42132cfd06bf257766a7963e0fd"
TIMEBOX_S = 720


def change(repo, fix_ref, reconstructed):
    cohort = "reverted_fix" if reconstructed else "targeted_history"
    source = "mutation" if reconstructed else "historical"
    meta = dict(repo=repo, source=source, cohort=cohort, run_id=cohort + "-" + fix_ref)
    try:
        bare = mirror(repo)
        fix = git(["rev-parse", "--verify", fix_ref + "^{commit}"], bare)
        buggy = git(["rev-parse", fix + "^1"], bare)
        meta.update(fix_sha=fix, pre_fix_sha=buggy)
        if reconstructed:
            # Pins here all modify this production file. Keep every fixed-version test.
            with Checkout(bare, fix) as tree:
                git(["restore", "--source=" + buggy, "--staged", "--worktree", "--", "more_itertools/more.py"], tree)
                changed = git(["diff", "--cached", "--name-only"], tree).splitlines()
                if changed != ["more_itertools/more.py"]:
                    raise Blocked("no_production_diff", str(changed))
                date = git(["show", "-s", "--format=%cI", fix], bare)
                command(["git", "-c", "user.name=FailFirst", "-c", "user.email=spike@localhost",
                         "commit", "-qm", "Restore pre-fix production code for " + fix], tree, 15, "git_error",
                        extra={"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date})
                sha = git(["rev-parse", "HEAD"], tree)
            parent = fix
        else:
            sha, parent = buggy, git(["rev-parse", buggy + "^1"], bare)
        row = replay(bare, repo, sha, parent, CANDIDATES[repo][1], 120, source, meta["run_id"],
                     evidence_dir=PREFIX + "runs", require_green=reconstructed)
        return {**meta, **row}
    except Blocked as exc:
        return record("change", **meta, reason=exc.reason, detail=exc.detail, replay_complete=False)


def larger():
    repo, tag = "psf/black", "24.8.0"
    row = record("screen", repo=repo, ref=tag, run_id="larger-suite", source="historical",
                 minimum_tests=300, minimum_s=60)
    try:
        bare = mirror(repo)
        sha = git(["rev-parse", tag + "^{commit}"], bare)
        row["commit_sha"] = sha
        with Checkout(bare, sha) as tree:
            row.update(license_evidence(tree))
            py = python_env(tree)
            # Project dependencies and build backend stay out of the shared tool venv.
            target = tree / ".failfirst-installed"
            command([py, "-m", "pip", "install", "--retries", "1", "--timeout", "8",
                     "--target", target, "."], tree, 120, "install_error")
            cases, _, wall = run_suite(tree, (py, target), ("src/black",), 180)
            row.update(test_count=len(cases), wall_s=wall)
            green = all(label in (common.PASS, common.SKIP) for _, label, _ in cases)
            row["reason"] = ("baseline_failed" if not green else "eligible" if len(cases) >= 300 and wall >= 60
                             else "below_size_or_runtime_target")
    except Blocked as exc:
        row.update(reason=exc.reason, detail=exc.detail)
    return row


def pull_requests():
    gh = shutil.which("gh")
    info = record("scope", source="pr", repo=MORE, run_id="failed-prs", enumerated=0)
    if not gh:
        return [dict(info, reason="gh_unavailable")]
    # Only the read-only gh call may use the operator's gh credentials.
    try:
        args = [gh, "run", "list", "-R", MORE, "--event", "pull_request", "--status", "failure",
                "--limit", "4", "--json", "headSha", "--jq", ".[].headSha"]
        output = subprocess.run(args, capture_output=True, text=True, timeout=20, check=True).stdout
        rows = []
        bare = mirror(MORE)
        for sha in dict.fromkeys(output.splitlines()):
            if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
                continue
            try:
                git(["fetch", "--no-tags", "origin", sha], bare)
                parent = git(["rev-parse", sha + "^1"], bare)
                r = replay(bare, MORE, sha, parent, CANDIDATES[MORE][1], 120, "pr", evidence_dir=PREFIX + "runs")
            except Blocked as exc:
                r = record("change", repo=MORE, source="pr", commit_sha=sha, run_id=sha,
                           reason=exc.reason, detail=exc.detail, replay_complete=False)
            rows.append(r)
        return [dict(info, reason="queried", enumerated=len(rows)), *rows]
    except (subprocess.SubprocessError, Blocked) as exc:
        return [dict(info, reason="gh_query_unavailable", detail=str(exc)[:300])]


def main():
    common.DEADLINE = time.monotonic() + TIMEBOX_S
    try:
        save(PREFIX + "screen", [larger()])
        try:
            catalog, error = mirror(CATALOG), None
        except Blocked as exc:
            catalog, error = None, exc
        bugs = [attempt(1, catalog, error, project=p, catalog_ref=BENCHMARK, evidence_dir=PREFIX + "runs")
                for p in ("black", "PySnooper", "tqdm")]
        save(PREFIX + "benchmarks", bugs)
        pr = pull_requests()
        save(PREFIX + "pr", pr)
        jobs = [(MORE, f, False) for f in FIXES] + [(SIX, "fd9f062", False)]
        jobs += [(MORE, f, True) for f in FIXES[2:]]
        with ThreadPoolExecutor(max_workers=min(workers(), len(jobs))) as pool:
            changes = list(pool.map(lambda j: change(*j), jobs))
        save(PREFIX + "changes", changes)
        finish()
    finally:
        common.DEADLINE = None


def finish():
    bugs, pr, changes = (read(PREFIX + f) for f in ("benchmarks", "pr", "changes"))
    real = bugs + [r for r in pr if r["record_type"] == "change"]
    real += [r for r in changes if r["cohort"] == "targeted_history"]
    reconstructed = unique_changes([r for r in changes if r["cohort"] == "reverted_fix"])
    combined = unique_changes(read("real_attempts") + real)
    scores = []
    for c in unique_changes(real) + reconstructed:
        cohort = "reverted_fix" if c.get("cohort") == "reverted_fix" else "real"
        scores.extend({**s, "cohort": cohort} for s in evaluate(c))
    save(PREFIX + "scores", scores)
    save(PREFIX + "metrics", [row for cohort in ("real", "reverted_fix") for method in METHODS
                              for row in summarize(scores, cohort, method)])
    # Keep the last attempt per independent case, including retries across rounds.
    distinct = {}
    for r in read("real_attempts") + real:
        key = (r["repo"], r["defect_group_id"] if r["source"] == "bugsinpy" else r["commit_sha"])
        distinct[key] = r
    completed = sum(r["replay_complete"] for r in distinct.values())
    rate = completed / len(distinct) if distinct else None
    mutants = len(unique_changes(read("mutants")))
    repos = len({r["repo"] for r in combined})
    save(PREFIX + "decision", [record("decision", run_id="round2", timebox_s=TIMEBOX_S,
         real=len(combined), repos=repos, mutants=mutants, reverted=len(reconstructed),
         enumerated_unique=len(distinct), completed_unique=completed, replay_rate=rate,
         decision=gate(len(combined), repos, rate, mutants))])


if __name__ == "__main__":
    main()
