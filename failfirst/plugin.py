"""Opt-in pytest ordering from a previous FailFirst snapshot.

Installed via the failfirst pytest11 entry point.
"""
from pathlib import Path
import subprocess

import pytest
from .diff import changed_lines, git_bytes
from .ranking import ordered_tests
from .reader import parent_features
from .report import RunReport, warn
from .snapshot import Snapshot, repo_node


def pytest_addoption(parser):
    group = parser.getgroup("FailFirst")
    group.addoption("--failfirst-report", metavar="JSON", help="write observed first-failure positions")
    group.addoption("--failfirst-outcomes", metavar="JSON", help="write completed per-test outcomes")
    group.addoption("--failfirst-ranking", choices=("coverage_lines", "coverage_overlap"),
                    default="coverage_lines", help="rank by parent lines or files")
    group.addoption("--failfirst-save", metavar="JSONL", help="save this full suite for the next commit")
    group.addoption("--failfirst-parent", metavar="JSONL", help="saved test rows for HEAD's first parent")
    group.addoption("--failfirst-run", metavar="ID", help="one completed run in the parent snapshot")


def pytest_configure(config):
    report = config.getoption("--failfirst-report")
    if report:
        config.pluginmanager.register(RunReport(report, config.getoption("--failfirst-outcomes")), "failfirst-report")
    try:
        configure_capture(config)
    except Exception as exc:
        warn(config, f"capture disabled: {exc}")


def configure_capture(config):
    output = config.getoption("--failfirst-save")
    if not output:
        return
    if config.getoption("numprocesses", default=0):
        raise pytest.UsageError("FailFirst MVP requires a serial pytest invocation")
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


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_collection_modifyitems(config, items):
    yield
    report = config.pluginmanager.getplugin("failfirst-report")
    if report:
        report.original = [item.nodeid for item in items]
    path = config.getoption("--failfirst-parent")
    run = config.getoption("--failfirst-run")
    if path is None and run is None:
        return
    try:
        if not path or not run:
            raise ValueError("supply both --failfirst-parent and --failfirst-run")
        if config.getoption("numprocesses", default=0):
            raise ValueError("ranking requires serial pytest")
        root = Path(git_bytes(config.invocation_params.dir, "rev-parse", "--show-toplevel").decode().strip())
        parent = git_bytes(root, "rev-parse", "HEAD^1").decode().strip()
        prior = parent_features(path, parent, run)
        changes = changed_lines(root, parent, "HEAD")
        ranked = ordered_tests(items, prior, changes, config.getoption("--failfirst-ranking"),
                               node_id=lambda item: repo_node(item, root))
    except Exception as exc:
        # Optional ordering must never turn a usable pytest collection into an error.
        # Terminal output bypasses pytest's -W error and capture settings.
        warn(config, "keeping pytest order. " + " ".join(str(exc).splitlines()))
        return
    items[:] = ranked
