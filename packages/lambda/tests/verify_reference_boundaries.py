"""Check the V7 cutoff baseline and targeted Chapter 4 correction on real PDFs."""
import json
import sys
from pathlib import Path
root=Path(sys.argv[1])
manifest=json.loads((root/"manifest.json").read_text())
# All 16 existing candidate boundaries observed in V7 artifact 16137334128.
# They are regression fixtures, not independent gold adjudications.
expected={1:(9,4401),2:(18,5929),3:(7,1785),4:(20,4613),
          5:(29,188),6:(14,706),7:(14,1603),8:(11,51),
          9:(20,4323),10:(24,3502),11:(10,3660),12:(11,293),
          13:(13,4412),14:(17,5659),15:(11,3781),16:(10,3879),17:(2,2732)}
docs={int(Path(d["source"]).stem[-3:]):d for d in manifest["documents"]}
assert set(docs)==set(expected)
for chapter,doc in sorted(docs.items()):
    pages=doc["pages"]
    boundary=next(((p["page"],p["body_characters"]) for p in pages
                   if p["excluded_reference_characters"]),None)
    print("REFERENCE_BOUNDARY",json.dumps({"chapter":chapter,"expected":expected[chapter],
          "observed":boundary,"excluded_chars":sum(p["excluded_reference_characters"] for p in pages)}),flush=True)
    assert boundary==expected[chapter],(chapter,boundary)
    for p in pages:
        if p["page"]<boundary[0]:
            assert p["body_characters"]==p["characters"]
        elif p["page"]>boundary[0]:
            assert p["body_characters"]==0
    candidates=[e for p in pages for e in p["reference_heading_evidence"]]
    assert sum(e["classification"]=="bibliography_candidate" for e in candidates)==1
    if chapter==4:
        assert doc["sha256"]=="ab07bda1fdc2390cc5c4f33dfe4cc8739abb7dceedf2ffde1179d3cac942e2c2"
        assert [(e["page"],e["char_start"],e["classification"]) for e in candidates]==[
            (8,227,"table_header_candidate"),(9,4016,"table_header_candidate"),
            (20,4613,"bibliography_candidate")]
        assert sum(p["excluded_reference_characters"] for p in pages)==67078
        assert pages[7]["body_characters"]==pages[7]["characters"]
        assert pages[8]["body_characters"]==pages[8]["characters"]
        print("CHAPTER4_REFERENCE_EVIDENCE",json.dumps(candidates),flush=True)
print("REFERENCE_REGRESSION: 16 unchanged boundaries, 1 targeted corrected boundary; clinical review pending.")
