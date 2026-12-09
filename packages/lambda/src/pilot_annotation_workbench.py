"""Build an offline, human-operated review and gold-label workbench.

No model calls, no generated approvals, no changes to the parser.
"""
import argparse
import base64
import json
from pathlib import Path

import pymupdf

from pilot_review_gate import (canonical, read, verify_packet, read_decisions,
                               QUALITY_FIELDS, IMMUTABLE_FIELDS, EDITABLE_FIELDS)
from clinical_mentions import TYPES, VERSION

TEMPLATE = Path(__file__).with_name("pilot_annotation_workbench.html")


def page_images(rows, input_dir):
    images = {}
    sources = {}
    for r in rows:
        sources.setdefault(r["source"], set()).add(int(r["page"]))
    for source, numbers in sources.items():
        with pymupdf.open(input_dir / source) as pdf:
            for n in sorted(numbers):
                pix = pdf[n-1].get_pixmap(matrix=pymupdf.Matrix(1.65, 1.65), alpha=False)
                images[f"{source}:{n}"] = "data:image/jpeg;base64," + base64.b64encode(
                    pix.tobytes("jpeg", jpg_quality=88)).decode("ascii")
    return images


def build_html(template, packet, rows, decisions, images):
    data = {"pilotSha":canonical(packet),"goldVersion":VERSION,
            "types":list(TYPES),"qualityFields":list(QUALITY_FIELDS),
            "csvFields":list(IMMUTABLE_FIELDS+EDITABLE_FIELDS),
            "rows":[{**r,**decisions[cid]} for cid,r in rows.items()],
            "images":images}
    if set(images)!={r["source"]+":"+r["page"] for r in rows.values()}:
        raise ValueError("Missing or unexpected page image")
    if any("\r" in r["text"] for r in rows.values()):
        raise ValueError("Textarea line-ending normalization would alter offsets")
    if template.count("__PAYLOAD__")!=1:
        raise ValueError("Invalid HTML template")
    # JSON embedded as inert data. Prevent script element breakout by source text.
    payload=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    return template.replace("__PAYLOAD__",payload)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--packet",type=Path,required=True)
    p.add_argument("--review",type=Path,required=True)
    p.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    packet=read(args.packet)
    rows=verify_packet(packet,read(args.baseline/"manifest.json"),args.baseline,args.input)
    decisions=read_decisions(args.review,rows)
    if any(d["decision"]!="PENDING" or any(d[k]!="PENDING" for k in QUALITY_FIELDS)
           or d["reviewer"] or d["notes"] for d in decisions.values()):
        raise ValueError("Workbench must start from blank independent review packet")
    images=page_images(rows.values(),args.input)
    output=build_html(TEMPLATE.read_text(encoding="utf-8"),packet,rows,decisions,images)
    with args.output.open("x",encoding="utf-8") as f:
        f.write(output)
    print("WORKBENCH",json.dumps({"rows":len(rows),"original_page_images":len(images),
                                  "approved":0,"gold_complete":0,"bytes":args.output.stat().st_size}))

if __name__=="__main__":
    main()
