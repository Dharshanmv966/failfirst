"""Run each stage in order, refresh its report, and checkpoint changed results locally."""
import argparse
import subprocess
import sys
from spike.common import ROOT, WORK


def run(start):
    WORK.mkdir(exist_ok=True)
    for n in range(start, 5):
        log_path = WORK / f"stage-{n}.log"
        with log_path.open("w") as log:
            steps = [["unittest", "discover", "-v"], [f"spike.stage{n}"]]
            if n == 4:
                steps.append(["spike.verify"])
            steps.append(["spike.checkpoint", str(n)])
            for step in steps:
                args = [sys.executable, "-m", *step]
                subprocess.run(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
        # The batch owns these output paths. Keep unrelated staged files out of its commits.
        outputs = ["STATUS.md", "results"]
        subprocess.run(["git", "add", "--", *outputs], cwd=ROOT, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet", "--", *outputs], cwd=ROOT)
        if diff.returncode == 1:
            subprocess.run(["git", "commit", "--only", "-m", f"Refresh stage {n} evidence",
                            "--", *outputs], cwd=ROOT, check=True)
        else:
            diff.check_returncode()
        print(f"Stage {n} checkpoint ready. Log: {log_path.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--from-stage", type=int, choices=range(1, 5), default=1)
    run(p.parse_args().from_stage)
