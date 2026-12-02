"""Collect setup, call and teardown contexts into inclusive parent-line ranges."""
from pathlib import Path


def compact(numbers):
    ranges = []
    for n in sorted(numbers):
        if ranges and ranges[-1][1] + 1 == n:
            ranges[-1][1] = n
        else:
            ranges.append([n, n])
    return ranges


def coverage_lines(data, checkout, roots=None):
    checkout = checkout.resolve()
    result = {}
    for name in data.measured_files():
        path = (checkout / name).resolve()
        if path.suffix != ".py" or checkout not in path.parents:
            continue
        rel = path.relative_to(checkout).as_posix()
        if roots is not None and not any(rel == root or rel.startswith(root + "/") for root in roots):
            continue
        by_test = {}
        for lineno, contexts in data.contexts_by_lineno(name).items():
            for context in contexts:
                node, _, phase = context.rpartition("|")
                if node and phase in {"setup", "run", "teardown"}:
                    by_test.setdefault(node, set()).add(lineno)
        for node, numbers in by_test.items():
            result.setdefault(node, {})[rel] = compact(numbers)
    return result
