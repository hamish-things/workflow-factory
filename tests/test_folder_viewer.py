"""Regression tests for the shared, offline folder viewer."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.folder_viewer import TEMPLATE, inventory, prepare, render


class FolderViewerTests(unittest.TestCase):
    def setUp(self):
        self.example = json.loads(TEMPLATE.with_name("example.json").read_text())

    def test_routes_and_paths(self):
        result = prepare(self.example)
        nodes = {n["id"]: n for n in result["nodes"]}
        self.assertEqual(nodes["scan"]["path"], "stages/1.0_prepare/1.1_read/scan")
        self.assertEqual(nodes["source"]["children"], ["scan", "text"])
        self.assertEqual(nodes["output"]["path"], "runs/{run-id}/document.md")
        self.assertNotIn("__FOLDER_DATA__", render(self.example))

    def test_inert_text(self):
        self.example["title"] = "</script><script>alert(1)</script>"
        html = render(self.example)
        self.assertNotIn(self.example["title"], html)
        self.assertIn(r"\u003c/script>", html)

    def test_invalid_trees(self):
        for addition in ({"id": "root", "name": "other"}, {"id": "new", "name": ".."},
                         {"id": "new", "name": "runs"}, {"id": "new", "name": "more", "next": "bad"}):
            spec = dict(self.example, nodes=self.example["nodes"] + [dict(addition, parent="root")])
            with self.assertRaises(ValueError):
                prepare(spec)
        with self.assertRaises(ValueError):
            prepare(dict(self.example, routes=[{"target": "absent"}]))

    def test_names_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "stages").mkdir()
            (root / "stages/sample.md").write_text("PRIVATE BODY")
            (root / ".hidden").touch()
            (root / "alias").symlink_to(root / "stages")
            (root / "tree.html").touch()
            view = inventory(root, 2, root / "tree.html")
            self.assertEqual([n["name"] for n in view["nodes"][1:]], ["stages", "sample.md"])
            self.assertNotIn("PRIVATE BODY", render(view))
            self.assertEqual(len(inventory(root, 1, root / "tree.html")["nodes"]), 2)
