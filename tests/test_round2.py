from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from spike import bugsinpy, common, round2
from spike.harness import run_suite


class FollowupTests(unittest.TestCase):
    def test_exact_interpreter_required(self):
        with patch.object(bugsinpy.shutil, "which", return_value=None):
            with self.assertRaisesRegex(common.Blocked, "CPython 3.8.3"):
                bugsinpy.interpreter(common.ROOT, "3.8.3")
        with patch.object(bugsinpy.shutil, "which", return_value="/interpreter"), TemporaryDirectory() as tmp:
            log = Path(tmp, "version")
            log.write_text("Python 3.8.3\n")
            with patch.object(bugsinpy, "command", return_value=log):
                self.assertEqual(bugsinpy.interpreter(common.ROOT, "3.8.3"), "/interpreter")

    def test_reconstructed_fixes_are_outside_gate(self):
        with TemporaryDirectory() as tmp, patch.object(common, "RESULTS", Path(tmp)):
            synthetic = common.record("change", cohort="reverted_fix", source="mutation", repo="x",
                                      reason="kept", commit_sha="m", defect_group_id="f")
            original = common.record("change", source="bugsinpy", repo="x", reason="install_error",
                                     defect_group_id="case", replay_complete=False)
            common.save("real_attempts", [original])
            common.save("round2/benchmarks", [dict(original, reason="interpreter_unavailable")])
            common.save("round2/changes", [synthetic])
            with patch.object(round2, "evaluate", return_value=[]):
                round2.finish()
            d, = common.read("round2/decision")
            self.assertEqual((d["real"], d["mutants"], d["reverted"], d["enumerated_unique"]), (0, 0, 1, 1))

    def test_serial_pytest_captures_reorders_and_rejects_wrong_parent(self):
        # Use the pinned toolchain if provisioned by Stage 1. This test never downloads packages.
        tool = next((r.parent / "bin/python" for r in (common.WORK / "venvs").glob("*/ready")
                     if not r.parent.name.startswith("bug-")), None)
        if not tool:
            self.skipTest("run stage 1 to provision the pinned pytest toolchain")
        with TemporaryDirectory(dir=common.WORK) as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            common.git(["init", "-q"], repo)
            for name in ("a", "aa", "b"):
                (repo / f"{name}.py").write_text("value = 1\n")
                (repo / f"test_{name}.py").write_text(f"def test_value():\n    import {name}\n    assert {name}.value == 1\n")
            def commit():
                common.git(["add", "."], repo)
                common.git(["-c", "user.name=Fixture", "-c", "user.email=test@localhost", "commit", "-qm", "fixture"], repo)
                return common.git(["rev-parse", "HEAD"], repo)
            parent = commit()
            file = base / "parent.jsonl"
            plugin = ("-p", "spike.prioritize")
            with common.Checkout(repo, parent) as tree:
                run_suite(tree, (tool, tree), ("a.py", "aa.py", "b.py"), 30, pytest_args=(*plugin, f"--failfirst-save={file}"))
            capture = [json.loads(line) for line in file.read_text().splitlines()]
            self.assertEqual([row["commit_sha"] for row in capture], [parent, parent, parent])
            self.assertEqual(capture[2]["files"], ["b.py"])
            (repo / "b.py").write_text("value = 2\n")
            (repo / "test_new.py").write_text("def test_new():\n    pass\n")
            head = commit()
            with common.Checkout(repo, head) as tree:
                args = (*plugin, "--failfirst-run=capture", f"--failfirst-parent={file}")
                ordinary, _, _ = run_suite(tree, (tool, tree), (), 30, cov=False)
                self.assertEqual(ordinary[2][:2], ("test_b.py::test_value", common.FLAKY))
                cases, _, _ = run_suite(tree, (tool, tree), (), 30, cov=False, pytest_args=args)
                self.assertEqual([r[0].partition("::")[0] for r in cases], ["test_new.py", "test_b.py", "test_a.py", "test_aa.py"])
                self.assertEqual([r[1] for r in cases], [common.PASS, common.FLAKY, common.PASS, common.PASS])
                file.write_text(file.read_text().replace(parent, head))
                with self.assertRaisesRegex(common.Blocked, "no test rows for first parent"):
                    run_suite(tree, (tool, tree), (), 30, cov=False, pytest_args=args)
