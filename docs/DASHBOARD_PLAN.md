# FailFirst Evidence Explorer

- D0 Refresh the CI handoff, evidence introduction and installation instructions.
- D1 Build deterministic static data from Round 4 scores, metrics and raw laptop runs. Check each method and denominator against saved budgets.
- D2 Build the race, budget curves and repository breakdown with case links and separate cohort filters.
- D3 Add laptop benchmarks and an illustrated explanation. Verify accessibility, persistent limits, responsive layouts and compressed size.
- D4 Build under /failfirst/, add the official Pages workflow and link the passing build. Leave publication to the owner.

At each boundary run pytest and Ruff, including data tests once present. From D2 run npm build, lint and typecheck and capture browser views at desktop and phone widths under .work. Record results in STATUS.md and commit locally. Never push.
