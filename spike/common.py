"""Files, clean subprocesses and immutable input snapshots for the spike."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".work"
RESULTS = ROOT / "results"
LOCK = ROOT / "spike/toolchain.txt"
FIELDS = "repo commit_sha parent_sha test_id outcome duration_s source defect_group_id run_id".split()
PASS, FAIL = "Pass", "Fail(reproducible)"
FLAKY, INSTALL = "Flaky(suspected)", "InstallError(exclude)"
COLLECT, PRE, SKIP = "CollectionError(separate)", "PreExisting(fails on parent too)", "Skipped(unknown, not pass)"
# slug, release tag, importable production paths relative to the checkout
CANDIDATES = {
    "benjaminp/six": ("1.17.0", ("six.py",)),
    "kjd/idna": ("v3.10", ("idna",)),
    "more-itertools/more-itertools": ("v10.5.0", ("more_itertools",)),
}
ENV_LOCK = threading.Lock()
DEADLINE = None


def record(kind, **values):
    return {**dict.fromkeys(FIELDS), "record_type": kind, **values}


def save(name, rows):
    path = RESULTS / (name + ".jsonl")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix("." + uuid.uuid4().hex + ".tmp")
    with temp.open("w") as f:
        for row in rows:
            f.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
    temp.replace(path)


def read(name):
    path = RESULTS / (name + ".jsonl")
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


class Blocked(Exception):
    def __init__(self, reason, detail):
        self.reason, self.detail = reason, detail[-650:]
        super().__init__(reason + ": " + self.detail)


def command(args, cwd, timeout, reason, *, extra=None, allowed=(0,)):
    """Private HOME, allowlisted environment, disk log and whole-process-group deadline."""
    if DEADLINE is not None and list(args)[1:3] != ["worktree", "remove"]:
        if shutil.disk_usage(WORK).free < 5 * 1024**3:
            raise Blocked("disk_reserve", "Less than 5 GiB free before next command")
        remaining = DEADLINE - time.monotonic()
        if remaining <= 0:
            raise Blocked("timebox", "Stage deadline reached")
        timeout = min(timeout, remaining)
    private = WORK / "home"
    private.mkdir(parents=True, exist_ok=True)
    scratch = WORK / "tmp"
    scratch.mkdir(exist_ok=True)
    logs = WORK / "logs"
    logs.mkdir(exist_ok=True)
    path = logs / (uuid.uuid4().hex + ".log")
    env = dict(PATH="/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", HOME=str(private), TMPDIR=str(scratch),
               LANG="en_US.UTF-8", LC_ALL="C", PYTHONUTF8="1", PYTHONNOUSERSITE="1",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0",
               PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1",
               PYTHONDONTWRITEBYTECODE="1")
    env.update(extra or {})
    errors = path.with_suffix(".stderr.log")
    with path.open("wb") as log, errors.open("wb") as err:
        proc = subprocess.Popen(list(map(str, args)), cwd=cwd, env=env, stdout=log,
                                stderr=err, start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            raise Blocked("timeout", f"{reason} exceeded {timeout:.2f}s")
        finally:
            # A test server can outlive pytest, even after pytest exits normally.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
    if code not in allowed:
        tails = []
        for stream in (path, errors):
            with stream.open("rb") as f:
                f.seek(max(0, stream.stat().st_size - 8192))
                tails.extend(f.read().decode(errors="replace").splitlines()[-30:])
        raise Blocked(reason, "\n".join(tails[-30:]).replace(str(ROOT), "."))
    return path


def git(args, cwd=ROOT):
    return command(["git", *args], cwd, 90, "git_error").read_text().strip()


def mirror(repo):
    path = WORK / "mirrors" / repo.replace("/", "_")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        command(["git", "clone", "--bare", "https://github.com/" + repo + ".git", path],
                WORK, 120, "source_unavailable")
    return path


class Checkout:
    def __init__(self, mirror_path, sha):
        self.mirror, self.sha = mirror_path, sha
        self.path = WORK / "trees" / uuid.uuid4().hex

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        git(["worktree", "add", "--detach", self.path, self.sha], self.mirror)
        return self.path

    def __exit__(self, *exc):
        git(["worktree", "remove", "--force", self.path], self.mirror)


def python_env(tree):
    digest = hashlib.sha256(LOCK.read_bytes() + sys.version.encode()).hexdigest()[:16]
    base = WORK / "venvs" / digest
    py = base / "bin/python"
    with ENV_LOCK:
        if not (base / "ready").exists():
            command([sys.executable, "-m", "venv", "--clear", base], tree, 120, "install_error")
            command([py, "-m", "pip", "install", "--retries", "1", "--timeout", "10",
                     "--only-binary=:all:", "--no-deps", "-r", LOCK], tree, 180, "install_error")
            (base / "ready").touch()
    return py


def workers():
    return max(1, (os.cpu_count() or 2) - 1)
