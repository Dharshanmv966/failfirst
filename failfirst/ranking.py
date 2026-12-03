"""Shared sort key for a live collection and an offline evaluation."""
from bisect import bisect_left, bisect_right

FAILURES = {"Fail(reproducible)", "Flaky(suspected)", "PreExisting(fails on parent too)"}


def ordered_tests(items, prior, changed, method, *, node_id=None):
    """A stable sort leaves exact ties in the supplied pytest order."""
    points = {path: sorted(lines) for path, lines in changed.items()}

    if not any(points.keys() & row["files"] for row in prior.values()):
        return sorted(items, key=lambda item: (node_id(item) if node_id else item) in prior)

    def priority(item):
        node = node_id(item) if node_id is not None else item
        if node not in prior:
            return (0,)
        row = prior[node]
        files = points.keys() & row["files"]
        hits = 0
        if method == "coverage_lines":
            for path in files:
                numbers = points[path]
                for lo, hi in row.get("lines", {}).get(path, ()):
                    hits += bisect_right(numbers, hi) - bisect_left(numbers, lo)
        return (1, -hits, -len(files), row["outcome"] not in FAILURES, row["duration_s"])

    return sorted(items, key=priority)
