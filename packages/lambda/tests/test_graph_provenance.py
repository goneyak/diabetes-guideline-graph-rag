import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "packages" / "lambda" / "src"
sys.path.insert(0, str(SRC))

def load(name):
    spec = importlib.util.spec_from_file_location(name, SRC / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

builder = load("unified_graph_builder")
gremlin = load("graph_to_neptune")
google = types.ModuleType("google")
google.genai = types.ModuleType("genai")
with patch.dict(sys.modules, {"google": google}), patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
    chat = load("chat_handler")


class GraphProvenanceTests(unittest.TestCase):
    def make_chunk(self, cid="c1", page=1, sha="a"*64):
        text = "Example evidence"
        return {"chunk_id": cid, "source": "guide.pdf", "text": text,
                "intent": [], "entities": {"Medication Dosage": ["Example"],
                                           "Medication Frequency": ["Example"]},
                "provenance": {"document_sha256": sha, "page": page,
                               "char_start": 4, "char_end": 4 + len(text),
                               "offset_basis": "extracted_page_text"},
                "annotation": {"model_id": "mock"}}

    def test_parallel_edges_and_deduplicated_evidence(self):
        b = builder.UnifiedGraphBuilder("", "")
        b.graph.add_nodes_from(["a", "b"])
        e1 = b._add_relation("a", "b", "TEST_A", {"chunk_id": "c1"})
        e2 = b._add_relation("a", "b", "TEST_B", {"chunk_id": "c2"})
        self.assertNotEqual(e1, e2)
        self.assertEqual(e1, b._add_relation("a", "b", "TEST_A", {"chunk_id": "c2"}))
        b._add_relation("a", "b", "TEST_A", {"chunk_id": "c1"})
        exported = b.export_graph()
        self.assertEqual(len(exported["edges"]), 2)
        self.assertEqual({x["chunk_id"] for x in exported["edges"][0]["evidence"]}, {"c1", "c2"})
        self.assertEqual(len(exported["edges"][0]["evidence"]), 2)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "graph.json"
            b.save_graph(out)
            self.assertEqual(json.loads(out.read_text()), exported)
            with self.assertRaises(FileExistsError):
                b.save_graph(out)

    def test_page_provenance_survives_export_and_context(self):
        b = builder.UnifiedGraphBuilder("", "")
        chunk = self.make_chunk()
        chunk["entities"]["Diseases"] = ["Example"]
        b.process_chunks([chunk])
        data = b.export_graph()
        self.assertEqual(data["schema_version"], 2)
        c = next(n for n in data["nodes"] if n["id"] == "c1")
        self.assertEqual(c["provenance"]["page"], 1)
        self.assertEqual(c["annotation"], chunk["annotation"])
        mentions = [e for e in data["edges"] if e["type"] == "MENTIONS"]
        shared = next(e for e in mentions if len(e["evidence"]) == 2)
        self.assertEqual({r["category"] for r in shared["evidence"]},
                         {"Medication Dosage", "Medication Frequency"})
        disease = next(n for n in data["nodes"] if n["type"] == "Disease")
        evidence, viz = chat.build_guideline_context(data, {"diseases": [disease]})
        self.assertEqual(evidence[0]["provenance"], c["provenance"])
        self.assertTrue(all(e.get("id") and e.get("evidence") for e in viz["edges"]))

    def test_document_versions_and_order_independent_ids(self):
        chunks = [self.make_chunk("c1"), self.make_chunk("c2", 2, "b"*64)]
        a, b = builder.UnifiedGraphBuilder("", ""), builder.UnifiedGraphBuilder("", "")
        a.process_chunks(chunks)
        b.process_chunks(list(reversed(chunks)))
        self.assertEqual(a.export_graph(), b.export_graph())
        docs = [n for n in a.export_graph()["nodes"] if n["type"] == "Document"]
        self.assertEqual(len(docs), 2)

    def test_legacy_is_not_given_fake_page(self):
        b = builder.UnifiedGraphBuilder("", "")
        chunk = self.make_chunk()
        del chunk["provenance"]
        b.process_chunks([chunk])
        p = b.graph.nodes["c1"]["provenance"]
        self.assertEqual(p, {"status": "legacy_filename_only"})

    def test_invalid_location_or_duplicate_chunk_fails(self):
        b = builder.UnifiedGraphBuilder("", "")
        bad = self.make_chunk()
        bad["provenance"]["char_end"] += 1
        with self.assertRaises(ValueError):
            b.process_chunks([bad])
        b.process_chunks([self.make_chunk()])
        with self.assertRaises(ValueError):
            b.process_chunks([self.make_chunk()])

    def test_load_chunks_rejects_malformed_and_mismatched_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "c1.json"
            b = builder.UnifiedGraphBuilder(tmp, "")
            with self.assertRaises(ValueError):
                b.load_chunks()
            f.write_text(json.dumps(self.make_chunk("c2")))
            with self.assertRaises(ValueError):
                b.load_chunks()
            f.write_text("{")
            with self.assertRaises(ValueError):
                b.load_chunks()
            f.write_text(json.dumps(self.make_chunk()))
            self.assertEqual(b.load_chunks()[0]["chunk_id"], "c1")

    def test_neptune_export_blocks_unvalidated_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "queries.txt"
            with self.assertRaisesRegex(ValueError, "Schema v2"):
                gremlin.generate_gremlin_queries({"schema_version": 2, "nodes": [], "edges": []}, out)
            self.assertFalse(out.exists())

    def test_export_rejects_reserved_id_and_edge_reference_overrides(self):
        b = builder.UnifiedGraphBuilder("", "")
        b.graph.add_nodes_from(["a", "b"])
        b._add_relation("a", "b", "TEST", {"chunk_id":"c1"})
        b.graph.nodes["a"]["id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "native ID"):
            b.export_graph()
        del b.graph.nodes["a"]["id"]
        b.graph["a"]["b"]["TEST"]["target"] = "wrong"
        with self.assertRaisesRegex(ValueError, "conflicting"):
            b.export_graph()

    def test_export_rejects_duplicate_edge_ids_and_nonfinite_payload(self):
        b = builder.UnifiedGraphBuilder("", "")
        b.graph.add_nodes_from(["a", "b"])
        first = b._add_relation("a", "b", "FIRST", {"chunk_id":"c1"})
        b._add_relation("a", "b", "SECOND", {"chunk_id":"c2"})
        b.graph["a"]["b"]["SECOND"]["id"] = first
        with self.assertRaisesRegex(ValueError, "conflicting"):
            b.export_graph()
        b.graph.remove_edge("a", "b", key="SECOND")
        b.graph.nodes["a"]["weight"] = float("nan")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.json"
            with self.assertRaises(ValueError):
                b.save_graph(path)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
