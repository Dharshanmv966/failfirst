"""Bound gzip expansion and publish complete immutable objects atomically."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Protocol
import zlib

from failfirst.reader import validate_row


class Storage(Protocol):
    def put(self, digest: str, data: bytes): ...
    def get(self, digest: str) -> bytes: ...


class LocalStorage:
    def __init__(self, root):
        self.root = Path(root)

    def put(self, digest, data):
        self.root.mkdir(parents=True, exist_ok=True)
        dest = self.root / digest
        if dest.exists():
            return
        with NamedTemporaryFile(dir=self.root, delete=False) as stream:
            stream.write(data)
        os.replace(stream.name, dest)

    def get(self, digest):
        return (self.root / digest).read_bytes()


def unpack(blob, commit, limit):
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise OverflowError("expanded snapshot too large")
        seen = set()
        size = None
        for line in io.BytesIO(raw):
            row = json.loads(line)
            validate_row(row)
            if (row["commit_sha"] != commit or row["run_id"] != "capture" or row["record_type"] != "test"
                    or row["test_id"] in seen or row.get("schema_version") != 2):
                raise ValueError
            seen.add(row["test_id"])
            if size is None:
                size = row["snapshot_size"]
            if size != row["snapshot_size"]:
                raise ValueError
        if len(seen) != size:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError, EOFError, OSError, zlib.error) as exc:
        raise ValueError("invalid snapshot") from exc
    return hashlib.sha256(raw).hexdigest()
