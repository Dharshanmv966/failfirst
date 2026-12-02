import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from spike import common as c, export_coverage, harness, probe_plugin, stage1


class StageOne(unittest.TestCase):
    def test_junit_exact_ids_labels_and_collection_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "result.xml"
            cases = "".join(f'<testcase time="0.2"><properties><property name="failfirst_nodeid" value="{i}"/></properties>{status}</testcase>'
                            for i, status in enumerate(["", "<failure/>", "<skipped/>", "<error/>"]))
            path.write_text("<testsuite>" + cases + "</testsuite>")
            rows = harness.parse_junit(path, list("3210"))
            self.assertEqual([r[1] for r in rows], [c.FLAKY, c.SKIP, c.FLAKY, c.PASS])
            with self.assertRaises(c.Blocked):
                harness.parse_junit(path, ["0"])

    def test_coverage_filters_installed_files_and_preserves_parameter_ids(self):
        root = Path("/tmp/repo")
        data = Mock()
        data.measured_files.return_value = ["/tmp/repo/src/lib/x.py", "/outside/x.py", "/tmp/repo/tests/x.py"]
        data.contexts_by_lineno.return_value = {4: ["", "t[a|b]|run", "t[a|b]|setup"]}
        self.assertEqual(export_coverage.export(data, root, ["src/lib"]), {"t[a|b]": ["src/lib/x.py"]})

    def test_collection_order_plugin(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, FAILFIRST_ORDER=tmp + "/order"):
            item = Mock(nodeid="tests/a.py::test_a", user_properties=[])
            probe_plugin.pytest_collection_finish(Mock(items=[item]))
            self.assertEqual(json.loads(Path(tmp, "order").read_text()), [item.nodeid])
            self.assertEqual(item.user_properties[0][1], item.nodeid)

    def test_screen_requires_repeatable_pass(self):
        rows = []
        for run in ("base1", "base2"):
            rows.extend(harness.evidence({"run_id": run}, [("a", c.PASS, .002)], {"a": ["six.py"]}, 2))
        self.assertEqual(stage1.assess(rows), "eligible")
        rows[-1]["outcome"] = c.SKIP
        self.assertEqual(stage1.assess(rows), "unstable_baseline")

    def test_real_git_checkout_clean_process_and_atomic_jsonl(self):
        c.WORK.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=c.WORK) as tmp:
            root = Path(tmp)
            c.git(["init", "-q", "."], root)
            (root / "a").write_text("hello")
            c.git(["add", "a"], root)
            c.git(["-c", "user.name=Test", "-c", "user.email=test@localhost", "commit", "-qm", "fixture"], root)
            with c.Checkout(root, "HEAD") as tree:
                self.assertEqual((tree / "a").read_text(), "hello")
                with patch.dict(os.environ, FAILFIRST_SECRET_FIXTURE="hidden"):
                    output = c.command(["/usr/bin/env"], tree, 5, "env").read_text()
                    self.assertNotIn("FAILFIRST_SECRET_FIXTURE", output)
                with self.assertRaisesRegex(c.Blocked, "timeout"):
                    c.command(["/bin/sleep", "1"], tree, .03, "test")
            self.assertFalse(tree.exists())
            with patch.object(c, "RESULTS", root):
                row = c.record("attempt", reason="source_unavailable")
                c.save("log", [row])
                self.assertEqual(c.read("log"), [row])
                self.assertTrue(set(c.FIELDS).issubset(row))


if __name__ == "__main__":
    unittest.main()
