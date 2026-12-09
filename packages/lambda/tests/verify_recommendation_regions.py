"""Targeted visual gold check from Chapter 14 PDF page 4 (S286)."""
import json
import sys
from pathlib import Path

root=Path(sys.argv[1])
manifest=json.loads((root/"manifest.json").read_text())
docs={d["source"]:d for d in manifest["documents"]}
p=docs["dc25s014.pdf"]["pages"][3]
layout=json.loads((root/"layout"/"dc25s014.json").read_text())
text=layout["pages"][3]["text"]
observed={m["number"]:m for m in p["recommendation_candidates"]}
expected={"14.1":"B","14.2":"A","14.3":"B","14.4":"B","14.5":"A","14.6":"E","14.7":"C","14.8":None}
print("REC_PAGE4",json.dumps({"expected":expected,"observed":{n:m["grade_candidates"] for n,m in observed.items()},
      "rectangles":p["recommendation_regions"]["rectangles"],
      "alignment_failures":p["recommendation_regions"]["alignment_failures"]}),flush=True)
assert set(observed)==set(expected)
for number,grade in expected.items():
    m=observed[number]
    assert m["grade_candidates"]==([grade] if grade else []),(number,m)
    assert m["continuation_review"]==(grade is None)
assert "Self-management in pediatric diabetes" not in text[observed["14.1"]["char_start"]:observed["14.1"]["char_end"]]
assert "Nutrition management should be indi-" not in text[observed["14.6"]["char_start"]:observed["14.6"]["char_end"]]
for i in (1,2):
    assert not docs["dc25s014.pdf"]["pages"][i]["recommendation_candidates"]
assert not any(m["number"]=="7.0" for m in docs["dc25s006.pdf"]["pages"][1]["recommendation_candidates"])
count=rejected=0
for name,d in docs.items():
    chapter=int(Path(name).stem[-3:])
    for page in d["pages"]:
        for m in page["recommendation_candidates"]:
            assert int(m["number"].split(".")[0])==chapter
            count+=1
        rejected+=len(page["rejected_recommendation_candidates"])
print("REC_CORPUS",json.dumps({"candidates":count,"rejected_numeric_markers":rejected,
    "foreign_chapter_candidates":0,"gold_page_id_matches":len(observed),"gold_page_grade_matches":7}),flush=True)
