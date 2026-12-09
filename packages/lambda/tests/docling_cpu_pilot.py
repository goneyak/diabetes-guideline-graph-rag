"""Small local-only Docling pilot; no paid APIs, no annotation or graph mutation."""
import argparse
import hashlib
import importlib.metadata as metadata
import json
import time
from pathlib import Path

import pymupdf
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

PAGES = [(1,1,"control"),(6,2,"numeric_table"),(4,20,"reference_boundary"),
         (14,2,"rotated_table_glyph"),(14,3,"rotated_table_headers"),
         (14,4,"recommendation_regions")]

def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding="utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    opts=PdfPipelineOptions()
    opts.do_ocr=False
    opts.do_table_structure=True
    opts.enable_remote_services=False
    opts.accelerator_options=AcceleratorOptions(num_threads=2,device=AcceleratorDevice.CPU)
    converter=DocumentConverter(format_options={
        InputFormat.PDF:PdfFormatOption(pipeline_options=opts)})
    report={"versions":{n:metadata.version(n) for n in
        ("docling","docling-core","docling-parse","torch","pymupdf")},
        "config":{"cpu_threads":2,"ocr":False,"table_structure":True,
                  "remote_services":False},"pages":[]}
    for chapter,number,reason in PAGES:
        source=args.input/f"dc25s{chapter:03d}.pdf"
        key=f"{source.stem}-p{number:03d}"
        row={"source":source.name,"page":number,"reason":reason,
             "sha256":hashlib.sha256(source.read_bytes()).hexdigest()}
        started=time.monotonic()
        try:
            with pymupdf.open(source) as pdf:
                page=pdf[number-1]
                page.get_pixmap(matrix=pymupdf.Matrix(1.6,1.6),alpha=False).save(
                    args.output/f"{key}.png")
                raw=page.get_text("blocks",sort=False)
                baseline="\n".join(b[4] for b in raw if b[6]==0 and b[4].strip())
                (args.output/f"{key}-native.txt").write_text(baseline,encoding="utf-8")
            result=converter.convert(source,page_range=(number,number),raises_on_error=False)
            document=result.document
            data=document.export_to_dict()
            md=document.export_to_markdown()
            write(args.output/f"{key}-docling.json",data)
            (args.output/f"{key}-docling.md").write_text(md,encoding="utf-8")
            status=str(result.status.value)
            row.update(status=status,markdown_chars=len(md),
                       baseline_chars=len(baseline),
                       native_symbols={s:baseline.count(s) for s in ("≥","≤","$","%")},
                       docling_symbols={s:md.count(s) for s in ("≥","≤","$","%")},
                       tables=len(document.tables),
                       errors=[str(e) for e in result.errors])
        except Exception as exc:
            row.update(status="exception",error=repr(exc))
        row["seconds"]=round(time.monotonic()-started,3)
        report["pages"].append(row)
        print("DOCLING_PAGE",json.dumps(row,ensure_ascii=False),flush=True)
        write(args.output/"report.json",report)
    passed=sum(r["status"]=="success" for r in report["pages"])
    print("DOCLING_SUMMARY",json.dumps({"success":passed,"attempted":len(PAGES)}),flush=True)
    if passed!=len(PAGES):
        raise SystemExit("Pilot incomplete; inspect artifacts, do not promote.")

if __name__=="__main__":
    main()
