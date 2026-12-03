# FailFirst status

## Done

Round 4 screened 9 releases. 6 were eligible. Retained 265 mutants and 16 reconstructed fixes. See the feasibility report and per-repository checkpoints.

ML experiment justified: no (reconstructed A, 25% budget, line 15/16 (93.8%), strongest baseline coverage_overlap 9/16, original 6/16 (37.5%)).

## Next and blockers

Saved 12 of 12 eligible repository/cohort checkpoints. Dispositions: 6 candidates_exhausted, 2 dropped_remainder, 4 target_met.
Normal resume keeps completed cases and continues time-boxed parts. Use `--retry-excluded` for failed installs, screens or replays. Limit a retry with `--repo pallets/click --cohort reconstructed`. A repository may exhaust its matching fixes before reaching the target. The original gate remains PIVOT.

## Exact Mac Terminal commands

Run from the checkout, then wait for the background job before verifying.

```sh
cd "$HOME/Documents/ChatGPT/failfirst 2/FailFirst"
source .venv/bin/activate
mkdir -p .work/unit-tmp
export TMPDIR="$PWD/.work/unit-tmp"
unsetopt BG_NICE
nohup caffeinate -i python3.12 -m spike.round4 --cohort mutants --repo pypa/packaging --repo pallets/jinja --repo python-attrs/attrs --minutes 25 > .work/round4.log 2>&1 &
round4_pid=$!
wait "$round4_pid"
tail -n 30 .work/round4.log
python3.12 -m spike.round4_report && python3.12 -m spike.verify && python3.12 -m spike.checkpoint 4
git diff --stat
git add results/round4 results/verification.jsonl results/feasibility_report.md README.md STATUS.md
git diff --cached --quiet || git commit -m "Refresh measured Round 4 cohorts"
```

If you choose to publish the local commits, run `git push origin main` yourself.
