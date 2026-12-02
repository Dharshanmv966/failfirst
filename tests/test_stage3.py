from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from spike import bugsinpy, common, history


class RealReplay(unittest.TestCase):
    def test_named_case_metadata_and_blocker(self):
        info = bugsinpy.metadata('test_file="tests/a.py;tests/b.py"\npython_version="3.8.3"')
        self.assertEqual(bugsinpy.trigger_paths(info), [Path("tests/a.py"), Path("tests/b.py")])
        with self.assertRaises(common.Blocked):
            bugsinpy.trigger_paths({"test_file": "../bad"})
        with patch.object(bugsinpy, "mirror", side_effect=common.Blocked("source_unavailable", "DNS")):
            rows = bugsinpy.cases([1, 2, 3])
        self.assertEqual(len({r["defect_group_id"] for r in rows}), 3)
        self.assertTrue(all(not r["replay_complete"] and r["outcome"] is None for r in rows))

    def test_first_parent_window_and_actual_git_diff(self):
        with TemporaryDirectory(dir=common.WORK) as tmp:
            root = Path(tmp)
            common.git(["init", "-q", "."], root)
            for version in range(3):
                (root / "mod.py").write_text(f"x = {version}\n")
                common.git(["add", "mod.py"], root)
                common.git(["-c", "user.name=Test", "-c", "user.email=test@localhost", "commit", "-qm", str(version)], root)
            pairs = history.pairs(root, "HEAD", 2)
            self.assertEqual(len(pairs), 2)
            self.assertEqual(pairs[0][0], pairs[1][1])
            def rows(tree, env, roots, timeout, meta, name, cov=False):
                value = (tree / "mod.py").read_text()
                label = common.FLAKY if value == "x = 2\n" else common.PASS
                return [common.record("test", **meta, run_id=name, test_id="t", outcome=label)]
            with patch.object(history, "run_rows", side_effect=rows), patch.object(history, "save"):
                r = history.replay(root, "local/test", *pairs[1], ("mod.py",), 3, prepare_tree=lambda _: None)
            self.assertTrue(r["replay_complete"])
            self.assertEqual(r["reason"], "kept")
            self.assertEqual(r["files"], ["mod.py"])
