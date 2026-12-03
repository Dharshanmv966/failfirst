import gzip
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import pytest
import yaml

from ci import action
from tests.test_lines import commit


def test_metadata():
    root = Path(__file__).resolve().parents[1]
    meta, ci, example = [yaml.safe_load((root / path).read_text()) for path in
                         ("action.yml", ".github/workflows/ci.yml", "examples/server-workflow.yml")]
    assert meta["runs"]["using"] == "composite"
    assert any(s.get("uses") == "./" for s in ci["jobs"]["tests"]["steps"])
    assert example["jobs"]["test"]["steps"][-1]["with"]["token"]


def test_real_action_cache_and_server(tmp_path, monkeypatch):
    target = tmp_path / "target"
    target.mkdir()
    monkeypatch.chdir(target)
    subprocess.run(["git", "init", "-q"], check=True)
    (target / ".gitignore").write_text(".coverage*\n__pycache__/\n.pytest_cache/\n")
    (target / "logic.py").write_text("def value(hit):\n    if hit:\n        return 1\n    return 2\n")
    (target / "test_logic.py").write_text("from logic import value\n"
        "def test_other(): assert value(False) == 2\ndef test_hit(): assert value(True) == 1\n")
    commit(target)
    cache = tmp_path / "cache" / "snapshot.gz"
    monkeypatch.setenv("FF_PACKAGE", "logic")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    for key in ("FF_URL", "GITHUB_OUTPUT", "PYTEST_DISABLE_PLUGIN_AUTOLOAD", "COV_CORE_SOURCE",
                "COV_CORE_CONFIG", "COV_CORE_DATAFILE"):
        monkeypatch.delenv(key, raising=False)
    def run(name):
        work = tmp_path / name
        work.mkdir()
        return action.run(work, cache)
    assert run("first") == 0
    parent = cache.read_bytes()
    assert len(gzip.decompress(parent).splitlines()) == 2
    (target / "logic.py").write_text((target / "logic.py").read_text().replace("return 1", "return 333"))
    commit(target)
    monkeypatch.setenv("FF_CACHE_HIT", "true")
    assert run("second") == 1
    assert json.loads((tmp_path / "second/report").read_text())["prioritized_first"] == 1
    monkeypatch.setenv("FF_URL", "http://127.0.0.1")
    for key in ("GITHUB_JOB", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT"):
        monkeypatch.setenv(key, "demo")
    with patch.object(action, "api", side_effect=[parent, b"{}", b"{}"]) as api:
        assert run("service") == 1
    assert [call.args[0] for call in api.call_args_list] == ["GET", "POST", "PUT"]
    assert json.loads(api.call_args_list[1].args[2])["report"]["original_first"] == 2
    with patch.object(action, "api", side_effect=OSError("offline")), patch.object(action, "plain", return_value=0) as fallback:
        assert run("offline") == 1
        fallback.assert_called_once()
    assert "Ordinary order estimate **2**" in (tmp_path / "summary").read_text()


def test_transport_and_bootstrap(monkeypatch, tmp_path):
    monkeypatch.setenv("FF_URL", "http://example.org")
    with pytest.raises(ValueError):
        action.api("GET", "stats")
    with pytest.raises(ValueError):
        action.NoRedirect().redirect_request()
    monkeypatch.setenv("RUNNER_TEMP", str(tmp_path))
    with patch.object(action, "run", side_effect=OSError()), patch.object(action, "plain", return_value=5):
        assert action.main() == 5
    monkeypatch.setenv("FF_TOKEN", "test-only")
    with patch.object(subprocess, "call", return_value=1) as call:
        assert action.plain() == 1
        assert "FF_TOKEN" not in call.call_args.kwargs["env"]
        assert call.call_args.args[0][0] == sys.executable
