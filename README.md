# FailFirst

FailFirst is a serial pytest plugin that changes which test runs first. It uses a clean Git parent's per-test coverage to prioritize tests that exercised lines touched by the child commit. Pytest still runs the complete collection. The project is an experimental non-ML prototype.

## Install and run

In the target project's test environment, install this checkout with `python -m pip install -e /absolute/path/to/FailFirst` (or `python -m pip install -e .` from the FailFirst root). Pytest discovers the `failfirst` entry point automatically.

On the clean parent of the change, from the **target repository**, replace `my_package` with its actual import name and run its complete suite.

```sh
python -m pytest --cov=my_package --cov-context=test --failfirst-save=/tmp/failfirst-parent.jsonl
```

On its direct child, restore that snapshot and run the same suite.

```sh
python -m pytest --failfirst-parent=/tmp/failfirst-parent.jsonl --failfirst-run=capture
```

Use a unique artifact path per CI job. The default ranking is `coverage_lines`. Pass `--failfirst-ranking=coverage_overlap` for the file-only comparison. Older snapshots use file overlap. An unreadable, invalid or wrong-parent snapshot produces one warning and preserves pytest's order.

## Demo

From the FailFirst checkout in the installed environment, run the offline demo below. Its two-commit fixture puts both branches in one file. Only the slower test executes the changed return statement. The demo checks all outcomes and the actual orders for ordinary pytest, file ranking and line ranking.

```sh
python -m unittest -v tests.test_lines.PluginDemo.test_line_ranking_moves_failure_file_ranking_ties
```

## Measured evidence

| Cohort and test budget | Ordinary pytest | File overlap | Line overlap |
|---|---:|---:|---:|
| Round 3 mutants, 10% | 7/45 | 27/45 | 45/45 |
| Round 3 reconstructed fixes, 10% | 1/4 | 0/4 | 4/4 |
| Round 4 mutants, 25% | 149/265 | 220/265 | 261/265 |
| Round 4 reconstructed A, 25% | 6/16 | 9/16 | 15/16 |
| Round 4 reconstructed B, 25% | — | — | — |

Cells count faulty changes detected within the stated fraction of tests. Round 3 line ranking had median first-failure position 1 in both cohorts. Its mutants were easy by construction. All four reconstructed fixes came from one project and one production file, retained the tests introduced with the fix, and used suites lasting seconds. Black failed baseline. Native real faults remain at zero. Round 4 B removes fix-aware tests; a dash means no denominator.

ML experiment justified: no (reconstructed A, 25% budget, line 15/16 (93.8%), strongest baseline coverage_overlap 9/16, original 6/16 (37.5%)).

See the [Round 3 ledger](results/round3/metrics.jsonl), [Round 4 ledger](results/round4/metrics.jsonl), [feasibility report](results/feasibility_report.md) and [resume commands](STATUS.md).

AI tools assisted with implementation, tests and documentation.
