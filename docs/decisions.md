# Experiment decisions

## Initial spike and first blocked run

- The supplied task controls stage transitions, authorship and local commits. The shared chat URL could not be read. The checkout's SPIKE.md and the supplied task define the protocol.
- Screen pinned releases of six (MIT), idna (BSD-3-Clause), and more-itertools (MIT). Use the fastest repeatable green candidate and, when eligible under the same harness, the next fastest. Keep repository tags and resolved commit IDs distinct.
- GitHub and PyPI DNS failed in the execution sandbox. Local conda packages include some source and tests but no verified upstream Git history or usable pytest/pytest-cov installation. Do not construct artificial upstream commits. Resume with outbound DNS and HTTPS to github.com, pypi.org and files.pythonhosted.org, or supply genuine local bare mirrors and the pinned toolchain.
- Use Python 3.12 and the pinned wheel set in spike/toolchain.txt. Isolate revision-specific package installs in each detached worktree and reuse the tool venv. An allowlisted environment and a private HOME reduce credential exposure. These are process controls, not OS isolation from readable files. Use a disposable account or container when running untrusted inputs outside this sandbox.
- Per-test records have the requested fields. Other JSONL records have the same fields, null where inapplicable, plus a record_type and explanatory fields. An acquisition failure has no test outcome. Baseline files store the test-to-files map directly as a files array on each test row. An observed failure stays suspected until a second run confirms it.
- Mutate only production Python files measured in the primary baseline. Use whole-suite repetitions, stable test IDs and a passing parent observation. Mark mismatched test manifests separately. A survivor is undetected, with semantic equivalence unproven.
- Enumerate first-parent history ending at the selected release. Each unit is one named benchmark case or one identified commit. Count acquisition failures for named cases in overall replay success. An unresolved historical window does not create thirty imaginary attempts. PR sampling is optional.
- Benchmark controls run the published trigger on fixed and buggy snapshots with the benchmark test transplant. Native parent/head tests are assessed separately. The declared interpreter is preferred; any available-interpreter fallback is recorded along with its actual version when setup succeeds. Legacy dependencies or missing pytest-cov can exclude a native replay. Treat oracle confirmation alone as separate from evaluated history.
- All metrics use integer floor budgets, parent-order tie breaks and one fixed shuffle seed. Last-failed-first uses the immediately preceding Git parent. Record first failing rank and suite percentage for each fault, and aggregate both change-level and failing-test-level recall. Unknown outcomes remain outside the confirmed-failure denominator.
- Use two-sided 95% exact intervals in the tables. The approximately 94% lower bound for fifty detections out of fifty is one-sided. Gate counts deduplicate matching repository/commit and group identifiers. Related code changes can still be statistically dependent.
- On this network-blocked run, the supplied thresholds yield a provisional PIVOT to the non-ML prioritizer. Revisit once genuine upstream suites can be measured.
- An independent pip preflight in a local worktree also failed on PyPI name resolution. A valid source mirror alone would leave the dependency blocker in place.

## Follow-up after the owner ran the networked batch

The owner's round-one run superseded the earlier DNS-blocked results. The original refresh commits were already recorded as pushed. The follow-up used a twelve-minute execution limit, cached Git mirrors and a fixed list of candidate fixes selected before observing replay outcomes. Stop after this sample and apply the original gate.

Use exact benchmark Python versions. The earlier fallback on the three Black cases actually failed building cryptography with a missing pkg_resources module. The log does not establish that Python 3.12 makes every Black bug impossible. If available, uv can provision the requested patch version. Record an unavailable interpreter explicitly.

Keep source-only reversed fixes under the mutation provenance with a separate reverted_fix cohort. They count toward neither the ordinary AST mutant threshold nor the real-change threshold. The follow-up gate deduplicates retried benchmark cases and native commit identities across rounds. Source-specific outcomes and runtime blockers are in results/round2/.

Ship the serial non-ML pytest ordering plugin under the PIVOT gate. New tests run first, then known tests by file overlap and last observed failure. Preserve collection order for ties. The smoke case is the first qualifying reconstruction in the predefined list.
