# Explaining FailFirst

## Two-minute pitch

A developer waiting on a red build cares which test fails first. FailFirst keeps the whole serial pytest suite and changes its order. On the parent commit it records which source lines each test exercised. On the child it reads the Git diff in parent coordinates and moves tests that covered those lines earlier. New tests get an early slot because the parent could never have observed them.

The strongest example comes from reconstructed fixes. Within a quarter of the suite, line overlap detected 15/16 changes, file overlap detected 9/16 and ordinary order detected 6/16. Those fixes retained their regression tests. When we removed the changed tests, no case remained detectable. That limits what I can say about a future genuine failure. [Round 4 evidence](../results/feasibility_report.md)

The engineering problem was making an optional optimization trustworthy. A missing parent preserves ordinary pytest order. The Action can cache snapshots or talk to a service. A retried upload gets the same run receipt, including when concurrent requests arrive at different workers. I tested this against PostgreSQL, then measured the service on a laptop. The clearest scaling issue was visible in the database itself. Requests for the same repository waited to update its rate counter. [Concurrency result](../results/mvp/postgres-concurrency.json) · [Laptop measurements](benchmarks.md)

## Interview questions

**Why use line coverage instead of ML?** The line rule beat the strongest baseline on the retained reconstructed cohort. We have no natural-fault sample to train and independently evaluate a model on. Each scheduling decision can be traced to parent coverage and the diff.

**How do you prevent leakage?** Freeze coverage, durations and outcomes on the direct Git parent. Current outcomes only enter the report after scheduling.

**What happens to new tests?** Their IDs are absent from the parent map, so they run first in their relative collection order. A wholly unusable snapshot instead triggers ordinary pytest order for everyone.

**How do you measure the first failure?** Record ordinary collection order and the outcomes pytest actually emits. Find the earliest failing ID in each ordering. Setup and teardown failures count. An order-dependent suite requires separate replays to validate that comparison.

**How does idempotency survive a race?** Insert with unique constraints on repository plus delivery key and on repository plus commit and CI run ID. A concurrent loser rolls back, reads the committed row and checks key and payload digest before returning the same receipt. Conflicting data gets a conflict response.

**Why store snapshots outside PostgreSQL?** The database coordinates repository and commit identity. A shared folder stores gzip bytes under the digest of their decompressed content. An atomic rename precedes reference commit. A crash in between can leave an unreferenced blob.

**How are repositories isolated?** Provision a random token per repository. Store its hash and compare digests in constant time. Enforce compressed request and expanded snapshot bounds. A database-backed quota works across API workers.

**What happens during an outage?** Missing parent data preserves ordinary collection order. Publication can fail after tests finish. The Action warns and runs ordinary pytest, preserving a genuine failing exit. Cache-only mode needs no API server.

**Where would you scale first?** Sampling showed contention on the shared token-counter row. Repeat the load test with several active repositories, then compare quota implementations. The large-run client sent requests serially, so that measurement alone cannot establish server capacity. [Benchmark report](benchmarks.md)

**What does the evidence leave open?** Mutations are easier to detect than natural bugs, reconstructed failures depended on fix-aware tests, and no native faulty change qualified. The next experiment is a prospective opt-in evaluation on genuine CI changes, measuring capture overhead, order-dependent outcomes and elapsed time to first failure.
