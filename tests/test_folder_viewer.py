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

    def test_compare_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            spec = {"nodes": [
                dict(id="r", name="Project", kind="Folder", evidence="verified"),
                dict(id="a", parent="r", name="a.md", presence="present"),
                dict(id="b", parent="r", name="b.md"),
                dict(id="c", parent="r", name="alias", kind="Folder"),
                dict(id="d", parent="c", name="b.md"),
                dict(id="e", parent="r", name="{route}", kind="Folder"),
            ]}
            (directory / "b.md").touch()
            (directory / "alias").symlink_to(directory)
            self.assertNotIn("evidence", prepare(spec)["nodes"][0])
            self.assertNotIn("presence", prepare(spec)["nodes"][1])
            with self.assertRaises(ValueError):
                prepare(spec, verify=True)
            rows = prepare(spec, directory)["nodes"]
            self.assertEqual([row.get("presence") for row in rows],
                             [None, "needed", "present", "needed", "needed", None])
            self.assertFalse(any("evidence" in row for row in rows))

    def test_scoped_evidence(self):
        from scripts.verdict import write_check
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source, output = directory / "source.md", directory / "draft.md"
            source.write_text("PRIVATE SOURCE")
            output.write_text("PRIVATE DRAFT")
            check = write_check(directory, "draft", True, "PRIVATE REASON", [output], [source])
            spec = inventory(directory)

            def locks():
                rows = prepare(spec, directory, verify=True)["nodes"]
                return {r["name"] for r in rows if r.get("evidence") == "verified"}

            self.assertFalse(any("evidence" in r for r in prepare(spec, directory)["nodes"]))
            self.assertEqual(locks(), {directory.name, output.name})
            self.assertNotIn("PRIVATE", render(spec, directory, verify=True))
            spec["nodes"][0]["step"] = "unrelated"
            self.assertFalse(locks())
            spec["nodes"][0]["step"] = "draft"
            source.write_text("changed")
            self.assertFalse(locks())
            source.write_text("PRIVATE SOURCE")
            output.write_text("changed")
            self.assertFalse(locks())
            for bad in ("pass", "fail: PRIVATE REASON", ""):
                check.write_text(bad)
                self.assertFalse(locks())
                self.assertNotIn("PRIVATE", render(spec, directory, verify=True))
            check.unlink()
            self.assertFalse(locks())
