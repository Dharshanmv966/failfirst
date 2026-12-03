# Engineering MVP

Work in order. At each boundary verify the stage, record the result and exact next step in STATUS.md, and commit locally. Preserve the full suite, parent-only inputs and measured cohort boundaries throughout.

- **M0 Design.** Document architecture, data model, API, failure modes, exclusions and design decisions.
- **M1 Plugin hardening.** Add capture and prioritize commands, new-test priority, safe snapshot fallback and an observed first-failure comparison. Prove collection and outcomes on a real pytest fixture.
- **M2 Service.** Build FastAPI, PostgreSQL, SQLAlchemy, Alembic and Compose. Verify idempotency under concurrent delivery, bounded content-addressed gzip snapshots, token isolation, stats, metrics and rate limiting.
- **M3 GitHub Action.** Fetch parent data, run pytest, upload results and snapshots, summarize first failures and support cache-only CI. Include example, dogfood and lint/test workflows.
- **M4 Load and scale tests.** Exercise rising ingest, duplicate storms, snapshot reads, stats and a packaging-sized run with k6. Save machine details, raw summaries, worker comparisons and query plans. Document laptop results and limits.
- **M5 Documentation.** Publish quick start, architecture, separated Round 4 cohorts, limitations, benchmark summary and interview questions. Run final tests and lint, record the handoff and stop owned processes.
