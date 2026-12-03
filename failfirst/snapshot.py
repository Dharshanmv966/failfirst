"""Save one completed serial pytest run for the next commit."""
import json
import os
from pathlib import Path
import tempfile

from .report import warn
from .contexts import coverage_lines

FLAKY, PASS, SKIP = "Flaky(suspected)", "Pass", "Skipped(unknown, not pass)"


def repo_node(item, root):
    """Pytest changes its rootdir for some CLI paths. Store a Git-relative file ID."""
    try:
        file = Path(item.path).resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return item.nodeid
    _, sep, name = item.nodeid.partition("::")
    return file + sep + name


class Snapshot:
    def __init__(self, output, root, commit, parent):
        self.output = Path(output).resolve()
        self.root, self.commit, self.parent = root, commit, parent
        self.reports = {}
        self.finished = set()

    def pytest_runtest_logreport(self, report):
        row = self.reports.setdefault(report.nodeid, [None, 0.0])
        row[1] += report.duration
        if report.failed:
            row[0] = FLAKY
        elif report.skipped and row[0] != FLAKY:
            row[0] = SKIP
        elif report.when == "call" and row[0] is None:
            row[0] = PASS
        if report.when == "teardown":
            self.finished.add(report.nodeid)

    def pytest_sessionfinish(self, session, exitstatus):
        if exitstatus not in (0, 1):
            return
        try:
            self.save(session)
        except Exception as exc:
            warn(session.config, f"could not save snapshot: {exc}")

    def save(self, session):
        from coverage import Coverage
        import pytest
        ids = [i.nodeid for i in session.items]
        if not ids or len(ids) != len(self.finished) or set(ids) != self.finished:
            raise pytest.UsageError("FailFirst capture needs a complete suite with unique node IDs")
        cov = Coverage(config_file=session.config.getoption("cov_config"))
        cov.load()
        lines = coverage_lines(cov.get_data(), self.root)
        if not any(lines.get(node) for node in ids):
            raise pytest.UsageError("No current test contexts matched measured project files")
        self.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode="w", dir=self.output.parent, delete=False) as out:
            for order, item in enumerate(session.items):
                node = item.nodeid
                label, duration = self.reports[node]
                paths = lines.get(node, {})
                row = dict(record_type="test", schema_version=2, snapshot_size=len(ids),
                           repo=self.root.name, commit_sha=self.commit, parent_sha=self.parent,
                           run_id="capture", source="historical", defect_group_id=None,
                           test_id=repo_node(item, self.root), order=order, outcome=label,
                           duration_s=duration, files=sorted(paths), lines=paths)
                out.write(json.dumps(row) + "\n")
        os.replace(out.name, self.output)
