# Local service benchmarks

Laptop measurements on a MacBook Air with Apple M4, 10 logical CPUs, 16 GB RAM and macOS 27.2.1. The Docker Linux guest reported 10 CPUs. Client and service shared the laptop. Each configuration ran once, in increasing worker order, against a growing database. Short runs, warm caches, client CPU and worker startup can affect comparisons. These are service request timings.

The ingest scenario ramped from 10 through 100 to 200 offered requests/s. Duplicate storms used 32 concurrent clients with one pre-existing key. Downloads and stats used 8 clients each. A download checked the entire gzip body. Large ingest sent 26,921 synthetic outcomes per unique run from a single client, matching the Round 4 packaging collection size. Each scenario checked both response semantics and the expected change in stored run count.

| API workers | Scenario | Requests | p50 ms | p95 ms | p99 ms | Completed req/s | HTTP errors |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | ingest | 819 | 2.29 | 6.67 | 12.66 | 102.36 | 0.00% |
| 1 | duplicate | 2115 | 72.37 | 120.58 | 151.12 | 419.37 | 0.00% |
| 1 | download | 3075 | 12.32 | 18.59 | 24.60 | 614.43 | 0.00% |
| 1 | stats | 3106 | 12.31 | 18.25 | 22.40 | 620.03 | 0.00% |
| 1 | large | 116 | 31.20 | 36.52 | 42.89 | 23.15 | 0.00% |
| 2 | ingest | 819 | 2.40 | 6.32 | 12.83 | 102.36 | 0.00% |
| 2 | duplicate | 3365 | 46.62 | 93.74 | 126.50 | 667.37 | 0.00% |
| 2 | download | 4556 | 9.91 | 16.53 | 20.91 | 898.62 | 0.00% |
| 2 | stats | 2961 | 12.47 | 20.21 | 29.40 | 591.58 | 0.00% |
| 2 | large | 122 | 29.52 | 33.30 | 38.67 | 24.25 | 0.00% |
| 4 | ingest | 819 | 2.45 | 6.54 | 11.47 | 102.37 | 0.00% |
| 4 | duplicate | 3981 | 35.35 | 86.70 | 125.83 | 791.92 | 0.00% |
| 4 | download | 6534 | 5.08 | 10.53 | 13.36 | 1305.83 | 0.00% |
| 4 | stats | 4775 | 8.29 | 15.63 | 19.73 | 953.79 | 0.00% |
| 4 | large | 117 | 30.98 | 35.52 | 40.03 | 23.31 | 0.00% |

## Database plans

EXPLAIN ANALYZE with buffers on a transaction-local copy of 2,816 measured rows. The before scan had no indexes. The after scan had the service's run lookup and rank indexes. The sample targets the load-test repository. Each timing is a single execution.

| Query | Before plan | Before ms | After plan | After ms |
|---|---|---:|---|---:|
| retry_key | Seq Scan | 0.169 | Index Scan | 0.021 |
| ci_identity | Seq Scan | 0.215 | Index Scan | 0.018 |
| retry_lookup | Seq Scan | 0.253 | Bitmap Heap Scan / BitmapOr / Bitmap Index Scan / Bitmap Index Scan | 0.023 |
| repo_stats | Aggregate / Seq Scan | 0.363 | Aggregate / Seq Scan | 0.336 |

## Bottleneck and next experiment

During the four-worker run, 54 of 98 samples with active database sessions showed a lock wait on the per-token rate-counter update. The peak was 23 simultaneous waiters on that update. Authenticated reads also write this shared row. The single-repository workload concentrates contention. A follow-up should compare multiple active tokens and a sharded limiter with equivalent quotas before changing the deployment.

The large-body endpoint completed 23.15 requests/s with one worker and 23.31 with four. One load client serializes those requests. Separating client JSON encoding, server validation and database write time would locate the dominant cost. These runs do not establish a service capacity ceiling or a CI time saving.

## Reproduce

Start the dedicated local Compose stack as in the README. Provision example/bench and set TOKEN_FILE to its private token file. Set RATE_PER_MINUTE high enough for the offered load. For each worker setting, export API_WORKERS, run `docker compose -p failfirst-mvp up -d --wait api`, check /health and invoke `python -m benchmarks.run "$API_WORKERS"`. Use a private database containing only synthetic workload data. Capture waits.sql during the final run and plans.sql afterwards using psql -qAtX -v ON_ERROR_STOP=1. Save the outputs as waits.json and plans.json under benchmarks. Run `python -m benchmarks.summarize`.

Sources include [k6 exports](../benchmarks/raw/), [workloads](../benchmarks/config.json), [machine](../benchmarks/machine.json), [container](../benchmarks/container.json), [wait samples](../benchmarks/waits.json), [plans](../benchmarks/plans.json) and the [packaging screen](../results/round4/screens/pypa_packaging.jsonl).
