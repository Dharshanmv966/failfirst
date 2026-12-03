"""Run resumable Round 4 experiments within a three-hour wall budget."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
import time

from spike.common import WORK
from spike.round4_screen import screen_job
from spike.round4_sources import PROJECTS, acquire
from spike.round4_report import write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry-excluded", action="store_true")
    parser.add_argument("--screen-only", action="store_true")
    parser.add_argument("--repo", action="append", choices=PROJECTS, help="limit a resume to selected repositories")
    parser.add_argument("--cohort", choices=("mutants", "reconstructed"), help="resume a single cohort")
    parser.add_argument("--minutes", type=int, default=180, help="wall budget for this invocation, up to 180 minutes")
    args = parser.parse_args()
    if not 1 <= args.minutes <= 180:
        parser.error("--minutes must be from 1 to 180")
    deadline = time.monotonic() + args.minutes * 60
    WORK.mkdir(exist_ok=True)
    with (WORK / "round4.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.exit(1, "A Round 4 writer is already running.\n")
        sources = acquire(args.retry_excluded)
        if args.repo:
            sources = {repo: row for repo, row in sources.items() if repo in args.repo}
        with ProcessPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(screen_job, repo, row, args.retry_excluded, deadline) for repo, row in sources.items()]
            screens = [job.result() for job in jobs]
        if not args.screen_only:
            from spike.round4_cases import study
            study(screens, args.retry_excluded, deadline, (args.cohort,) if args.cohort else ("reconstructed", "mutants"))
        write()


if __name__ == "__main__":
    main()
