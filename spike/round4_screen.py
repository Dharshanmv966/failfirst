"""Screen a release twice and record the upstream dependency declarations used."""
import json
import sys
import time
import tomllib

from spike import common
from spike.common import Blocked, Checkout, WORK, command, git, mirror, read, record, save
from spike.harness import license_evidence, run_suite
from spike.round4_sources import PROJECTS

PREFIX = "round4/"


def key(repo):
    return repo.replace("/", "_")


def requirements(tree, repo):
    cfg = tomllib.loads((tree / "pyproject.toml").read_text()) if (tree / "pyproject.toml").exists() else {}
    for name in ("requirements/tests.txt", "tests/requirements.txt", "requirements/test.txt", "requirements/tests.in"):
        if (tree / name).is_file():
            args = [".", "-r", name]
            if repo == "pallets/flask" and (tree / "requirements/tests-min.txt").exists():
                args += ["-c", "requirements/tests-min.txt"]
            return args
    groups = cfg.get("dependency-groups", {})
    for name in ("test", "tests", "testing"):
        if name in groups:
            return [".", *expand_group(groups, name)]
    for name in ("tests", "test", "testing"):
        if name in cfg.get("project", {}).get("optional-dependencies", {}):
            return [f".[{name}]", "mypy==1.11.1"] if repo == "python-attrs/attrs" else [f".[{name}]"]
    if repo == "pytest-dev/pluggy" and "testing =" in (tree / "setup.cfg").read_text():
        return [".[testing]"]
    raise Blocked("requirements_unknown", "No recognized test requirements in this revision")


def expand_group(groups, name, parents=()):
    if name in parents:
        raise Blocked("requirements_cycle", name)
    result = []
    for item in groups[name]:
        if isinstance(item, str):
            result.append(item)
        else:
            result.extend(expand_group(groups, item["include-group"], (*parents, name)))
    return result


def environment(tree, repo):
    # The venv is a sibling of the worktree so pytest cannot collect its tests.
    base = WORK / "round4-envs" / key(repo)
    py = base / "bin/python"
    command([sys.executable, "-m", "venv", "--clear", base], tree, 45, "venv_error")
    deps = requirements(tree, repo)
    tmp = WORK / "round4-tmp" / key(repo)
    tmp.mkdir(parents=True, exist_ok=True)
    extra = dict(TMPDIR=str(tmp), PATH=f"{base}/bin:/usr/bin:/bin:/opt/homebrew/bin",
                 VIRTUAL_ENV=str(base), PIP_CACHE_DIR=str(WORK / "pip-cache"))
    command([py, "-m", "pip", "install", "--index-url", "https://pypi.org/simple",
             "--retries", "1", "--timeout", "10", "pytest>=7,<9", "pytest-cov==6.0.0",
             "-e", *deps], tree, 220, "install_error", extra=extra)
    packages = command([py, "-m", "pip", "list", "--format=json"], tree, 20, "install_error", extra=extra)
    installed = {p["name"]: p["version"] for p in json.loads(packages.read_text())}
    sha = git(["rev-parse", "HEAD"], tree)
    save(PREFIX + "environments/" + key(repo) + "-" + sha,
         [record("environment", repo=repo, commit_sha=sha, requirements=deps, packages=installed)])
    return (py, base), dict(TMPDIR=str(tmp), PYTEST_DISABLE_PLUGIN_AUTOLOAD="",
                            PIP_NO_INDEX="1", PIP_NO_INPUT="1", PIP_CACHE_DIR=str(WORK / "pip-cache"),
                            LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8", TZ="UTC")


def labels(cases):
    return {node: outcome for node, outcome, _ in cases}


def permitted_deselections(diagnostics, total):
    reasons = {}
    for node, detail in diagnostics.items():
        if not any(msg in detail.lower() for msg in (
                "network is unreachable", "nodename nor servname provided", "address family not supported",
                "socket.gaierror", "operation not supported", "network access disabled")):
            raise Blocked("baseline_failed", f"{node}: {detail}")
        reasons[node] = detail
    if 100 * len(reasons) > 2 * total:
        raise Blocked("deselection_limit", f"{len(reasons)}/{total}")
    return reasons


def screen(repo, source):
    row = record("screen", repo=repo, ref=source["ref"], commit_sha=source["commit_sha"], eligible=False, protocol=2)
    try:
        if not source["commit_sha"]:
            raise Blocked(source["reason"], source["detail"])
        with Checkout(mirror(repo), source["commit_sha"]) as tree:
            row.update(license_evidence(tree), requirements=requirements(tree, repo))
            env, extra = environment(tree, repo)
            diagnostics = {}
            first, _, wall = run_suite(tree, env, (), 270, cov=False, diagnostics=diagnostics, extra_env=extra)
            row.update(test_count=len(first), minutes=wall / 60, failures=diagnostics)
            drops = permitted_deselections(diagnostics, len(first))
            opts = ["--deselect=" + n for n in drops]
            if drops:
                original = set(labels(first))
                first, _, wall = run_suite(tree, env, (), 3 * wall, cov=False, pytest_args=opts, extra_env=extra)
                if set(labels(first)) != original - drops.keys():
                    raise Blocked("deselection_mismatch", "Unexpected surviving manifest")
            second, _, repeat = run_suite(tree, env, (), 3 * wall, cov=False, pytest_args=opts, extra_env=extra)
            row.update(test_count=len(first), deselected=drops, baseline_s=[wall, repeat],
                       minutes=(wall + repeat) / 120, wall_s=max(wall, repeat),
                       skipped=sum(out == common.SKIP for _, out, _ in first))
            if list(labels(first).items()) != list(labels(second).items()) or common.FLAKY in labels(first).values():
                raise Blocked("unstable_baseline", "Baseline labels or order differ, or a test failed")
            row["eligible"] = len(first) >= 200
            row["reason"] = "eligible" if row["eligible"] else "too_small"
    except Blocked as exc:
        row.update(reason=exc.reason, detail=exc.detail)
    except Exception as exc:
        row.update(reason="screen_error", detail=str(exc)[-650:])
    save(PREFIX + "screens/" + key(repo), [row])
    print(repo, row["reason"], row.get("test_count"), flush=True)
    return row


def screen_job(repo, source, retry, deadline):
    old = read(PREFIX + "screens/" + key(repo))
    stale = old and repo in {"python-attrs/attrs", "pallets/flask"} and old[0].get("protocol", 1) < 2
    if old and not stale and (old[0]["eligible"] or not retry):
        return old[0]
    common.DEADLINE = min(deadline, time.monotonic() + 600)
    try:
        return screen(repo, source)
    finally:
        common.DEADLINE = None
