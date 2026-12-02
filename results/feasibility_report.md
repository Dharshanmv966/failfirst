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
