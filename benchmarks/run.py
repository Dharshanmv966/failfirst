"""Run one worker configuration against a dedicated, already-running local Compose repo."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "benchmarks"


def main(workers):
    cfg = json.loads((DIR / "config.json").read_text())
    sha = "b"*40
    base = os.environ.get("BASE", "http://127.0.0.1:8765/repos/example/bench")
    if urlsplit(base).hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("use a dedicated local benchmark service")
    token = Path(os.environ["TOKEN_FILE"]).read_text().strip()
    prefix = uuid4().hex
    n = cfg["small_tests"]
    size = json.loads((ROOT / "results/round4/screens/pypa_packaging.jsonl").read_text().splitlines()[0])["test_count"]
    snap = b"".join((json.dumps(dict(schema_version=2, record_type="test", commit_sha=sha, run_id="capture",
                  test_id=f"tests/test_package.py::test_requirement[{i}]", snapshot_size=cfg["snapshot_tests"],
                  duration_s=0.01, files=["package.py"], lines={"package.py": [[i + 1, i + 3]]}, outcome="Pass")) + "\n").encode()
                  for i in range(cfg["snapshot_tests"]))
    packed = gzip.compress(snap, mtime=0)
    report = dict(complete=True, collected=n, original_first=n, prioritized_first=1)
    outcomes = {f"tests/test_package.py::test_requirement[{i}]": "passed" if i else "failed" for i in range(n)}
    duplicate = prefix + "-duplicate"
    data = dict(commit_sha=sha, ci_run_id=duplicate, report=report, outcomes=outcomes)
    logs = ROOT / ".work" / "k6"
    logs.mkdir(parents=True, exist_ok=True)
    with httpx.Client(headers={"Authorization": "Bearer " + token}, timeout=8, trust_env=False) as client:
        client.put(base + "/snapshots/" + sha, content=packed).raise_for_status()
        actual = client.get(base + "/snapshots/" + sha).raise_for_status().content
        assert gzip.decompress(actual) == snap
        receipt = client.post(base + "/runs", json=data, headers={"Idempotency-Key": duplicate}).raise_for_status().json()["run_id"]
        for scenario in ("ingest", "duplicate", "download", "stats", "large"):
            if shutil.disk_usage(ROOT).free < 5 * 1024**3:
                raise RuntimeError("disk reserve reached")
            dest = DIR / "raw" / f"{workers}w-{scenario}.json"
            before = client.get(base + "/stats").raise_for_status().json()["runs"]
            env = dict(PATH=os.environ["PATH"], HOME=str(ROOT / ".work/home"), FF_TOKEN=token, BASE=base,
                       SCENARIO=scenario, SHA=sha, SUITE_SIZE=str(size), PREFIX=prefix, DUPLICATE_ID=duplicate,
                       RECEIPT=receipt, GZIP_HASH=hashlib.sha256(actual).hexdigest())
            with (logs / (dest.stem + ".log")).open("w") as log:
                proc = subprocess.run(["k6", "run", "--quiet", "--no-usage-report", "--summary-export", dest,
                                       DIR / "load.js"], stdout=log, stderr=subprocess.STDOUT, env=env, timeout=75)
            proc.check_returncode()
            after = client.get(base + "/stats").raise_for_status().json()["runs"]
            total = json.loads(dest.read_text())["metrics"]["http_reqs"]["count"]
            expected = total if scenario in ("ingest", "large") else 0
            assert after - before == expected, (scenario, after - before, expected)
            print(workers, scenario, total, "verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workers", type=int, choices=(1, 2, 4))
    main(parser.parse_args().workers)
