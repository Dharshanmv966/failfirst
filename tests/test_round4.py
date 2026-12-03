"""Offline Round 4 exercises. Fixtures use Git and pytest without upstream installs."""
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from spike import black_diagnose, common, netcheck
from spike import round4_cases as cases
from spike import round4_changes as changes
from spike import round4_report as report
from spike import round4_screen as screen
from spike import round4_sources as sources
from spike.round3 import make_candidate
from tests.test_lines import commit, pytest_python


class Round4Logic(unittest.TestCase):
    def test_frozen_upstream_clock_cannot_supply_wall_time(self):
        sample = dict(method="original", first_position=1, first_failure_s=1308754866.2, wall_s=.946,
                      total_tests=100, failing_tests=1, hits={"10":1, "25":1, "50":1},
                      timing_exclusion="upstream_frozen_clock")
        row = report.summaries([dict(cohort="mutants", repo="pallets/itsdangerous", reason="kept",
                                     scores=[sample], buckets=["small"])])[0]
        self.assertIsNone(row["seconds"])
        self.assertEqual(row["budget"]["25"][0][:2], [1,1])

    def test_deselections_require_diagnosis_and_full_denominator(self):
        reason = {"t": "OSError: Network is unreachable"}
        self.assertEqual(screen.permitted_deselections(reason, 50), reason)
        for failures, n in [(reason, 49), ({"t": "assert 404 == 400"}, 500)]:
            with self.assertRaises(common.Blocked):
                screen.permitted_deselections(failures, n)

    def test_buckets_and_grey_zone(self):
        self.assertEqual(changes.buckets(["x"], 10, {"x"}), ["small"])
        self.assertEqual(changes.buckets(["x", "y"], 11, {"x"}), ["large", "multi-file", "absent-file"])
        for line, original, expected in [(79, 30, "yes"), (80, 20, "undetermined"), (90, 80, "no"),
                                          (99, 95, "undetermined")]:
            self.assertEqual(report.ml_rule((line, 100), (original, 100)), expected)
        self.assertEqual(report.ml_rule((0, 0), (0, 0)), "unmeasured")
        self.assertEqual(report.median_stats([1, 2, 3, 4, 5]), [3, None])
        self.assertEqual(report.median_stats([1, 2, 3, 4, 5, 6]), [3.5, [1, 6]])

    def test_network_probe_closes_all_three(self):
        clients = [Mock(), Mock(), Mock()]
        clients[0].request.side_effect = OSError("offline")
        with patch.object(netcheck, "HTTPSConnection", side_effect=clients) as factory, patch("builtins.print"):
            self.assertEqual(netcheck.main(), 1)
        self.assertEqual([c.args[0] for c in factory.call_args_list], list(netcheck.HOSTS))
        self.assertTrue(all(c.close.called for c in clients))

    def test_requirements_are_revision_specific(self):
        with tempfile.TemporaryDirectory(dir=common.WORK) as tmp:
            tree = Path(tmp)
            (tree / "pyproject.toml").write_text('[project.optional-dependencies]\ntests=["pytest"]')
            self.assertEqual(screen.requirements(tree, "p/x"), [".[tests]"])
            (tree / "tests").mkdir()
            (tree / "tests/requirements.txt").touch()
            self.assertEqual(screen.requirements(tree, "p/x"), [".", "-r", "tests/requirements.txt"])
            self.assertEqual(screen.key("p/x"), "p_x")

    def test_nested_group_and_cycle(self):
        groups = {"tests": [{"include-group": "base"}, "pretend"], "base": ["pytest"]}
        self.assertEqual(screen.expand_group(groups, "tests"), ["pytest", "pretend"])
        groups["base"] = [{"include-group": "tests"}]
        with self.assertRaises(common.Blocked):
            screen.expand_group(groups, "tests")

    def test_source_acquisition_checkpoints_each_repo(self):
        with tempfile.TemporaryDirectory(dir=common.WORK) as tmp, patch.object(common, "RESULTS", Path(tmp)), \
                patch.object(sources, "PROJECTS", {"one": ("v1", ()), "two": ("v2", ())}), \
                patch.object(sources, "mirror"), patch.object(sources, "git", side_effect=[
                    common.Blocked("source_unavailable","offline"), "second", "first"]) as git:
            self.assertIsNone(sources.acquire()["one"]["commit_sha"])
            self.assertEqual(sources.acquire()["two"]["commit_sha"], "second")
            self.assertEqual(sources.acquire(True)["one"]["commit_sha"], "first")
            self.assertEqual(git.call_count, 3)

    def test_black_diagnosis_limits_collection_order(self):
        def run(*args, diagnostics, **kwargs):
            names = [f"t{i}" for i in range(24)]
            diagnostics.update({n: "expected 1" for n in reversed(names)})
            return [(n, common.FLAKY, 1) for n in names], {}, 2
        with patch.object(black_diagnose, "read", return_value=[dict(wall_s=2)]), \
                patch.object(black_diagnose, "mirror"), patch.object(black_diagnose, "git"), \
                patch.object(black_diagnose, "Checkout"), patch.object(black_diagnose, "environment"), \
                patch.object(black_diagnose, "run_suite", side_effect=run), patch.object(black_diagnose, "save"), \
                patch("builtins.print"):
            rows = black_diagnose.main()
            self.assertEqual([r["test_id"] for r in rows], [f"t{i}" for i in range(20)])

    def test_resume_skips_kept_and_retries_failure(self):
        row = {"eligible": False, "protocol": 2}
        with patch.object(screen, "read", return_value=[row]), patch.object(screen, "screen") as run:
            self.assertIs(screen.screen_job("p/x", {}, False, time.monotonic()+10), row)
            run.assert_not_called()
            screen.screen_job("p/x", {}, True, time.monotonic()+10)
            run.assert_called_once()
        with patch.object(cases, "read", return_value=[dict(reason="target_met")]), patch.object(cases, "run_cohort") as run:
            cases.part({"repo": "p/x"}, "mutants", True, time.monotonic()+10)
            run.assert_not_called()

    def test_shards_must_match_parent_labels(self):
        ordinary = [("t"+str(i), common.PASS, .001) for i in range(100)]
        def runner(tree, env, roots, timeout, *, pytest_args, extra_env, allow_empty_coverage):
            excluded = json.loads(Path(extra_env["FAILFIRST_EXCLUSIONS"]).read_text())
            if not excluded:
                raise common.Blocked("timeout", "instrumented full suite")
            selected = [r for r in ordinary if r[0] not in excluded]
            return selected, {r[0]: {"a.py": [[1,1]]} for r in selected}, 1
        with patch.object(cases, "run_suite", side_effect=runner):
            _, observed = cases.capture(None, None, {}, (), [], 1, ordinary)
            self.assertEqual(set(observed), set(screen.labels(ordinary)))
        with patch.object(cases, "run_suite", return_value=([], {}, 1)), self.assertRaises(common.Blocked):
            cases.capture(None, None, {}, (), [], 1, ordinary)


class LocalHistory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=common.WORK)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        common.git(["init", "-q"], self.root)
        src = self.root / "src/demo"
        tests = self.root / "tests"
        src.mkdir(parents=True)
        tests.mkdir()
        (src / "__init__.py").write_text("def value(): return 1\n")
        (src / "old.txt").write_text("old")
        (tests / "test_demo.py").write_text(
            "from demo import value\ndef test_existing(): assert value() == 2\n"
            "def test_modified(): assert value() > 0\n")
        self.before = commit(self.root)
        (src / "__init__.py").write_text("def value(): return 2\n")
        (src / "old.txt").unlink()
        (src / "new.txt").write_text("new")
        (tests / "test_demo.py").write_text(
            "from demo import value\ndef test_existing(): assert value() == 2\n"
            "def test_modified(): assert value() == 2\n")
        common.git(["add", "-A"], self.root)
        common.git(["-c", "user.name=F", "-c", "user.email=f@localhost","commit","-qm","fix value"], self.root)
        self.sha = common.git(["rev-parse", "HEAD"], self.root)
        self.repo = "fixture/demo"
        with patch.dict(changes.PROJECTS, {self.repo: ("tag", ("src/demo",))}), patch.dict(changes.REVIEWED, {self.repo:self.sha}):
            self.job, = changes.mine(self.root, self.repo, self.sha)
        self.job.update(repo=self.repo, cohort="reconstructed")

    def test_mine_and_restore_additions_deletions_and_test_definitions(self):
        self.assertEqual(self.job["files"], ["src/demo/__init__.py","src/demo/new.txt","src/demo/old.txt"])
        sha = make_candidate(self.root,self.job)
        self.assertEqual(common.git(["diff", "--name-only", self.before, sha], self.root), "tests/test_demo.py")
        self.assertEqual(common.git(["rev-parse", sha+"^"], self.root), self.sha)
        nodes = ["tests/test_demo.py::test_modified[abc]", "tests/test_demo.py::test_existing"]
        self.assertEqual(changes.fix_aware(self.root, self.job, nodes), {nodes[0]})

    def test_real_pytest_replays_both_variants(self):
        nodes = ["tests/test_demo.py::test_existing", "tests/test_demo.py::test_modified"]
        prior = [dict(test_id=n, outcome=common.PASS, order=i, duration_s=.01, files=["src/demo/__init__.py"],
                      lines={"src/demo/__init__.py":[[1,1]]}) for i,n in enumerate(nodes)]
        with common.Checkout(self.root, self.sha) as tree:
            res = cases.evaluate(tree, self.root, (pytest_python(), tree), {}, [], 5, prior, self.job)
        self.assertEqual((res["reason"], res["variant_b"]), ("kept","kept"))
        self.assertEqual(res["fix_aware_ids"], [nodes[1]])
        self.assertTrue(all(s["failing_tests"]==1 and s["total_tests"]==1 for s in res["b_scores"]))
        rows = report.summaries([dict(self.job, **res)])
        decisions, verdict = report.decision(rows)
        self.assertIn("reconstructed B", verdict)
        self.assertEqual({r["cohort"] for r in decisions}, {"reconstructed A", "reconstructed B"})
        self.assertIn("unbounded", report.render_details(rows))
        self.assertIn(self.sha, report.section([], [dict(self.job, **res)], rows))
