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

## Stage 2 · Introduce a controlled change

Run `python3.12 -m spike.stage2` after screening. Inspect mutants.jsonl and mutation_summary.jsonl.

| Script | What it does |
|---|---|
| spike/mutator.py | Finds expressions in covered Python files, substitutes a comparison, arithmetic or boolean operator, or changes a returned constant. A seeded shuffle chooses sites. |
| spike/stage2.py | Gives each site a private checkout, commits one edit there, installs the project and runs every test. An observed failure triggers another full run. The parent measurement supplies the timeout. |
| spike/comparison.py | Compares matching test IDs on the parent, candidate and repeat. A pass on the parent followed by failure twice qualifies as a reproducible regression. |

### Three things to explain in an interview

1. Run the full suite to know which tests a prioritizer would have missed. Running only selected tests hides misses.
2. A surviving mutant could be behaviorally equivalent or poorly tested. Proving equivalence requires more evidence.
3. A single source change is the sample unit. Ten tests failing on that change still represent one faulty change.

## Stage 3 · Look for real regressions

Run `python3.12 -m spike.stage3`. The stage has a hard four-hour budget. Each attempt records its source, identifiers and disposition.

| Script | What it does |
|---|---|
| spike/history.py | Enumerates consecutive first-parent commits ending at the pinned release. For each pair it measures the parent, runs the candidate and confirms any failures. It keeps both run records and the actual Git diff filenames. |
| spike/bugsinpy.py | Reads benchmark metadata for Black bugs 1–3. When acquisition succeeds, it runs the published trigger against fixed and buggy code. A reproducible trigger is followed by a native parent-to-buggy full-suite replay for the prioritization experiment. |
| spike/stage3.py | Coordinates the two sources, deadline and optional PR scope. real_scope.jsonl distinguishes an unenumerated window from a suite that actually failed. |

### Three things to explain in an interview

1. A buggy revision in a benchmark may already have the same bug on its Git parent. A fixed-versus-buggy control verifies a symptom, while parent replay checks whether the sampled change introduced it.
2. A regression test written after a fix can reveal a real bug. Its future coverage would leak information into a simulated CI decision.
3. Acquisition failure, collection failure, pre-existing failure and a completed green replay have different meanings. Count them separately and define the replay denominator.
