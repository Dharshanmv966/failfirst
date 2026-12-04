# Engineering MVP handoff

M0 through M5 are complete. The design, hardened pytest plugin, repository service, composite Action, laptop benchmarks and public documentation are recorded in the repository. The non-ML spike evidence remains in results/feasibility_report.md.

## M5 verification

- The full suite passed and Ruff passed. The Starlette test client emitted a dependency deprecation warning. See results/mvp/verification.json.
- The live server-mode Action driver recorded both test runs and uploaded both snapshots. The intentionally failing child kept its failing exit and reported the first failure at position one versus an ordinary-order estimate of two. See results/mvp/action-server.json.
- The cache-mode driver also ran the local repository suite and produced a snapshot and job summary. Hosted runner execution and GitHub cache restoration remain unverified.
- The final index scan checked provider-token patterns, private keys, credential literals, authenticated URLs and exact ephemeral test credentials, including decompressed tracked snapshots. The scan found zero matches and confirmed that local work and temporary paths were absent from the index.
- The failfirst-mvp Compose project is stopped. Its database and snapshot volumes remain available. All task-owned foreground and background commands finished.

## Exact next step

When ready to verify remotely, push HEAD to a verification branch. In GitHub Actions open CI and inspect the tests job, cache save step and FailFirst summary. Once green, create and push an empty child commit on that branch. Check the second CI run for an exact parent cache hit, a complete pytest run and the job summary. The workflow uses cache-only mode. Hosted server-mode verification additionally requires a reachable service and repository secret.

To repeat local checks from the checkout with test dependencies installed, run `.venv/bin/python -m pytest -q` and `.venv/bin/ruff check .`.
