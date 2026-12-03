"""Observe a serial run after scheduling. Never feed these outcomes back into ranking."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def warn(config, message):
    terminal = config.pluginmanager.getplugin("terminalreporter")
    if terminal:
        terminal.write_line(f"FailFirst warning: {message}")
    else:
        import sys
        print(f"FailFirst warning: {message}", file=sys.stderr)


def write_json(dest, value):
    path = Path(dest)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        json.dump(value, stream, separators=(",", ":"))
    os.replace(stream.name, path)


class RunReport:
    def __init__(self, report, outcomes):
        self.report = report
        self.outcomes = outcomes
        self.original = []
        self.observed = {}
        self.finished = set()

    def pytest_runtest_logreport(self, report):
        old = self.observed.setdefault(report.nodeid, "passed")
        if report.failed or (report.skipped and old != "failed"):
            self.observed[report.nodeid] = report.outcome
        if report.when == "teardown":
            self.finished.add(report.nodeid)

    def pytest_sessionfinish(self, session, exitstatus):
        try:
            complete = (exitstatus in (0, 1) and bool(self.original)
                        and len(self.original) == len(self.finished)
                        and set(self.original) == self.finished == self.observed.keys())
            failed = {node for node, outcome in self.observed.items() if outcome == "failed"}

            def first(order):
                if complete:
                    return next((i for i, node in enumerate(order, 1) if node in failed), None)

            if self.outcomes and complete:
                write_json(self.outcomes, self.observed)
            write_json(self.report, dict(complete=complete, collected=len(self.original),
                                         original_first=first(self.original),
                                         prioritized_first=first(self.observed)))
        except Exception as exc:
            warn(session.config, f"could not save run report: {exc}")
