"""Offline legacy Gremlin export regressions; no Neptune connection."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import graph_to_neptune as export


def fixture():
    return {
        "nodes": [
            {"id":"a'\\b","type":"Disease","name":"line\nnext","enabled":True,"intent":["a", "b"]},
            {"id":"b","type":"Chunk","label":"section","score":1.5},
        ],
        "edges":[{"source":"a'\\b","target":"b","type":"MENTIONS","weight":0.5,
                  "reviewed":False,"metadata":{"source":"fixture.pdf"}}],
    }


class NeptuneExportTests(unittest.TestCase):
    def test_native_ids_and_balanced_multi_property_edge(self):
        q = export.build_queries(fixture())
        self.assertEqual(len(q), 3)
        self.assertIn(".property(T.id,'a\\'\\\\b')", q[0])
        self.assertIn(".property(single,'enabled',true)", q[0])
        self.assertIn("'line\\nnext'", q[0])
        self.assertIn(".property(single,'label','section')", q[1])
        self.assertIn(".to(__.V('b')).property(T.id,'legacy-export-edge-", q[2])
        self.assertIn(".property('reviewed',false).property('weight',0.5).iterate()", q[2])
        self.assertEqual(q, export.build_queries(fixture()))
        self.assertTrue(all("\n" not in line for line in q))

    def test_explicit_edge_id_and_nested_json(self):
        data = fixture()
        data["edges"][0]["id"] = "e"
        q = export.build_queries(data)[-1]
        self.assertIn(".property(T.id,'e')", q)
        expected = export.literal(json.dumps({"source":"fixture.pdf"}, separators=(",", ":")))
        self.assertIn(".property('metadata'," + expected + ")", q)

    def test_invalid_ids_and_dangling_edges_do_not_create_output(self):
        for mode in ("duplicate_node","missing_id","missing_endpoint","duplicate_edge","missing_type"):
            data = fixture()
            if mode == "duplicate_node":
                data["nodes"].append(dict(data["nodes"][0]))
            elif mode == "missing_id":
                del data["nodes"][0]["id"]
            elif mode == "missing_endpoint":
                data["edges"][0]["target"] = "absent"
            elif mode == "duplicate_edge":
                data["edges"].append(dict(data["edges"][0]))
            else:
                del data["edges"][0]["type"]
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "out.txt"
                with self.assertRaises(ValueError):
                    export.generate_gremlin_queries(data, path)
                self.assertFalse(path.exists())

    def test_no_overwrite_and_schema_v2_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.txt"
            self.assertEqual(export.generate_gremlin_queries(fixture(), path), 3)
            previous = path.read_bytes()
            self.assertEqual(len(previous.splitlines()), 3)
            with self.assertRaises(FileExistsError):
                export.generate_gremlin_queries(fixture(), path)
            self.assertEqual(path.read_bytes(), previous)
            for v in (2, True, 3):
                with self.assertRaisesRegex(ValueError, "Schema v2"):
                    export.generate_gremlin_queries({**fixture(),"schema_version":v}, Path(tmp) / "other.txt")

    def test_nonfinite_and_invalid_properties(self):
        for value in (float("nan"), float("inf"), 2**63, {"n":float("nan")}):
            data = fixture()
            data["nodes"][0]["invalid"] = value
            with self.assertRaises(ValueError):
                export.build_queries(data)

    def test_unicode_controls_and_quote_escaping(self):
        text = "한글\t\n\r'\\$"
        encoded = export.literal(text)
        self.assertEqual(encoded[0], "'")
        self.assertEqual(encoded[-1], "'")
        self.assertNotIn("\n", encoded)
        self.assertIn("\\u", encoded)
        self.assertIn("\\'", encoded)
        self.assertIn("\\\\", encoded)


if __name__ == "__main__":
    unittest.main()
