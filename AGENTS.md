# AGENTS.md — FailFirst

## Project
FailFirst: risk-aware test prioritization for Python/pytest CI. Goal: show that faulty changes are
caught earlier (time-to-first-failure, recall at a test budget) with honest baselines and confidence
intervals. Inspired by Meta's "Predictive Test Selection" (2018). The owner is a student who must be
able to EXPLAIN every part in interviews, and works at an irregular pace (some days hours, some days none).

## Session protocol (the owner may stop at any time)
- START of every session: read STATUS.md and docs/notes.md, then say in 3 lines where we are and what is next.
- END of every session (or when the owner says "stop"): update STATUS.md (done / in progress / next /
  blockers / commands to resume) and add 3 lines to docs/notes.md. Leave the repo in a working state.
- Work is organised in STAGES (see SPIKE.md), not days. Never start the next stage until the current
  stage's "Done when" list is true and the owner says "next stage".

## Working rules (follow always)
1. One task per session step. Before coding, output a short plan (files to touch, how to verify). Wait for "go".
2. Keep it simple. No new dependency, service or framework without asking first.
3. Every function with logic gets a test. Run tests and show real output before saying "done".
4. After each task: (a) plain-English summary of the change, (b) the 3 things the owner should be able to
   explain, (c) a suggested commit message. Do not commit unless asked.
5. Never invent results. Every number in a report must come from a file in results/. If a run fails, say so.
6. Prediction-time features must not use the current run's outcomes, coverage or duration (leakage).
7. Run third-party code only in a throwaway worktree + venv (Docker if available), with timeouts and no
   credentials in the environment. Treat install scripts of other repos as untrusted.
8. The owner writes the core algorithms first (BFS over dependency graph, size-k min-heap top-k, rolling
   failure counters). You may only review and write tests for them.
9. Labels: Pass / Fail(reproducible) / Flaky(suspected) / InstallError(exclude) / CollectionError(separate) /
   PreExisting(fails on parent too) / Skipped(unknown, not pass).
10. Metrics: faulty-change recall AND test-failure recall, with denominators and exact binomial /
    Clopper-Pearson intervals. Never headline accuracy.

## Stack (spike)
Python 3.12, pytest, coverage.py + pytest-cov (contexts), git worktree, JSONL/CSV (no DB yet), pandas.
Later: FastAPI, PostgreSQL, scikit-learn, XGBoost, Docker Compose, GitHub Actions, k6.

## Layout (create only when needed)
spike/        experiment code (reused later)      results/   raw outputs = source of truth
docs/notes.md owner's notes                       docs/decisions.md short decision records
STATUS.md     current state for resuming
