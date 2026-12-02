# FailFirst feasibility report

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
