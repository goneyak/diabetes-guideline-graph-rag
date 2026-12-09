import json
import sys
import unittest
import tempfile
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from clinical_layout import reference_boundary, recommendation_markers, split_spans, inspect_pdf
from guideline_ingestion import make_layout_chunks, annotate, VERSION
from unified_graph_builder import UnifiedGraphBuilder


def page(text):
    return {"text": text, "blocks": [{"char_start": 0, "char_end": len(text),
                                      "bbox": [0, 0, 100, 100]}],
            "tables": [], "review_flags": [], "page_size": [200, 200]}


class LayoutTests(unittest.TestCase):
    def test_reference_candidate_requires_support(self):
        pages = [page("clinical body"), page("References\n1. Author\n2. Author")]
        self.assertEqual(reference_boundary(pages)[0], (1, 0))
        self.assertIsNone(reference_boundary([page("References\nclinical content")])[0])
        self.assertIsNone(reference_boundary([page("References"), page("References\n1. A\n2. B")])[0])

    def test_recommendation_boundaries_and_oversized_text(self):
        text = "intro\n\n5.1 Consider treatment only if condition. A\n\n5.2 Avoid treatment. B"
        markers = recommendation_markers(text)
        self.assertEqual([m["number"] for m in markers], ["5.1", "5.2"])
        self.assertEqual(markers[0]["grade_candidates"], ["A"])
        spans = split_spans(text, 15)
        self.assertTrue(any("Consider treatment only if condition." in text[a:b] for a,b in spans))
        self.assertTrue(any("Avoid treatment." in text[a:b] for a,b in spans))

    def test_offsets_links_tables_and_reference_audit(self):
        pages = [page("5.1 Consider therapy if"), page("condition is met. A\n\n5.2 Avoid therapy. B"),
                 page("References\n1. Author\n2. Author")]
        pages[1]["tables"] = [{"table_index": 0, "rows": [["A", "B"]]}]
        chunks, audit = make_layout_chunks("g.pdf", "a"*64, pages)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertEqual(audit[2]["body_characters"], 0)
        self.assertEqual(audit[1]["tables"][0]["rows"], [["A", "B"]])
        for c in chunks:
            p = c["provenance"]
            self.assertEqual(c["text"], pages[p["page"]-1]["text"][p["char_start"]:p["char_end"]])
        self.assertEqual(chunks[0]["structure"]["next_page_chunk_id"], chunks[1]["chunk_id"])
        self.assertEqual(chunks[1]["structure"]["previous_page_chunk_id"], chunks[0]["chunk_id"])
        b = UnifiedGraphBuilder("", "")
        b.process_chunks(chunks)
        node = b.graph.nodes[chunks[0]["chunk_id"]]
        self.assertEqual(node["structure"], chunks[0]["structure"])

    def test_ambiguous_reference_not_removed(self):
        chunks, audit = make_layout_chunks("g.pdf", "a"*64,
                                           [page("References\nclinical body")])
        self.assertEqual(audit[0]["excluded_reference_characters"], 0)
        self.assertIn("clinical body", chunks[0]["text"])

    def test_annotation_review_gate(self):
        chunks, pages = make_layout_chunks("g.pdf", "a"*64, [page("Body")])
        manifest = {"version": VERSION, "layout_review_required": True,
                    "chunks": chunks, "documents": [{"chunk_count": len(chunks), "pages": pages}]}
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "Layout review required"):
                annotate(manifest, Path(tmp), "mock", lambda p,t: self.fail("must not call"))

    def test_actual_synthetic_pdf_blocks(self):
        import pymupdf
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "synthetic.pdf"
            with pymupdf.open() as doc:
                p = doc.new_page()
                p.insert_text((50, 70), "5.1 Example recommendation. A")
                doc.save(path)
            pages = inspect_pdf(path)
            self.assertIn("Example recommendation", pages[0]["text"])
            for block in pages[0]["blocks"]:
                self.assertTrue(pages[0]["text"][block["char_start"]:block["char_end"]].strip())


if __name__ == "__main__":
    unittest.main()
