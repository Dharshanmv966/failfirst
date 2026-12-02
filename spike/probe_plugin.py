"""Loaded only by the experiment's pytest process. Preserve real node IDs in JUnit."""
import json
import os
from pathlib import Path


def pytest_collection_finish(session):
    ids = []
    for item in session.items:
        ids.append(item.nodeid)
        item.user_properties.append(("failfirst_nodeid", item.nodeid))
    Path(os.environ["FAILFIRST_ORDER"]).write_text(json.dumps(ids))
