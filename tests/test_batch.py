"""Exercise connected stage paths with isolated fixtures; never add fixture rows to results/."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from spike import bugsinpy, common, harness, mutator, stage1, stage2, stage3


class BatchWiring(unittest.TestCase):
    def setUp(self):
        common.WORK.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=common.WORK)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.output = self.root / "data"
        override = patch.object(common, "RESULTS", self.output)
        override.start()
        self.addCleanup(override.stop)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "six.py").write_text("def add(a, b):\n    return a + b\n")
        (self.repo / "LICENSE").write_text("Permission is hereby granted to test this fixture.")
        common.git(["init", "-q", "."], self.repo)
        common.git(["add", "."], self.repo)
        common.git(["-c", "user.name=Test", "-c", "user.email=test@localhost", "commit", "-qm", "initial"], self.repo)
        self.sha = common.git(["rev-parse", "HEAD"], self.repo)

    def test_screen_through_mutant_keep_with_exact_commit(self):
        suite = ([("t", common.PASS, .01)], {"t": ["six.py"]}, 1.)
        with patch.object(harness, "mirror", return_value=self.repo), patch.object(harness, "prepare"), patch.object(harness, "run_suite", return_value=suite):
            common.git(["tag", "1.17.0"], self.repo)
            row = stage1.screen("benjaminp/six")
        self.assertEqual(row["reason"], "eligible")
        row.update(primary=True, selected=True)
        common.save("screen", [row])
        def run(tree, env, roots, timeout, cov=True):
            self.assertEqual(timeout, 3.)
            self.assertIn("a - b", (tree / "six.py").read_text())
            return [("t", common.FLAKY, .02)], {}, 1.
        with patch.object(stage2, "mirror", return_value=self.repo), patch.object(stage2, "prepare"), patch.object(stage2, "run_suite", side_effect=run):
            stage2.main()
        c, = common.read("mutants")
        self.assertEqual((c["reason"], c["parent_sha"], c["files"]), ("kept", self.sha, ["six.py"]))
        self.assertNotEqual(c["commit_sha"], c["parent_sha"])
        tests = [r for r in common.read(c["evidence"]) if r["record_type"] == "test"]
        self.assertEqual([r["outcome"] for r in tests], [common.FAIL, common.FAIL])
        self.assertEqual(common.read("mutation_summary")[0]["kept"], 1)

    def test_preserves_first_run_when_repeat_times_out(self):
        common.git(["tag", "1.17.0"], self.repo)
        suite = ([("t", common.PASS, .01)], {"t": ["six.py"]}, 1.)
        with patch.object(harness, "mirror", return_value=self.repo), patch.object(harness, "prepare"), patch.object(harness, "run_suite", side_effect=[suite, common.Blocked("timeout", "repeat")]):
            row = stage1.screen("benjaminp/six")
        self.assertEqual(row["reason"], "timeout")
        self.assertEqual(common.read("baseline/benjaminp_six")[-1]["run_id"], "base1")

    def test_benchmark_trigger_control_and_two_confirmations(self):
        (self.repo / "tests").mkdir()
        (self.repo / "tests/t.py").write_text("x = 1")
        common.git(["add", "tests/t.py"], self.repo)
        common.git(["-c", "user.name=Test", "-c", "user.email=test@localhost", "commit", "-qm", "trigger"], self.repo)
        fixed = common.git(["rev-parse", "HEAD"], self.repo)
        info = dict(test_file="tests/t.py", fixed_commit_id=fixed, buggy_commit_id=self.sha)
        err = common.Blocked("trigger_nonzero", "AssertionError")
        with patch.object(bugsinpy, "prep", return_value=(None, {})), patch.object(bugsinpy, "command", side_effect=[None, err, err]):
            result = bugsinpy.confirm_case(self.repo, info, self.root, Path("python"))
        self.assertEqual(result, ["pass", "fail", "fail"])
