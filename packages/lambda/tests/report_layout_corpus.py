"""Print reproducible corpus inventory and verify exact extracted-page provenance."""
import json
import sys
from collections import Counter
from pathlib import Path

root = Path(sys.argv[1])
manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
flags = Counter()
totals = Counter()
for doc in manifest["documents"]:
    layout = json.loads((root / "layout" / (Path(doc["source"]).stem + ".json")).read_text(encoding="utf-8"))
    pages = layout["pages"]
    chunks = [c for c in manifest["chunks"] if c["source"] == doc["source"]]
    assert len(chunks) == doc["chunk_count"]
    assert len(pages) == len(doc["pages"])
    for c in chunks:
        p = c["provenance"]
        assert p["document_sha256"] == doc["sha256"]
        assert c["text"] == pages[p["page"]-1]["text"][p["char_start"]:p["char_end"]]
    counts = {"pages": len(pages), "chunks": len(chunks),
              "table_candidates": sum(len(p["tables"]) for p in doc["pages"]),
              "recommendation_candidates": sum(len(p["recommendation_candidates"]) for p in doc["pages"]),
              "excluded_reference_chars": sum(p["excluded_reference_characters"] for p in doc["pages"]),
              "empty_pages": sum(p["empty_extraction"] for p in doc["pages"])}
    totals.update(counts)
    for p in doc["pages"]:
        flags.update(p["review_flags"])
    print(doc["source"], json.dumps(counts, sort_keys=True))
assert len(manifest["documents"]) == 17
assert sum(d["chunk_count"] for d in manifest["documents"]) == len(manifest["chunks"])
assert len({c["chunk_id"] for c in manifest["chunks"]}) == len(manifest["chunks"])
print("CORPUS_TOTALS", json.dumps(totals, sort_keys=True))
print("REVIEW_FLAGS", json.dumps(flags, sort_keys=True))
print("Exact extracted-page span checks passed; clinical layout not adjudicated.")
