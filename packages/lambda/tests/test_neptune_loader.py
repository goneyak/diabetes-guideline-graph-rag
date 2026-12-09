"""Legacy loader regressions using the actual Gremlin SDK with a mock remote.

No database or AWS account required. Remote behavior is not integration proof.
"""
import io
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import graph_processor_handler as loader
from gremlin_python.process.traversal import T, Cardinality

EXAMPLES = SRC.parent / "examples"


class NeptuneLoaderTests(unittest.TestCase):
    def test_actual_csv_sample(self):
        n, e = loader.parse_csv_graph((EXAMPLES / "sample-graph.csv").read_text())
        self.assertEqual((len(n), len(e)), (2, 1))
        self.assertEqual((e[0]["source"], e[0]["target"]), ("d1", "m1"))
        self.assertEqual(e, loader.parse_csv_graph((EXAMPLES / "sample-graph.csv").read_text())[1])

    def test_actual_json_sample_and_missing_edge_id(self):
        data = json.loads((EXAMPLES / "sample-graph.json").read_text())
        n, e = loader.parse_json_graph(json.dumps(data))
        self.assertEqual(e[0]["id"], "e1")
        del data["edges"][0]["id"]
        a = loader.parse_json_graph(json.dumps(data))[1]
        b = loader.parse_json_graph(json.dumps(data))[1]
        self.assertEqual(a, b)
        self.assertEqual(len(a), 1)

    def test_schema_v2_still_blocked(self):
        with self.assertRaisesRegex(ValueError, "Schema v2"):
            loader.parse_json_graph('{"schema_version":2,"nodes":[],"edges":[]}')

    def test_invalid_edges_and_properties_fail_before_connection(self):
        n = [{"id":"a","label":"Disease","properties":{}}]
        with patch.object(loader,"DriverRemoteConnection") as remote:
            for e in ([{"source":"a","target":"missing","label":"test"}],
                      [{"source":"a","target":"a","label":"test","properties":{"nested":[]}}],
                      [{"source":"a","target":"a","label":"test","properties":{"n":float("nan")}}]):
                with self.assertRaises(ValueError):
                    loader.insert_into_neptune(n,e)
            remote.assert_not_called()

    def test_new_vertices_use_native_id_and_single_cardinality(self):
        g = MagicMock()
        g.V.return_value.hasNext.return_value = False
        created = g.addV.return_value
        created.property.return_value = created
        loader.write_graph(g,[{"id":"a","label":"Disease","properties":{"name":"Example"}}],[])
        created.property.assert_any_call(T.id,"a")
        created.property.assert_any_call(Cardinality.single,"name","Example")
        created.iterate.assert_called_once()

    def test_existing_vertices_do_not_add(self):
        g = MagicMock()
        v = g.V.return_value
        v.hasNext.return_value = True
        v.label.return_value.next.return_value = "Disease"
        v.property.return_value = v
        loader.write_graph(g,[{"id":"a","label":"Disease","properties":{"name":"Example"}}],[])
        g.addV.assert_not_called()
        v.property.assert_called_once_with(Cardinality.single,"name","Example")
        v.iterate.assert_called_once()

    def test_edge_create_and_retry_use_same_id(self):
        e = {"id":"e","source":"a","target":"b","label":"RELATED","properties":{"x":1}}
        g = MagicMock()
        existing = g.E.return_value
        existing.hasNext.side_effect = [False, True]
        existing.label.return_value.next.return_value = "RELATED"
        existing.outV.return_value.id.return_value.next.return_value = "a"
        existing.inV.return_value.id.return_value.next.return_value = "b"
        created = g.V.return_value.addE.return_value.to.return_value
        created.property.return_value = created
        existing.property.return_value = existing
        loader.write_graph(g,[],[e])
        loader.write_graph(g,[],[e])
        g.V.return_value.addE.assert_called_once_with("RELATED")
        created.property.assert_any_call(T.id,"e")
        existing.property.assert_called_once_with("x",1)

    def test_existing_edge_conflict_rejected(self):
        g = MagicMock()
        g.E.return_value.hasNext.return_value = True
        g.E.return_value.label.return_value.next.return_value = "OTHER"
        with self.assertRaisesRegex(ValueError,"identity conflicts"):
            loader.write_graph(g,[],[{"id":"e","source":"a","target":"b","label":"RELATED","properties":{}}])
        g.V.assert_not_called()

    def test_s3_key_version_and_failure_propagation(self):
        data = (EXAMPLES / "sample-graph.json").read_bytes()
        s3 = Mock()
        s3.get_object.side_effect = lambda **kw: {"Body":io.BytesIO(data)}
        event = {"Records":[{"eventSource":"aws:s3","s3":{"bucket":{"name":"fixture"},"object":{"key":"my+graph%2Bv1.json","versionId":"v1"}}}]}
        with patch.object(loader,"s3_client",s3), patch.object(loader,"insert_into_neptune") as insert:
            self.assertEqual(loader.handler(event,Mock(aws_request_id="r"))["statusCode"],200)
            s3.get_object.assert_called_with(Bucket="fixture",Key="my graph+v1.json",VersionId="v1")
            insert.side_effect = RuntimeError("database unavailable")
            with self.assertRaisesRegex(RuntimeError,"database unavailable"):
                loader.handler(event,Mock(aws_request_id="r"))

    def test_connection_closed_when_write_fails(self):
        n = [{"id":"a","label":"Disease","properties":{}}]
        with patch.dict(os.environ,{"NEPTUNE_ENDPOINT":"fixture"}), patch.object(loader,"DriverRemoteConnection") as remote, patch.object(loader,"traversal"), patch.object(loader,"write_graph",side_effect=RuntimeError("fail")):
            with self.assertRaisesRegex(RuntimeError,"fail"):
                loader.insert_into_neptune(n,[])
            remote.return_value.close.assert_called_once()

if __name__ == "__main__":
    unittest.main()
