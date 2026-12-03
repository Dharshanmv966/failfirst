"""Prepare one checkout, run the full suite and read pytest evidence."""
import argparse
import json
from pathlib import Path
import hashlib
import tempfile
import time
from xml.etree import ElementTree
from spike.common import (Blocked, CANDIDATES, Checkout, FLAKY, PASS, ROOT, SKIP, WORK,
                          command, git, mirror, python_env, record, save)


def parse_junit(path, order):
    tests = {}
    for case in ElementTree.parse(path).iter("testcase"):
        prop = case.find("./properties/property[@name='failfirst_nodeid']")
        if prop is None or prop.get("value") in tests:
            raise Blocked("collection_error", "JUnit case has missing or duplicate pytest node ID")
        failures = case.find("failure") is not None or case.find("error") is not None
        label = FLAKY if failures else SKIP if case.find("skipped") is not None else PASS
        tests[prop.get("value")] = (label, float(case.get("time", 0)))
    if not tests or set(tests) != set(order) or len(order) != len(tests):
        raise Blocked("collection_error", "Incomplete suite or duplicate collection IDs")
    return [(key, *tests[key]) for key in order]


def prepare(tree):
    py = python_env(tree)
    # Install the revision itself into a private target. Run source from this checkout.
    target = tree / ".failfirst-installed"
    command([py, "-m", "pip", "install", "--no-deps", "--no-build-isolation",
             "--no-index", "--no-compile", "--target", target, "."], tree, 120, "install_error",
            extra={"PATH": str(py.parent) + ":/usr/bin:/bin:/opt/homebrew/bin", "VIRTUAL_ENV": str(py.parent.parent)})
    return py, target


def run_suite(tree, env, roots, timeout, *, cov=True, pytest_args=(), frozen_order=None, timings=None, diagnostics=None, extra_env=None, allow_empty_coverage=False):
    py, target = env
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        out = Path(tmp)
        xml, order = out / "suite.xml", out / "order.json"
        args = [py, "-m", "pytest", "--rootdir", tree, "-q", "-o", "addopts=", "-o", "junit_family=xunit2",
                "-p", "probe_plugin", "--junitxml", xml]
        extra = dict(PATH=str(py.parent) + ":" + str(target / "bin") + ":/usr/bin:/bin:/opt/homebrew/bin", VIRTUAL_ENV=str(py.parent.parent),
                     PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", FAILFIRST_ORDER=str(order),
                     PYTHONPATH=":".join(map(str, [tree / "src", tree, ROOT / "spike", target])),
                     COVERAGE_FILE=str(out / ".coverage"), PYTHONHASHSEED="0")
        extra.update(extra_env or {})
        if extra_env and extra_env.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD") == "":
            extra.pop("PYTEST_DISABLE_PLUGIN_AUTOLOAD")
        if frozen_order is not None:
            plan = out / "plan.json"
            plan.write_text(json.dumps(frozen_order))
            extra["FAILFIRST_PLAN"] = str(plan)
        if timings is not None:
            extra["FAILFIRST_CLOCK"] = str(out / "clock.json")
        if cov:
            if "PYTEST_DISABLE_PLUGIN_AUTOLOAD" in extra:
                args += ["-p", "pytest_cov.plugin"]
            args += ["--cov-context=test", "--cov-report="]
            for root in roots:
                module = root.removeprefix("src/").removesuffix(".py").replace("/", ".")
                args += ["--cov", module]
        if pytest_args:
            args.extend(pytest_args)
            extra["PYTHONPATH"] += ":" + str(ROOT)
        start = time.clock_gettime(time.CLOCK_MONOTONIC)
        extra["FAILFIRST_START"] = str(start)
        command(args, tree, timeout, "collection_error", extra=extra, allowed=(0, 1))
        wall = time.clock_gettime(time.CLOCK_MONOTONIC) - start
        if not xml.exists() or not order.exists():
            raise Blocked("collection_error", "Missing pytest evidence")
        cases = parse_junit(xml, json.loads(order.read_text()))
        if diagnostics is not None:
            for case in ElementTree.parse(xml).iter("testcase"):
                for element in (*case.findall("failure"), *case.findall("error")):
                    prop = case.find("./properties/property[@name='failfirst_nodeid']")
                    if prop is not None:
                        diagnostics[prop.get("value")] = (element.get("message") or element.text or "pytest failure")[-500:]
        if timings is not None:
            clock = json.loads((out / "clock.json").read_text())
            if clock["executed"] != [node for node, _, _ in cases]:
                raise Blocked("order_mismatch", "Execution order differs from collection")
            timings.update(clock["failed_at_s"])
        coverage = {}
        if cov:
            path = command([py, "-m", "spike.export_coverage", out / ".coverage", tree, *roots],
                           tree, 60, "coverage_error", extra={"PYTHONPATH": str(ROOT)})
            coverage = json.loads(path.read_text())
            if not allow_empty_coverage and not any(coverage.get(node) for node, _, _ in cases):
                raise Blocked("coverage_error", "No measured context matched a collected test")
        return cases, coverage, wall


def revision(repo, ref):
    bare = mirror(repo)
    sha = git(["rev-parse", "--verify", ref + "^{commit}"], bare)
    parents = git(["show", "-s", "--format=%P", sha], bare).split()
    return bare, sha, parents[0] if parents else None


def evidence(meta, cases, coverage, wall):
    yield record("suite", **meta, wall_s=wall, minutes=wall / 60)
    for i, (node, label, duration) in enumerate(cases):
        paths = coverage.get(node, {})
        ranges = dict(schema_version=2, snapshot_size=len(cases), lines=paths) if coverage and isinstance(paths, dict) else {}
        yield record("test", **meta, test_id=node, outcome=label, duration_s=duration,
                     order=i, files=sorted(paths), **ranges)


def license_evidence(tree):
    for path in sorted(tree.iterdir()):
        if path.is_file() and path.name.lower().startswith(("license", "licence", "copying")):
            raw = path.read_bytes()
            body = " ".join(raw.decode(errors="replace").lower().split())
            if "permission is hereby granted" in body:
                family = "MIT-style"
            elif "redistribution and use in source and binary forms" in body:
                family = "BSD-style"
            else:
                continue
            return dict(license_file=path.name, license_family=family,
                        license_sha256=hashlib.sha256(raw).hexdigest())
    raise Blocked("license_unverified", "Expected MIT or BSD license text in release")


def baseline(repo, ref):
    bare, sha, parent = revision(repo, ref)
    with Checkout(bare, sha) as tree:
        yield record("release", repo=repo, source="historical", commit_sha=sha, parent_sha=parent,
                     run_id="screen", **license_evidence(tree))
        env = prepare(tree)
        timeout = 120
        for run in ("base1", "base2"):
            cases, coverage, wall = run_suite(tree, env, CANDIDATES[repo][1], timeout)
            yield from evidence(dict(repo=repo, commit_sha=sha, parent_sha=parent,
                                      source="historical", run_id=run), cases, coverage, wall)
            timeout = 3 * wall


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("repo", choices=CANDIDATES)
    p.add_argument("commit")
    args = p.parse_args()
    save("manual/" + args.repo.replace("/", "_"), baseline(args.repo, args.commit))
