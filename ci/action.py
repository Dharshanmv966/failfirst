"""Composite action runner. Test failures stay visible across infrastructure retries."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib import request, parse

BOUND = 16 << 20
EXPANDED = 64 << 20


def warning(message):
    print("::warning::FailFirst " + str(message).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"), flush=True)


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise ValueError("service redirect refused")


def api(method, path, data=None, headers=None):
    base = os.environ["FF_URL"].rstrip("/")
    url = parse.urlsplit(base)
    if url.scheme != "https" and not (url.scheme == "http" and url.hostname in ("localhost", "127.0.0.1", "::1")):
        raise ValueError("service requires HTTPS or loopback")
    repo = "/".join(parse.quote(part, safe="") for part in os.environ["GITHUB_REPOSITORY"].split("/"))
    req = request.Request(f"{base}/repos/{repo}/{path}", method=method, data=data,
                          headers={"Authorization": "Bearer " + os.environ["FF_TOKEN"], **(headers or {})})
    with request.build_opener(NoRedirect()).open(req, timeout=4) as response:
        data = response.read(BOUND + 1)
        if len(data) > BOUND:
            raise ValueError("response too large")
        return data


def revision(ref):
    return subprocess.check_output(["git", "rev-parse", "--verify", ref], text=True, timeout=5).strip()


def restore(parent, work, cache):
    if os.environ.get("FF_URL"):
        packed = api("GET", "snapshots/" + parent)
    else:
        if os.environ.get("FF_CACHE_HIT") != "true":
            raise ValueError("no exact parent cache entry")
        if cache.stat().st_size > BOUND:
            raise ValueError("cache entry too large")
        packed = cache.read_bytes()
    with gzip.GzipFile(fileobj=io.BytesIO(packed)) as stream:
        raw = stream.read(EXPANDED + 1)
    if len(raw) > EXPANDED:
        raise ValueError("expanded snapshot too large")
    (work / "parent").write_bytes(raw)


def plain():
    return subprocess.call([sys.executable, "-m", "pytest", "-p", "no:failfirst"],
                           env={k: v for k, v in os.environ.items() if k != "FF_TOKEN"})


def run(work, cache):
    commit = revision("HEAD")
    args = []
    try:
        restore(revision("HEAD^1"), work, cache)
        args.extend([f"--failfirst-parent={work / 'parent'}", "--failfirst-run=capture"])
    except Exception as exc:
        warning(f"using ordinary collection order ({exc})")
    # Expose only the plugin package to the target interpreter.
    (work / "failfirst").symlink_to(Path(__file__).resolve().parents[1] / "failfirst", target_is_directory=True)
    (work / "ff_bootstrap.py").write_text(
        "from failfirst import plugin\n"
        "def pytest_addhooks(pluginmanager):\n"
        "    if not pluginmanager.hasplugin('failfirst'):\n"
        "        pluginmanager.register(plugin, 'failfirst')\n")
    env = {k: v for k, v in os.environ.items() if k != "FF_TOKEN"}
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(work), env.get("PYTHONPATH")]))
    args.extend([f"--cov={os.environ['FF_PACKAGE']}", "--cov-context=test", "--cov-report=",
                 f"--failfirst-save={work / 'snapshot'}", f"--failfirst-report={work / 'report'}",
                 f"--failfirst-outcomes={work / 'outcomes'}"])
    code = subprocess.call([sys.executable, "-m", "pytest", "-p", "ff_bootstrap", *args], env=env)
    if code not in (0, 1):
        warning("instrumented run did not finish; retrying ordinary pytest")
        return plain()
    try:
        report = json.loads((work / "report").read_text())
        if not report["complete"]:
            raise ValueError("incomplete suite")
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as out:
                message = (f"First failure at **{report['prioritized_first']}** of {report['collected']}. "
                           f"Ordinary order estimate **{report['original_first']}**."
                           if report["prioritized_first"] else f"No observed failure across {report['collected']} tests.")
                out.write("### FailFirst\n\n" + message + "\n")
        path = work / "snapshot"
        if path.stat().st_size > EXPANDED:
            raise ValueError("snapshot exceeds expanded limit")
        packed = gzip.compress(path.read_bytes(), mtime=0)
        if len(packed) > BOUND:
            raise ValueError("compressed snapshot too large")
        if os.environ.get("FF_URL"):
            ci = "-".join([os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"],
                           os.environ["GITHUB_JOB"], os.environ.get("FF_VARIANT", "")])
            body = json.dumps(dict(commit_sha=commit, ci_run_id=ci, report=report,
                                   outcomes=json.loads((work / "outcomes").read_text()))).encode()
            key = hashlib.sha256(ci.encode()).hexdigest()
            api("POST", "runs", body, {"Content-Type": "application/json", "Idempotency-Key": key})
            api("PUT", "snapshots/" + commit, packed, {"Content-Type": "application/gzip"})
        else:
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_bytes(packed)
            if os.environ.get("GITHUB_OUTPUT"):
                with open(os.environ["GITHUB_OUTPUT"], "a") as out:
                    out.write(f"captured={commit}\n")
    except Exception as exc:
        warning(f"report or publication failed ({exc}); running ordinary pytest")
        fallback = plain()
        return code or fallback
    return code


def main():
    try:
        with tempfile.TemporaryDirectory(dir=os.environ.get("RUNNER_TEMP")) as folder:
            return run(Path(folder), Path.home() / ".cache/failfirst-action/snapshot.gz")
    except Exception as exc:
        warning(f"could not initialize ({exc}); running ordinary pytest")
        return plain()


if __name__ == "__main__":
    raise SystemExit(main())
