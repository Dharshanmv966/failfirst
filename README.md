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

| Existing experiment | Ordinary pytest order | File overlap |
|---|---:|---:|
| Mutants detected in the first 10% of tests | 7/45 | 26/45 |
| Reconstructed fixes detected at 10%, 25%, 50% | 1/4, 2/4, 2/4 | 1/4, 2/4, 2/4 |
| Live reconstructed-fix demo, first failing position | 40/634 | 40/634 |

Sources are [Stage 4 metrics](results/metrics.jsonl), [reconstructed-fix metrics](results/round2/metrics.jsonl) and [live demo records](results/round2/demo.jsonl). These historical file-overlap measurements precede the line-ranking upgrade.

The suites are small. All four reconstructed fixes touched one production file and retained tests written with knowledge of the fix. There are no qualifying native real faults yet. Round 3 line-ranking recall and time to first failure are **not yet run** on these upstream cohorts. See the [generated report](results/feasibility_report.md) for measured results and the [Mac run instructions](STATUS.md) to repeat the experiment.

AI tools assisted with implementation, tests and documentation.
