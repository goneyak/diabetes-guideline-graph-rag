"""Local, deterministic entity-mention baseline for the reviewed research pilot.

No inference of relations, diagnoses, assertion status or clinical facts.
Gold mentions use the same half-open character offsets, with nested mentions
allowed. This small dictionary is a baseline, not a comprehensive terminology.
"""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from pilot_review_gate import canonical, read, verify_packet, read_decisions, release

VERSION = "clinical-mention-v1"
TYPES = ("Disease","Medication","ExaminationMethod","ExaminationIndicator",
         "LabValue","MedicationAttribute","Treatment","PatientPopulation",
         "Symptom","Procedure","TimeAttribute","AdverseEffect")
# Explicit lexical examples, fixed before gold annotation. Not ontology IDs.
LEXICON = {
    "Disease": ("type 1 diabetes mellitus","type 2 diabetes mellitus","type 1 diabetes",
                "type 2 diabetes","gestational diabetes mellitus","gestational diabetes",
                "diabetes mellitus","diabetes","prediabetes","chronic kidney disease","CKD",
                "heart failure","hypertension","diabetic ketoacidosis","DKA",
                "cardiovascular disease","obesity","retinopathy","neuropathy","hypoglycemia",
                "hyperglycemia"),
    "Medication": ("metformin","insulin","semaglutide","liraglutide","empagliflozin",
                   "dapagliflozin","sulfonylureas","statins","SGLT2 inhibitors",
                   "GLP-1 receptor agonists","GLP-1 RAs","ACE inhibitors","ARBs"),
    "ExaminationMethod": ("oral glucose tolerance test","OGTT","continuous glucose monitoring",
                          "CGM","blood glucose monitoring","BGM"),
    "ExaminationIndicator": ("hemoglobin A1c","HbA1c","A1C","fasting plasma glucose","FPG",
                              "plasma glucose","blood glucose","eGFR","UACR","blood pressure",
                              "LDL cholesterol","LDL-C","BMI","body mass index"),
    "Treatment": ("physical activity","medical nutrition therapy","diabetes self-management education",
                  "lifestyle intervention","weight loss"),
    "PatientPopulation": ("pregnant women","pregnant individuals","older adults","children",
                          "adolescents","people with diabetes","adults with diabetes",
                          "people with prediabetes"),
    "Symptom": ("polyuria","polydipsia","fatigue","nausea","vomiting"),
    "Procedure": ("metabolic surgery","bariatric surgery","kidney transplantation"),
}
# No unit or sign normalization. Bare numbers, percentages and calendar
# years are intentionally not classified. Percent alone is not a lab result.
QUANTITY = (
    ("LabValue", re.compile(r"(?<![\w.])(?:[<>≤≥]=?\s*)?\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\s*(?:mg/dL|mmol/L|mmHg|mL/min/1\.73\s*m²)(?!\w)")),
    ("MedicationAttribute", re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\s*(?:mg/kg|mg|mcg|µg|units/kg|units)(?!\w)")),
    ("TimeAttribute", re.compile(r"(?<![\w.])\d+(?:\.\d+)?(?:\s*[-–]\s*\d+(?:\.\d+)?)?\s*(?:hours?|days?|weeks?|months?|years?)(?!\w)")),
)


def mention(kind,start,end,text):
    return {"type":kind,"start":start,"end":end,"surface":text[start:end]}


def validate_mentions(text, mentions):
    if not isinstance(mentions,list):
        raise ValueError("Mentions must be a list")
    seen=set()
    for m in mentions:
        if not isinstance(m,dict) or set(m)!={"type","start","end","surface"}:
            raise ValueError("Invalid mention fields")
        kind,start,end=m["type"],m["start"],m["end"]
        if kind not in TYPES or type(start) is not int or type(end) is not int:
            raise ValueError("Invalid mention type or offset")
        if not 0<=start<end<=len(text) or text[start:end]!=m["surface"] or not m["surface"].strip():
            raise ValueError("Ungrounded mention")
        key=(kind,start,end)
        if key in seen:
            raise ValueError("Duplicate mention")
        seen.add(key)
    return seen


def extract(text):
    candidates=[]
    for kind,terms in LEXICON.items():
        for term in terms:
            pattern=r"(?<!\w)"+r"\s+".join(re.escape(t) for t in term.split())+r"(?!\w)"
            for m in re.finditer(pattern,text,re.IGNORECASE):
                candidates.append(mention(kind,m.start(),m.end(),text))
    for kind,pattern in QUANTITY:
        for m in pattern.finditer(text):
            candidates.append(mention(kind,m.start(),m.end(),text))
    # Longest same-type mention wins; different types may overlap.
    chosen=[]
    for m in sorted(candidates,key=lambda x:(-(x["end"]-x["start"]),x["start"],x["type"])):
        if not any(m["type"]==x["type"] and m["start"]<x["end"] and x["start"]<m["end"] for x in chosen):
            chosen.append(m)
    chosen.sort(key=lambda x:(x["start"],x["end"],x["type"]))
    validate_mentions(text,chosen)
    return chosen


def gold_template(packet):
    return {"version":VERSION,"pilot_sha256":canonical(packet),"labels":[
        {"chunk_id":e["chunk"]["chunk_id"],"chunk_sha256":e["chunk_sha256"],
         "status":"PENDING","reviewer":"","mentions":[]}
        for e in packet["entries"]]}


def gold_by_chunk(gold,packet,reviewed):
    if gold.get("version")!=VERSION or gold.get("pilot_sha256")!=canonical(packet):
        raise ValueError("Gold packet mismatch")
    originals={e["chunk"]["chunk_id"]:e for e in packet["entries"]}
    eligible={c["chunk_id"]:c for c in reviewed["chunks"]}
    rows={}
    for row in gold["labels"]:
        cid=row["chunk_id"]
        if cid not in originals or cid in rows or row["chunk_sha256"]!=originals[cid]["chunk_sha256"]:
            raise ValueError("Gold identity mismatch")
        if cid in eligible:
            if row["status"]!="COMPLETE" or not row["reviewer"].strip():
                raise ValueError("Gold annotation pending: "+cid)
            validate_mentions(eligible[cid]["text"],row["mentions"])
        rows[cid]=row
    if set(rows)!=set(originals):
        raise ValueError("Missing gold rows")
    return {cid:rows[cid]["mentions"] for cid in eligible}


def metrics(tp,fp,fn):
    p=tp/(tp+fp) if tp+fp else None
    r=tp/(tp+fn) if tp+fn else None
    f=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
    return {"tp":tp,"fp":fp,"fn":fn,"precision":p,"recall":r,"f1":f}


def evaluate(chunks,predictions,gold):
    ids={c["chunk_id"] for c in chunks}
    if len(ids)!=len(chunks) or set(predictions)!=ids or set(gold)!=ids:
        raise ValueError("Evaluation chunk coverage mismatch")
    counts={t:Counter() for t in TYPES}
    for c in chunks:
        cid=c["chunk_id"]
        pred=validate_mentions(c["text"],predictions[cid])
        truth=validate_mentions(c["text"],gold[cid])
        for label,items in (("tp",pred&truth),("fp",pred-truth),("fn",truth-pred)):
            for kind,_,_ in items:
                counts[kind][label]+=1
    total=sum(counts.values(),Counter())
    return {"chunks":len(chunks),"micro":metrics(total["tp"],total["fp"],total["fn"]),
            "by_type":{kind:metrics(c["tp"],c["fp"],c["fn"]) for kind,c in counts.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--packet",type=Path,required=True)
    p.add_argument("--review",type=Path,required=True)
    p.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--gold",type=Path)
    p.add_argument("--prepare-gold",action="store_true")
    args=p.parse_args()
    packet=read(args.packet)
    expected=verify_packet(packet,read(args.baseline/"manifest.json"),args.baseline,args.input)
    decisions=read_decisions(args.review,expected)
    if args.prepare_gold:
        if args.gold:
            p.error("--prepare-gold cannot be combined with --gold")
        result=gold_template(packet)
    else:
        # Recompute approval rather than trust a mutable standalone release file.
        reviewed=release(packet,decisions,hashlib.sha256(args.review.read_bytes()).hexdigest())
        chunks=reviewed["chunks"]
        labels=gold_by_chunk(read(args.gold),packet,reviewed) if args.gold else None
        predictions={c["chunk_id"]:extract(c["text"]) for c in chunks}
        result={"version":VERSION,"engine":"local-lexicon-regex-v1",
                "lexicon_sha256":canonical(LEXICON),
                "reviewed_release_sha256":canonical(reviewed),"clinical_approval":False,
                "graph_promotion_permitted":False,
                "predictions":[{"chunk_id":c["chunk_id"],"chunk_sha256":canonical(c),
                    "source":c["source"],"provenance":c["provenance"],
                    "mentions":predictions[c["chunk_id"]]} for c in chunks],
                "metrics":evaluate(chunks,predictions,labels) if labels is not None else None}
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")

if __name__=="__main__":
    main()
