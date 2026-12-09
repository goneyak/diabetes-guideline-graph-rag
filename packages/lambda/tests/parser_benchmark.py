"""Run a fixed, risk-enriched parser comparison without LLM calls.

Raw parser outputs are not a gold standard. Visual adjudication is separate.
"""
import argparse
import hashlib
import importlib.metadata
import json
import re
import time
from collections import Counter
from pathlib import Path

import pymupdf
import pdfplumber
from pypdf import PdfReader
import pymupdf4llm


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def baseline(page):
    return {"text": "\n".join(b[4] for b in page.get_text("blocks", sort=False)
                              if b[6] == 0 and b[4].strip())}


def fitz_sorted(page):
    return {"text": page.get_text("text", sort=True)}


def plumber(page):
    return {"text": page.extract_text() or "",
            "tables": page.extract_tables()}


def markdown(doc, index):
    return {"text": pymupdf4llm.to_markdown(doc, pages=[index], show_progress=False)}


def metrics(text):
    return {"chars": len(text), "numeric_tokens": len(re.findall(r"\d+(?:\.\d+)?", text)),
            "symbols": dict(Counter(ch for ch in text if ch in "≥≤><$µμ±−×%")),
            "references_headings": len(re.findall(r"(?im)^\s*references\s*$", text))}


def run(input_dir, out, selection):
    out.mkdir(parents=True, exist_ok=False)
    (out / "pages").mkdir()
    versions = {p: importlib.metadata.version(p) for p in
                ["PyMuPDF", "pdfplumber", "pypdf", "pymupdf4llm"]}
    results = []
    for item in selection:
        source, n = item["source"], item["page"]
        path = input_dir / source
        key = f"{path.stem}-p{n:03d}"
        index = n - 1
        with pymupdf.open(path) as doc, pdfplumber.open(path) as pp:
            page = doc[index]
            page.get_pixmap(matrix=pymupdf.Matrix(1.6,1.6), alpha=False).save(
                out / "pages" / (key + ".png"))
            parsers = {
                "v3_blocks": lambda: baseline(page),
                "pymupdf_sorted": lambda: fitz_sorted(page),
                "pdfplumber": lambda: plumber(pp.pages[index]),
                "pypdf": lambda: {"text": PdfReader(path).pages[index].extract_text() or ""},
                "pymupdf4llm": lambda: markdown(doc, index),
            }
            record = {**item, "key": key, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                      "rotation": page.rotation, "parsers": {}}
            for name, fn in parsers.items():
                start = time.perf_counter()
                try:
                    data = fn()
                    stats = metrics(data["text"])
                    save(out / "pages" / (key + "-" + name + ".json"), data)
                    record["parsers"][name] = {"status": "ok", **stats,
                                               "seconds": round(time.perf_counter()-start, 3)}
                except Exception as exc:
                    record["parsers"][name] = {"status": "error", "error": type(exc).__name__,
                                               "seconds": round(time.perf_counter()-start, 3)}
            results.append(record)
            print("PAGE", json.dumps(record, ensure_ascii=False), flush=True)
    save(out / "results.json", {"versions": versions, "pages": results})
    for name in results[0]["parsers"]:
        rows = [p["parsers"][name] for p in results]
        ok = [r for r in rows if r["status"] == "ok"]
        print("PARSER_SUMMARY", json.dumps({"parser": name, "ok": len(ok),
              "errors": len(rows)-len(ok), "total_seconds": round(sum(r["seconds"] for r in rows),3),
              "total_chars": sum(r["chars"] for r in ok)}), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input-dir", type=Path, default=Path("datasets/diabetes_care"))
    p.add_argument("--selection", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    run(args.input_dir, args.output, json.loads(args.selection.read_text()))
