import ast
import unittest
from spike.common import FAIL, FLAKY, PASS, PRE, SKIP, record
from spike.comparison import classify
from spike.mutator import apply, sample, sites


class MutationTests(unittest.TestCase):
    def test_every_site_changes_one_expression_and_compiles(self):
        text = "def f(é, b):\n    if é + 1 < b <= 4 and b:\n        return False\n    return None\n"
        variants = list(sites("m.py", text))
        self.assertEqual({s["operator"] for s in variants}, {"comparison", "arithmetic", "boolean", "return_constant"})
        for s in variants:
            result = apply(text, s)
            compile(result, "fixture.py", "exec")
            self.assertNotEqual(ast.dump(ast.parse(result)), ast.dump(ast.parse(text)))
        self.assertEqual(sample(variants, 2), sample(reversed(variants), 2))
        self.assertEqual(len({s["site_id"] for s in variants}), len(variants))

    def test_confirmation_and_exclusions(self):
        def run(label, node="a"):
            return [record("test", test_id=node, outcome=label)]
        for parent, first, repeat, reason, label in [
            (PASS, FLAKY, FLAKY, "kept", FAIL), (PASS, FLAKY, PASS, "flaky_or_unknown_parent", FLAKY),
            (FLAKY, FLAKY, FLAKY, "pre_existing", PRE), (SKIP, FLAKY, FLAKY, "flaky_or_unknown_parent", FLAKY),
            (PASS, PASS, PASS, "no_detected_failure", PASS)]:
            a, b = run(first), run(repeat)
            self.assertEqual(classify(run(parent), a, b)[0], reason)
            self.assertEqual(a[0]["outcome"], label)
        self.assertEqual(classify(run(PASS), run(FLAKY, "new"), run(FLAKY, "new"))[0], "manifest_changed")
