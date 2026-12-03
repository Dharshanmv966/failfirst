"""Run resumable Round 4 experiments within a three-hour wall budget."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import fcntl
import time

from spike.common import WORK
from spike.round4_screen import screen_job
from spike.round4_sources import acquire


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retry-excluded", action="store_true")
    parser.add_argument("--screen-only", action="store_true")
    args = parser.parse_args()
    deadline = time.monotonic() + 3 * 3600
    WORK.mkdir(exist_ok=True)
    with (WORK / "round4.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        sources = acquire(args.retry_excluded)
        with ProcessPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(screen_job, repo, row, args.retry_excluded, deadline) for repo, row in sources.items()]
            screens = [job.result() for job in jobs]
        if not args.screen_only:
            from spike.round4_cases import study
            study(screens, args.retry_excluded, deadline)


if __name__ == "__main__":
    main()
