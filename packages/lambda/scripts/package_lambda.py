#!/usr/bin/env python3
"""Package only existing Lambda handlers and their pinned runtime dependencies.

Target Python 3.12 Linux x86_64 (manylinux2014 wheels). No AWS calls.
Build into ignored build/; never copy .env or research data.
"""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
OUTPUT = ROOT / "build" / "lambda-assets"
ASSETS = {
    "chat": (("chat_handler.py", "entity_identity.py"), ("google-genai",)),
    "graph": (("graph_processor_handler.py",), ("boto3", "gremlinpython")),
}


def build():
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("Use Python 3.12 to build Lambda assets")
    pins = {}
    for line in (SRC / "requirements.txt").read_text().splitlines():
        if "==" in line and not line.lstrip().startswith("#"):
            name, version = line.strip().split("==", 1)
            pins[name] = version
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lambda-assets-", dir=OUTPUT.parent) as tmp:
        staged = Path(tmp) / "lambda-assets"
        for kind, (modules, dependencies) in ASSETS.items():
            target = staged / kind
            target.mkdir(parents=True)
            reqs = [name + "==" + pins[name] for name in dependencies]
            subprocess.run([sys.executable, "-m", "pip", "install",
                            "--disable-pip-version-check", "--only-binary=:all:",
                            "--platform", "manylinux2014_x86_64",
                            "--implementation", "cp", "--python-version", "3.12",
                            "--target", str(target), *reqs], check=True)
            for module in modules:
                shutil.copy2(SRC / module, target / module)
            manifest = {"python": "3.12", "architecture": "x86_64",
                        "requirements": reqs, "source_sha256": {
                            module: hashlib.sha256((SRC / module).read_bytes()).hexdigest()
                            for module in modules}}
            (target / ".asset-ready.json").write_text(json.dumps(manifest, indent=2))
        if OUTPUT.exists():
            shutil.rmtree(OUTPUT)
        staged.rename(OUTPUT)
    print("LAMBDA_PACKAGES: PASS")


if __name__ == "__main__":
    build()
