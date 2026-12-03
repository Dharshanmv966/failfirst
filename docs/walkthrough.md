# Running and explaining FailFirst

Run commands from the Git root, using Python 3.12. The experiments need git and outbound package/source access. The offline integration fixtures also require pytest and pytest-cov. Install the plugin in the test environment or use the pinned harness environment.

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
| spike/metrics.py | Builds the original five rankings and the coverage_lines ranking from parent evidence and a Git diff. Counts budget hits and inverts binomial tail probabilities for exact confidence intervals. |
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

Run `python3.12 -m unittest discover -v` from the Git root. The fixture suites are separate from experiment evidence. The Git and pytest integration tests need the installed plugin dependencies or the provisioned pinned tool environment.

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

The original plugin prioritized newly collected tests, then used changed-file overlap and previous failures. The current default uses the parent-line ranking described below. Both versions run the complete serial suite.

**Inspect the historical live demonstration from the FailFirst Git root**

```sh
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
| spike/prioritize.py | Compatibility loader for the installed failfirst plugin. |
| spike/pytest_snapshot.py | Compatibility imports for failfirst/snapshot.py. |
| spike/demo.py | Captures a fresh snapshot on the fixed parent, then runs ordinary and line-ranked pytest in separate checkouts. Fresh demo output goes to results/demo/latest.jsonl. The published Round 2 demo stays in its original ledger. |
| tests/test_round2.py | Checks interpreter matching, gate accounting and a real two-commit pytest example in which the observed failure moves forward. |

**Three things to explain in an interview**

1. A historical regression is a naturally occurring faulty change. Reversing a fix keeps tests written with knowledge of the bug, which makes that experiment easier to reproduce and a different source of evidence.
2. With coarse file coverage, hundreds of tests can touch the same file. The tie-breaker may leave their order unchanged, as the live demo illustrates.
3. A practical speed claim needs measured time to the first failure on representative CI jobs. A better test position on a short synthetic suite gives limited evidence for that claim.

## Parent-line ranking

Install the plugin in the target's test environment and use the capture and rank commands in [README.md](../README.md). The `pytest11` entry point loads `failfirst/plugin.py`. For explicit legacy invocations, `spike.prioritize` registers the same plugin. Capture uses fresh pytest-cov test contexts and publishes the JSONL after teardown of every collected test. Each version-two row stores its Git-relative node ID, commit, duration, outcome, file paths and inclusive line ranges. The row count helps detect an interrupted or truncated copy.

`failfirst/contexts.py` unions setup, run and teardown lines for each node ID. For example, lines 8, 9, 10 and 15 become `[[8,10],[15,15]]`. `failfirst/ranking.py` counts the distinct changed parent lines inside each test's ranges. The order is new tests first, then greatest line overlap, greatest file overlap, previous failure, shortest parent duration and original pytest order. In the file comparison only the line score is disabled. A stable sort preserves exact ties.

**3 things to explain in an interview**

1. Two tests can execute different branches of the same file. Only the test reaching the changed branch earns its line points.
2. A newly collected test has no parent observation. Moving it first is an explicit rule. For known tests a shorter duration breaks a tie after the failure-history signal.
3. Freeze the order from the diff and parent snapshot. Child outcomes label the experiment after the decision. A reached line alone cannot tell you whether an assertion will catch a fault.

## Mapping a diff to covered lines

`failfirst/diff.py` reads Git's zero-context patch and NUL-delimited file records from the same diff. Old paths survive renames, spaces and unusual characters. The minus side of each hunk gives its first parent line and count. Multiple hunks contribute to one set per parent path.

| Hunk or file change | What contributes to the score |
|---|---|
| Modify or delete parent lines | Each parent line in the minus range |
| Insert after parent line 8 | Lines 8 and 9 when present |
| Insert at the beginning or end | Only the existing adjacent parent line |
| Rename | Use coverage for the old path. A pure rename has file overlap only |
| Delete a Python file | Use executed lines from the deleted parent file |
| New file, empty parent or unmeasured code | No line hits |
| Non-Python parent file | Ignored |

**3 things to explain in an interview**

1. A line number belongs to a particular revision. An insertion near the top shifts child line numbers, while the saved coverage still uses the parent coordinates.
2. A pure insertion removes zero lines. Its two neighbours are a heuristic for which existing tests might reach the insertion. At a file boundary there may be only one neighbour.
3. An edit during a rename still matches the previous filename. Sets prevent two nearby insertions from awarding the same parent line twice.

## Keeping pytest usable on snapshot errors

`failfirst/reader.py` checks the selected run against `HEAD^1`, validates required fields and verifies version-two range ordering and row count. A matching legacy snapshot supplies files, durations and outcomes. A missing file, unusable snapshot, missing first parent or failed diff leaves the collected items in their incoming order. The plugin emits one terminal warning for the serial job. Even with warnings treated as errors, the actual pytest outcomes determine the exit code.

**3 things to explain in an interview**

1. A wrong commit can have familiar paths and node IDs with entirely different line numbers. Exact first-parent matching protects the ranking.
2. A valid older snapshot supports file scoring. A broken snapshot causes the plugin to keep ordinary order. Version-one rows contain no count to detect loss of entire otherwise-valid rows.
3. The plugin prepares the complete reordered list before replacing pytest's list. A read or scoring error cannot leave a partially reordered suite. A red suite still exits red.

## Running and reading Round 3

`python3.12 -m spike.round3` in the updated checkout runs the Mac experiment. `spike/round3.py` selects retained cases from the ledgers, rebuilds synthetic children from recorded edit sites or reversed production paths, and caches a fresh line snapshot once per repository and parent SHA. A rebuilt child can have a different commit ID because commit metadata contributes to its SHA. The cases ledger keeps the original and actual IDs. Reconstructed tests stay at the fixed revision.

The runner freezes six orders, then executes each in its own checkout. `spike/probe_plugin.py` records the actual start order and a monotonic timestamp on the first failed pytest report for each failing node. The clock starts at test-process launch and includes startup, collection and setup. A case enters the paired comparison only if manifests and outcomes match across all six orders, the parent passed its failing tests and any previously recorded failure IDs agree. A timeout, survivor or ordering discrepancy is recorded as an exclusion.

Black's ordinary suite screen records collection size and minutes for release 24.8.0. Its isolated install includes the daemon and Jupyter extras. After a successful install, the runner samples three seeded mutation sites on the release and attempts two predeclared source reversals. Black mutants and reversals have their own tables. Empty native cohorts have undefined recall. A warm dependency cache, a fixed method execution order and a single timed run per method limit wall-clock comparisons.

Each case is written atomically. Each part saves a checkpoint and refreshes scores and aggregates. The part limits are 60 minutes for existing mutants, 30 each for reconstructed and native faults, 15 for Black screening and 60 each for the Black cohorts. Install and suite subprocesses also have individual timeouts. Rerun the same command to resume untouched cases. Add `--retry-excluded` to repeat failures. One writer owns the ledger at a time.

`spike/round3_report.py` reads those ledgers at checkpoint 4. The report separates change-level and test-level recall at each floor-rounded budget and gives two-sided exact binomial intervals, median first-failure position and median elapsed seconds. `tests/test_lines.py` exercises live capture, fallback and the branch demo. `tests/test_round3.py` executes the six-order pipeline on a throwaway fixture, including exclusion and resume. Fixture data never enters the upstream results.

## Round 4

From the checkout, activate `.venv` and run `python3.12 -m spike.round4`. For a Mac background run, verification and the local commit commands, see [STATUS.md](../STATUS.md). The runner uses up to three processes. Each runs serial pytest. A repository/cohort has one writer. Compressed parent snapshots, per-change rows and part summaries survive an interruption. To investigate a specific part, for example, use `python3.12 -m spike.round4 --repo pallets/jinja --cohort reconstructed --retry-excluded`.

| Script | Rerun | Three things to explain in an interview |
|---|---|---|
| `spike/netcheck.py` | `python3.12 -m spike.netcheck` | A TLS response proves reachability. A 404 on the files host still counts. Each connection has a ten-second timeout. |
| `spike/round4_sources.py` | `python3.12 -m spike.round4_sources` | The release tag identifies what was screened. The full commit fixes the source bytes. A per-release checkpoint lets the next candidate proceed if acquisition fails. |
| `spike/round4_screen.py` | `python3.12 -m spike.round4 --screen-only` | Each revision supplies its testing dependencies. Two serial baselines must agree. Only diagnosed platform or network deselections up to 2% qualify, with skipped tests recorded separately. |
| `spike/round4_changes.py` | `python3.12 -m unittest tests.test_round4.LocalHistory` | Mine commit messages and require both production Python and tests. Restore the entire changed package path set including additions and deletions. Compare per-test source, including decorators, before assigning parametrized IDs to B. |
| `spike/round4_cases.py` | `python3.12 -m spike.round4 --cohort mutants` | Freeze orders from parent coverage, outcomes, durations and the diff. Reject a changed suite or disagreeing failure sets across orders. For B, replay surviving tests and compare against the surviving A failures. |
| `spike/round4.py` | `python3.12 -m spike.round4` | One batch lock protects writes. Workers have whole-part and per-command deadlines. Resume skips retained cases and the retry flag makes exclusions eligible again. |
| `spike/round4_report.py` | `python3.12 -m spike.round4_report` | Change recall needs any failure, while failing-test recall counts every failure. Seconds are measured from launch to the first failure report. A reconstructed B denominator counts only verified changes detectable without the changed tests. |

The optional `python3.12 -m spike.black_diagnose` repeats Black’s archived release setup, attaches each JUnit failure reason to its pytest node ID, and prints at most twenty in collection order. Its ledger under `results/round4/` is separate from both measured cohorts.

The ordinary parent run and its coverage run must be green. Large coverage captures can be split in collection order, with each shard checked against the full parent manifest and outcomes. Ranking uses durations recorded during parent coverage. The mutant stream uses the existing AST mutator on covered production files in seed-2018 order. Easy mutants and short suites limit what its recall says about CI.

For a reconstruction the fixed commit is the prediction parent. Its own first parent supplies the production bytes to restore. The runner leaves the fixed commit's tests in place. This direction gives the evaluation a green snapshot but makes A vulnerable to fix-aware tests. B detects changed function or method source including decorators, and excludes every collected parameter for an edited definition. Added test files are fully excluded. For non-Python or unresolvable definitions in a changed test file, B conservatively excludes that file's collected cases. Shared fixtures and imported helper edits can still affect unchanged definitions. A change with no surviving failure is counted separately.

A human-check sample shows the first failing position in each of six orders. Identical orders can share a timed full-suite replay, recorded in the score as `timing_from`. Every retained case has at least two independent executions. The detailed tables use the floor of the test-count budget. Timing percentages divide the measured seconds to the first failure by that same replay's full duration. Exact confidence intervals describe sampling variation under independence; changes from one codebase can share tests and faults.

Run `python3.12 -m spike.round4_crosscheck` after generating the report. It uses each saved first-failure position to count quarter-suite detections, compares every repository and cohort against the aggregate table, and checks the displayed counts before the report is written. The final judgment compares line coverage with the strongest baseline at this budget.

The failfirst entry point translates capture/prioritize into a single pytest invocation. The plugin saves collection order after other collection hooks finish and before replacing the list. RunReport reduces real setup, call and teardown reports to an outcome per test. A complete run compares the first observed failure in each order. An interrupted run emits null ranks.

The Compose DB is reachable only on its project network. Alembic creates the schema before Uvicorn starts. service/db.py declares the tables used by SQLAlchemy Core. service/provision.py hashes a random token read on stdin and inserts or rotates it. service/models.py cross-checks report positions and outcome counts. service/api.py bounds the request, authenticates its repository, charges its rate window and runs a short transaction. service/storage.py validates each decompressed JSONL row before writing a blob. tests/live_postgres.py compares receipt identities and row counts across simultaneous real HTTP calls.

ci/action.py expands a bounded snapshot, exposes the plugin to the project's Python, runs pytest, and publishes completed artifacts. Input errors and missing cache entries lead to ordinary collection order. Report or upload errors lead to a plain pytest retry. action.yml handles exact cache restore/save outside the Python process. The dogfood workflow installs test dependencies, runs Ruff and calls the local composite. The example uses repository-specific server settings.

benchmarks/run.py prepares one isolated synthetic repository, fixes a duplicate receipt and verifies database row deltas after each k6 scenario. load.js checks each HTTP response and writes its timing distribution. The large run takes the test count from the saved packaging screen. waits.sql samples database wait categories without logging query parameters. plans.sql measures the lookup and aggregate queries on a transaction-local copy of the observed run table. summarize.py renders the checked-in measurements into the laptop report.
