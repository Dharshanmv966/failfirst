"""Screen all pinned candidates and retain up to two repeatable green suites."""
from concurrent.futures import ThreadPoolExecutor
from spike.common import Blocked, CANDIDATES, COLLECT, INSTALL, PASS, SKIP, read, record, save, workers
from spike.harness import baseline


def assess(rows):
    runs = [[r for r in rows if r["record_type"] == "test" and r["run_id"] == run]
            for run in ("base1", "base2")]
    outcomes = [{r["test_id"]: r["outcome"] for r in rs} for rs in runs]
    if outcomes[0] != outcomes[1]:
        return "unstable_baseline"
    if PASS not in outcomes[0].values() or set(outcomes[0].values()) - {PASS, SKIP}:
        return "baseline_not_green"
    if max(r["wall_s"] for r in rows if r["record_type"] == "suite") > 120:
        return "suite_too_slow"
    return "eligible"


def screen(repo):
    tag, _ = CANDIDATES[repo]
    meta = dict(repo=repo, ref=tag, source="historical", run_id="screen")
    try:
        rows = baseline(repo, tag)
        reason = assess(rows)
        meta.update(commit_sha=rows[0]["commit_sha"], parent_sha=rows[0]["parent_sha"],
                    mean_s=sum(r["wall_s"] for r in rows if r["record_type"] == "suite") / 2)
    except Blocked as exc:
        rows, reason = [], exc.reason
        meta.update(detail=exc.detail, outcome={"install_error": INSTALL, "collection_error": COLLECT}.get(reason))
    save("baseline/" + repo.replace("/", "_"), rows)
    return record("screen", **meta, reason=reason)


def main():
    with ThreadPoolExecutor(max_workers=workers()) as pool:
        rows = list(pool.map(screen, CANDIDATES))
    eligible = sorted((r for r in rows if r["reason"] == "eligible"), key=lambda r: r["mean_s"])
    for row in rows:
        row["selected"] = row in eligible[:2]
        row["primary"] = bool(eligible and row == eligible[0])
    save("screen", rows)


if __name__ == "__main__":
    main()
