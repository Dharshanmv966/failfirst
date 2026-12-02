"""Probe named Black benchmark bugs and separately check for a native parent-to-head regression."""
import hashlib
from pathlib import Path
import re
import shutil
import sys
import time
from spike.common import (Blocked, COLLECT, Checkout, ENV_LOCK, INSTALL, WORK, command,
                          git, mirror, record)
from spike.history import replay

REPO = "psf/black"
CATALOG = "soarsmu/BugsInPy"


def metadata(text):
    return dict(re.findall(r'^([a-z_]+)="([^"]*)"', text, re.MULTILINE))


def trigger_paths(info):
    paths = [Path(p) for p in info["test_file"].split(";") if p]
    if not paths or any(p.is_absolute() or ".." in p.parts for p in paths):
        raise Blocked("metadata_error", "Unsafe or missing benchmark trigger path")
    return paths


def case_env(tree, version, requirements):
    major_minor = ".".join(version.split(".")[:2])
    exe = shutil.which("python" + major_minor) or sys.executable
    digest = hashlib.sha256(requirements.read_bytes() + exe.encode()).hexdigest()[:16]
    base = WORK / "venvs" / ("bug-" + digest)
    py = base / "bin/python"
    with ENV_LOCK:
        if not (base / "ready").exists():
            command([exe, "-m", "venv", "--clear", base], tree, 120, "install_error")
            command([py, "-m", "pip", "install", "--retries", "1", "-r", requirements],
                    tree, 180, "install_error")
            (base / "ready").touch()
    return py


def prep(tree, py, case_dir):
    env = dict(PATH=str(py.parent) + ":/usr/bin:/bin:/opt/homebrew/bin", VIRTUAL_ENV=str(py.parent.parent))
    if (case_dir / "setup.sh").is_file():
        command(["/bin/bash", "-e", case_dir / "setup.sh"], tree, 120, "install_error", extra=env)
    target = tree / ".failfirst-installed"
    command([py, "-m", "pip", "install", "--no-deps", "--target", target, "."],
            tree, 120, "install_error", extra=env)
    return (py, target), {**env, "PYTHONPATH": str(tree) + ":" + str(target)}


def confirm_case(bare, info, case_dir, py):
    """A clean fixed control, then two buggy trigger runs in fresh checkouts."""
    paths = trigger_paths(info)
    outputs = []
    timeout = 120
    for rev in ("fixed_commit_id", "buggy_commit_id", "buggy_commit_id"):
        with Checkout(bare, info[rev]) as tree:
            git(["checkout", info["fixed_commit_id"], "--", *map(str, paths)], tree)
            for rel in paths:
                if (case_dir / rel).is_file():
                    shutil.copyfile(case_dir / rel, tree / rel)
            _, env = prep(tree, py, case_dir)
            try:
                start = time.monotonic()
                command(["/bin/bash", "-e", case_dir / "run_test.sh"], tree, timeout, "trigger_nonzero", extra=env)
                if not outputs:
                    timeout = 3 * (time.monotonic() - start)
                outputs.append("pass")
            except Blocked as exc:
                if exc.reason != "trigger_nonzero":
                    raise
                if not re.search(r"(?:AssertionError|\bFAILED\b|\bFAIL:)", exc.detail):
                    raise Blocked("trigger_error", exc.detail)
                outputs.append("fail")
            if len(outputs) == 1 and outputs[0] != "pass":
                break
    return outputs


def attempt(number, catalog=None, catalog_error=None):
    case = f"black-{number}"
    meta = dict(repo=REPO, source="bugsinpy", defect_group_id=case, run_id=case)
    extra = dict(benchmark_revision=None, trigger_runs=[], replay_complete=False)
    try:
        if catalog_error:
            raise catalog_error
        head = git(["rev-parse", "HEAD"], catalog)
        extra["benchmark_revision"] = head
        with Checkout(catalog, head) as catalog_tree:
            case_dir = catalog_tree / "projects/black/bugs" / str(number)
            info = metadata((case_dir / "bug.info").read_text())
            bare = mirror(REPO)
            sha = info["buggy_commit_id"]
            parents = git(["show", "-s", "--format=%P", sha], bare).split()
            parent = parents[0] if parents else None
            meta.update(commit_sha=sha, parent_sha=parent)
            extra.update(fixed_sha=info["fixed_commit_id"], required_python=info["python_version"])
            py = case_env(catalog_tree, info["python_version"], case_dir / "requirements.txt")
            extra["actual_python"] = command([py, "-V"], catalog_tree, 5, "install_error").read_text().strip()
            extra["trigger_runs"] = confirm_case(bare, info, case_dir, py)
            if extra["trigger_runs"] != ["pass", "fail", "fail"]:
                raise Blocked("benchmark_not_reproduced", str(extra["trigger_runs"]))
            # Future regression-test transplants never become ranking features.
            version_text = extra["actual_python"].split()[1].split(".")
            modern = tuple(map(int, version_text[:2])) >= (3, 9)
            tools = ["pytest-cov==6.0.0", "coverage==7.6.12"] if modern else ["pytest-cov==2.12.1", "coverage==5.5"]
            # Constrain the benchmark's existing versions when adding measurement tools.
            constraints = command([py, "-m", "pip", "freeze"], catalog_tree, 30, "install_error")
            command([py, "-m", "pip", "install", "--retries", "1", "-c", constraints, *tools],
                    catalog_tree, 180, "install_error")
            roots = ("black.py", "src/black", "blib2to3")
            result = replay(bare, REPO, sha, parent, roots, 120, "bugsinpy", case,
                            prepare_tree=lambda tree: prep(tree, py, case_dir)[0])
            extra.pop("replay_complete")
            return {**result, **extra}
    except (OSError, KeyError, Blocked) as exc:
        reason = exc.reason if isinstance(exc, Blocked) else "metadata_error"
        return record("change", **meta, **extra, reason=reason, detail=str(exc)[-650:],
                      outcome={"install_error": INSTALL, "collection_error": COLLECT}.get(reason))


def cases(numbers):
    try:
        catalog, err = mirror(CATALOG), None
    except Blocked as exc:
        catalog, err = None, exc
    return [attempt(number, catalog, err) for number in numbers]
