import importlib.util
import json
import tempfile
import sys
import unittest
from pathlib import Path

path = Path(__file__).resolve().parents[1] / "src" / "guideline_ingestion.py"
sys.path.insert(0, str(path.parent))
spec = importlib.util.spec_from_file_location("guideline_ingestion", path)
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)


def empty():
    return {"intent": [], "entities": {k: [] for k in g.ENTITIES}}


class GuidelineTests(unittest.TestCase):
    def test_stable_ids_and_case(self):
        pages = ["HbA1c and CKD.\n\nRecommendation 5.1", "Second page"]
        a, audit = g.make_chunks("doc.pdf", "hash", pages, 20)
        b, _ = g.make_chunks("doc.pdf", "hash", pages, 20)
        self.assertEqual(a, b)
        self.assertEqual(len({x["chunk_id"] for x in a}), len(a))
        for chunk in a:
            p = chunk["provenance"]
            self.assertEqual(chunk["text"], pages[p["page"]-1][p["char_start"]:p["char_end"]])
        self.assertIn("HbA1c", a[0]["text"])

    def test_references_and_empty_page(self):
        chunks, audit = g.make_chunks("doc.pdf", "hash",
                                     ["Clinical text\nReferences\nCitation", "Another citation", ""])
        self.assertEqual(len(chunks), 1)
        self.assertNotIn("Citation", chunks[0]["text"])
        self.assertEqual(audit[1]["body_characters"], 0)
        self.assertTrue(audit[2]["empty_extraction"])

    def test_validation(self):
        value = empty()
        value["entities"]["Diseases"] = ["diabetes"]
        self.assertEqual(g.validate_annotation(value, "Diabetes")["entities"]["Diseases"], ["diabetes"])
        with self.assertRaises(ValueError):
            g.validate_annotation(value, "CKD")
        with self.assertRaises(ValueError):
            g.validate_annotation({"intent": []}, "CKD")

    def test_resume_and_failure_isolation(self):
        chunks, pages = g.make_chunks("doc.pdf", "hash", ["One", "Two"])
        manifest = {"version": g.VERSION, "chunks": chunks, "documents": [
            {"source": "doc.pdf", "chunk_count": 2, "pages": pages}]}
        with tempfile.TemporaryDirectory() as root:
            out = Path(root)
            def invoke(prompt, text):
                return "invalid" if text == "One" else json.dumps(empty())
            self.assertEqual(g.annotate(manifest, out, "test", invoke, 1), 1)
            self.assertEqual(len(list((out / "annotated").glob("*.json"))), 1)
            calls = []
            def retry(prompt, text):
                calls.append(text)
                return json.dumps(empty())
            self.assertEqual(g.annotate(manifest, out, "test", retry, 1), 0)
            self.assertEqual(calls, ["One"])
            self.assertEqual(len(list((out / "failures").glob("*.json"))), 0)
            with self.assertRaises(ValueError):
                g.annotate(manifest, out, "different-model", retry, 1)


if __name__ == "__main__":
    unittest.main()
