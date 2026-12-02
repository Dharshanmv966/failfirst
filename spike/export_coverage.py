"""Read coverage.py's data inside its own venv and emit checkout-relative paths."""
import json
from pathlib import Path
import sys


def export(data, checkout, roots):
    checkout = checkout.resolve()
    files = {}
    for name in data.measured_files():
        path = Path(name).resolve()
        if checkout not in path.parents:
            continue
        rel = path.relative_to(checkout).as_posix()
        if roots is not None and not any(rel == root or rel.startswith(root + "/") for root in roots):
            continue
        for contexts in data.contexts_by_lineno(name).values():
            for context in contexts:
                node, _, phase = context.rpartition("|")
                if node and phase in {"setup", "run", "teardown"}:
                    files.setdefault(node, set()).add(rel)
    return {node: sorted(paths) for node, paths in files.items()}


if __name__ == "__main__":
    from coverage import CoverageData
    data = CoverageData(basename=sys.argv[1])
    data.read()
    print(json.dumps(export(data, Path(sys.argv[2]).resolve(), sys.argv[3:])))
