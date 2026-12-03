"""Run against a freshly provisioned Compose repo. Send simultaneous real HTTP requests."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from uuid import uuid4

import httpx


def main():
    repo = os.environ.get("FAILFIRST_REPO", "example/demo")
    url = os.environ.get("FAILFIRST_URL", "http://127.0.0.1:8765") + "/repos/" + repo
    headers = {"Authorization": "Bearer " + Path(os.environ["TOKEN_FILE"]).read_text().strip()}
    ci = uuid4().hex
    data = dict(commit_sha="a"*40, ci_run_id=ci, outcomes={"test": "failed"},
                report=dict(complete=True, collected=1, original_first=1, prioritized_first=1))
    with httpx.Client(headers=headers, timeout=15, trust_env=False) as client:
        before = client.get(url + "/stats").raise_for_status().json()["runs"]
        def send(_):
            return client.post(url + "/runs", headers={"Idempotency-Key": ci}, json=data).raise_for_status().json()["run_id"]
        with ThreadPoolExecutor(max_workers=16) as pool:
            receipts = set(pool.map(send, range(48)))
        after = client.get(url + "/stats").raise_for_status().json()["runs"]
    assert len(receipts) == after - before == 1
    print(json.dumps(dict(requests=48, clients=16, distinct_receipts=len(receipts), new_rows=after-before)))


if __name__ == "__main__":
    main()
