"""Read both snapshot schemas and validate a complete parent run."""
import json
import math
from pathlib import Path
from .ranking import FAILURES


def validate_row(row):
    version = row.get("schema_version", 1)
    if type(version) is not int or version not in (1, 2):
        raise ValueError("unsupported snapshot version")
    files = row["files"]
    if not isinstance(files, list) or any(not isinstance(f, str) for f in files):
        raise ValueError("invalid coverage paths")
    duration = row["duration_s"]
    if type(duration) not in (float, int) or not math.isfinite(duration) or duration < 0:
        raise ValueError("invalid parent duration")
    if not isinstance(row["test_id"], str) or not row["test_id"]:
        raise ValueError("missing parent test ID")
    if row["outcome"] not in FAILURES | {"Pass", "Skipped(unknown, not pass)"}:
        raise ValueError("invalid parent outcome")
    if version == 1:
        row.pop("lines", None)
        return
    if type(row["snapshot_size"]) is not int or row["snapshot_size"] < 1:
        raise ValueError("invalid snapshot size")
    lines = row["lines"]
    if not isinstance(lines, dict) or lines.keys() != set(files):
        raise ValueError("coverage paths and line ranges disagree")
    for ranges in lines.values():
        if not isinstance(ranges, list):
            raise ValueError("invalid line ranges")
        previous = 0
        for pair in ranges:
            if not isinstance(pair, list) or len(pair) != 2 or any(type(n) is not int for n in pair):
                raise ValueError("invalid line range")
            lo, hi = pair
            if not previous < lo <= hi:
                raise ValueError("unordered line ranges")
            previous = hi


def parent_features(path, sha, run):
    features = {}
    with Path(path).open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if (row["record_type"], row["commit_sha"], row["run_id"]) != ("test", sha, run):
                continue
            validate_row(row)
            node = row["test_id"]
            if node in features:
                raise ValueError("duplicate parent test")
            features[node] = row
    if not features:
        raise ValueError("no matching first-parent snapshot and run")
    sizes = {row.get("snapshot_size") for row in features.values()}
    if sizes != {None} and sizes != {len(features)}:
        raise ValueError("incomplete snapshot")
    return features
