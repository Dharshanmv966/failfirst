"""Read coverage contexts inside the pinned experiment environment."""
import json
from pathlib import Path
import sys
from failfirst.contexts import coverage_lines


def export(data, checkout, roots):
    return {node: sorted(paths) for node, paths in coverage_lines(data, checkout, roots).items()}


if __name__ == "__main__":
    from coverage import CoverageData
    data = CoverageData(basename=sys.argv[1])
    data.read()
    print(json.dumps(coverage_lines(data, Path(sys.argv[2]), sys.argv[3:])))
