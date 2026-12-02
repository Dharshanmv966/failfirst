# FailFirst status

Checkpoint through stage 4.

## Done

The repository screen and pinned-environment harness are implemented. See results/feasibility_report.md for the measured dispositions.

Gate: **PIVOT**. Qualified real changes: 0. Retained mutants: 45. Per-stage ledgers and the walkthrough are available.

## In progress

No jobs running at this checkpoint.

## Next

Use the non-ML pytest plugin. The combined gate is PIVOT, with 0 eligible native faults and 4 validated reconstructions. Use docs/walkthrough.md for capture and prioritization.

## Blockers

See results/round2/screen.jsonl, benchmarks.jsonl and pr.jsonl for the larger-suite installation, benchmark interpreters and PR access.

## Resume

Replay the working demonstration from the repository root using the pinned tool environment:

```sh
python3.12 -m spike.demo
python3.12 -m spike.verify
python3.12 -m spike.checkpoint 4
```

To repeat the bounded source experiments, run `python3.12 -m spike.round2` first.
