"""Loopback HTTP regressions, with external clients mocked."""
import http.client
import importlib.util
import json
import os
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from http.server import HTTPServer

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

def load(name):
    spec = importlib.util.spec_from_file_location(name, SRC / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

google = types.ModuleType("google")
google.genai = types.ModuleType("genai")
with patch.dict(sys.modules, {"google": google}), patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
    chat = load("chat_handler")
with patch.dict(sys.modules, {"chat_handler": chat, "graph_processor_handler": types.ModuleType("graph_processor_handler")}):
    local = load("local_http_server")

class LocalAPITests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        pdf = root / "pdfs"
        pdf.mkdir()
        (pdf / "dc25s001.pdf").write_bytes(b"%PDF-test")
        (root / "secret.txt").write_text("private")
        (pdf / "dc25s002.pdf").symlink_to(root / "secret.txt")
        p = patch.multiple(local, PDF_DIR=pdf, GRAPH_DATA={
            "nodes": [{"id":"a","type":"Disease"},{"id":"b","type":"Medication"}],
            "edges": [{"source":"a","target":"b","type":"MENTIONS"}]})
        p.start()
        self.addCleanup(p.stop)
        self.server = HTTPServer(("127.0.0.1", 0), local.LocalHTTPHandler)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(thread.join, 2)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            c.request(method, path, body=body, headers=headers or {})
            r = c.getresponse()
            return r.status, r.read()
        finally:
            c.close()

    def post(self, path, value):
        status, data = self.request("POST", path, json.dumps(value).encode())
        return status, json.loads(data)

    def test_pdf_containment(self):
        self.assertEqual(self.request("GET", "/diabetes_care/dc25s001.pdf"), (200, b"%PDF-test"))
        for path in ("/diabetes_care/../secret.txt", "/diabetes_care/%2e%2e%2fsecret.txt",
                     "/diabetes_care/dc25s002.pdf", "/diabetes_care/secret.txt"):
            status, body = self.request("GET", path)
            self.assertEqual(status, 404)
            self.assertNotIn(b"private", body)

    def test_graph_type_query(self):
        status, data = self.post("/api/graph/query", {"type":"findNodes","params":{"type":"Disease"}})
        self.assertEqual(status, 200)
        self.assertEqual([n["id"] for n in data["nodes"]], ["a"])

    def test_graph_limit(self):
        for val in ("abc", "-1", "0", "10001", "", "1&limit=2"):
            self.assertEqual(self.request("GET", "/api/graph?limit=" + val)[0], 400)
        status, body = self.request("GET", "/api/graph?limit=1")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["edges"], [])
        with patch.object(local, "GRAPH_DATA", None):
            self.assertEqual(self.request("GET", "/api/graph")[0], 503)

    def test_upload_is_not_implemented(self):
        status, data = self.post("/api/graph/upload", {"nodes": [], "edges": []})
        self.assertEqual(status, 501)
        self.assertIn("not implemented", data["error"])

    def test_invalid_connection_id_and_unavailable_graph(self):
        for value in (None, [], "", " "):
            status, _ = self.post("/api/graph/query", {"type":"findConnections","params":{"nodeId":value}})
            self.assertEqual(status, 400)
        with patch.object(local, "GRAPH_DATA", None):
            self.assertEqual(self.post("/api/graph/query", {"type":"findNodes","params":{"type":"Disease"}})[0], 503)

    def test_malformed_json(self):
        for v in (None, [], 42, "text"):
            self.assertEqual(self.post("/api/graph/query", v)[0], 400)
        self.assertEqual(self.post("/api/graph/query", {"type":"findNodes","params":[]})[0], 400)
        for raw in (b"{", b"\xff"):
            self.assertEqual(self.request("POST", "/api/chat", raw)[0], 400)
        self.assertEqual(self.request("POST", "/api/chat", b"x"*65537)[0], 413)
        self.assertEqual(self.request("POST", "/api/chat", b"", {"Content-Length":"-1"})[0], 400)

    def test_invalid_chat_message(self):
        with patch.object(chat, "genai_client", Mock()) as client:
            for v in (None, [], {}, {"message":"   "}, {"message":1}):
                self.assertEqual(chat.handler({"body":json.dumps(v)}, None)["statusCode"], 400)
            self.assertEqual(chat.handler({"body":"{"}, None)["statusCode"], 400)
            self.assertEqual(chat.handler({"body":json.dumps({"message":"x"*16001})}, None)["statusCode"], 413)
            client.models.generate_content.assert_not_called()

    def test_valid_chat_contract(self):
        with patch.object(chat, "GRAPH_DATA", local.GRAPH_DATA), patch.object(chat, "genai_client", Mock()), patch.object(chat, "process_message_with_graph", return_value=("answer", None)) as process:
            status, data = self.post("/api/chat", {"message":"test"})
            self.assertEqual(status, 200)
            self.assertEqual(data["message"], "answer")
            process.assert_called_once_with("test")

    def test_malformed_model_response(self):
        client = Mock()
        for value in ([], None, {"entities":[]}):
            client.models.generate_content.return_value.text = json.dumps(value)
            with patch.object(chat, "genai_client", client):
                with self.assertRaises(chat.ModelResponseError):
                    chat.extract_entities_and_intents("test")

class CloudChatContractTests(unittest.TestCase):
    """Existing graph retrieval path, no paid inference or AWS calls."""
    def setUp(self):
        self.graph = {
            "nodes": [
                {"id":"d","type":"Document","source":"fixture.pdf"},
                {"id":"c","type":"Chunk","text":"Synthetic guideline excerpt."},
                {"id":"m","type":"Disease","name":"Example disease"},
            ],
            "edges": [
                {"source":"d","target":"c","type":"CONTAINS"},
                {"source":"c","target":"m","type":"MENTIONS"},
            ],
        }
        self.client = Mock()
        self.extraction = Mock(text=json.dumps({"entities":{"diseases":["Example disease"]},"intents":[]}))
        self.event = {"body":json.dumps({"message":"Example disease"})}
        p = patch.multiple(chat, GRAPH_DATA=self.graph, genai_client=self.client)
        p.start()
        self.addCleanup(p.stop)

    def test_unavailable_graph_does_not_call_model(self):
        for graph in (None, {}, {"nodes":[],"edges":[]}, {"nodes":[{}],"edges":None}):
            with patch.object(chat, "GRAPH_DATA", graph):
                r = chat.handler(self.event, None)
                self.assertEqual(r["statusCode"], 503)
                self.assertEqual(json.loads(r["body"])["error"], "Graph data unavailable")
        self.client.models.generate_content.assert_not_called()

    def test_missing_model_configuration(self):
        with patch.object(chat, "genai_client", None):
            self.assertEqual(chat.handler(self.event, None)["statusCode"], 503)

    def test_extraction_failure_is_not_no_evidence(self):
        for value in ("not json", None, '{"entities":{"diseases":"Example disease"}}',
                      '{"entities":{"diseases":[7]}}'):
            self.client.models.generate_content.return_value.text = value
            r = chat.handler(self.event, None)
            self.assertEqual(r["statusCode"], 502)
            self.assertNotIn("message", json.loads(r["body"]))
        self.client.models.generate_content.side_effect = RuntimeError("private error")
        r = chat.handler(self.event, None)
        self.assertEqual(r["statusCode"], 502)
        self.assertNotIn("private error", r["body"])

    def test_empty_retrieval_remains_valid_no_evidence(self):
        self.client.models.generate_content.return_value.text = '{"entities":{"diseases":[]},"intents":[]}'
        r = chat.handler(self.event, None)
        self.assertEqual(r["statusCode"], 200)
        self.assertEqual(json.loads(r["body"])["message"], chat.NO_EVIDENCE)
        self.client.models.generate_content.assert_called_once()

    def test_blank_or_failed_generation_is_not_success(self):
        for answer in (None, "", "   ", RuntimeError("private error")):
            self.client.models.generate_content.side_effect = [
                self.extraction, answer if isinstance(answer, Exception) else Mock(text=answer)]
            r = chat.handler(self.event, None)
            self.assertEqual(r["statusCode"], 502)
            self.assertNotIn("message", json.loads(r["body"]))
            self.assertNotIn("private error", r["body"])

    def test_success_preserves_grounding_and_response_contract(self):
        self.client.models.generate_content.side_effect = [self.extraction, Mock(text="Fixture answer [fixture.pdf, c]")]
        r = chat.handler(self.event, None)
        self.assertEqual(r["statusCode"], 200)
        data = json.loads(r["body"])
        self.assertEqual(data["message"], "Fixture answer [fixture.pdf, c]")
        self.assertTrue(data["messageId"])
        self.assertEqual({n["id"] for n in data["graphData"]["nodes"]}, {"d","c","m"})
        prompt = self.client.models.generate_content.call_args.kwargs["contents"]
        self.assertIn("Synthetic guideline excerpt.", prompt)
        self.assertIn("fixture.pdf", prompt)
        self.assertIn('"chunk_id": "c"', prompt)

    def test_base64_gateway_request(self):
        import base64
        self.client.models.generate_content.return_value.text = '{"entities":{},"intents":[]}'
        encoded = base64.b64encode(self.event["body"].encode()).decode()
        self.assertEqual(chat.handler({"body":encoded,"isBase64Encoded":True}, None)["statusCode"], 200)
        for bad in ("%%%","/w==",None):
            self.assertEqual(chat.handler({"body":bad,"isBase64Encoded":True}, None)["statusCode"], 400)

if __name__ == "__main__":
    unittest.main()
