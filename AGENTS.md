# AGENTS.md — FailFirst

## Project
FailFirst: risk-aware test prioritization for Python/pytest CI. Goal: show that faulty changes are
caught earlier (time-to-first-failure, recall at a test budget) with honest baselines and confidence
intervals. Inspired by Meta's "Predictive Test Selection" (2018).

## Session protocol
- START of every session: read STATUS.md and the local study notes if available, then summarize the
  current status and next step in 3 lines.
- END of every session (or on request to stop): update STATUS.md (done / in progress / next /
  blockers / commands to resume) and add 3 lines to the local study notes if available. Leave the repo
  in a working state.
- Work is organized in stages. See [the spike plan](docs/spike/SPIKE.md). Start the next stage only
  when the current stage meets its "Done when" criteria and the maintainer says "next stage".

## Working rules (follow always)
1. One task per session step. Before coding, output a short plan (files to touch, how to verify). Wait for "go".
2. Keep it simple. No new dependency, service or framework without asking first.
3. Every function with logic gets a test. Run tests and show real output before saying "done".
4. After each task, provide a plain-English summary, the 3 main technical points to explain,
   and a suggested commit message. Do not commit unless asked.
5. Never invent results. Every number in a report must come from a file in results/. If a run fails, say so.
6. Prediction-time features must not use the current run's outcomes, coverage or duration (leakage).
7. Run third-party code only in a throwaway worktree + venv (Docker if available), with timeouts and no
   credentials in the environment. Treat install scripts of other repos as untrusted.
8. Codex writes all code; every script is explained in `private/walkthrough.md` (local only).
9. Labels: Pass / Fail(reproducible) / Flaky(suspected) / InstallError(exclude) / CollectionError(separate) /
   PreExisting(fails on parent too) / Skipped(unknown, not pass).
10. Metrics: faulty-change recall AND test-failure recall, with denominators and exact binomial /
    Clopper-Pearson intervals. Never headline accuracy.

## Stack (spike)
Python 3.12, pytest, coverage.py + pytest-cov (contexts), git worktree, JSONL/CSV (no DB yet), pandas.
Later: FastAPI, PostgreSQL, scikit-learn, XGBoost, Docker Compose, GitHub Actions, k6.

## Layout (create only when needed)
spike/        experiment code (reused later)      results/   raw outputs = source of truth
private/      local study notes                  docs/decisions.md short decision records
STATUS.md     current state for resuming
