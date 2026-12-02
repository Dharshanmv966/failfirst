# FailFirst feasibility report

## Stage 1 · Repository screening

| Repository | Release | Result | Mean full-suite minutes |
|---|---|---|---:|
| benjaminp/six | 1.17.0 | source_unavailable | — |
| kjd/idna | v3.10 | source_unavailable | — |
| more-itertools/more-itertools | v10.5.0 | source_unavailable | — |

Selected 0 of 3 candidates. A dash means no timing was measured. See `screen.jsonl` and `baseline/`.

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
