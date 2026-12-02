# FailFirst feasibility report

## Stage 1 · Repository screening

| Repository | Release | Result | Mean full-suite minutes |
|---|---|---|---:|
| benjaminp/six | 1.17.0 | source_unavailable | — |
| kjd/idna | v3.10 | source_unavailable | — |
| more-itertools/more-itertools | v10.5.0 | source_unavailable | — |

Selected 0 of 3 candidates. A dash means no timing was measured. See `screen.jsonl` and `baseline/`.

Independent toolchain preflight on Python 3.12.16: install_error. See `toolchain.jsonl`. Source acquisition and tool installation are separate observations.

## Stage 2 · Controlled defects

Target 60. Generated 0, retained 0. Status: no_verified_baseline.

| Disposition | Count |
|---|---:|
| timeout | 0 |
| install_error | 0 |
| no_detected_failure | 0 |
| Proven equivalent | Unmeasured |

A surviving mutant can expose a gap in the tests or preserve behavior. A passing suite alone cannot distinguish those cases. Source: `mutation_summary.jsonl`.

## Stage 3 · Real changes

Completed 0/3 enumerated real-case replays. Replay success 0.0%.
The denominator includes named cases blocked during acquisition. The historical window contributes only identifiable commits.

| Source | Attempted unit | Disposition |
|---|---|---|
| bugsinpy | black-1 | source_unavailable |
| bugsinpy | black-2 | source_unavailable |
| bugsinpy | black-3 | source_unavailable |
| historical | 0 identified | no_verified_baseline |
| pr | 0 identified | gh_unavailable |

Replay success requires complete parent and candidate suites plus a repeat when needed. A green replay can succeed without discovering a fault. See `real_attempts.jsonl` and `real_scope.jsonl`.

## Stage 4 · Baselines and decision

**PIVOT** under the owner's judgment thresholds. Eligible real faulty changes: 0, contributing repositories: 0, kept mutants: 0. End-to-end real replay success (two-sided exact interval): 0/3 [0.0%, 70.8%].

GitHub source acquisition failed during DNS resolution. The named benchmark cases share that infrastructure failure. Their replay fraction measures this batch only. No upstream test duration, coverage or recall was observed.

### Controlled mutations

Each budget cell shows faulty-change recall followed by failing-test recall. Fractions give hits/eligible units, with two-sided exact intervals. A dash indicates an empty denominator.

| Ranking | Changes | Median first position | Median suite % to first | 10% | 25% | 50% |
|---|---:|---:|---:|---|---|---|
| original | 0 | — | — | — / — | — / — | — / — |
| seeded random | 0 | — | — | — / — | — / — | — / — |
| fastest first | 0 | — | — | — / — | — / — | — / — |
| last failed first | 0 | — | — | — / — | — / — | — / — |
| coverage overlap | 0 | — | — | — / — | — / — | — / — |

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

The next defensible implementation is a non-ML prioritizer. Restoring acquisition and repeating this spike could change the gate. This run gives no estimate of performance on real CI failures.

Every score uses the parent collection order, durations, outcomes and file coverage, plus changed filenames from Git. Last-failed-first uses the immediately preceding parent run. Ties retain parent order. Each budget uses the floor of its fraction of the suite. Skips occupy budget slots and count as unknown. Missing or changed manifests are excluded and logged. First position is one-based.

Coverage overlap can look strong when a mutant changes one already-covered file. Mutants share code and tests. Related commits and multiple failing tests on a single change also violate simple independence assumptions. The requested binomial intervals are descriptive under those dependencies.

Precision illustration, separate from observations: with 50/50 detections, the 95% *one-sided* exact lower bound is 94.18%. The lower endpoint of the *two-sided* interval used in the tables is 92.89%.

Machine-readable sources: `rankings.jsonl` (per change), `metrics.jsonl` (aggregates), and `decision.jsonl` (gate, thresholds and precision illustration).

Offline engineering checks: 16 run, 0 failures, 0 errors, 0 skipped. Schema and gate checks: verified. These checks use local fixtures and contribute no experiment samples. See `verification.jsonl`.
