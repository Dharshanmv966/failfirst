# Running and explaining FailFirst

Run commands from the Git root, using Python 3.12. The experiments need git and outbound package/source access. The spike's own tests use the standard library.

## Stage 1 · Establish a baseline

Run `python3.12 -m spike.stage1` to screen all candidates, or `python3.12 -m spike.harness benjaminp/six 1.17.0` for a single release.

| Script | What it does |
|---|---|
| spike/common.py | Provides JSONL records, atomic writes, git mirrors, disposable checkouts, clean subprocess environments and a shared pinned tool venv. The stage commands exercise these helpers. |
| spike/stage1.py | Runs two full suites for each available candidate, compares IDs and labels, and selects by measured wall time. A failed checkout produces a reason in screen.jsonl. |
| spike/harness.py | Installs the checked-out project, launches pytest, and joins JUnit results to pytest collection order. It records wall time separately from per-test duration. |
| spike/probe_plugin.py | Puts the original pytest node ID into each JUnit case and writes the ordered collection list. If the lists disagree, the harness excludes the incomplete run. |
| spike/export_coverage.py | Reads coverage contexts inside the tool venv and maps each node ID to the production files executed in its setup, test and teardown. The harness invokes it. |

### Three things to explain in an interview

1. A commit SHA identifies code. A run ID distinguishes two executions of that code, which may behave differently.
2. JUnit gives outcomes and timing. Context coverage connects a test, including parameter values, to files it exercised. Reaching a line does not prove the test asserts the correct behavior.
3. Two matching executions establish repeatability on this machine for the observed runs. Skips remain unknown, and collection errors never become passes.
