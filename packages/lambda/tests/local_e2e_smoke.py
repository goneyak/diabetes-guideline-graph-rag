"""Offline cross-runtime integration: real PDF/JSON/HTTP/JS; mocked Gemini only.

The PDF and clinical wording are synthetic fixtures, never clinical evidence.
No network calls except a loopback HTTP server. No AWS resources or paid inference.
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import HTTPServer
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "packages" / "lambda" / "src"
sys.path.insert(0, str(SRC))
os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
os.environ["GEMINI_API_KEY"] = ""

import pymupdf
import chat_handler as chat
import local_http_server as local
from unified_graph_builder import UnifiedGraphBuilder


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        pdf = root / "dc25s001.pdf"
        # Synthetic source text; exercise actual PDF extraction and source hash.
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text((72, 72), "Example condition: Example therapy is not recommended.")
            document.save(pdf)
        with pymupdf.open(pdf) as document:
            text = document[0].get_text()
        digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
        builder = UnifiedGraphBuilder(str(root), "")
        builder.process_chunks([{
            "chunk_id": "fixture-c1", "source": pdf.name, "text": text,
            "entities": {"Diseases": ["Example condition"], "Medication Name": ["Example therapy"]},
            "provenance": {"document_sha256": digest, "page": 1, "char_start": 0,
                           "char_end": len(text), "offset_basis": "extracted_page_text"},
            "annotation": {"model_id": "synthetic-fixture"}
        }])
        output = root / "graph.json"
        builder.save_graph(output)
        data = local.load_graph_data(str(output))
        assert data == builder.export_graph(), "Graph JSON round trip changed"
        local.GRAPH_DATA = chat.GRAPH_DATA = data
        local.PDF_DIR = root

        calls = []
        class FakeModel:
            def generate_content(self, *, model, contents, config=None):
                calls.append((model, contents, config))
                if config is not None:
                    if "simulate extraction failure" in contents:
                        raise RuntimeError("private fixture error")
                    entities = ["Unmatched fixture"] if "unmatched fixture" in contents else ["Example condition"]
                    return SimpleNamespace(text=json.dumps({"entities": {"diseases": entities}, "intents": []}))
                if "simulate generation failure" in contents:
                    raise RuntimeError("private fixture error")
                return SimpleNamespace(text="Synthetic fixture answer [dc25s001.pdf, fixture-c1]")

        chat.genai_client = SimpleNamespace(models=FakeModel())
        server = HTTPServer(("127.0.0.1", 0), local.LocalHTTPHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            subprocess.run([
                "node", str(ROOT / "packages/frontend/tests/local-e2e.mjs"),
                f"http://127.0.0.1:{server.server_port}", digest,
            ], check=True, timeout=45)
            # Extraction + generation, extraction-only no match, extraction
            # failure, then extraction + failed generation. No other calls.
            assert len(calls) == 6, f"Unexpected model call count: {len(calls)}"
            generation = [prompt for _, prompt, config in calls if config is None]
            assert len(generation) == 2
            for prompt in generation:
                assert "not recommended" in prompt
                assert "fixture-c1" in prompt and digest in prompt
                assert '"page": 1' in prompt
                assert pdf.name in prompt
            print("LOCAL_E2E: PASS (real PDF/JSON/HTTP/JS; model mocked)")
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)
            chat.genai_client = None
            local.GRAPH_DATA = chat.GRAPH_DATA = None


if __name__ == "__main__":
    main()
