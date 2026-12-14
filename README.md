# FailFirst

I built FailFirst to move pytest tests that exercised changed lines toward the front of CI. I use coverage from the Git parent to order the full serial collection. That lets developers see a relevant failure earlier while the remaining tests continue.

## Evidence

[Live dashboard](https://dharshanmv966.github.io/failfirst/)

On 265 faults injected into six open-source Python libraries, ordering tests by which ones touch the changed lines put a failing test in the first 25 percent of the run for 261 of them. Ordinary pytest order did so for 149.

Mutants are small bugs I injected automatically into code the tests already cover. Reconstructed A are real past bug fixes with the fix undone, keeping the tests added with the fix (16 cases). Reconstructed B is the same without the fix's own tests, and no cases survived.

| Cohort | Ordinary pytest | File overlap | Line overlap |
|---|---:|---:|---:|
| Mutants | 149/265 | 220/265 | 261/265 |
| Reconstructed A | 6/16 | 9/16 | 15/16 |
| Reconstructed B | — | — | — |

My experiment design made mutants easier than real bugs. I retained mutants that changed covered code and had a reproducible failure. For Reconstructed A, I restored pre-fix production code and kept the fix's own tests. When I removed the changed tests in B, no retained faulty change had a surviving failure, so B has no denominator. I found no naturally occurring real faults in the spike. Related changes share code and tests. Based on this evidence, I chose to try this non-ML ordering rule. Total CI time savings remain unmeasured. [Feasibility report](results/feasibility_report.md) · [Change and failing-test recall with exact intervals](results/round4/details.md)

## Quick start

Install FailFirst into the target project's existing test environment. On a clean parent commit, replace the package name below. Keep the snapshot outside the repository and use a separate directory per job.

```sh
python -m pip install "git+https://github.com/Dharshanmv966/failfirst"
artifacts=$(mktemp -d)
failfirst capture --package my_package --snapshot "$artifacts/parent.jsonl"
```

On its direct child, in the same environment, run the following. In CI, restore the saved artifact first.

```sh
failfirst prioritize --parent "$artifacts/parent.jsonl" --report "$artifacts/report.json"
cat "$artifacts/report.json"
```

I put fresh tests first. For known tests, the plugin counts hits on changed parent lines, then uses file overlap, previous failure and duration to break ties. Missing, unreadable or wrong-parent data preserves collection order. In the report I compare the observed first failure with the earliest failing ID in ordinary order. That estimate assumes changing the order preserves outcomes. Green or incomplete runs have null ranks.

## CI and service

```mermaid
flowchart LR
  P[Parent coverage] --> A[GitHub Action]
  A --> T[Serial pytest]
  T -->|results and child snapshot| A
  A <-->|cache mode| C[Actions cache]
  A <-->|service mode| F[FastAPI]
  F --> D[(PostgreSQL runs and references)]
  F --> S[Gzip snapshot files]
```

I use the repository workflow to run Ruff and call the composite Action with the GitHub cache. For server mode, pin a published Action commit, configure a reachable HTTPS service and set the repository token as an Actions secret. Use trusted jobs for that token. A cache miss runs ordinary collection order and captures coverage for the child. A publication error can cause a plain pytest retry. [Dogfood workflow](.github/workflows/ci.yml) · [Server workflow example](examples/server-workflow.yml)

For a fresh local database, run these commands from the FailFirst checkout. Keep the database password in your password manager for subsequent starts with the same volume. Save the generated repository token in your secret store before closing the shell.

```sh
export FAILFIRST_DB_PASSWORD=$(openssl rand -hex 32)
docker compose -p failfirst-dev up --build -d --wait
export FAILFIRST_TOKEN=$(openssl rand -hex 32)
printf '%s\n' "$FAILFIRST_TOKEN" | docker compose -p failfirst-dev exec -T api python -m service.provision OWNER/REPO
curl --fail --retry 5 --retry-connrefused http://localhost:8765/health
curl --fail -H "Authorization: Bearer $FAILFIRST_TOKEN" http://localhost:8765/repos/OWNER/REPO/stats
docker compose -p failfirst-dev stop
```

## Laptop benchmark

On my laptop, I offered up to 200 requests per second in the ingest ramp. With one API worker, the service handled the ramp at 6.67 ms p95. The saved run-wide completion rate was 102.36 requests/s. This short run describes the saved workload and leaves the service's capacity limit unmeasured. With a single load client, I measured 23.15 requests/s at 36.52 ms p95 for the synthetic 26,921-test run. I recorded zero HTTP errors across the measured scenarios and found contention on the per-token rate counter in the database samples. [Benchmark report and raw sources](docs/benchmarks.md)

## How this was built

FailFirst was developed with AI coding assistance (OpenAI Codex). I directed the work, ran the experiments on my own machine and reviewed the results.

[Architecture](docs/architecture.md) · [Decisions](docs/decisions.md)
