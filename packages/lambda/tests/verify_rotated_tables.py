"""Real-corpus targeted grid checks; not full clinical cell adjudication."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from clinical_tables import compact, GRIDS, ROW_NAMES

root=Path(sys.argv[1])
layout=json.loads((root/"layout"/"dc25s014.json").read_text())
for n, count, corrections in [(2,7,9),(3,8,5)]:
    page=layout["pages"][n-1]
    t=page["rotated_table_candidate"]
    g=t["grid"]
    print("ROTATED_TABLE_RESULT",json.dumps({
        "page":n,"status":t["status"],"headers":[c["text"] for c in g[0][1:]],
        "row_labels":[r[0]["text"] for r in g[1:]],
        "cells":sum(len(r)-1 for r in g[1:]),
        "errors":t["validation_errors"],"assigned_chars":t["assigned_characters"],
        "caption":t["caption"]["text"],"glyph_corrections":sum(len(c["glyph_correction_offsets"]) for r in g for c in r)
    },ensure_ascii=False),flush=True)
    assert t["status"]=="candidate",t["validation_errors"]
    assert len(g)==7 and all(len(row)==count+1 for row in g)
    assert [compact(c["text"]) for c in g[0][1:]]==[compact(x) for x in GRIDS[n]["headers"]]
    assert [compact(row[0]["text"]) for row in g[1:]]==[compact(x) for x in ROW_NAMES]
    assert sum(len(c["glyph_correction_offsets"]) for r in g for c in r)==corrections
    assert all(c["text"] for r in g[1:] for c in r[1:])
    assert "rotated_content_unresolved" in page["review_flags"]
    assert t["requires_clinical_review"]
    if n==3:
        assert compact(g[1][-2]["text"])=="14.89"
        assert compact(g[1][-1]["text"])=="14.90and14.91"
print("90 nonempty disease-field cells across two source-pinned candidate grids; clinical review still required.")
