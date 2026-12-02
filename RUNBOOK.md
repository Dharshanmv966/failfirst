# RUNBOOK — what YOU do (step by step)

## 0. One-time setup (30–45 min)
1. Check tools (Terminal): `python3 --version` (want 3.11+; 3.12 best), `git --version`. Missing -> `brew install python git`.
2. Create folder + repo:
   mkdir failfirst && cd failfirst && git init
   Put AGENTS.md, SPIKE.md, RUNBOOK.md here. Create empty `docs/notes.md`.
   git add -A && git commit -m "init: spec files"
3. Create a PUBLIC GitHub repo `failfirst` (public = free Actions later), then:
   git remote add origin https://github.com/Dharshanmv966/failfirst.git && git branch -M main && git push -u origin main
4. Open the folder in Codex. Pick its strongest reasoning/coding model, highest reasoning setting for plans.

## 1. Per stage loop (repeat for Stage 1..4)
a. Study the "read first" item below (time-boxed).
b. Paste to Codex:  "Read AGENTS.md, SPIKE.md, STATUS.md (create it if missing). We are on Stage N.
   Give a plan first; do not code until I say go."
c. Read the plan. Ask "why" on anything you don't understand. Say "go".
d. After each piece: run the commands Codex shows YOU, yourself. Read the diff.
e. Explain it back in docs/notes.md in your own words (3 lines). If you can't, ask Codex to explain.
f. `git add -A && git commit -m "stage N: <what>"`  (small commits).
g. Stopping for the day? Say "stop": Codex updates STATUS.md. Commit + push. Resume later with the same message in (b).
h. Stage finished only when SPIKE.md "Done when" is true. Then say "next stage".

## 2. Read first (per stage)
- S1: pytest docs "Get started" + `--junitxml`; coverage.py "contexts" + pytest-cov `--cov-context=test`. (~1.5 h)
- S2: what mutation testing is (mutmut README); Python `ast` module overview. Write the mutator logic yourself first. (~1 h)
- S3: `git worktree` + `git log/diff`; BugsInPy README. (~1 h)
- S4: Meta engineering blog on predictive test selection (30 min); Clopper-Pearson idea (just: "confidence interval for a proportion").

## 3. Your DSA piece (do it yourself, no AI, any time)
Write on paper/IDE: (1) top-k with a size-k min-heap (`heapq`), (2) multi-source BFS over a dict graph.
Ask Codex only to write tests/review. These are your interview answers.

## 4. Decision (end of Stage 4)
Open results/feasibility_report.md. Compare with the gate in SPIKE.md. Bring it here (or the numbers) and we
decide GO / PIVOT, then write the real project kickoff.

## 5. Safety + sanity
- Never put keys/passwords in the environment while running other people's repos.
- If a stage exceeds 1.5x its budget, stop and tell me what's blocking; don't brute-force.
- Numbers go in the report only if they exist in results/.
