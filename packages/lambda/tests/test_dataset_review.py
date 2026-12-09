import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from dataset_review import inventory, make_review_packet, require_review, sha
from guideline_ingestion import make_layout_chunks, PROMPT, VERSION


class DatasetReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.inputs = self.root / "pdfs"
        self.inputs.mkdir()
        (self.root / "layout").mkdir()
        docs, chunks = [], []
        for i in range(1, 18):
            name = f"dc25s{i:03d}.pdf"
            raw = name.encode()
            (self.inputs / name).write_bytes(raw)
            page = {"text": "Clinical evidence.\n", "blocks": [], "tables": [],
                    "page_size": [100, 100], "review_flags": []}
            digest = sha(raw)
            records, audit = make_layout_chunks(name, digest, [page])
            docs.append({"source": name, "sha256": digest, "pages": audit,
                         "chunk_count": len(records)})
            chunks.extend(records)
            (self.root / "layout" / (Path(name).stem + ".json")).write_text(
                json.dumps({"source": name, "sha256": digest, "pages": [page]}))
        self.manifest = {"version": VERSION, "layout_review_required": True,
                         "documents": docs, "chunks": chunks, "chunk_count": len(chunks)}

    def packet(self):
        return make_review_packet(self.manifest, self.root, self.inputs, PROMPT)

    def accept(self):
        path = self.root / "page_review.csv"
        with path.open(newline="") as f:
            rows = list(csv.DictReader(f))
        for row in rows:
            row.update(decision="ACCEPT", reviewer="synthetic test", notes="fixture only")
        with path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def test_inventory_and_review_gate(self):
        packet = self.packet()
        self.assertEqual(packet["page_count"], 17)
        self.assertEqual(packet["request_estimate"]["max_calls_at_3_attempts"], 51)
        with self.assertRaisesRegex(ValueError, "unresolved page"):
            require_review(self.manifest, self.root, self.inputs, PROMPT)
        self.accept()
        self.assertEqual(len(require_review(self.manifest, self.root, self.inputs, PROMPT)), 64)
        self.packet()  # preserve completed decisions
        require_review(self.manifest, self.root, self.inputs, PROMPT)

    def test_missing_page_decision_rejected(self):
        self.packet()
        self.accept()
        path = self.root / "page_review.csv"
        path.write_text("\n".join(path.read_text().splitlines()[:-1]) + "\n")
        with self.assertRaisesRegex(ValueError, "missing page decisions"):
            require_review(self.manifest, self.root, self.inputs, PROMPT)

    def test_pdf_change_rejected(self):
        self.packet()
        self.accept()
        (self.inputs / "dc25s001.pdf").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "PDF hash mismatch"):
            require_review(self.manifest, self.root, self.inputs, PROMPT)

    def test_uncovered_body_rejected(self):
        c = self.manifest["chunks"][0]
        c["text"] = c["text"][1:]
        c["provenance"]["char_start"] += 1
        with self.assertRaisesRegex(ValueError, "uncovered content"):
            inventory(self.manifest, self.root, self.inputs, PROMPT)

    def test_layout_change_invalidates_review(self):
        self.packet()
        self.accept()
        path = self.root / "layout" / "dc25s001.json"
        path.write_text(path.read_text() + "\n")
        with self.assertRaisesRegex(ValueError, "stale"):
            require_review(self.manifest, self.root, self.inputs, PROMPT)


if __name__ == "__main__":
    unittest.main()
