"""Real corpus regression, not a clinical table certification."""
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
layout = json.loads((root / "layout" / "dc25s014.json").read_text())
assert layout["sha256"] == "af94b9f093b17c58337b06085ba18261f3d6ae769f1ca1593db3685bdfd4d717"
for page_number, expected in [(2,9),(3,5)]:
    page = layout["pages"][page_number-1]
    patches = page["glyph_corrections"]
    print("GLYPH_RESULT", json.dumps({"page": page_number, "patches": len(patches),
          "raw_dollars": page["raw_text"].count("$"), "corrected_dollars": page["text"].count("$"),
          "corrected_ge": page["text"].count("≥"), "flags": page["review_flags"]}), flush=True)
    assert len(patches) == expected
    assert len(page["text"]) == len(page["raw_text"])
    differences = [i for i,(a,b) in enumerate(zip(page["raw_text"],page["text"])) if a != b]
    assert set(differences) == {p["offset"] for p in patches}
    assert all(page["raw_text"][i] == "$" and page["text"][i] == "≥" for i in differences)
    assert "rotated_content_unresolved" in page["review_flags"]
    assert "glyph_alignment_unresolved" not in page["review_flags"]
print("14 source-pinned glyph substitutions verified; rotated tables still blocked.")
