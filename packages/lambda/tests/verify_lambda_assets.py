"""Verify bundled assets in isolated Python processes with no installed-site imports."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "build" / "lambda-assets"

for kind, module in (("chat", "chat_handler"), ("graph", "graph_processor_handler")):
    path = ASSETS / kind
    manifest = json.loads((path / ".asset-ready.json").read_text())
    for name, expected in manifest["source_sha256"].items():
        assert hashlib.sha256((ROOT / "src" / name).read_bytes()).hexdigest() == expected
        assert hashlib.sha256((path / name).read_bytes()).hexdigest() == expected
    assert not list(path.rglob(".env"))
    env = {**os.environ, "PYTHONPATH": str(path), "GEMINI_API_KEY": "",
           "AWS_EC2_METADATA_DISABLED": "true"}
    subprocess.run([sys.executable, "-S", "-c",
                    f"import {module}; assert callable({module}.handler)"],
                   cwd=path, env=env, check=True)
    print(f"ASSET_IMPORT {kind}: PASS")
