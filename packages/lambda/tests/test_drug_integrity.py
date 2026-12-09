"""Regression coverage for A02-01 and A02-02 against the pinned corpus."""
import importlib.util
import json
import os
import tempfile
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "datasets" / "diatetic_structured_with_ids.json"
sys.path.insert(0, str(ROOT / "packages" / "lambda" / "src"))
spec = importlib.util.spec_from_file_location(
    "unified_graph_builder",
    ROOT / "packages" / "lambda" / "src" / "unified_graph_builder.py",
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DrugIntegrityTests(unittest.TestCase):
    def builder(self, source=SOURCE):
        return module.UnifiedGraphBuilder("", str(source))

    @unittest.skipUnless(os.environ.get('RUN_AUTHORIZED_REAL_CORPUS') == '1',
                         'Requires separately authorized local drug corpus')
    def test_full_corpus_roundtrip(self):
        b = self.builder()
        rows = b.load_drug_data()
        counts = Counter()
        expected = {}
        for row in rows:
            drug_id = b._normalize_entity_id(row["drug_name"], "Drug")
            for section, items in row.items():
                if section == "drug_name":
                    continue
                counts[section] += len(items)
                for item in items:
                    self.assertNotIn(item["id"], expected)
                    expected[item["id"]] = (drug_id, section, item["label"])
        self.assertEqual(len(rows), 57)
        self.assertEqual(sum(counts.values()), 484)
        self.assertEqual(counts["BoxedWarning"], 28)
        self.assertEqual(counts["Ingredient"], 2)
        b.process_drug_data(rows)
        self.assertEqual(b.graph.number_of_nodes(), 541)
        self.assertEqual(b.graph.number_of_edges(), 484)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "graph.json"
            b.save_graph(out)
            result = json.loads(out.read_text(encoding="utf-8"))
        nodes = {n["id"]: n for n in result["nodes"]}
        edges = {(e["source"], e["target"]): e for e in result["edges"]}
        self.assertEqual(len(nodes), 541)
        self.assertEqual(len(edges), 484)
        self.assertEqual(Counter(n["type"] for n in nodes.values() if n["type"] != "Drug"), counts)
        for item_id, (drug_id, section, label) in expected.items():
            self.assertEqual(nodes[item_id]["label"], label)
            self.assertEqual(nodes[item_id]["type"], section)
            self.assertEqual(edges[(drug_id, item_id)]["type"], b.drug_relationship_mapping[section])
        self.assertEqual(b.drug_relationship_mapping["BoxedWarning"], "HAS_BOXED_WARNING")
        self.assertEqual(b.drug_relationship_mapping["Ingredient"], "HAS_INGREDIENT")

    def test_synthetic_drug_roundtrip(self):
        b = self.builder()
        b.process_drug_data([{"drug_name": "Synthetic drug A",
                              "Warning": [{"id": "w", "label": "Fictional fixture warning"}],
                              "Ingredient": [{"id": "i", "label": "Fictional fixture ingredient"}]}])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "graph.json"
            b.save_graph(out)
            result = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(len(result["nodes"]), 3)
        self.assertEqual(len(result["edges"]), 2)
        self.assertEqual({e["type"] for e in result["edges"]},
                         {"HAS_WARNING", "HAS_INGREDIENT"})

    def test_unknown_section_rejected_before_mutation(self):
        b = self.builder()
        rows = [{"drug_name": "A", "Warning": [{"id": "w", "label": "warning"}]},
                {"drug_name": "B", "Unexpected": []}]
        with self.assertRaisesRegex(ValueError, "Unmapped"):
            b.process_drug_data(rows)
        self.assertEqual(b.graph.number_of_nodes(), 0)

    def test_duplicate_item_id_rejected(self):
        b = self.builder()
        rows = [{"drug_name": "A", "Warning": [{"id": "w", "label": "warning"}],
                 "BoxedWarning": [{"id": "w", "label": "different"}]}]
        with self.assertRaisesRegex(ValueError, "colliding"):
            b.process_drug_data(rows)
        self.assertEqual(b.graph.number_of_nodes(), 0)

    def test_existing_graph_collision_rejected(self):
        b = self.builder()
        b.graph.add_node("w", type="Disease")
        with self.assertRaisesRegex(ValueError, "colliding"):
            b.process_drug_data([{"drug_name": "A", "Warning": [{"id": "w", "label": "text"}]}])
        self.assertEqual(list(b.graph.nodes), ["w"])
        self.assertEqual(b.graph.nodes["w"]["type"], "Disease")

    def test_malformed_and_normalized_id_collision(self):
        for rows in (
            [{"drug_name": "A", "Warning": [{"id": "w", "label": ""}]}],
            [{"drug_name": "A", "Warning": "wrong type"}],
            [{"drug_name": "Drug A"}, {"drug_name": "drug  a"}],
            [],
        ):
            with self.subTest(rows=rows):
                b = self.builder()
                with self.assertRaises(ValueError):
                    b.process_drug_data(rows)
                self.assertEqual(b.graph.number_of_nodes(), 0)

    def test_missing_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                self.builder(Path(tmp) / "missing.json").load_drug_data()


if __name__ == "__main__":
    unittest.main()
