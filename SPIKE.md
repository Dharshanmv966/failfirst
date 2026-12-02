# SPIKE — feasibility, in stages (pace-independent)

Question: can we get enough REAL, reproducible faulty changes + per-test outcomes to evaluate FailFirst
honestly? No ML, API, database server, dashboard or AWS in this spike.

Rules: work one stage at a time; each stage ends when its "Done when" list is true. Hours are a budget,
not a deadline. If total active time passes ~25 h, stop and decide with what exists.

Row schema for everything in results/ (JSONL, importable to Postgres later):
repo, commit_sha, parent_sha, test_id, outcome, duration_s, source(mutation|historical|bugsinpy|pr),
defect_group_id, run_id

## Stage 1 — One repo, reproducible per-test data  (budget 3–5 h)
- Shortlist 3 small public pytest repos (full suite < ~2 min, installable pinned deps, permissive licence).
  Verify by actually installing and running; never assume. Choose the best one.
- Script: given repo + commit -> git worktree -> venv -> install -> `pytest --junitxml` and pytest-cov with
  `--cov-context=test` -> JSONL rows + test->files coverage map.
Done when: two runs of the same commit give identical outcomes; results/ has rows + coverage map;
time per full run is recorded.

## Stage 2 — Controlled defects (mutation)  (budget 4–6 h)
- Tiny AST mutator (< 150 lines, owner must understand it): comparison, arithmetic, boolean operators,
  return-constant changes. (mutmut only for comparison.)
- ~60 mutants in covered files. For EACH run the FULL suite (not only selected tests).
- Keep a mutant only if baseline passes, >=1 test fails, and it reproduces on rerun. Drop and COUNT
  timeouts, equivalent mutants, install errors. Set defect_group_id.
Done when: results/ has kept mutants with per-test outcomes + a table of drop reasons.

## Stage 3 — Real defects  (budget 4–6 h, hard time-box)
- Try 3–5 BugsInPy bugs; separately replay ~30 consecutive commits of the chosen repo; if easy, failing
  PR-head commits via `gh`.
- Record every failure reason (install, collection, flaky, pre-existing). Not reproducing is a valid finding.
Done when: results/ has the real faulty changes found (even few) + reasons for every exclusion.

## Stage 4 — Baselines + decision  (budget 3–4 h)
- Rankings: original order, seeded random, fastest-first, last-failed-first (where history exists),
  coverage-overlap (changed files from diff -> tests covering them, PREVIOUS coverage only).
- Per faulty change: position of first failing test; % of tests needed to catch it (recall at 10/25/50% budget).
  Aggregate with exact binomial intervals. Keep mutation and real results SEPARATE.
- Write results/feasibility_report.md: counts, replay success rate, minutes per run, drop reasons,
  baseline table, honest caveats.
- Gate (judgment values): GO if >= ~40 independent reproducible faulty changes, >= 2 repos, >= ~50% replay
  success. Else PIVOT: non-ML prioritizer, or FaultBench. State the decision and why.
Note: coverage-overlap will likely look near-perfect on mutants (single-line faults). Do not treat that as a
win; real defects are the meaningful test.
