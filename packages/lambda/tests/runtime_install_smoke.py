"""Real dependency/import and local server smoke, no live external calls."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

SRC=Path(__file__).resolve().parents[1]/"src"
sys.path.insert(0,str(SRC))
# No credentials; prevent AWS metadata access even if runner settings change.
os.environ["AWS_EC2_METADATA_DISABLED"]="true"
os.environ["GEMINI_API_KEY"]=""
import boto3
from google import genai
import gremlin_python
import graph_processor_handler as processor
import chat_handler
import local_http_server
import guideline_ingestion
import unified_graph_builder

assert processor.s3_client is None
assert chat_handler.genai_client is None
print("SDK_IMPORTS: PASS (no client initialization)")
subprocess.run([sys.executable,str(SRC/"local_test.py"),"json"],check=True)
# Let the OS allocate a free port; invoke the actual server module's run_server
# in a child using synthetic graph data and real installed SDKs.
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    ready=root/"port"
    script="""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import local_http_server as local
from http.server import HTTPServer
local.GRAPH_DATA={"nodes":[{"id":"d","type":"Document","source":"fixture.pdf"}],"edges":[]}
local.chat_handler.GRAPH_DATA=local.GRAPH_DATA
server=HTTPServer(("127.0.0.1",0),local.LocalHTTPHandler)
Path(sys.argv[2]).write_text(str(server.server_port))
server.serve_forever()
"""
    child=subprocess.Popen([sys.executable,"-c",script,str(SRC),str(ready)])
    try:
        deadline=time.monotonic()+20
        while not ready.exists():
            if child.poll() is not None or time.monotonic()>deadline:
                raise RuntimeError("Local server failed to start")
            time.sleep(.05)
        base="http://127.0.0.1:"+ready.read_text()
        with urllib.request.urlopen(base+"/health",timeout=5) as response:
            assert json.load(response)["status"]=="healthy"
        with urllib.request.urlopen(base+"/api/graph?limit=1",timeout=5) as response:
            assert json.load(response)["nodes"][0]["id"]=="d"
        print("LOCAL_HTTP_SMOKE: PASS")
    finally:
        child.terminate()
        child.wait(timeout=5)
