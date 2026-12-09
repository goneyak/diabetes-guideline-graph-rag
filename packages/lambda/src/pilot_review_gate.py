"""Verify the frozen V8 pilot and release only explicitly reviewed research chunks."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

BASELINE_SHA = "66679d5e4a65635d3a74d4fdba601ff1ace4059a59d6732756d9d1e5f4d31897"
PACKET_SHA = "c534b0beacd6a5322dd04576b6a9b7ecf09602fcbe21ab1352769db1e7d6a5ba"
QUALITY_FIELDS = ("text_integrity","semantic_completeness","clinical_fidelity")
EDITABLE_FIELDS = (*QUALITY_FIELDS,"decision","reviewer","notes")
IMMUTABLE_FIELDS = ("chunk_id","chunk_sha256","source","page","char_start","char_end",
                    "stratum","flags","text","preceding_context","following_context")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return sha(json.dumps(value,sort_keys=True,ensure_ascii=False).encode())


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_packet(packet,baseline,root,input_dir):
    if canonical(packet)!=PACKET_SHA or canonical(baseline)!=BASELINE_SHA:
        raise ValueError("Frozen pilot or baseline digest mismatch")
    if packet["baseline_sha256"]!=BASELINE_SHA or packet["annotation_permitted"]:
        raise ValueError("Invalid pilot provenance")
    docs={d["source"]:d for d in baseline["documents"]}
    original={c["chunk_id"]:c for c in baseline["chunks"]}
    layouts={}
    rows={}
    for entry in packet["entries"]:
        c=entry["chunk"]
        cid=c["chunk_id"]
        if cid in rows or original.get(cid)!=c or canonical(c)!=entry["chunk_sha256"]:
            raise ValueError("Pilot chunk identity mismatch")
        name=c["source"]
        p=c["provenance"]
        n,start,end=p["page"],p["char_start"],p["char_end"]
        d=docs[name]
        if name not in layouts:
            layout=read(root/"layout"/(Path(name).stem+".json"))
            if not layout["sha256"]==d["sha256"]==sha((input_dir/name).read_bytes()) or layout["source"]!=name:
                raise ValueError("Original document mismatch")
            if len(layout["pages"])!=len(d["pages"]):
                raise ValueError("Layout page count mismatch")
            layouts[name]=layout["pages"]
        if p["document_sha256"]!=d["sha256"] or not 1<=n<=len(layouts[name]):
            raise ValueError("Pilot source provenance mismatch")
        page=layouts[name][n-1]["text"]
        cutoff=d["pages"][n-1]["body_characters"]
        if not 0<=start<end<=cutoff or page[start:end]!=c["text"]:
            raise ValueError("Pilot source span mismatch")
        rows[cid]={"chunk_id":cid,"chunk_sha256":entry["chunk_sha256"],
                   "source":name,"page":str(n),"char_start":str(start),"char_end":str(end),
                   "stratum":entry["stratum"],"flags":";".join(c["structure"]["review_flags"]),
                   "text":c["text"],"preceding_context":page[max(0,start-400):start],
                   "following_context":page[end:min(cutoff,end+400)]}
    if len(rows)!=50:
        raise ValueError("Expected exactly 50 frozen pilot chunks")
    return rows


def read_decisions(path,expected):
    decisions={}
    with path.open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=list(IMMUTABLE_FIELDS+EDITABLE_FIELDS):
            raise ValueError("Review CSV schema mismatch")
        for row in reader:
            cid=row["chunk_id"]
            if cid not in expected or cid in decisions or None in row:
                raise ValueError("Unknown or duplicate review row")
            if any(row[k]!=expected[cid][k] for k in IMMUTABLE_FIELDS):
                raise ValueError("Review evidence changed: "+cid)
            if any(row[k] is None for k in EDITABLE_FIELDS):
                raise ValueError("Missing review fields")
            decisions[cid]={k:row[k] for k in EDITABLE_FIELDS}
    if set(decisions)!=set(expected):
        raise ValueError("Missing review rows")
    return decisions


def approved_ids(decisions):
    accepted=set()
    for cid,d in decisions.items():
        quality=[d[k] for k in QUALITY_FIELDS]
        if d["decision"] not in ("ACCEPT","REJECT"):
            raise ValueError("Pending decision: "+cid)
        if any(x not in ("PASS","FAIL","UNCERTAIN") for x in quality):
            raise ValueError("Incomplete quality review: "+cid)
        if not d["reviewer"].strip() or not d["notes"].strip():
            raise ValueError("Reviewer and notes required: "+cid)
        if d["decision"]=="ACCEPT":
            if any(x!="PASS" for x in quality):
                raise ValueError("Cannot accept failed or uncertain quality: "+cid)
            accepted.add(cid)
        elif all(x=="PASS" for x in quality):
            raise ValueError("Reject requires failed or uncertain quality: "+cid)
    if not accepted:
        raise ValueError("No accepted pilot chunks")
    return accepted


def release(packet,decisions,review_hash):
    expected={e["chunk"]["chunk_id"] for e in packet["entries"]}
    if set(decisions)!=expected:
        raise ValueError("Review decisions do not match pilot")
    accepted=approved_ids(decisions)
    chunks=[e["chunk"] for e in packet["entries"] if e["chunk"]["chunk_id"] in accepted]
    return {"version":"v8-reviewed-extraction-pilot-v1","experimental_only":True,
            "clinical_approval":False,"production_use_permitted":False,
            "research_extraction_permitted":True,"baseline_sha256":BASELINE_SHA,
            "pilot_sha256":canonical(packet),"review_csv_sha256":review_hash,
            "review_decisions":decisions,"chunk_count":len(chunks),
            "rejected_count":len(expected)-len(chunks),"chunks":chunks}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--packet",type=Path,required=True)
    p.add_argument("--review",type=Path,required=True)
    p.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    p.add_argument("--output",type=Path)
    p.add_argument("--verify-pending",action="store_true")
    args=p.parse_args()
    packet=read(args.packet)
    expected=verify_packet(packet,read(args.baseline/"manifest.json"),args.baseline,args.input)
    decisions=read_decisions(args.review,expected)
    if args.verify_pending:
        if args.output or any(d["decision"]!="PENDING" for d in decisions.values()):
            raise ValueError("Expected unmodified pending review")
        try:
            approved_ids(decisions)
        except ValueError as exc:
            if not str(exc).startswith("Pending decision:"):
                raise
        else:
            raise ValueError("Pending review unexpectedly released")
        print("PILOT_GATE: 50 verified source chunks; 0 accepted; release blocked as expected")
        return
    if args.output is None:
        p.error("--output required to release explicitly reviewed subset")
    result=release(packet,decisions,sha(args.review.read_bytes()))
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,ensure_ascii=False,indent=2)
        f.write("\n")
    print("PILOT_RELEASE",json.dumps({"accepted":result["chunk_count"],
          "rejected":result["rejected_count"],"release_sha256":canonical(result)}))

if __name__=="__main__":
    main()
