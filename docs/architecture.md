# Engineering MVP design

```mermaid
flowchart LR
  A[CI checkout] --> P[Serial pytest plugin]
  C[Actions cache] -->|parent snapshot| P
  P -->|child snapshot| C
  A <-->|authenticated requests| API[FastAPI]
  API --> DB[(PostgreSQL)]
  API --> B[Gzip blob folder]
  P -->|completed run report| A
```

The runner resolves HEAD's first parent and reads coverage in that parent's line coordinates. New tests lead the queue. Known tests use the spike's stable line-overlap ordering. The collection is replaced only after ranking succeeds. Actual setup, call and teardown outcomes arrive after ranking. The report compares the earliest observed failure in execution order with the earliest observed failing ID in ordinary collection order. The second position assumes order-independent outcomes.

## Data and API

Each repository has a token digest. A run records the repository, commit, CI run identity, idempotency key, payload digest, test outcomes and first-failure positions. Database uniqueness serializes retries by either identity. A snapshot reference maps repository and commit to an immutable blob digest. Workers share the blob directory. Persist the file before committing its reference.

- GET /health and GET /metrics expose readiness and operational counters.
- POST /repos/{owner}/{repo}/runs records one completed run and returns its stable receipt.
- PUT and GET /repos/{owner}/{repo}/snapshots/{commit} publish and retrieve a bounded gzip snapshot.
- GET /repos/{owner}/{repo}/stats aggregates completed first-failure reports.

## Failure modes and scope

Missing history, corrupt snapshots and unsupported ranking inputs preserve pytest order. Snapshot/report write failures warn and preserve pytest's exit status. Infrastructure failures can lose telemetry. Incomplete runs cannot produce a complete comparison. Service authentication, payload bounds and rate limits protect the service independently of the test runner. Cache misses start a new chain from the current run. CI keeps genuine pytest failures visible.

The design supports serial pytest and a single database with shared local blob storage. Distributed test ordering, test selection, model training, cross-host blob replication and hosted credential management are outside this MVP.
