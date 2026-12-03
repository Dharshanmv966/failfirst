# Engineering MVP status

M0 Design complete. The network preflight reached all hosts. The design contract check passed for the stage list, diagram, API and failure modes.

Next: M1. Harden capture and prioritize, add the CLI and observed failure report, then run the real-plugin regression suite.

The prior spike evidence and its limitations are in results/feasibility_report.md.

M1 Plugin hardening complete. The CLI, new-test priority, fallback and real outcome comparison passed the plugin and follow-up suites (14 tests, .work/m1-tests.log). Next: check Docker and Compose, then implement and test the transactional service and blob store.

M2 Service complete. Compose migrations and live PostgreSQL concurrency passed. See results/mvp/postgres-concurrency.json. Local endpoint tests passed for isolation, conflicts, rotation, bounds, rate limiting and snapshot integrity. Next: M3, check gh and implement and verify both Action modes and CI.

M3 GitHub Action complete. The local action fixture passed cache and HTTP-client orchestration checks, including a real failing pytest run and an offline retry. Ruff passed. Hosted GitHub execution requires a published revision. Next: M4, verify k6 and Compose, measure workers and query plans, then stop the stack.

M4 Load and scale complete. All k6 scenarios ran against Compose at every requested worker count with verified row deltas. Raw results, laptop specs, sampled waits and query plans are under benchmarks/. The benchmark reproducibility test passed. The project stack was stopped and no containers remained running. Next: M5, publish the quick start, evidence and interview guide; run complete offline tests, Ruff and the final handoff.
