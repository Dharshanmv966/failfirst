# FailFirst

FailFirst moves pytest tests that exercised changed lines toward the front of CI. It uses coverage from the Git parent, then runs the full serial collection. A developer can see a relevant failure earlier while the remaining tests continue.

## Round 4 evidence

Each cell counts faulty changes detected within the first 25% of tests. A single failing test counts as a detection for its change.

| Cohort | Ordinary pytest | File overlap | Line overlap |
|---|---:|---:|---:|
| Mutants | 149/265 | 220/265 | 261/265 |
| Reconstructed A | 6/16 | 9/16 | 15/16 |
| Reconstructed B | — | — | — |

Mutants were easier than real bugs in the experiment design. Each retained mutant changed covered code and had a reproducible failure. Reconstructed A restored pre-fix production code while keeping the fix's own tests. Removing the changed tests in B left no retained faulty change with a surviving failure, so B has no denominator. The spike found no naturally occurring real faults. Related changes share code and tests. The evidence supports trying this non-ML ordering rule. Total CI time savings remain unmeasured. [Feasibility report](results/feasibility_report.md) · [Change and failing-test recall with exact intervals](results/round4/details.md)

## Quick start

Install FailFirst into the target project's existing test environment. On a clean parent commit, replace the package and checkout path below. Keep the snapshot outside the repository and use a separate directory per job.

```sh
python -m pip install -e /absolute/path/to/FailFirst
artifacts=$(mktemp -d)
failfirst capture --package my_package --snapshot "$artifacts/parent.jsonl"
```

On its direct child, in the same environment, run the following. In CI, restore the saved artifact first.

```sh
failfirst prioritize --parent "$artifacts/parent.jsonl" --report "$artifacts/report.json"
cat "$artifacts/report.json"
```

Fresh tests lead. For known tests the plugin counts hits on changed parent lines, then uses file overlap, previous failure and duration to break ties. Missing, unreadable or wrong-parent data preserves collection order. The report compares the observed first failure with the earliest failing ID in ordinary order. That estimate assumes changing the order preserves outcomes. Green or incomplete runs have null ranks.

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

The repository workflow runs Ruff and calls the composite Action using the GitHub cache. For server mode, pin a published Action commit, configure a reachable HTTPS service and set the repository token as an Actions secret. Use trusted jobs for that token. A cache miss runs ordinary collection order and captures coverage for the child. A publication error can cause a plain pytest retry. [Dogfood workflow](.github/workflows/ci.yml) · [Server workflow example](examples/server-workflow.yml)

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

With one API worker, rising-rate ingest completed 102.36 requests/s at 6.67 ms p95. The synthetic 26,921-test run completed 23.15 requests/s at 36.52 ms p95 with a single load client. All measured scenarios recorded zero HTTP errors. Database samples showed contention on the per-token rate counter. These short, local measurements describe the service under the saved workloads. [Benchmark report and raw sources](docs/benchmarks.md)

Codex wrote the implementation. [Architecture](docs/architecture.md) · [Decisions](docs/decisions.md) · [Interview guide](docs/interview.md)
