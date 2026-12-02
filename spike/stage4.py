"""Evaluate frozen parent-only rankings and apply the owner's judgment thresholds."""
from statistics import median
from spike.common import FAIL, read, record, save
from spike.metrics import BUDGETS, METHODS, interval, rank, score


def evaluate(change):
    prior = [r for r in read(change["prior"]) if r["record_type"] == "test"
             and r["run_id"] == change["prior_run"]]
    if not prior or any(r["repo"] != change["repo"] or r["commit_sha"] != change["parent_sha"] for r in prior):
        raise ValueError("Prediction features must come from this change's actual parent")
    # Freeze all orders before reading candidate evidence.
    orders = {m: rank(m, prior, change.get("changed_lines", change["files"])) for m in METHODS}
    observed = [r for r in read(change["evidence"]) if r["record_type"] == "test" and r["run_id"] == "first"]
    failures = {r["test_id"] for r in observed if r["outcome"] == FAIL}
    if set(orders["original"]) != {r["test_id"] for r in observed}:
        raise ValueError("Candidate manifest differs from prediction manifest")
    meta = {key: change[key] for key in ("repo", "commit_sha", "parent_sha", "source", "defect_group_id")}
    return [record("score", **meta, run_id="evaluate", method=m,
                   line_evidence=("changed_lines" in change and all("lines" in r for r in prior)), **score(order, failures)) for m, order in orders.items()]


def unique_changes(changes):
    seen, groups, keep = set(), set(), []
    for c in changes:
        key, group = (c["repo"], c["commit_sha"]), (c["repo"], c["defect_group_id"])
        if c["reason"] == "kept" and key not in seen and group not in groups:
            seen.add(key)
            groups.add(group)
            keep.append(c)
    return keep


def summarize(rows, cohort, method):
    subset = [r for r in rows if r["method"] == method and
              r.get("cohort", "mutation" if r["source"] == "mutation" else "real") == cohort]
    result = []
    for budget in BUDGETS:
        hits = [r["hits"][str(budget)] for r in subset]
        changes, tests = sum(h > 0 for h in hits), sum(hits)
        n, total = len(subset), sum(r["failing_tests"] for r in subset)
        result.append(record("aggregate", run_id="evaluate", cohort=cohort, method=method, budget=budget,
                             changes_hit=changes, changes_total=n, changes_ci=interval(changes, n),
                             tests_hit=tests, tests_total=total, tests_ci=interval(tests, total),
                             median_first_position=median(r["first_position"] for r in subset) if n else None,
                             median_percent_to_first=median(r["percent_to_first"] for r in subset) if n else None))
    return result


def gate(real, repos, rate, mutants):
    if real >= 40 and repos >= 2 and rate is not None and rate >= .5:
        return "GO full"
    if 10 <= real <= 39 and mutants >= 50:
        return "GO adjusted"
    return "PIVOT"


def main():
    attempts = read("real_attempts")
    real, mutants = unique_changes(attempts), unique_changes(read("mutants"))
    rows = [row for c in mutants + real for row in evaluate(c)]
    save("rankings", rows)
    save("metrics", [r for cohort in ("mutation", "real") for m in METHODS for r in summarize(rows, cohort, m)])
    done = sum(r["replay_complete"] for r in attempts)
    rate = done / len(attempts) if attempts else None
    repos = len({c["repo"] for c in real})
    save("decision", [record("decision", run_id="gate", real=len(real), mutants=len(mutants), repos=repos,
          replay_complete=done, enumerated=len(attempts), replay_rate=rate, replay_ci=interval(done, len(attempts)),
          decision=gate(len(real), repos, rate, len(mutants)), full_min_real=40, full_min_repos=2,
          full_min_rate=.5, adjusted_real=[10, 39], adjusted_min_mutants=50,
          example_trials=50, example_hits=50, confidence=.95, example_one_sided_lower=.05**(1/50),
          example_two_sided=interval(50, 50), random_seed=2018)])


if __name__ == "__main__":
    main()
