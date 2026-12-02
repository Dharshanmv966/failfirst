"""Loaded only by the experiment's pytest process. Preserve real node IDs in JUnit."""
import json
import os
import time
from pathlib import Path


def pytest_collection_finish(session):
    ids = []
    for item in session.items:
        ids.append(item.nodeid)
        item.user_properties.append(("failfirst_nodeid", item.nodeid))
    Path(os.environ["FAILFIRST_ORDER"]).write_text(json.dumps(ids))

# Timing is opt-in and belongs only to the evaluation process.
executed = []
failed_at_s = {}


def pytest_collection_modifyitems(items):
    plan = os.environ.get("FAILFIRST_PLAN")
    if plan:
        order = json.loads(Path(plan).read_text())
        positions = {node: i for i, node in enumerate(order)}
        if len(positions) != len(items) or set(positions) != {i.nodeid for i in items}:
            raise ValueError("Candidate manifest differs from frozen parent manifest")
        items.sort(key=lambda item: positions[item.nodeid])


def pytest_runtest_logstart(nodeid):
    if os.environ.get("FAILFIRST_CLOCK"):
        executed.append(nodeid)


def pytest_runtest_logreport(report):
    if os.environ.get("FAILFIRST_CLOCK") and report.failed:
        failed_at_s.setdefault(report.nodeid, time.monotonic() - float(os.environ["FAILFIRST_START"]))


def pytest_sessionfinish():
    clock = os.environ.get("FAILFIRST_CLOCK")
    if clock:
        Path(clock).write_text(json.dumps(dict(executed=executed, failed_at_s=failed_at_s)))
