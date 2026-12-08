#!/usr/bin/env python3
"""Tests for discovery and rejection of incompatible module trees."""
import importlib.util
import pathlib
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "qa_patch", pathlib.Path(__file__).with_name("apply-anaconda-upstream-qa.py"))
qa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(qa)

class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path("/usr/lib/python3.15/site-packages")
        self.origin = self.root / "pyanaconda/__init__.py"
        self.files = [str(self.root / p) for p in qa.EXPECTED]

    def test_real_system_tree(self):
        self.assertEqual(qa.discover_root(self.files, self.origin), self.root)

    def test_reject_local(self):
        local = pathlib.Path("/usr/local/lib/python3.15/site-packages")
        with self.assertRaises(ValueError):
            qa.discover_root([str(local / p) for p in qa.EXPECTED], local / "pyanaconda/__init__.py")

    def test_reject_partial(self):
        with self.assertRaises(ValueError):
            qa.discover_root(self.files[:-1], self.origin)

    def test_reject_ambiguous(self):
        other = pathlib.Path("/usr/lib64/python3.15/site-packages")
        with self.assertRaises(ValueError):
            qa.discover_root(self.files + [str(other / p) for p in qa.EXPECTED], self.origin)

    def test_reject_wrong_import(self):
        with self.assertRaises(ValueError):
            qa.discover_root(self.files, pathlib.Path("/tmp/pyanaconda/__init__.py"))

    def test_prepare_is_nonmutating_and_strict(self):
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            entries = []
            for p in sorted(qa.EXPECTED):
                file = root / p
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("value = 1\n")
                entries.append({"path": p, "hunks": [{"old": "value = 1\n", "new": "value = 2\n"}]})
            changes = qa.prepare(root, {"files": entries})
            self.assertEqual(len(changes), 3)
            self.assertTrue(all(v == "value = 2\n" for v in changes.values()))
            self.assertTrue(all(p.read_text() == "value = 1\n" for p in changes))
            entries[-1]["hunks"][0]["old"] = "unmatched\n"
            with self.assertRaises(ValueError):
                qa.prepare(root, {"files": entries})
            self.assertTrue(all(p.read_text() == "value = 1\n" for p in changes))

if __name__ == "__main__":
    unittest.main(verbosity=2)
