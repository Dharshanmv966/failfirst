"""Parent-only rankings, budget scoring and binomial intervals without external packages."""
import math
import random

from failfirst.ranking import ordered_tests

METHODS = ("original", "seeded_random", "fastest_first", "last_failed_first", "coverage_overlap", "coverage_lines")
BUDGETS = (10, 25, 50)


def rank(method, prior, changed):
    """Input is a parent run's ordered test rows. Ties preserve its collection order."""
    rows = sorted(prior, key=lambda r: r["order"])
    if method == "seeded_random":
        random.Random(2018).shuffle(rows)
    elif method == "fastest_first":
        rows.sort(key=lambda r: r["duration_s"])
    elif method == "last_failed_first":
        failures = {"Fail(reproducible)", "Flaky(suspected)", "PreExisting(fails on parent too)"}
        rows.sort(key=lambda r: r["outcome"] not in failures)
    elif method in ("coverage_overlap", "coverage_lines"):
        if isinstance(changed, dict):
            by_id = {r["test_id"]: r for r in rows}
            return ordered_tests(by_id, by_id, changed, method)
        # Historical stage ledgers contain filenames only. Reproduce their original
        # stable file-overlap ordering, including when lines are unavailable.
        files = set(changed)
        rows.sort(key=lambda r: -len(files.intersection(r["files"])))
    elif method != "original":
        raise ValueError(method)
    return [r["test_id"] for r in rows]


def score(order, failures):
    indices = [pos for pos, node in enumerate(order, 1) if node in failures]
    if len(indices) != len(failures) or not indices:
        raise ValueError("Gold failures must be a nonempty subset of the ranked manifest")
    return dict(first_position=indices[0], percent_to_first=100 * indices[0] / len(order),
                total_tests=len(order), failing_tests=len(indices),
                hits={str(b): sum(i <= len(order) * b // 100 for i in indices) for b in BUDGETS})


def binomial_cdf(coefficients, n, p):
    """Sum binomial probabilities in log space to avoid overflow for large n."""
    log_p, log_q = math.log(p), math.log1p(-p)
    logs = [c + i * log_p + (n - i) * log_q for i, c in enumerate(coefficients)]
    high = max(logs)
    return math.exp(min(0., high + math.log(math.fsum(math.exp(x - high) for x in logs))))


def upper_bound(k, n, tail):
    if k == n:
        return 1.
    if k == 0:
        return -math.expm1(math.log(tail) / n)
    coefficients = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                    for i in range(k + 1)]
    lo, hi = 0., 1.
    for _ in range(52):
        mid = (lo + hi) / 2
        if binomial_cdf(coefficients, n, mid) > tail:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def interval(k, n, confidence=.95):
    if not 0 <= k <= n:
        raise ValueError("Invalid binomial counts")
    if not n:
        return None
    tail = (1 - confidence) / 2
    return [1 - upper_bound(n - k, n, tail), upper_bound(k, n, tail)]
