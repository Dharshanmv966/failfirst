"""Service contract, including simultaneous deliveries through independent sessions."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import gzip
import hashlib
import json
import secrets

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, func, select

from service.api import create
from service.db import repos, runs
from service.provision import provision
from service.storage import LocalStorage

BASE = "/repos/example/demo"
SHA = "a" * 40


@pytest.fixture
def service(tmp_path, monkeypatch):
    url = "sqlite:///" + str(tmp_path / "db")
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_engine(url)
    token = secrets.token_hex(32)
    provision(engine, "example/demo", token)
    heads = {"Authorization": "Bearer " + token}
    storage = LocalStorage(tmp_path / "blobs")
    with TestClient(create(engine, storage, rate=1000)) as client:
        yield client, heads, engine, storage
    engine.dispose()


def payload():
    return dict(commit_sha=SHA, ci_run_id="one", outcomes={"a": "passed", "b": "failed"},
                report=dict(complete=True, collected=2, original_first=2, prioritized_first=1))


def snapshot():
    return dict(record_type="test", schema_version=2, run_id="capture", commit_sha=SHA, test_id="t",
                files=["a.py"], lines={"a.py": [[1, 2]]}, duration_s=1, outcome="Pass", snapshot_size=1)


def test_race_and_conflicts(service):
    client, heads, engine, _ = service
    headers = {**heads, "Idempotency-Key": "one"}
    def deliver(_):
        res = client.post(BASE + "/runs", json=payload(), headers=headers)
        assert res.status_code == 200, res.text
        return res.json()["run_id"]
    with ThreadPoolExecutor(max_workers=16) as pool:
        assert len(set(pool.map(deliver, range(48)))) == 1
    with engine.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(runs)) == 1
    for key, ci in [("other", "one"), ("one", "other")]:
        assert client.post(BASE + "/runs", headers={**headers, "Idempotency-Key": key},
                           json=dict(payload(), ci_run_id=ci)).status_code == 409
    assert client.get(BASE + "/stats", headers=heads).json() == dict(
        runs=1, failing_runs=1, mean_original_first=2, mean_prioritized_first=1)
    assert client.get("/health").status_code == 200
    assert "failfirst_requests_total" in client.get("/metrics").text


def test_snapshots_access_validation_and_limits(service):
    client, heads, engine, storage = service
    url = BASE + "/snapshots/" + SHA
    raw = json.dumps(snapshot()).encode()
    blob = gzip.compress(raw)
    assert client.get(url, headers=heads).status_code == 404
    for _ in range(2):
        assert client.put(url, content=blob, headers=heads).json() == {"digest": hashlib.sha256(raw).hexdigest()}
    assert gzip.decompress(client.get(url, headers=heads).content) == raw
    assert client.put(url, content=gzip.compress(raw + b" "), headers=heads).status_code == 409
    for bad in [b"garbage", gzip.compress(b"null"), blob[:-5], gzip.compress(b""), gzip.compress(raw + b"\n" + raw)]:
        assert client.put(url, content=bad, headers=heads).status_code == 422
    assert client.put(url.replace(SHA, "c"*40), content=blob, headers=heads).status_code == 422
    assert client.get(url.replace("demo", "unknown"), headers=heads).status_code == 401
    assert client.get(url).status_code == 401
    with TestClient(create(engine, storage, maximum=len(blob), expanded=4)) as small:
        assert small.put(url, headers=heads, content=blob + b" ").status_code == 413
        assert small.put(url, headers=heads, content=blob).status_code == 413


def test_rate_rotation_and_input_validation(service):
    client, heads, engine, storage = service
    req = payload()
    for report in [dict(collected=3), dict(complete=False), dict(original_first=50), dict(prioritized_first=None)]:
        body = deepcopy(req)
        body["report"].update(report)
        assert client.post(BASE + "/runs", headers={**heads, "Idempotency-Key": "k"}, json=body).status_code == 422
    assert client.post(BASE + "/runs", headers=heads, json=req).status_code == 422
    provision(engine, "example/demo", secrets.token_hex(32))
    assert client.get(BASE + "/stats", headers=heads).status_code == 401
    with pytest.raises(ValueError):
        provision(engine, "example/demo", "short")
    with engine.begin() as conn:
        assert conn.scalar(select(repos.c.token_digest)) != heads["Authorization"][7:]
    token = secrets.token_hex(32)
    provision(engine, "example/other", token)
    with TestClient(create(engine, storage, rate=1)) as small:
        for status in (200, 429):
            assert small.get("/repos/example/other/stats", headers={"Authorization": "Bearer " + token}).status_code == status
