"""Freeze a 50-chunk V8 review sample. No model calls or approval."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

BASELINE_SHA = "66679d5e4a65635d3a74d4fdba601ff1ace4059a59d6732756d9d1e5f4d31897"
BLOCKERS = {"rotated_content_unresolved","glyph_alignment_unresolved",
            "unresolved_special_font_dollar","table_structure_review",
            "table_caption_without_detected_table"}
SEED = "pilot-v1:"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return sha(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode())


def rejection_reasons(c):
    p,s=c["provenance"],c["structure"]
    reasons=sorted(set(s["review_flags"]) & BLOCKERS)
    if "$" in c["text"]:
        reasons.append("ambiguous_dollar")
    if p["oversized"]:
        reasons.append("oversized")
    if len(c["text"].strip())<100:
        reasons.append("short_fragment")
    if any(m.get("continuation_review") or not m.get("grade_candidates")
           for m in s["recommendation_candidates"]):
        reasons.append("incomplete_recommendation")
    return reasons


def select(chunks):
    groups=defaultdict(list)
    reasons=Counter()
    eligible=Counter()
    for c in chunks:
        rejected=rejection_reasons(c)
        if rejected:
            reasons.update(rejected)
            continue
        kind="recommendation" if c["structure"]["recommendation_candidates"] else "prose"
        groups[(kind,c["source"])].append(c)
        eligible[c["source"]]+=1
    for items in groups.values():
        items.sort(key=lambda c:sha((SEED+c["chunk_id"]).encode()))
    selected=[]
    for kind in ("recommendation","prose"):
        keys=sorted(k for k in groups if k[0]==kind)
        count=0
        while count<25:
            previous=count
            for k in keys:
                if groups[k] and count<25:
                    selected.append((kind,groups[k].pop(0)))
                    count+=1
            if count==previous:
                raise ValueError("Insufficient eligible candidates: "+kind)
    return selected,eligible,reasons


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",type=Path,required=True)
    p.add_argument("--input",type=Path,default=Path("datasets/diabetes_care"))
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    m=read(args.baseline/"manifest.json")
    if m["version"]!="a03-v8" or canonical(m)!=BASELINE_SHA:
        raise ValueError("Unexpected baseline manifest")
    docs={d["source"]:d for d in m["documents"]}
    expected={f"dc25s{i:03d}.pdf" for i in range(1,18)}
    assert set(docs)==expected and len(m["chunks"])==936
    layouts={}
    for name,d in docs.items():
        digest=sha((args.input/name).read_bytes())
        layout=read(args.baseline/"layout"/(Path(name).stem+".json"))
        assert layout["source"]==name and layout["sha256"]==d["sha256"]==digest
        assert len(layout["pages"])==len(d["pages"])
        layouts[name]=layout["pages"]
    selected,eligible,reasons=select(m["chunks"])
    assert len(selected)==50 and sum(eligible.values())==420
    assert len({c["chunk_id"] for _,c in selected})==50
    assert len({c["source"] for _,c in selected})==16
    assert len({(c["source"],c["provenance"]["page"]) for _,c in selected})==40
    assert sum(len(c["text"]) for _,c in selected)==66968
    args.output.mkdir(parents=True,exist_ok=False)
    rows=[]; entries=[]
    for kind,c in selected:
        s=c["source"]; prov=c["provenance"]; n=prov["page"]
        start,end=prov["char_start"],prov["char_end"]
        body=layouts[s][n-1]["text"]
        cutoff=docs[s]["pages"][n-1]["body_characters"]
        assert prov["document_sha256"]==docs[s]["sha256"]
        assert 0<=start<end<=cutoff and body[start:end]==c["text"]
        assert not rejection_reasons(c)
        entries.append({"stratum":kind,"chunk":c,"chunk_sha256":canonical(c),
                        "clinical_review":"PENDING"})
        rows.append({"chunk_id":c["chunk_id"],"chunk_sha256":canonical(c),
                     "source":s,"page":n,"char_start":start,"char_end":end,
                     "stratum":kind,"flags":";".join(c["structure"]["review_flags"]),
                     "text":c["text"],"preceding_context":body[max(0,start-400):start],
                     "following_context":body[end:min(cutoff,end+400)],
                     "text_integrity":"PENDING","semantic_completeness":"PENDING",
                     "clinical_fidelity":"PENDING","decision":"PENDING",
                     "reviewer":"","notes":""})
    packet={"version":"v8-extraction-pilot-v1","baseline_sha256":BASELINE_SHA,
            "baseline_run":47993025164,"experimental_only":True,
            "clinical_approval":False,"annotation_permitted":False,
            "seed":SEED,"entries":entries}
    (args.output/"pilot-manifest.json").write_text(json.dumps(packet,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    with (args.output/"pilot-review.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    summary={"baseline_chunks":936,"eligible":sum(eligible.values()),"sample":50,
             "chapters":16,"source_pages":40,"characters":66968,
             "strata":dict(Counter(k for k,_ in selected)),
             "eligible_by_source":dict(sorted(eligible.items())),
             "sample_by_source":dict(sorted(Counter(c["source"] for _,c in selected).items())),
             "no_eligible_sources":sorted(expected-set(eligible)),
             "exclusion_reasons_nonexclusive":dict(reasons),"approved":0,
             "packet_sha256":canonical(packet)}
    (args.output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8")
    print("V8_PILOT_SUMMARY",json.dumps(summary),flush=True)

if __name__=="__main__":
    main()
