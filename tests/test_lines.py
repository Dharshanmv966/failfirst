"""Offline Git, coverage and full serial pytest regressions."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from failfirst.contexts import compact
from failfirst.diff import changed_lines
from failfirst.ranking import ordered_tests
from failfirst.reader import parent_features
from spike import common
from spike.metrics import rank


def pytest_python():
    if importlib.util.find_spec("pytest_cov") and importlib.util.find_spec("pytest"):
        return Path(sys.executable)
    for marker in sorted((common.WORK / "venvs").glob("*/ready")):
        if not marker.parent.name.startswith("bug-"):
            return marker.parent / "bin/python"
    raise RuntimeError("Install FailFirst with pip install -e . in the test environment")


def commit(root):
    common.git(["add", "-A"], root)
    common.git(["-c", "user.name=Fixture", "-c", "user.email=test@localhost", "commit", "-qm", "fixture"], root)
    return common.git(["rev-parse", "HEAD"], root)


class GitDiffTests(unittest.TestCase):
    def test_parent_coordinates_and_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            common.git(["init", "-q"], root)
            old = "old name\t.py"
            lines = "".join(f"x{i} = {i}\n" for i in range(1, 16)).rstrip("\n")
            (root / old).write_text(lines)
            (root / "delete.py").write_text("x\ny")
            (root / "empty.py").touch()
            (root / "same.py").write_text("x=1\n")
            (root / "notes.txt").write_text("old")
            parent = commit(root)
            (root / old).rename(root / "renamed.py")
            modified = ("# first\n" + lines.replace("x3 = 3\n", "").replace("x6 = 6", "x6 = 7")
                        .replace("x10 = 10", "# between\nx10 = 10").replace("x15 = 15", "x15 = 16"))
            (root / "renamed.py").write_text(modified)
            (root / "delete.py").unlink()
            (root / "empty.py").write_text("new\n")
            (root / "same.py").rename(root / "renamed only.py")
            (root / "new.py").write_text("x = 99")
            (root / "notes.txt").write_text("new")
            child = commit(root)
            self.assertEqual(changed_lines(root, parent, child),
                             {old: {1, 3, 6, 9, 10, 15}, "delete.py": {1, 2},
                              "same.py": set(), "empty.py": set()})
            parent = child
            with (root / "empty.py").open("a") as stream:
                stream.write("after\n")
            child = commit(root)
            self.assertEqual(changed_lines(root, parent, child), {"empty.py": {1}})
            self.assertEqual(changed_lines(root, child, child), {})


class RankingTests(unittest.TestCase):
    def test_every_sort_key_and_stable_ties(self):
        def row(files, ranges, duration, failed=False):
            return dict(files=files, lines=ranges, duration_s=duration, outcome=common.FLAKY if failed else common.PASS)
        features = {
            "two_lines": row(["a"], {"a": [[3, 6]]}, 10),
            "two_files": row(["a", "b"], {"a": [[3, 3]]}, 100),
            "previous_fail": row(["a"], {"a": [[3, 3]]}, 20, True),
            "short": row(["a"], {"a": [[3, 3]]}, 1),
            "tie": row(["a"], {"a": [[3, 3]]}, 1),
            "slow": row(["a"], {"a": [[3, 3]]}, 5),
        }
        changed = {"a": {3, 5}, "b": {9}}
        nodes = ["slow", "tie", "new1", "short", "previous_fail", "two_files", "new2", "two_lines"]
        expected = ["new1", "new2", "two_lines", "two_files", "previous_fail", "tie", "short", "slow"]
        for _ in range(2):
            self.assertEqual(ordered_tests(nodes, features, changed, "coverage_lines"), expected)
        self.assertEqual(ordered_tests(nodes, features, changed, "coverage_overlap")[2], "two_files")
        prior = [dict(features[n], test_id=n, order=i) for i, n in enumerate(nodes) if n in features]
        self.assertEqual(rank("coverage_lines", prior, changed), expected[2:])
        self.assertEqual(compact({1, 2, 4, 6, 7, 8}), [[1, 2], [4, 4], [6, 8]])

    def test_new_tests_lead_without_known_coverage(self):
        prior = {"old": {"files": []}}
        self.assertEqual(ordered_tests(["old", "new"], prior, {}, "coverage_lines"), ["new", "old"])

    def test_cli_forwards_full_suite_and_exit_code(self):
        from failfirst.cli import main
        with patch("pytest.main", return_value=1) as run:
            self.assertEqual(main(["capture", "--snapshot", "out", "--package", "pkg", "--", "-q"]), 1)
            run.assert_called_with(["-q", "--failfirst-save=out", "--cov=pkg", "--cov-context=test"])
            main(["prioritize", "--parent", "in", "--report", "r"])
            run.assert_called_with(["--failfirst-parent=in", "--failfirst-run=capture", "--failfirst-report=r"])

    def test_version_one_loads_and_bad_rows_rejected(self):
        base = dict(record_type="test", commit_sha="parent", test_id="a", files=["x.py"],
                    outcome="Pass", duration_s=2, run_id="capture")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "snapshot"
            path.write_text(json.dumps(base))
            loaded = parent_features(path, "parent", "capture")
            self.assertEqual(loaded["a"], base)
            v2 = dict(base, schema_version=2, lines={"x.py": [[1, 2]]}, snapshot_size=1)
            for invalid in [dict(duration_s=-1), dict(duration_s=float("nan")), dict(duration_s=True),
                            dict(files="x.py"), dict(schema_version=3), dict(schema_version=False),
                            dict(lines={"x.py": [[2, 1]]}), dict(lines={"x.py": [[1, 2], [2, 3]]}),
                            dict(lines={"x.py": [1]}), dict(lines={"x.py": {}}), dict(lines={}),
                            dict(snapshot_size=2), dict(snapshot_size=False), dict(outcome="unknown"), dict(test_id=None)]:
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    path.write_text(json.dumps(dict(v2, **invalid)))
                    parent_features(path, "parent", "capture")
            path.write_text("\n".join([json.dumps(base)] * 2))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                parent_features(path, "parent", "capture")


class PluginDemo(unittest.TestCase):
    """One file, two branches. The failing test is intentionally the slower parent test."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root = Path(cls.tmp.name) / "repo"
        cls.root.mkdir()
        cls.snapshot = cls.root.parent / "parent.jsonl"
        common.git(["init", "-q"], cls.root)
        cls.module = cls.root / "logic.py"
        cls.module.write_text("def answer(flag):\n    if flag:\n        return 1\n    return 2\n")
        (cls.root / "test_logic.py").write_text(
            "import time\nfrom logic import answer\n"
            "def test_other():\n    assert answer(False) == 2\n"
            "def test_hit():\n    time.sleep(.08)\n    assert answer(True) == 1\n")
        cls.parent = commit(cls.root)
        status, _, log = cls.run_pytest("--cov=logic", "--cov-context=test", f"--failfirst-save={cls.snapshot}")
        if status:
            raise AssertionError(log)
        cls.module.write_text(cls.module.read_text().replace("return 1", "return 3"))
        cls.head = commit(cls.root)
        cls.args = [f"--failfirst-parent={cls.snapshot}", "--failfirst-run=capture"]

    @classmethod
    def run_pytest(cls, *args):
        dest = cls.root.parent / "order.json"
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHONPATH=str(common.ROOT),
                   COVERAGE_FILE=str(cls.root.parent / ".coverage"), FAILFIRST_ORDER=str(dest))
        result = subprocess.run([pytest_python(), "-m", "pytest", "--rootdir", cls.root, "-q", "-W", "error",
                                 "-p", "no:cacheprovider", "-p", "spike.probe_plugin", "-p", "spike.prioritize", "-p", "pytest_cov.plugin",
                                 *args], cwd=cls.root, capture_output=True, text=True, env=env, timeout=30)
        return result.returncode, json.loads(dest.read_text()), result.stdout + result.stderr

    def test_line_ranking_moves_failure_file_ranking_ties(self):
        rows = [json.loads(line) for line in self.snapshot.read_text().splitlines()]
        self.assertEqual([r["files"] for r in rows], [["logic.py"], ["logic.py"]])
        self.assertEqual(rows[1]["lines"]["logic.py"], [[2, 3]])
        ordinary = ["test_logic.py::test_other", "test_logic.py::test_hit"]
        for args, expected in [((), ordinary), ((*self.args, "--failfirst-ranking=coverage_overlap"), ordinary),
                               (self.args, ordinary[::-1])]:
            status, order, log = self.run_pytest(*args)
            self.assertEqual((status, order), (1, expected), log)
            self.assertIn("1 failed, 1 passed", log)
        legacy = self.root.parent / "legacy"
        legacy.write_text("\n".join(json.dumps({k: v for k, v in row.items() if k not in
                                             ("schema_version", "snapshot_size", "lines")}) for row in rows))
        status, order, log = self.run_pytest(f"--failfirst-parent={legacy}", "--failfirst-run=capture")
        self.assertEqual((status, order), (1, ordinary))
        self.assertNotIn("FailFirst warning", log)

    def test_fallbacks_warn_once_keep_all_outcomes_and_order(self):
        path = self.root.parent / "invalid"
        rows = self.snapshot.read_text()
        ordinary = ["test_logic.py::test_other", "test_logic.py::test_hit"]
        for name, body, args in [
                ("missing", None, [f"--failfirst-parent={path}", "--failfirst-run=capture"]),
                ("bad JSON", "[", [f"--failfirst-parent={path}", "--failfirst-run=capture"]),
                ("bad row type", "null", [f"--failfirst-parent={path}", "--failfirst-run=capture"]),
                ("wrong SHA", rows.replace(self.parent, self.head), [f"--failfirst-parent={path}", "--failfirst-run=capture"]),
                ("truncated", rows.splitlines()[0], [f"--failfirst-parent={path}", "--failfirst-run=capture"]),
                ("wrong run", rows, [f"--failfirst-parent={path}", "--failfirst-run=absent"]),
                ("missing path option", None, ["--failfirst-run=capture"]),
                ("missing run option", None, [f"--failfirst-parent={path}"])]:
            with self.subTest(name=name):
                if body is not None:
                    path.write_text(body)
                status, order, log = self.run_pytest(*args)
                self.assertEqual((status, order), (1, ordinary), log)
                self.assertIn("1 failed, 1 passed", log)
                self.assertEqual(log.count("FailFirst warning:"), 1, log)

    def test_reports_observed_ranks_and_identical_outcomes(self):
        report = self.root.parent / "summary.json"
        outcomes = self.root.parent / "outcomes.json"
        baseline = None
        for args, position in [((), 2), (self.args, 1)]:
            status, _, log = self.run_pytest(*args, f"--failfirst-report={report}", f"--failfirst-outcomes={outcomes}")
            self.assertEqual(status, 1, log)
            self.assertEqual(json.loads(report.read_text()), dict(complete=True, collected=2,
                             original_first=2, prioritized_first=position))
            observed = json.loads(outcomes.read_text())
            if baseline is None:
                baseline = observed
            self.assertEqual(observed, baseline)
            self.assertEqual(sorted(observed.values()), ["failed", "passed"])
        status, _, log = self.run_pytest(*self.args, "-x", f"--failfirst-report={report}")
        self.assertEqual(status, 1, log)
        self.assertFalse(json.loads(report.read_text())["complete"])
        status, _, log = self.run_pytest(f"--failfirst-report={self.root}", f"--failfirst-save={self.root}")
        self.assertEqual(status, 1, log)
        self.assertIn("capture disabled", log)
        self.assertIn("could not save run report", log)

    def test_git_diff_error_and_non_repository_keep_order(self):
        with patch.dict(os.environ, GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="diff.orderFile",
                        GIT_CONFIG_VALUE_0=str(self.root.parent / "no-such-orderfile")):
            status, order, log = self.run_pytest(*self.args)
        self.assertEqual((status, order), (1, ["test_logic.py::test_other", "test_logic.py::test_hit"]))
        self.assertEqual(log.count("FailFirst warning:"), 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            (root / "test_outside.py").write_text("def test_passes():\n    pass\n")
            with patch.object(type(self), "root", root):
                status, order, log = self.run_pytest(*self.args)
        self.assertEqual((status, order), (0, ["test_outside.py::test_passes"]))
        self.assertEqual(log.count("FailFirst warning:"), 1)

    def test_absent_changed_file_preserves_full_live_suite(self):
        with common.Checkout(self.root, self.parent) as tree:
            (tree / "brand_new.py").write_text("x = 1\n")
            commit(tree)
            # Put a slower test first to distinguish fallback from duration sorting.
            rows = [json.loads(line) for line in self.snapshot.read_text().splitlines()]
            rows[0]["duration_s"], rows[1]["duration_s"] = 5, 1
            path = self.root.parent / "absent-parent.jsonl"
            path.write_text("\n".join(json.dumps(r) for r in rows))
            with patch.object(type(self), "root", tree):
                normal = self.run_pytest()
                ranked = self.run_pytest(f"--failfirst-parent={path}", "--failfirst-run=capture")
            self.assertEqual(ranked[:2], normal[:2])
            self.assertEqual(len(ranked[1]), 2)
            self.assertIn("2 passed", ranked[2])

    def test_missing_first_parent_keeps_green_suite_green(self):
        with common.Checkout(self.root, self.parent) as tree:
            # Run from the root commit so rev-parse HEAD^1 genuinely fails.
            with patch.object(type(self), "root", tree):
                status, order, log = self.run_pytest(*self.args)
        self.assertEqual(status, 0, log)
        self.assertEqual(len(order), 2)
        self.assertEqual(log.count("FailFirst warning:"), 1)
