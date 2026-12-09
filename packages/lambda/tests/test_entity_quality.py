import importlib.util
import json
import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "packages" / "lambda" / "src"
sys.path.insert(0, str(SRC))
from entity_identity import lexical_key, query_keys, surface_present, review_flags


def load(name):
    spec = importlib.util.spec_from_file_location(name, SRC / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load("unified_graph_builder")
ingest = load("guideline_ingestion")
google = types.ModuleType("google")
google.genai = types.ModuleType("genai")
with patch.dict(sys.modules, {"google": google}), patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
    chat = load("chat_handler")


def annotation(category, value):
    entities = {k: [] for k in ingest.ENTITIES}
    entities[category] = [value]
    return {"intent": [], "entities": entities}


class EntityQualityTests(unittest.TestCase):
    def test_distinct_full_length_and_punctuation_ids(self):
        b = builder.UnifiedGraphBuilder("", "")
        for left, right, kind in (
            ("a" * 60 + "X", "a" * 60 + "Y", "Disease"),
            ("Drug A+B", "Drug A-B", "Drug"),
            ("insulin U-100", "insulin U-200", "Drug"),
            ("mg", "Mg", "MedicationAttribute"),
            ("α", "β", "Medication"),
            ("5.0", "50", "LabValue"),
        ):
            self.assertNotEqual(b._normalize_entity_id(left, kind),
                                b._normalize_entity_id(right, kind))
        self.assertNotEqual(b._normalize_entity_id("insulin", "Medication"),
                            b._normalize_entity_id("insulin", "Drug"))

    def test_normalized_forms_and_deterministic_export(self):
        b = builder.UnifiedGraphBuilder("", "")
        self.assertEqual(b._normalize_entity_id(" Type 2   Diabetes ", "Disease"),
                         b._normalize_entity_id("type 2 diabetes", "Disease"))
        chunks = [{"chunk_id": "a", "source": "g.pdf", "text": "Diabetes",
                   "entities": {"Diseases": ["Diabetes"]}},
                  {"chunk_id": "b", "source": "g.pdf", "text": "diabetes",
                   "entities": {"Diseases": ["diabetes"]}}]
        b.process_chunks(chunks)
        other = builder.UnifiedGraphBuilder("", "")
        other.process_chunks(chunks[::-1])
        self.assertEqual(b.export_graph(), other.export_graph())
        d = next(n for n in b.export_graph()["nodes"] if n["type"] == "Disease")
        self.assertEqual(d["surface_forms"], ["Diabetes", "diabetes"])
        self.assertEqual(len([e for e in b.export_graph()["edges"] if e["target"] == d["id"]]), 2)

    def test_aliases_are_retrieval_only_and_typed(self):
        b = builder.UnifiedGraphBuilder("", "")
        self.assertNotEqual(b._normalize_entity_id("T2DM", "Disease"),
                            b._normalize_entity_id("type 2 diabetes", "Disease"))
        graph = {"nodes": [
            {"id": "1", "type": "Disease", "name": "Type 2 diabetes mellitus"},
            {"id": "2", "type": "Disease", "name": "T2D"},
            {"id": "3", "type": "Disease", "name": "Type 1 diabetes"},
            {"id": "4", "type": "Medication", "name": "T2DM"},
            {"id": "5", "type": "Disease", "name": "Diabetes"},
        ]}
        with patch.object(chat, "GRAPH_DATA", graph):
            hits = chat.find_nodes_in_graph({"diseases": ["t2dm", "T2DM"]})
            self.assertEqual({n["id"] for n in hits["diseases"]}, {"1", "2"})
            self.assertEqual(chat.find_nodes_in_graph({"diseases": "T2DM"})["diseases"], [])
        self.assertEqual(query_keys("T2DM", "Medication"), frozenset({"T2DM"}))

    def test_complete_surface_matching_and_case_sensitive_units(self):
        self.assertFalse(surface_present("insulin", "hyperinsulinemia", "Medication Name"))
        self.assertTrue(surface_present("Insulin", "Use insulin.", "Medication Name"))
        self.assertFalse(surface_present("mg", "Mg", "Medication Dosage"))
        self.assertTrue(surface_present("5 mg", "Dose: 5   mg.", "Medication Dosage"))
        with self.assertRaises(ValueError):
            ingest.validate_annotation(annotation("Medication Name", "insulin"), "hyperinsulinemia")

    def test_observed_category_errors_rejected(self):
        for category, text in [("Duration", "2025"), ("Examination Methods", "meta-analysis"),
                               ("Diseases", "glucose metabolism")]:
            with self.subTest(category=category):
                self.assertTrue(review_flags(category, text))
                with self.assertRaisesRegex(ValueError, "Entity review required"):
                    ingest.validate_annotation(annotation(category, text), text)
        self.assertEqual(ingest.validate_annotation(annotation("Duration", "5 years"), "5 years"),
                         annotation("Duration", "5 years"))

    def test_legacy_flags_preserve_evidence_but_do_not_anchor(self):
        b = builder.UnifiedGraphBuilder("", "")
        b.process_chunks([{"chunk_id": "legacy", "source": "guide.pdf",
                           "text": "Glucose metabolism.",
                           "entities": {"Diseases": ["glucose metabolism"]}}])
        data = b.export_graph()
        node = next(n for n in data["nodes"] if n["type"] == "Disease")
        mention = next(e for e in data["edges"] if e["type"] == "MENTIONS")
        self.assertIn("physiologic_process_as_disease", mention["evidence"][0]["review_flags"])
        self.assertEqual(chat.build_guideline_context(data, {"diseases": [node]})[0], [])

    def test_distinct_drug_products_remain_separate(self):
        b = builder.UnifiedGraphBuilder("", "")
        b.process_drug_data([{"drug_name": "A B"}, {"drug_name": "A-B"},
                             {"drug_name": "Insulin U-100"}, {"drug_name": "Insulin U-200"}])
        self.assertEqual(b.graph.number_of_nodes(), 4)


if __name__ == "__main__":
    unittest.main()
