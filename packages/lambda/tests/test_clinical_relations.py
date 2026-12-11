import importlib.util
import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "packages" / "lambda" / "src"
sys.path.insert(0, str(SRC))

def load(name):
    spec = importlib.util.spec_from_file_location(name, SRC / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

builder = load("unified_graph_builder")
google = types.ModuleType("google")
google.genai = types.ModuleType("genai")
with patch.dict(sys.modules, {"google": google}), patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
    chat = load("chat_handler")


class ClinicalRelationTests(unittest.TestCase):
    def setUp(self):
        self.texts = [
            "Medication A is not recommended for Disease B.",
            "Medication A is contraindicated in Disease B.",
            "Medication A may be considered for Disease B only in subgroup C.",
        ]
        b = builder.UnifiedGraphBuilder("", "")
        b.process_chunks([
            {"chunk_id": f"c{i}", "source": "guideline.pdf", "text": text,
             "entities": {"Medication Name": ["Medication A"], "Diseases": ["Disease B"],
                          "Clinical Manifestations": ["Symptom C"],
                          "Examination Methods": ["Test D"]}}
            for i, text in enumerate(self.texts)])
        self.data = {
            "nodes": [{"id": k, **v} for k, v in b.graph.nodes(data=True)],
            "edges": [{"source": s, "target": t, **v}
                      for s, t, v in b.graph.edges(data=True)]}
        self.disease = next(n for n in self.data["nodes"] if n["type"] == "Disease")
        self.med = next(n for n in self.data["nodes"] if n["type"] == "Medication")

    def test_no_clinical_predicates_from_comention(self):
        self.assertEqual({e["type"] for e in self.data["edges"]}, {"CONTAINS", "MENTIONS"})
        self.assertEqual(sum(e["type"] == "MENTIONS" for e in self.data["edges"]), 12)

    def test_legacy_predicates_blocked_even_with_source_chunk(self):
        legacy = {"source": self.med["id"], "target": self.disease["id"],
                  "type": "TREATS", "source_chunk": "c0"}
        self.data["edges"].extend([legacy, {**legacy, "type": "CAUSES"},
                                   {**legacy, "type": "DIAGNOSES"},
                                   {**legacy, "type": "RELATED_TO"},
                                   {**legacy, "type": "UNKNOWN"}])
        view = chat.safe_graph_view(self.data)
        self.assertEqual({e["type"] for e in view["edges"]}, {"CONTAINS", "MENTIONS"})
        self.assertIn(legacy, self.data["edges"])

    def test_full_context_preserves_qualifiers_and_sources(self):
        evidence, viz = chat.build_guideline_context(
            self.data, {"diseases": [self.disease], "medications": [self.med]})
        self.assertEqual([r["text"] for r in evidence], self.texts)
        self.assertTrue(all(r["source"] == "guideline.pdf" for r in evidence))
        self.assertEqual({r["chunk_id"] for r in evidence}, {"c0", "c1", "c2"})
        self.assertEqual({e["type"] for e in viz["edges"]}, {"CONTAINS", "MENTIONS"})
        self.assertTrue(all(e["source"] in {n["id"] for n in viz["nodes"]} and
                            e["target"] in {n["id"] for n in viz["nodes"]} for e in viz["edges"]))

    def test_missing_source_and_oversized_text_abstain(self):
        graph = {"nodes": self.data["nodes"],
                 "edges": [e for e in self.data["edges"] if e["type"] != "CONTAINS"]}
        self.assertEqual(chat.build_guideline_context(graph, {"diseases": [self.disease]})[0], [])
        self.assertEqual(chat.build_guideline_context(
            self.data, {"diseases": [self.disease]}, max_chars=1)[0], [])

    def test_generation_abstains_without_call(self):
        client = Mock()
        with patch.object(chat, "GRAPH_DATA", self.data), patch.object(chat, "genai_client", client):
            result, viz = chat.generate_ai_response_with_graph("question", {}, {})
            self.assertEqual(result, chat.NO_EVIDENCE)
            self.assertIsNone(viz)
            client.models.generate_content.assert_not_called()

    def test_generation_prompt_has_text_not_inferred_facts(self):
        client = Mock()
        client.models.generate_content.return_value.text = "mock response"
        self.data["edges"].append({"source": self.med["id"], "target": self.disease["id"],
                                   "type": "TREATS", "source_chunk": "c0"})
        with patch.object(chat, "GRAPH_DATA", self.data), patch.object(chat, "genai_client", client):
            result, viz = chat.generate_ai_response_with_graph("question", {}, {"diseases": [self.disease]})
        self.assertEqual(result, "mock response")
        prompt = client.models.generate_content.call_args.kwargs["contents"]
        for text in self.texts:
            self.assertIn(text, prompt)
        self.assertNotIn("Treatments for", prompt)
        self.assertNotIn("TREATS", {e["type"] for e in viz["edges"]})

    def test_explicit_drug_section_kept_but_not_used_as_guideline_claim(self):
        graph = {"nodes": [{"id": "d", "type": "Drug"}, {"id": "w", "type": "BoxedWarning"}],
                 "edges": [{"source": "d", "target": "w", "type": "HAS_BOXED_WARNING"}]}
        self.assertEqual(len(chat.safe_graph_view(graph)["edges"]), 1)
        self.assertEqual(chat.build_guideline_context(graph, {"medications": [graph["nodes"][0]]})[0], [])

    def test_visualization_excludes_flagged_parallel_mentions(self):
        edge = next(e for e in self.data["edges"] if e["type"] == "MENTIONS"
                    and e["source"] == "c0" and e["target"] == self.disease["id"])
        flagged = {**edge, "id": "flagged-only", "evidence": [{"review_flags": ["review_required"]}]}
        self.data["edges"].append(flagged)
        evidence, viz = chat.build_guideline_context(self.data, {"diseases": [self.disease]})
        self.assertEqual(len(evidence), 3)
        self.assertNotIn("flagged-only", {e.get("id") for e in viz["edges"]})
        self.assertIn(edge["id"], {e.get("id") for e in viz["edges"]})

    def test_malformed_v2_mention_cannot_anchor_retrieval(self):
        self.data["schema_version"] = 2
        for edge in self.data["edges"]:
            if edge["type"] == "MENTIONS":
                edge["evidence"] = [{"bad": True}]
        self.assertEqual(chat.build_guideline_context(self.data, {"diseases": [self.disease]})[0], [])
        for edge in self.data["edges"]:
            if edge["type"] == "MENTIONS":
                del edge["evidence"]
        self.assertEqual(chat.build_guideline_context(self.data, {"diseases": [self.disease]})[0], [])

    def test_v2_mention_evidence_must_match_its_own_chunk(self):
        self.data["schema_version"] = 2
        for edge in self.data["edges"]:
            if edge["type"] == "MENTIONS" and edge["source"] != "c2":
                if edge["source"] == "c0":
                    edge["evidence"] = [{"review_flags": []}]
                else:
                    edge["evidence"] = [
                        {**r, "chunk_id": "c0"} for r in edge["evidence"]
                    ]
        evidence, viz = chat.build_guideline_context(
            self.data, {"diseases": [self.disease]})
        self.assertEqual([r["chunk_id"] for r in evidence], ["c2"])
        self.assertEqual({e["source"] for e in viz["edges"]
                          if e["type"] == "MENTIONS"}, {"c2"})

    def test_conflicting_chunk_source_or_document_hash_is_excluded(self):
        first = next(n for n in self.data["nodes"] if n["id"] == "c0")
        first["source"] = "different.pdf"
        evidence, _ = chat.build_guideline_context(self.data, {"diseases": [self.disease]})
        self.assertEqual({r["chunk_id"] for r in evidence}, {"c1", "c2"})
        first["source"] = "guideline.pdf"
        first["provenance"] = {"document_sha256": "a"*64}
        evidence, _ = chat.build_guideline_context(self.data, {"diseases": [self.disease]})
        self.assertEqual({r["chunk_id"] for r in evidence}, {"c1", "c2"})


if __name__ == "__main__":
    unittest.main()
