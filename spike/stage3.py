"""Time-box historical first-parent and named BugsInPy attempts; PRs are optional."""
import shutil
import time
from spike import common
from spike.bugsinpy import cases
from spike.common import Blocked, CANDIDATES, mirror, read, record, save
from spike.history import batch


def main():
    limit, hours = 30, 4
    common.DEADLINE = time.monotonic() + hours * 3600
    try:
        primary = next((r for r in read("screen") if r["primary"]), None)
        attempts = cases((1, 2, 3))
        reason, detail = "no_verified_baseline", None
        if primary:
            repo = primary["repo"]
            base = read("baseline/" + repo.replace("/", "_"))
            wall = next(r["wall_s"] for r in base if r["record_type"] == "suite" and r["run_id"] == "base2")
            try:
                attempts += batch(mirror(repo), repo, primary["commit_sha"], CANDIDATES[repo][1], 3 * wall, limit)
                reason = "completed"
            except Blocked as exc:
                reason, detail = exc.reason, exc.detail
        save("real_attempts", attempts)
        save("real_scope", [
            record("scope", source="historical", run_id="history-window", requested=limit,
                   enumerated=sum(r["source"] == "historical" for r in attempts), reason=reason, detail=detail),
            record("scope", source="pr", run_id="pr-scope", reason="gh_unavailable" if not shutil.which("gh")
                   else "optional_pr_sample_omitted", enumerated=0),
            record("scope", source="bugsinpy", run_id="stage3-timebox", budget_hours=hours,
                   reason="scheduled", enumerated=sum(r["source"] == "bugsinpy" for r in attempts))])
    finally:
        common.DEADLINE = None


if __name__ == "__main__":
    main()
