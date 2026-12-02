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

## Stage 4 · Rank tests and make the decision

Run `python3.12 -m spike.stage4` and `python3.12 -m spike.checkpoint 4`. Open feasibility_report.md alongside decision.jsonl. For an entire repeat, including local stage commits, use the background command in STATUS.md.

| Script | What it does |
|---|---|
| spike/metrics.py | Builds the five rankings from a parent snapshot and changed paths. Counts budget hits and inverts binomial tail probabilities for exact confidence intervals. |
| spike/stage4.py | Builds orders before loading candidate outcomes. Confirms the source SHA of all features, scores eligible changes, separates mutation and real cohorts, and applies the supplied gate. |
| spike/final_report.py | Formats the final baseline tables and explains denominators, dependence and the difference between one- and two-sided bounds. |
| spike/checkpoint.py | Regenerates the report through the requested stage from the JSONL ledgers, replacing the report atomically. Also writes the current status and resume command. |
| spike/verify.py | Checks the JSONL schema, test observations and gate counts, runs the offline tests, and records verification.jsonl. Rerun with `python3.12 -m spike.verify`. |
| spike/run.py | Runs the tests, stage and checkpoint in order, logs output under .work, and commits changed report/status outputs locally. Use `--from-stage N` to restart with earlier prerequisite ledgers intact. |

### Three things to explain in an interview

1. Give the predictor the diff and the parent snapshot. It can prioritize a test that covered the changed file yesterday. Today's failing tests are the answer key and are loaded only after the order is frozen.
2. Suppose a suite has twenty tests and failures rank second and eleventh. At a ten-percent budget you run two tests. You catch the change (one of one), catch half the failing tests (one of two), and consume ten percent of the suite to reach the first failure. This is a worked teaching example.
3. A perfect small sample still allows future misses. A one-sided lower bound answers how low recall could be, while a two-sided interval also reserves probability for the other tail. Grouping failures by change avoids counting one bug several times.

## Checking the implementation

Run `python3.12 -m unittest discover -v` from the Git root. The fixture suites are separate from experiment evidence. No external package is needed for these checks.

| Test script | What the checks exercise |
|---|---|
| tests/test_stage1.py | Exact JUnit IDs and skip/error labels, collection order, coverage paths, baseline stability, real Git worktree cleanup, subprocess timeout, environment and JSONL persistence. |
| tests/test_stage2.py | Four mutation families, Unicode offsets, valid syntax, deterministic sampling, reproduction, pre-existing failures, skips and changed manifests. |
| tests/test_stage3.py | Real Git first-parent enumeration and checkout/diff, controlled replay classification, and named benchmark exclusions. |
| tests/test_stage4.py | All rankings, budget rounding, candidate-feature isolation, known binomial endpoints, duplicate removal and gate boundaries. |
| tests/test_batch.py | Connects the screen, mutation commit, full-suite call boundary and retention logic using a fixture Git repository. Also checks preservation of partial runs and the benchmark control protocol. |

The empty __init__.py files mark Python packages. toolchain.txt pins the shared Python dependencies. A clean tool venv is prepared once per interpreter version and lockfile content. Detached source trees and large process logs are temporary. The committed results retain exclusions even if no source tree could be fetched.

An independent pinned-tool installation is attempted in a detached FailFirst worktree even if source acquisition fails. Its outcome and Python version are in toolchain.jsonl. The harness checks for the expected license text and saves its checksum when it reaches a candidate checkout.

## Using the non-ML pytest MVP

The plugin runs in a project's existing pytest environment. It moves newly collected tests to the front, then orders known tests by the number of changed files they previously covered. A failure on the previous run breaks ties. Equal scores retain pytest's collection order. It runs the complete serial suite. There is no model to train.

**Try the checked example from the FailFirst Git root**

```sh
python3.12 -m spike.demo
cat results/round2/demo.jsonl
```

The demo uses the local upstream mirror and the reconstructed commit created by the follow-up. On a fresh checkout, run Stage 1 to provision the mirrors and test tools, then run `python3.12 -m spike.round2`. In the recorded demo, pytest kept every outcome and the failing test's position stayed the same.

**Use it in another pytest repository**

Make the FailFirst checkout importable by that project's test venv. Run the following from the target repository in a serial job. Supply its actual package name to pytest-cov.

```sh
export PYTHONPATH="/absolute/path/to/failfirst${PYTHONPATH:+:$PYTHONPATH}"
python -m pytest -p spike.prioritize --cov=my_package --cov-context=test --failfirst-save=/tmp/parent.jsonl
```

Run that command on the clean parent commit. Retain the resulting JSONL as a CI artifact. From its direct child checkout, restore that artifact and run:

```sh
python -m pytest -p spike.prioritize --failfirst-parent=/tmp/parent.jsonl --failfirst-run=capture
```

The ranking command checks the snapshot's commit against `HEAD^1`. It needs that commit available locally. With a shallow clone, fetch its first parent. Use a fresh coverage data file for capture, keep the same test discovery options, and supply a unique snapshot path per CI job. A single observed parent failure is a history signal. Reproducible-fault labels still require confirmation.

| Script | Purpose |
|---|---|
| spike/round2.py | Runs the time-boxed larger-suite screen, declared-interpreter probes, targeted historical replays and source-only reversed fixes. Writes the follow-up ledgers and combined gate. |
| spike/round2_report.py | Builds the follow-up tables from the saved ledgers when checkpoint 4 is rendered. |
| spike/prioritize.py | Implements pytest options, verifies the parent SHA and reorders the collected items in place. |
| spike/pytest_snapshot.py | Records each test's reports, duration and coverage paths. Publishes a parent snapshot after a completed serial run. |
| spike/demo.py | Captures a fresh snapshot on the fixed parent, then runs ordinary and prioritized pytest in separate checkouts of the same reconstructed fault. |
| tests/test_round2.py | Checks interpreter matching, gate accounting and a real two-commit pytest example in which the observed failure moves forward. |

**Three things to explain in an interview**

1. A historical regression is a naturally occurring faulty change. Reversing a fix keeps tests written with knowledge of the bug, which makes that experiment easier to reproduce and a different source of evidence.
2. With coarse file coverage, hundreds of tests can touch the same file. The tie-breaker may leave their order unchanged, as the live demo illustrates.
3. A practical speed claim needs measured time to the first failure on representative CI jobs. A better test position on a short synthetic suite gives limited evidence for that claim.
