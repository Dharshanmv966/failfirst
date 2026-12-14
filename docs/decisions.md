# Experiment decisions

## Initial spike and first blocked run

- The spike plan defines the stage criteria. The repository working rules govern stage transitions, authorship and local commits.
- Screen pinned releases of six (MIT), idna (BSD-3-Clause), and more-itertools (MIT). Use the fastest repeatable green candidate and, when eligible under the same harness, the next fastest. Keep repository tags and resolved commit IDs distinct.
- The initial run could not resolve GitHub or PyPI. Local conda packages include some source and tests but no verified upstream Git history or usable pytest/pytest-cov installation. Do not construct artificial upstream commits. Resume with outbound DNS and HTTPS to github.com, pypi.org and files.pythonhosted.org, or supply genuine local bare mirrors and the pinned toolchain.
- Use Python 3.12 and the pinned wheel set in spike/toolchain.txt. Isolate revision-specific package installs in each detached worktree and reuse the tool venv. An allowlisted environment and a private HOME reduce credential exposure. These are process controls, not OS isolation from readable files. Use a disposable account or container when running untrusted inputs when these process controls are the only isolation available.
- Per-test records have the spike's defined fields. Other JSONL records have the same fields, null where inapplicable, plus a record_type and explanatory fields. An acquisition failure has no test outcome. Baseline files store the test-to-files map directly as a files array on each test row. An observed failure stays suspected until a second run confirms it.
- Mutate only production Python files measured in the primary baseline. Use whole-suite repetitions, stable test IDs and a passing parent observation. Mark mismatched test manifests separately. A survivor is undetected, with semantic equivalence unproven.
- Enumerate first-parent history ending at the selected release. Each unit is one named benchmark case or one identified commit. Count acquisition failures for named cases in overall replay success. An unresolved historical window does not create thirty imaginary attempts. PR sampling is optional.
- Benchmark controls run the published trigger on fixed and buggy snapshots with the benchmark test transplant. Native parent/head tests are assessed separately. The declared interpreter is preferred; any available-interpreter fallback is recorded along with its actual version when setup succeeds. Legacy dependencies or missing pytest-cov can exclude a native replay. Treat oracle confirmation alone as separate from evaluated history.
- All metrics use integer floor budgets, parent-order tie breaks and one fixed shuffle seed. Last-failed-first uses the immediately preceding Git parent. Record first failing rank and suite percentage for each fault, and aggregate both change-level and failing-test-level recall. Unknown outcomes remain outside the confirmed-failure denominator.
- Use two-sided 95% exact intervals in the tables. The approximately 94% lower bound for fifty detections out of fifty is one-sided. Gate counts deduplicate matching repository/commit and group identifiers. Related code changes can still be statistically dependent.
- On this network-blocked run, the original gate thresholds yield a provisional PIVOT to the non-ML prioritizer. Revisit once genuine upstream suites can be measured.
- An independent pip preflight in a local worktree also failed on PyPI name resolution. A valid source mirror alone would leave the dependency blocker in place.

## Follow-up after the networked batch

The networked round-one run superseded the earlier DNS-blocked results. The original refresh commits had already been published. The follow-up used a twelve-minute execution limit, cached Git mirrors and a fixed list of candidate fixes selected before observing replay outcomes. Stop after this sample and apply the original gate.

Use exact benchmark Python versions. The earlier fallback on the three Black cases actually failed building cryptography with a missing pkg_resources module. The log does not establish that Python 3.12 makes every Black bug impossible. If available, uv can provision the requested patch version. Record an unavailable interpreter explicitly.

Keep source-only reversed fixes under the mutation provenance with a separate reverted_fix cohort. They count toward neither the ordinary AST mutant threshold nor the real-change threshold. The follow-up gate deduplicates retried benchmark cases and native commit identities across rounds. Source-specific outcomes and runtime blockers are in results/round2/.

Ship the serial non-ML pytest ordering plugin under the PIVOT gate. New tests run first, then known tests by file overlap and last observed failure. Preserve collection order for ties. The smoke case is the first qualifying reconstruction in the predefined list.

## Line ranking and Round 3

The line-ranking work started from a fresh clone of the existing project. The outstanding Round 2 evidence was carried over in a separate commit before the line-ranking changes.

Version-two snapshots use inclusive ranges and a per-run row count. Insertions anchor to existing parent neighbours, including a single neighbour at a boundary. The package uses the same sort key for the two live coverage rankings and the paired Round 3 comparison. Historical file-only stage ledgers retain their original tie ordering. The gate thresholds and the earlier observations are independent of this upgrade.

Round 3 includes only complete paired cases and rebuilds ephemeral mutant commits from the recorded AST edit. One full timed run per order keeps the Mac batch bounded. Repeating the failing suite across orders checks reproducibility. Three seeded Black mutation sites and two pinned pre-release fixes are a bounded exploratory sample. Install Black with daemon and Jupyter extras because the previous Black screen could not import aiohttp. Keep all Black results separate. At this stage, the upstream runs still required network access from the Mac and remained pending.

## Round 4 environment

The release pins are in `spike/round4_sources.py`. The HTTPS preflight reached all three hosts. The initial command `nohup python3.12 -m spike.round4_sources > .work/round4-sources.log 2>&1 & wait` produced `zsh: nice(5) failed: operation not permitted` when zsh tried to lower background priority. Acquisition completed. Later launches use `unsetopt BG_NICE` in zsh. Flask 3.1.0 initially returned 404 where its request-context test expected 400. Use the release's checked-in runtime minimum constraints alongside its normal test requirements and repeat both baselines.

Use a minimum of 200 collected tests, including ordinary pytest skips only when the two ordered outcome maps agree. Pin attrs' declared minimum mypy 1.11.1, since its YAML fixtures check diagnostic text. Werkzeug's failed release had more than 2% failing even before checking whether each failure qualified for deselection.

Use a reproducible, reviewed list of ordinary behavior changes matched against the pinned Git histories and the fix/bug/regression message criterion. Include a later pinned tag for Click and a pinned history tip for Flask to expand the small candidate lists. The release screen and the green control for each individual fix are separate. Production means all changed paths in the distribution's source roots, including packaged data and removed files. Diff size is added plus removed lines; small is at most ten. An absent file has no recorded parent coverage. With no matching files the plugin preserves collection order. Coverage instrumentation that exceeds the per-command budget can be split on the parent; every shard must match the ordinary parent labels.

Keep cohorts separate. Use pooled reconstructed B for the ML decision when it exists, followed by reconstructed A and then mutants. Use ten percentage points for a clear lead. The middle band and an unclear lead are explicitly undecided under the decision rule. The small-sample and dependence caveats apply to all verdicts. No original gate thresholds changed.

The inspection command `pgrep -f "$PWD/.work/round4-envs/pallets_werkzeug/bin/[p]ython"` returned `sysmond service not found; Cannot get process list`. Use owned job completion, process-group cleanup and the batch lock for cleanup checks. The process launcher now reaps its own process group after a normal exit as well as a timeout.

The final resume used the saved mutant attempts for packaging, Jinja and attrs with one 25-minute budget per repository. It retained verified cases when a part ran out of time. The process-list service was unavailable. A host-level lookup confirmed stale Werkzeug servers confined to this checkout, and a path-scoped termination removed them. The final ML comparison uses the strongest of the five baselines and labels the intermediate band borderline. The separate cross-check counts first-failure positions directly.

## Engineering MVP

Use the Round 4 line ranking with first-parent features. Preserve original collection order for known tests when no changed path has coverage. Count failure positions after execution to avoid leakage. Use PostgreSQL unique constraints for replay safety across workers. Store gzip bytes on a shared volume so the database only coordinates identity and statistics. Start with synchronous requests and a local disk storage interface. A separate queue or cache would need a measured workload justification.

Keep the position report small and emit per-test outcomes separately for optional ingestion. Preserve null positions for incomplete or green suites. Capture and report storage failures emit terminal warnings even when pytest treats Python warnings as errors.

Both run identities are immutable. A retry must match the stored key, tuple and canonical payload digest. A conflict returns HTTP 409. Let a racing insert wait for the unique index and read the winner after rollback. Limiting uses a fixed minute window on the repository row so adding workers cannot multiply the allowance. Metrics count requests per process. A blob reference becomes visible only after the local atomic rename and database commit. A crash between those operations can leave an unreachable blob. Snapshot identity hashes decompressed bytes, making gzip timestamps irrelevant.

The composite action uses an exact first-parent cache key and checks the snapshot's embedded SHA again. Supply a stable variant per matrix job. Server mode identifies CI executions by run, attempt, job and variant. A failing suite can still publish its report. Publication failures warn and retry ordinary pytest while preserving a genuine failing exit. Disable credential persistence on checkout and omit the service token from the pytest environment. Only enable server credentials on trusted code.

The laptop workload showed contention on the shared quota row and a sequential aggregate for stats over the dominant repository. Keep the current guarantees and simple deployment for the MVP. Test traffic across multiple repository tokens and compare limiter designs before adding infrastructure. Preserve the raw request distributions, row-count checks and query plans.

## Evidence Explorer data

Build a committed, deterministic JSON projection with Python's standard library. Retain the saved failing-test counts at each budget and the first failure ID per ordering. A change counts once when its first failure fits in the integer test budget. Keep both kinds of saved interval, separated by repository and cohort. Fail the build if the reconstructed exclusion changes. Derive the offered ramp from the workload configuration and latency from raw k6 summaries.

## Explorer interface

Use Vite, React and strict TypeScript with Motion for transitions. D3 scales and step paths preserve the empirical first-position distribution. Canvas caps density at the available columns. One shared counter drives both tracks. Use local system fonts, native form controls and Biome for lint. Bundle JSON at build time. Only an explicit case selection changes the hash.

## Explorer delivery and limits

Self-host the Latin Inter variable font with its OFL license. Keep monospace IDs in the local system font. Ship one JavaScript bundle so scene changes never fetch chunks. Evaluate size on gzip bytes including data. Truncate latency and interval endpoints for display and preserve full values in JSON. Keep request counts per workload and worker setting. The test matrix is an explicitly fictional illustration.
