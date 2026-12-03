# FailFirst feasibility report

### Round 4 change recall at 25%

| Cohort at 25% | Line ranking | Original order |
|---|---:|---:|
| mutants | 261/265 | 149/265 |
| reconstructed A | 15/16 | 6/16 |
| reconstructed B | — | — |

## Stage 1 · Repository screening

| Repository | Release | Result | Mean full-suite minutes |
|---|---|---|---:|
| benjaminp/six | 1.17.0 | eligible | 0.024 |
| kjd/idna | v3.10 | eligible | 0.017 |
| more-itertools/more-itertools | v10.5.0 | eligible | 0.071 |

Selected 2 of 3 candidates. A dash means no timing was measured. See `screen.jsonl` and `baseline/`.

Independent toolchain preflight on Python 3.12.16: ready. See `toolchain.jsonl`. Source acquisition and tool installation are separate observations.

## Stage 2 · Controlled defects

Target 60. Generated 60, retained 45. Status: completed.

| Disposition | Count |
|---|---:|
| timeout | 0 |
| install_error | 0 |
| no_detected_failure | 15 |
| Proven equivalent | Unmeasured |

A surviving mutant can expose a gap in the tests or preserve behavior. A passing suite alone cannot distinguish those cases. Source: `mutation_summary.jsonl`.

## Stage 3 · Real changes

Completed 30/33 enumerated real-case replays. Replay success 90.9%.
The denominator includes named cases blocked during acquisition. The historical window contributes only identifiable commits.

| Source | Attempted unit | Disposition |
|---|---|---|
| bugsinpy | black-1 | install_error |
| bugsinpy | black-2 | install_error |
| bugsinpy | black-3 | install_error |
| historical | kjd_idna-33a8f7bb07b9082936fca7784afad4552ec53f9f | no_detected_failure |
| historical | kjd_idna-acb8c4a4f72f0c1af5f5a4d140471920544a668a | no_detected_failure |
| historical | kjd_idna-2eb16d3ca7ad60f160c6aabebfa199763a8da907 | no_detected_failure |
| historical | kjd_idna-21888f3dfd850edaeee9e80e66f52f2ee83f3b9c | no_detected_failure |
| historical | kjd_idna-f26d3060e6a9b7979748cfa4a3dec4206a846214 | no_detected_failure |
| historical | kjd_idna-974e86427c8a4587247a2454bddf276879339a48 | no_detected_failure |
| historical | kjd_idna-60a0a4cb61ec6834d74306bd8a1fa46daac94c98 | no_detected_failure |
| historical | kjd_idna-d516b874c3388047934938a500c7488d52c4e067 | no_detected_failure |
| historical | kjd_idna-1b121483ed04d9576a1291758f537e1318cddc8b | no_detected_failure |
| historical | kjd_idna-cd58a23173d2b0a40b95ee680baf3e59e8d33966 | no_detected_failure |
| historical | kjd_idna-c1b3154939907fab67c5754346afaebe165ce8e6 | no_detected_failure |
| historical | kjd_idna-1d365e17e10d72d0b7876316fc7b9ca0eebdd38d | no_detected_failure |
| historical | kjd_idna-5b78296662ffd3296e555f0e75a61b132c0ee6c4 | no_detected_failure |
| historical | kjd_idna-dd2a815911d52eea590940c4cff5dc8114e065e3 | no_detected_failure |
| historical | kjd_idna-0ba2f992c3fab050059821c796fa668c7e555493 | no_detected_failure |
| historical | kjd_idna-0ab935ae9d138dce7fd480b0e260b8354884dd04 | no_detected_failure |
| historical | kjd_idna-613bdde233107a84958e5aa1174068f88728829a | no_detected_failure |
| historical | kjd_idna-12d4dd133964b84a5b67d3b99b78d38be0c696c5 | no_detected_failure |
| historical | kjd_idna-a87e2b6fd38b4c42d6ab3cdc0cb820ac4c6218dc | no_detected_failure |
| historical | kjd_idna-1f613c53c6c725c76431671451a92f48e7a2e917 | no_detected_failure |
| historical | kjd_idna-a2b41c386e8e973757c69648a431d32f8ba4db69 | no_detected_failure |
| historical | kjd_idna-28c7c9e250c81c41cbce34e2f5b684345367c486 | no_detected_failure |
| historical | kjd_idna-6614f3fecdd472131f5ea873270bea1b617bce9a | no_detected_failure |
| historical | kjd_idna-7b49ee825c1d1830ef5626b8b074917d018bd890 | no_detected_failure |
| historical | kjd_idna-3a26791ede770443bb5e2133027dc57454ee0570 | no_detected_failure |
| historical | kjd_idna-d5b76966c9160c4b1dead9d1640da8e9e66afe8a | no_detected_failure |
| historical | kjd_idna-a1fd16821734235fb6ce4e0283a49a71d61535d2 | no_detected_failure |
| historical | kjd_idna-c43ac75cf649511c3d593164a32a3ff9cd0cdcd1 | no_detected_failure |
| historical | kjd_idna-3eef1680132907e90afb0feb29136f6895001f3c | no_detected_failure |
| historical | kjd_idna-729225d8b0c58bc66bb38d1d0faf281a757ece59 | no_detected_failure |
| historical | 30 identified | completed |
| pr | 0 identified | gh_unavailable |

Replay success requires complete parent and candidate suites plus a repeat when needed. A green replay can succeed without discovering a fault. See `real_attempts.jsonl` and `real_scope.jsonl`.

## Stage 4 · Baselines and decision

**PIVOT** under the owner's judgment thresholds. Eligible real faulty changes: 0, contributing repositories: 0, kept mutants: 45. End-to-end real replay success (two-sided exact interval): 30/33 [75.7%, 98.1%].

### Controlled mutations

Each budget cell shows faulty-change recall followed by failing-test recall. Fractions give hits/eligible units, with two-sided exact intervals. A dash indicates an empty denominator.

| Ranking | Changes | Median first position | Median suite % to first | 10% | 25% | 50% |
|---|---:|---:|---:|---|---|---|
| original | 45 | 23 | 71.9% | 7/45 [6.5%, 29.5%] / 10/105 [4.7%, 16.8%] | 17/45 [23.8%, 53.5%] / 27/105 [17.7%, 35.2%] | 22/45 [33.7%, 64.2%] / 53/105 [40.5%, 60.4%] |
| seeded random | 45 | 22 | 68.8% | 4/45 [2.5%, 21.2%] / 4/105 [1.0%, 9.5%] | 8/45 [8.0%, 32.1%] / 18/105 [10.5%, 25.7%] | 8/45 [8.0%, 32.1%] / 35/105 [24.4%, 43.2%] |
| fastest first | 45 | 19 | 59.4% | 9/45 [9.6%, 34.6%] / 9/105 [4.0%, 15.6%] | 18/45 [25.7%, 55.7%] / 21/105 [12.8%, 28.9%] | 21/45 [31.7%, 62.1%] / 30/105 [20.2%, 38.2%] |
| last failed first | 45 | 23 | 71.9% | 7/45 [6.5%, 29.5%] / 10/105 [4.7%, 16.8%] | 17/45 [23.8%, 53.5%] / 27/105 [17.7%, 35.2%] | 22/45 [33.7%, 64.2%] / 53/105 [40.5%, 60.4%] |
| coverage overlap | 45 | 3 | 9.4% | 26/45 [42.2%, 72.3%] / 31/105 [21.0%, 39.2%] | 36/45 [65.4%, 90.4%] / 52/105 [39.6%, 59.5%] | 41/45 [78.8%, 97.5%] / 81/105 [67.9%, 84.8%] |

### Real changes

Each budget cell shows faulty-change recall followed by failing-test recall. Fractions give hits/eligible units, with two-sided exact intervals. A dash indicates an empty denominator.

| Ranking | Changes | Median first position | Median suite % to first | 10% | 25% | 50% |
|---|---:|---:|---:|---|---|---|
| original | 0 | — | — | — / — | — / — | — / — |
| seeded random | 0 | — | — | — / — | — / — | — / — |
| fastest first | 0 | — | — | — / — | — / — | — / — |
| last failed first | 0 | — | — | — / — | — / — | — / — |
| coverage overlap | 0 | — | — | — / — | — / — | — / — |

### Interpretation

The full gate requires at least 40 independent real faulty changes from 2 repositories and 50% replay success. The adjusted gate requires 10–39 real changes and at least 50 mutants. All other outcomes lead to PIVOT.

The gate selects the non-ML prioritizer. Ranking performance on naturally failing CI changes remains unmeasured.

Orders use the parent collection, timing, outcomes and coverage together with the Git diff. The legacy file baseline preserves parent order on equal file scores. The line experiment also uses preceding failures and durations as tie breakers before parent order. Each budget uses the floor of its fraction of the suite. Skips occupy budget slots and count as unknown. Missing or changed manifests are excluded and logged. First position is one-based.

Coverage overlap can look strong when a mutant changes one already-covered file. Mutants share code and tests. Related commits and multiple failing tests on a single change also violate simple independence assumptions. The requested binomial intervals are descriptive under those dependencies.

Precision illustration, separate from observations: with 50/50 detections, the 95% *one-sided* exact lower bound is 94.18%. The lower endpoint of the *two-sided* interval used in the tables is 92.89%.

Machine-readable sources: `rankings.jsonl` (per change), `metrics.jsonl` (aggregates), and `decision.jsonl` (gate, thresholds and precision illustration).

Offline engineering checks: 42 run, 0 failures, 0 errors, 0 skipped. Schema and gate checks: verified. These checks use local fixtures and contribute no experiment samples. See `verification.jsonl`.

## Targeted follow-up

**PIVOT to the non-ML prioritizer.** Across both rounds there are 0 eligible real faulty changes and 45 controlled mutants. The follow-up reproduced 4/5 reconstructed fixes. These form a separate, semi-real cohort.

The execution time limit was 12 minutes. Selected actual commits immediately preceding named fixes, using fix subjects before replay. Reconstructed candidates restore the pre-fix production file on the fixed commit and retain its tests. Their passing fixed snapshot supplies ranking features.

| Source | Outcome |
|---|---|
| Targeted native history | 8 attempted. 1 collection_error, 1 install_error, 2 manifest_changed, 4 no_detected_failure |
| BugsInPy black-1 | CPython 3.8.3, interpreter_unavailable |
| BugsInPy PySnooper-1 | CPython 3.8.1, interpreter_unavailable |
| BugsInPy tqdm-1 | CPython 3.6.9, interpreter_unavailable |
| Larger suite, psf/black 24.8.0 | collection_error. Runtime unmeasured. |
| PR heads | 4 identified, queried |

Combined completion is 36/47 unique real attempts (76.6%). A retried benchmark case contributes once, with its latest result. A complete suite with a changed manifest can count as a completed replay and still be excluded from rankings.

### Reconstructed fixes

Budget cells show change-level hits/total and two-sided 95% exact intervals. The per-test denominators and intervals are in `round2/metrics.jsonl`.

| Ranking | Median first failing position | 10% | 25% | 50% |
|---|---:|---|---|---|
| original | 277.0 | 1/4 [0.6%, 80.6%] | 2/4 [6.8%, 93.2%] | 2/4 [6.8%, 93.2%] |
| seeded random | 312.5 | 0/4 [0.0%, 60.2%] | 0/4 [0.0%, 60.2%] | 2/4 [6.8%, 93.2%] |
| fastest first | 382.0 | 0/4 [0.0%, 60.2%] | 1/4 [0.6%, 80.6%] | 1/4 [0.6%, 80.6%] |
| last failed first | 277.0 | 1/4 [0.6%, 80.6%] | 2/4 [6.8%, 93.2%] | 2/4 [6.8%, 93.2%] |
| coverage overlap | 277.0 | 1/4 [0.6%, 80.6%] | 2/4 [6.8%, 93.2%] | 2/4 [6.8%, 93.2%] |

These fixes come from one project and touch the same production file. File coverage gives many tests equal priority. The sample cannot establish CI time savings.

- Live pytest, original: first failure at 40/634, full suite 1.33s. Outcomes match original: True.
- Live pytest, prioritized: first failure at 40/634, full suite 1.44s. Outcomes match original: True.

Sources: `round2/changes.jsonl`, `benchmarks.jsonl`, `screen.jsonl`, `pr.jsonl`, `scores.jsonl`, `metrics.jsonl`, `demo.jsonl` and `decision.jsonl`, all under `results/round2/`.

## Round 3

Black 24.8.0 ordinary suite — baseline_failed, 436 tests in 0.36 minutes.

Each included change completed all six full-suite orders with matching outcomes. Seconds run from pytest process launch to its first failure report, including collection. Budget cells show change recall and failing-test recall, each with a two-sided 95% exact binomial interval. Related tests and changes limit the independence assumption.

### Mutants

Checkpoint — processed. completed 45

| Ranking | Median position | Median seconds | 10% | 25% | 50% |
|---|---:|---:|---|---|---|
| original | 23 | 0.159 | 7/45 [6.5%, 29.5%] / 10/105 [4.7%, 16.8%] | 17/45 [23.8%, 53.5%] / 27/105 [17.7%, 35.2%] | 22/45 [33.7%, 64.2%] / 53/105 [40.5%, 60.4%] |
| seeded_random | 22 | 0.158 | 4/45 [2.5%, 21.2%] / 4/105 [1.0%, 9.5%] | 8/45 [8.0%, 32.1%] / 18/105 [10.5%, 25.7%] | 8/45 [8.0%, 32.1%] / 35/105 [24.4%, 43.2%] |
| fastest_first | 13 | 0.126 | 6/45 [5.1%, 26.8%] / 6/105 [2.1%, 12.0%] | 22/45 [33.7%, 64.2%] / 24/105 [15.2%, 32.1%] | 25/45 [40.0%, 70.4%] / 32/105 [21.9%, 40.2%] |
| last_failed_first | 23 | 0.155 | 7/45 [6.5%, 29.5%] / 10/105 [4.7%, 16.8%] | 17/45 [23.8%, 53.5%] / 27/105 [17.7%, 35.2%] | 22/45 [33.7%, 64.2%] / 53/105 [40.5%, 60.4%] |
| coverage_overlap | 1 | 0.125 | 27/45 [44.3%, 74.3%] / 27/105 [17.7%, 35.2%] | 44/45 [88.2%, 99.9%] / 48/105 [36.0%, 55.7%] | 44/45 [88.2%, 99.9%] / 79/105 [65.9%, 83.1%] |
| coverage_lines | 1 | 0.124 | 45/45 [92.1%, 100.0%] / 55/105 [42.4%, 62.2%] | 45/45 [92.1%, 100.0%] / 79/105 [65.9%, 83.1%] | 45/45 [92.1%, 100.0%] / 103/105 [93.3%, 99.8%] |

### Reconstructed fixes

Checkpoint — processed. completed 4

| Ranking | Median position | Median seconds | 10% | 25% | 50% |
|---|---:|---:|---|---|---|
| original | 277.0 | 0.615 | 1/4 [0.6%, 80.6%] / 1/4 [0.6%, 80.6%] | 2/4 [6.8%, 93.2%] / 2/4 [6.8%, 93.2%] | 2/4 [6.8%, 93.2%] / 2/4 [6.8%, 93.2%] |
| seeded_random | 312.5 | 0.891 | 0/4 [0.0%, 60.2%] / 0/4 [0.0%, 60.2%] | 0/4 [0.0%, 60.2%] / 0/4 [0.0%, 60.2%] | 2/4 [6.8%, 93.2%] / 2/4 [6.8%, 93.2%] |
| fastest_first | 332.5 | 0.304 | 0/4 [0.0%, 60.2%] / 0/4 [0.0%, 60.2%] | 1/4 [0.6%, 80.6%] / 1/4 [0.6%, 80.6%] | 1/4 [0.6%, 80.6%] / 1/4 [0.6%, 80.6%] |
| last_failed_first | 277.0 | 0.607 | 1/4 [0.6%, 80.6%] / 1/4 [0.6%, 80.6%] | 2/4 [6.8%, 93.2%] / 2/4 [6.8%, 93.2%] | 2/4 [6.8%, 93.2%] / 2/4 [6.8%, 93.2%] |
| coverage_overlap | 332.0 | 0.301 | 0/4 [0.0%, 60.2%] / 0/4 [0.0%, 60.2%] | 1/4 [0.6%, 80.6%] / 1/4 [0.6%, 80.6%] | 1/4 [0.6%, 80.6%] / 1/4 [0.6%, 80.6%] |
| coverage_lines | 1.0 | 0.234 | 4/4 [39.8%, 100.0%] / 4/4 [39.8%, 100.0%] | 4/4 [39.8%, 100.0%] / 4/4 [39.8%, 100.0%] | 4/4 [39.8%, 100.0%] / 4/4 [39.8%, 100.0%] |

### Native real

Checkpoint — processed. No cases measured.

### Black mutants

Checkpoint — processed. unknown_or_preexisting_failure 3

### Black reconstructed fixes

Checkpoint — processed. unknown_or_preexisting_failure 2

Sources are the parent snapshots and the screen, cases, parts, scores and metrics ledgers under `results/round3/`.

## Round 4 · Generalization and leakage

| Cohort at 25% | Line ranking | Original order |
|---|---:|---:|
| mutants | 261/265 | 149/265 |
| reconstructed A | 15/16 | 6/16 |
| reconstructed B | — | — |

Use reconstructed B first, then A, then mutants when a more direct cohort is empty. A clear lead means at least ten percentage points. The owner's rule leaves intermediate results undecided.

### Screening

| Release | Resolved commit | Suite | Mean minutes | Result |
|---|---|---:|---:|---|
| pallets/click 8.1.8 | 934813e4d421 | 650 | 0.018 | eligible |
| pallets/jinja 3.1.6 | 15206881c006 | 909 | 0.023 | eligible |
| pypa/packaging 24.2 | d8e3b31b7349 | 26921 | 0.164 | eligible |
| python-attrs/attrs 24.3.0 | 598494a61841 | 1428 | 0.534 | eligible |
| pallets/werkzeug 3.1.3 | 6389612fd1ee | 948 | 3.154 | baseline_failed |
| pallets/flask 3.1.0 | ab8149664182 | 492 | 0.022 | eligible |
| pallets/itsdangerous 2.2.0 | 096c8d42545d | 297 | 0.009 | eligible |
| pallets/markupsafe 3.0.2 | 28ace20b140d | 78 | 0.008 | too_small |
| pytest-dev/pluggy 1.5.0 | f8aa4a009716 | 109 | 0.008 | too_small |

Baseline skips retain pytest's unknown outcome. Failure IDs, exceptions, dependency declarations, license evidence, deselections and individual run times are in the screen ledgers. Failed screens can show the diagnostic run time in place of a two-run mean.

### Cohort accounting

| Eligible repository | Mutants kept / attempted | Reconstructed A kept / attempted | B kept | Only fix-aware |
|---|---:|---:|---:|---:|
| pallets/click | 60/95 | 2/14 | 0 | 2 |
| pallets/jinja | 60/82 | 5/8 | 0 | 5 |
| pypa/packaging | 28/30 | 4/7 | 0 | 4 |
| python-attrs/attrs | 14/25 | 2/6 | 0 | 2 |
| pallets/flask | 60/99 | 3/7 | 0 | 3 |
| pallets/itsdangerous | 43/54 | 0/0 | 0 | 0 |

#### Exclusions and time boxes

- pallets/click · mutants target_met (27 no_detected_failure, 2 order_dependent_outcomes, 6 timeout). reconstructed candidates_exhausted (3 no_detected_failure, 9 timeout).
- pallets/jinja · mutants target_met (2 collection_error, 18 no_detected_failure, 2 timeout). reconstructed target_met (1 collection_error, 2 no_detected_failure).
- pypa/packaging · mutants dropped_remainder (1 collection_error, 1 timebox). reconstructed candidates_exhausted (3 fixed_baseline_failed).
- python-attrs/attrs · mutants dropped_remainder (9 collection_error, 1 no_detected_failure, 1 timebox). reconstructed candidates_exhausted (1 collection_error, 1 fixed_baseline_failed, 2 install_error).
- pallets/werkzeug · baseline_failed. 26 baseline failures. tests/middleware/test_http_proxy.py::test_http_proxy: failed on setup with "TimeoutError: [Errno 60] Operation timed out"
- pallets/flask · mutants target_met (5 collection_error, 23 no_detected_failure, 2 order_dependent_outcomes, 1 timeout, 8 unconfirmed_failure). reconstructed candidates_exhausted (2 collection_error, 2 fixed_baseline_failed).
- pallets/itsdangerous · mutants candidates_exhausted (6 no_detected_failure, 5 timeout). reconstructed candidates_exhausted.
- pallets/markupsafe · too_small. 0 baseline failures. too_small
- pytest-dev/pluggy · too_small. 0 baseline failures. too_small

A retains the fixed revision's tests. B removes changed test definitions and their parameters from the parent ranking pool and child failure set. B times come from a filtered replay when the pool changes. Dropped B replays and empty parts retain their reason in the case and part ledgers. Reconstructed fixes and mutants are separate from native real faults.

### Stress buckets

| Cohort | Small | Large | Multi-file | Absent-file |
|---|---:|---:|---:|---:|
| mutants | 265 | 0 | 0 | 0 |
| reconstructed A | 7 | 9 | 3 | 0 |
| reconstructed B | 0 | 0 | 0 | 0 |

Small means at most ten added plus deleted production lines. Multi-file and absent-file buckets overlap the size buckets. Absent means at least one changed production path lacks parent coverage. When all changed paths lack coverage, the plugin preserves the entire ordinary order.

[Every ranking, budget, exact interval and time by repository, cohort and pooled stress bucket](round4/details.md). Historical itsdangerous runs used a test-controlled clock and are excluded from wall-time summaries. Timed n is shown per row. Intervals assume independence. Changes from the same codebase and failures from one change are related.

### Line recall at 25% by repository

| Cohort | Repository | Line | Original |
|---|---|---:|---:|
| mutants | pallets/click | 59/60 | 31/60 |
| mutants | pallets/jinja | 60/60 | 33/60 |
| mutants | pypa/packaging | 28/28 | 13/28 |
| mutants | python-attrs/attrs | 13/14 | 9/14 |
| mutants | pallets/flask | 58/60 | 32/60 |
| mutants | pallets/itsdangerous | 43/43 | 31/43 |
| mutants | pooled | 261/265 | 149/265 |
| reconstructed A | pallets/click | 1/2 | 0/2 |
| reconstructed A | pallets/jinja | 5/5 | 3/5 |
| reconstructed A | pypa/packaging | 4/4 | 1/4 |
| reconstructed A | python-attrs/attrs | 2/2 | 1/2 |
| reconstructed A | pallets/flask | 3/3 | 1/3 |
| reconstructed A | pooled | 15/16 | 6/16 |

### Human-check sample

Simple random sample without replacement, seed 2018, from retained A cases.

- pallets/flask `de8429ffda8cfb54db175529e2bae72a24e1fa7e`. Changed `src/flask/testing.py`, `tests/test_testing.py`. Failed `tests/test_testing.py::test_session_transaction_ipv6`. First positions original 454, seeded_random 439, fastest_first 333, last_failed_first 454, coverage_overlap 158, coverage_lines 2.
- pallets/click `61f8101f4e0d02cb902ef17853fa35ad88185265`. Changed `CHANGES.rst`, `src/click/core.py`, `tests/test_options.py`. Failed `tests/test_options.py::test_show_default_with_empty_string`. First positions original 289, seeded_random 59, fastest_first 354, last_failed_first 289, coverage_overlap 188, coverage_lines 1.
- pallets/jinja `56a724644b1ad9cb03745c10cca732715cdc79e9`. Changed `CHANGES.rst`, `src/jinja2/compiler.py`, `tests/test_compile.py`. Failed `tests/test_compile.py::test_undefined_import_curly_name`. First positions original 167, seeded_random 290, fastest_first 227, last_failed_first 167, coverage_overlap 130, coverage_lines 1.

Selection favors runnable pure-Python projects, detected mutants and reproducible failures. Screening and replay timeouts can select against larger suites. All ranking inputs precede the candidate run. This experiment supplies no native real faults.

ML experiment justified: no (reconstructed A, 25% budget, line 15/16 (93.8%), strongest baseline coverage_overlap 9/16, original 6/16 (37.5%)).
