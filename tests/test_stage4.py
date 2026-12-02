import unittest
from unittest.mock import patch
from spike import common, metrics, stage4


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.prior = [common.record("test", repo="r", commit_sha="p", run_id="prior", test_id=c,
                      order=i, duration_s=4-i, files=["x"] if c == "c" else [], outcome=common.FLAKY if c == "b" else common.PASS)
                      for i, c in enumerate("abcd")]

    def test_five_rankings_and_budget_floor(self):
        for name, expected in [("original", "abcd"), ("fastest_first", "dcba"),
                               ("last_failed_first", "bacd"), ("coverage_overlap", "cabd")]:
            self.assertEqual("".join(metrics.rank(name, self.prior, ["x"])), expected)
        self.assertEqual(metrics.rank("seeded_random", self.prior, []), metrics.rank("seeded_random", self.prior, []))
        s = metrics.score(list("abcd"), {"a", "b"})
        self.assertEqual((s["first_position"], s["percent_to_first"], s["hits"]), (1, 25, {"10": 0, "25": 1, "50": 2}))

    def test_exact_interval_known_values_and_symmetry(self):
        self.assertIsNone(metrics.interval(0, 0))
        self.assertAlmostEqual(metrics.interval(5, 10)[0], .1870860284)
        self.assertAlmostEqual(metrics.interval(5, 10)[1], .8129139716)
        self.assertAlmostEqual(metrics.interval(50, 50)[0], .025**(1/50))
        self.assertEqual(metrics.interval(0, 3)[0], 0)
        self.assertAlmostEqual(metrics.interval(1, 80)[0], 1 - metrics.interval(79, 80)[1])

    def test_no_candidate_features_and_matching_parent(self):
        c = dict(prior="base", evidence="head", prior_run="prior", parent_sha="p", repo="r",
                 source="historical", commit_sha="h", defect_group_id="g", files=["x"])
        head = [{**r, "run_id":"first", "commit_sha":"h", "outcome":common.FAIL if r["test_id"]=="c" else common.PASS}
                for r in self.prior]
        with patch.object(stage4, "read", side_effect=lambda name: self.prior if name == "base" else head):
            rows = stage4.evaluate(c)
            for r in head:
                r.update(files=["y"], duration_s=999, order=99)
            self.assertEqual(rows, stage4.evaluate(c))
            with self.assertRaisesRegex(ValueError, "parent"):
                stage4.evaluate({**c, "parent_sha": "future"})
        aggregate = stage4.summarize(rows, "real", "coverage_overlap")
        self.assertEqual(aggregate[1]["changes_hit"], 1)
        self.assertEqual(aggregate[1]["tests_total"], 1)

    def test_gate_boundaries_and_duplicates(self):
        self.assertEqual(stage4.gate(40, 2, .5, 0), "GO full")
        self.assertEqual(stage4.gate(39, 1, 0, 50), "GO adjusted")
        self.assertEqual(stage4.gate(10, 1, 0, 50), "GO adjusted")
        for args in [(9, 2, 1, 60), (40, 1, 1, 70), (40, 2, .49, 70), (10, 2, 1, 49)]:
            self.assertEqual(stage4.gate(*args), "PIVOT")
        c = dict(repo="r", commit_sha="a", defect_group_id="x", reason="kept")
        self.assertEqual(stage4.unique_changes([c, {**c, "defect_group_id":"y"}, {**c,"commit_sha":"b"}]), [c])
