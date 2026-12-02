# FailFirst status

## Done

The editable pytest plugin captures parent-line ranges, ranks the complete serial suite and preserves collection order on a snapshot error. Round 3 measures six full-suite orders.

Existing evidence includes 45 retained mutants, 4 reconstructed fixes and 0 eligible native faults. Combined gate **PIVOT**.

## Next

Round 3 upstream measurements and Black experiments are **not yet run**.

Run these commands in the updated checkout on a networked Mac. The runner saves each case and each part. Repeat its command after an interruption. Use `--retry-excluded` to retry failed installations or other exclusions.

## Mac commands

```sh
cd "$HOME/Documents/ChatGPT/failfirst 2/FailFirst"
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -c spike/toolchain.txt -e .
mkdir -p .work
caffeinate -i python3.12 -m spike.round3 > .work/round3.log 2>&1
tail -n 30 .work/round3.log
python3.12 -m spike.verify && python3.12 -m spike.checkpoint 4
git diff --stat
git add results/round3 results/verification.jsonl results/feasibility_report.md STATUS.md
git commit -m "Record measured Round 3 cohorts and verification"
git push origin main
```

Inspect the report and exclusions before committing or pushing. The fixture demo and capture/rank commands are in README.md.
