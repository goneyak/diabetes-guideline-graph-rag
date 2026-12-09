"""Diagnose actual rotated content and glyph mapping; no clinical correction."""
import argparse
import io
import json
from collections import Counter
from pathlib import Path

import pdfplumber
import pymupdf
from pypdf import PdfReader, PdfWriter


def normalize_pdf(path, index, degrees):
    # Rotate a copy's content, not the repository input.
    reader = PdfReader(path)
    page = reader.pages[index]
    page.rotate(degrees)
    page.transfer_rotation_to_content()
    writer = PdfWriter()
    writer.add_page(page)
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def inspect(path, index, output):
    with pymupdf.open(path) as doc:
        page = doc[index]
        directions = Counter()
        symbols = []
        for block in page.get_text("rawdict")["blocks"]:
            for line in block.get("lines", []):
                direction = tuple(round(x, 3) for x in line["dir"])
                for span in line["spans"]:
                    directions[direction] += len(span["chars"])
                    chars = span["chars"]
                    for i, char in enumerate(chars):
                        if char["c"] in "$≥≤":
                            symbols.append({"symbol": char["c"], "font": span["font"],
                                            "bbox": char["bbox"], "direction": direction,
                                            "context": "".join(c["c"] for c in chars[max(0,i-10):i+20])})
        report = {"source": path.name, "page": index + 1, "rotation": page.rotation,
                  "directions": [{"direction": d, "characters": n} for d,n in directions.most_common()],
                  "font_records": page.get_fonts(full=True), "symbols": symbols,
                  "rotation_trials": []}
    for degrees in (0, 90, 270):
        raw = normalize_pdf(path, index, degrees)
        with pymupdf.open(stream=raw, filetype="pdf") as doc, pdfplumber.open(io.BytesIO(raw)) as pp:
            p = doc[0]
            p.get_pixmap(matrix=pymupdf.Matrix(1.6,1.6), alpha=False).save(
                output / f"p{index+1:03d}-r{degrees}.png")
            text = pp.pages[0].extract_text() or ""
            tables = pp.pages[0].extract_tables()
            data = {"degrees": degrees, "pdfplumber_text": text, "tables": tables,
                    "pymupdf_text": p.get_text("text")}
            (output / f"p{index+1:03d}-r{degrees}.json").write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            report["rotation_trials"].append({"degrees": degrees, "chars": len(text),
                "tables": len(tables), "dollars": text.count("$"), "greater_equal": text.count("≥")})
    (output / f"p{index+1:03d}-diagnostic.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DIAGNOSTIC", json.dumps(report, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--pdf", type=Path, default=Path("datasets/diabetes_care/dc25s014.pdf"))
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    for index in (1, 2):
        inspect(args.pdf, index, args.output)
