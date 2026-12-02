from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from spike import common, round3, round3_report, stage4
from spike.verify import verify_round3
from spike.mutator import sites
from tests.test_lines import commit, pytest_python


class RoundThreeTests(unittest.TestCase):
    def test_batch_rebuilds_mutant_times_all_orders_and_resumes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            repo = base / "repo"
            repo.mkdir()
            common.git(["init", "-q"], repo)
            source = "def value(x):\n    if x:\n        return 1\n    return 2\n"
            (repo / "logic.py").write_text(source)
            (repo / "test_logic.py").write_text(
                "from logic import value\ndef test_a():\n    assert value(False) == 2\n"
                "def test_b():\n    assert value(True) == 1\n")
            parent = commit(repo)
            site = next(s for s in sites("logic.py", source) if s["line"] == 3)
            meta = dict(repo="fixture", parent_sha=parent, commit_sha="recorded-id", reason="kept",
                        source="mutation", defect_group_id="good", site=site, failing_ids=["test_logic.py::test_b"])
            bad = dict(meta, commit_sha="other-id", defect_group_id="bad", site=dict(site, file="missing.py"))
            with (patch.object(common, "RESULTS", base / "results"),
                  patch.dict(round3.CANDIDATES, fixture=("tag", ("logic.py",))),
                  patch.object(round3, "mirror", return_value=repo),
                  patch.object(round3, "environment", side_effect=lambda tree, repo: (pytest_python(), tree)),
                  patch.object(round3, "black_screen", side_effect=common.Blocked("install_error", "fixture"))):
                self.assertIn("not yet run", round3_report.section())
                common.save("mutants", [bad, meta])
                round3.main([])
                failed, done = common.read("round3/cases")
                self.assertEqual(failed["reason"], "item_error")
                self.assertEqual(done["reason"], "completed", done)
                scores = common.read("round3/scores")
                self.assertEqual({s["method"] for s in scores}, set(round3.METHODS))
                for s in scores:
                    self.assertTrue(0 < s["first_failure_s"] <= s["wall_s"])
                    self.assertEqual((s["total_tests"], s["failing_tests"]), (2, 1))
                self.assertEqual(scores[-1]["first_position"], 1)
                verify_round3()
                scores[0]["wall_s"] = 0
                common.save("round3/scores", scores)
                with self.assertRaisesRegex(ValueError, "derived"):
                    verify_round3()
                metrics = common.read("round3/metrics")
                self.assertTrue(all(r["changes_ci"] is None for r in metrics if r["cohort"] == "native_real"))
                self.assertIn("install_error", round3_report.section())
                with patch.object(round3, "measure") as run:
                    round3.main([])
                    run.assert_not_called()
                    run.return_value = dict(reason="failed_again")
                    round3.main(["--retry-excluded"])
                    self.assertEqual(run.call_count, 1)
                parts = common.read("round3/parts")
                self.assertEqual({r["run_id"] for r in parts}, set(round3.PART_MINUTES))
                prior = common.read("round3/parents/fixture-" + parent)
                self.assertEqual(prior[-1]["schema_version"], 2)
                self.assertEqual(prior[-1]["commit_sha"], parent)

    def test_black_candidates_restore_production_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            common.git(["init", "-q"], repo)
            path = repo / "src/black/a.py"
            path.parent.mkdir(parents=True)
            path.write_text("def size():\n    return 0\n")
            tests = repo / "test_a.py"
            tests.write_text("assert True\n")
            buggy = commit(repo)
            path.write_text("def size():\n    return 1\n")
            tests.write_text("assert 1\n")
            fixed = commit(repo)
            prior = [{"files": ["src/black/a.py"]}]
            with (patch.object(round3, "mirror", return_value=repo),
                  patch.object(round3, "BLACK_ROOTS", ("src/black",)),
                  patch.object(round3, "BLACK_FIXES", (fixed,)),
                  patch.object(round3, "parent_run", return_value=({}, prior))):
                models = round3.black_cases("black_mutants", fixed)
                self.assertEqual(len(models), 1)
                job, = round3.black_cases("black_reconstructed_fixes", fixed)
                sha = round3.make_candidate(repo, job)
                self.assertEqual(common.git(["diff", "--name-only", fixed, sha], repo), "src/black/a.py")
                self.assertEqual(common.git(["show", sha + ":src/black/a.py"], repo),
                                 common.git(["show", buggy + ":src/black/a.py"], repo))

    def test_stage4_uses_actual_parent_ranges(self):
        prior = [common.record("test", repo="r", commit_sha="p", run_id="prior", test_id=node,
                               files=["x.py"], lines={"x.py": [[line, line]]}, order=i, outcome=common.PASS,
                               duration_s=i+1) for i, (node, line) in enumerate([("a", 1), ("b", 2)])]
        head = [dict(r, run_id="first", outcome=common.FAIL if r["test_id"] == "b" else common.PASS) for r in prior]
        case = dict(prior="p", evidence="h", prior_run="prior", parent_sha="p", repo="r",
                    source="historical", commit_sha="h", defect_group_id="g", files=["x.py"],
                    changed_lines={"x.py": [2]})
        with patch.object(stage4, "read", side_effect=[prior, head]):
            scores = {r["method"]: r for r in stage4.evaluate(case)}
        self.assertEqual(scores["coverage_lines"]["first_position"], 1)
        self.assertEqual(scores["coverage_overlap"]["first_position"], 2)
        self.assertTrue(scores["coverage_lines"]["line_evidence"])
