"""Prepare a separate prose-only candidate manifest; no model API or graph writes."""
import argparse
import json
import time
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from docling_body_candidates import build_candidates,verify_candidates,VERSION
from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import DocumentConverter,PdfFormatOption

def write(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline",type=Path,required=True)
    parser.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/"docling").mkdir()
    baseline=json.loads((args.baseline/"manifest.json").read_text())
    assert baseline["version"]=="a03-v8"
    opts=PdfPipelineOptions()
    opts.do_ocr=False
    opts.do_table_structure=True
    opts.enable_remote_services=False
    opts.accelerator_options=AcceleratorOptions(num_threads=2,device=AcceleratorDevice.CPU)
    converter=DocumentConverter(format_options={InputFormat.PDF:PdfFormatOption(pipeline_options=opts)})
    manifest={"version":VERSION,"layout_review_required":True,
              "experimental_only":True,"clinical_approval":False,"documents":[],"chunks":[]}
    for doc in baseline["documents"]:
        source=doc["source"]; audit=doc["pages"]
        layout=json.loads((args.baseline/"layout"/(Path(source).stem+".json")).read_text())
        pages=layout["pages"]
        last=max(a["page"] for a in audit if a["body_characters"])
        start=time.monotonic()
        result=converter.convert(args.input/source,page_range=(1,last),raises_on_error=False)
        if str(result.status.value)!="success":
            raise RuntimeError(f"Docling conversion incomplete: {source}: {result.status}")
        data=result.document.export_to_dict()
        write(args.output/"docling"/(Path(source).stem+".json"),data)
        chunks,rejected=build_candidates(source,doc["sha256"],data,pages,audit)
        chars=verify_candidates(chunks,source,doc["sha256"],pages,audit)
        row={"source":source,"sha256":doc["sha256"],"pages_requested":last,
             "baseline_body_chars":sum(a["body_characters"] for a in audit),
             "candidate_chars":chars,"candidate_count":len(chunks),
             "candidate_pages":len({c["provenance"]["page"] for c in chunks}),
             "rejections":dict(Counter(r["reason"] for r in rejected)),
             "seconds":round(time.monotonic()-start,2)}
        write(args.output/"docling"/(Path(source).stem+"-rejected.json"),rejected)
        manifest["documents"].append(row)
        manifest["chunks"].extend(chunks)
        print("PROSE_CANDIDATES",json.dumps(row),flush=True)
        manifest["chunk_count"]=len(manifest["chunks"])
        write(args.output/"candidate-manifest.json",manifest)
    assert len(manifest["documents"])==17
    assert len({c["chunk_id"] for c in manifest["chunks"]})==manifest["chunk_count"]>0
    print("PROSE_SUMMARY",json.dumps({"documents":17,"chunks":manifest["chunk_count"],
        "candidate_chars":sum(d["candidate_chars"] for d in manifest["documents"]),
        "baseline_body_chars":sum(d["baseline_body_chars"] for d in manifest["documents"])}),flush=True)

if __name__=="__main__":
    main()
