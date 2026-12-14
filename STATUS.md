# Evidence Explorer handoff

The engineering MVP is complete. Hosted CI passed in cache mode with parent snapshot restore verified. Server mode passed locally but remains unverified on hosted runners.

See docs/DASHBOARD_PLAN.md. Resume checks with `.venv/bin/python -m pytest -q` and `.venv/bin/ruff check .`.

D0 complete. 52 tests and Ruff passed. Node and npm available. Next D1 data.

D1 complete. 55 tests and Ruff passed including deterministic regeneration. Next D2 app core.

D2 complete. 55 tests, Ruff, build, lint and typecheck passed. Chrome exercised three views at 1440, 390 and 360 px. Next D3 benchmarks, illustration and polish.

D3 complete. 55 tests, Ruff, build, lint and typecheck passed. Chrome screenshots under .work for all five views at 1440, 390 and 360 px. 177.66 kB gzip JavaScript. Next D4 Pages workflow.

D4 complete locally. Clean npm ci and production build passed. Vite reported 177.67 kB gzip for the single JavaScript asset including data, with a warning about its uncompressed size. Node gzip measured 175,992 bytes. All 55 tests passed with one Starlette dependency deprecation warning. Ruff, lint and typecheck passed. Chrome checked /failfirst/ including playback, the large suite, keyboard scrubbing, case hashes and reduced motion. See .work/scene-*.png.

No work in progress or local blockers. Nothing pushed. Hosted Pages remains unverified. Next, select GitHub Actions under Settings → Pages → Source. When main is published, check the Pages job and README link.

For local preview run `cd dashboard && npm ci --ignore-scripts && npm run build && npm run lint && npm run typecheck && npm run preview`. Open the printed /failfirst/ URL.
