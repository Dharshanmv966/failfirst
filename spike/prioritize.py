"""Opt-in pytest ordering from a previous FailFirst snapshot.

Load with -p spike.prioritize --failfirst-parent SNAPSHOT --failfirst-run RUN_ID.
"""
import json
from pathlib import Path
import subprocess

import pytest
from spike.pytest_snapshot import Snapshot, repo_node


def pytest_addoption(parser):
    group = parser.getgroup("FailFirst")
    group.addoption("--failfirst-save", metavar="JSONL", help="save this full suite for the next commit")
    group.addoption("--failfirst-parent", metavar="JSONL", help="saved test rows for HEAD's first parent")
    group.addoption("--failfirst-run", metavar="ID", help="one completed run in the parent snapshot")


def pytest_configure(config):
    output = config.getoption("--failfirst-save")
    if not (output or config.getoption("--failfirst-parent") or config.getoption("--failfirst-run")):
        return
    if config.getoption("numprocesses", default=0):
        raise pytest.UsageError("FailFirst MVP requires a serial pytest invocation")
    if not output:
        return
    if (config.getoption("cov_context", default=None) != "test" or config.getoption("cov_append", default=False)
            or config.getoption("no_cov", default=False)):
        raise pytest.UsageError("Capture needs fresh coverage with --cov=PACKAGE --cov-context=test")
    cwd = config.invocation_params.dir
    try:
        root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=cwd,
                                            text=True, timeout=10).strip())
        subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True, timeout=10)
        shas = subprocess.check_output(["git", "rev-list", "--parents", "-1", "HEAD"], cwd=root,
                                       text=True, timeout=10).split()
    except (OSError, subprocess.SubprocessError) as exc:
        raise pytest.UsageError("Capture requires a Git checkout with clean tracked files") from exc
    config.pluginmanager.register(Snapshot(output, root, shas[0], shas[1] if len(shas) > 1 else None))


def parent_features(path, sha, run):
    features = {}
    with Path(path).open() as stream:
        for line in stream:
            row = json.loads(line)
            if (row["record_type"], row["commit_sha"], row["run_id"]) != ("test", sha, run):
                continue
            node = row["test_id"]
            if node in features:
                raise ValueError(f"duplicate test in parent snapshot: {node}")
            files = row["files"]
            if not isinstance(files, list) or any(not isinstance(f, str) for f in files):
                raise ValueError(f"invalid coverage paths for {node}")
            failed = row["outcome"] in {"Fail(reproducible)", "Flaky(suspected)", "PreExisting(fails on parent too)"}
            features[node] = (set(files), failed)
    if not features:
        raise ValueError(f"no test rows for first parent {sha} and run {run!r}")
    return features


def priority(node, features, changed):
    # New tests first. For known tests, greatest overlap then previous failure.
    if node not in features:
        return (0, 0, 0)
    files, failed = features[node]
    return (1, -len(files & changed), -int(failed))


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(config, items):
    snapshot = config.getoption("--failfirst-parent")
    run = config.getoption("--failfirst-run")
    if not snapshot and not run:
        return
    if not snapshot or not run:
        raise pytest.UsageError("Specify both --failfirst-parent and --failfirst-run")
    try:
        root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"],
                                          cwd=config.invocation_params.dir, timeout=10, text=True).strip())
        parent = subprocess.check_output(["git", "rev-parse", "HEAD^1"], cwd=root, timeout=10, text=True).strip()
        paths = subprocess.check_output(["git", "diff", "--name-only", "--no-renames", "-z",
                                         parent, "HEAD", "--"], cwd=root, timeout=10)
        changed = {p.decode("utf-8", "surrogateescape") for p in paths.split(b"\0") if p}
        features = parent_features(snapshot, parent, run)
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as exc:
        raise pytest.UsageError(f"FailFirst could not use the requested parent snapshot: {exc}") from exc
    items.sort(key=lambda item: priority(repo_node(item, root), features, changed))
