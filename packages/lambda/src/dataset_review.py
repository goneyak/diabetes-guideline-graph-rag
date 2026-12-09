"""Create a review queue and enforce explicit page-level corpus approval."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from clinical_references import analyze_reference_boundary


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical_hash(value):
    return sha(json.dumps(value, sort_keys=True, ensure_ascii=False).encode())


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def inventory(manifest, root, input_dir, prompt):
    """Verify actual PDF bytes, layout files, and extracted-body coverage."""
    expected = {f"dc25s{i:03d}.pdf" for i in range(1, 18)}
    docs = manifest["documents"]
    if len(docs) != len(expected) or {d["source"] for d in docs} != expected:
        raise ValueError("Manifest must contain all 17 expected PDFs exactly once")
    if manifest.get("layout_review_required") is not True:
        raise ValueError("Layout review gate missing")
    chunks = manifest["chunks"]
    if len(chunks) != manifest["chunk_count"] or len({c["chunk_id"] for c in chunks}) != len(chunks):
        raise ValueError("Chunk count or identity mismatch")
    by_page = defaultdict(list)
    for c in chunks:
        by_page[(c["source"], c["provenance"]["page"])].append(c)
    rows, layout_hashes, flags = [], {}, Counter()
    used = set()
    for d in sorted(docs, key=lambda item: item["source"]):
        name = d["source"]
        if sha((input_dir / name).read_bytes()) != d["sha256"]:
            raise ValueError("PDF hash mismatch: " + name)
        layout_path = root / "layout" / (Path(name).stem + ".json")
        layout_bytes = layout_path.read_bytes()
        layout_hashes[name] = sha(layout_bytes)
        layout = json.loads(layout_bytes)
        if layout["source"] != name or layout["sha256"] != d["sha256"]:
            raise ValueError("Layout source mismatch: " + name)
        pages = layout["pages"]
        if len(pages) != len(d["pages"]) or not pages:
            raise ValueError("Layout page count mismatch: " + name)
        boundary, _, reference_evidence = analyze_reference_boundary(pages)
        count = 0
        for i, (page, audit) in enumerate(zip(pages, d["pages"]), 1):
            raw = page["text"]
            original = page.get("raw_text", raw)
            patches = page.get("glyph_corrections", [])
            if patches != audit.get("glyph_corrections", []) or page.get("direction_counts", []) != audit.get("direction_counts", []):
                raise ValueError("Glyph metadata mismatch")
            if page.get("rotated_table_candidate") != audit.get("rotated_table_candidate"):
                raise ValueError("Rotated table candidate metadata mismatch")
            if page.get("recommendation_regions") != audit.get("recommendation_regions"):
                raise ValueError("Recommendation region metadata mismatch")
            reconstructed = list(original)
            seen_offsets = set()
            for patch in patches:
                offset = patch["offset"]
                if (type(offset) is not int or not 0 <= offset < len(original)
                        or offset in seen_offsets or original[offset] != patch["before"]
                        or len(patch["after"]) != 1 or patch["document_sha256"] != d["sha256"]
                        or patch["page"] != i):
                    raise ValueError("Invalid glyph correction ledger")
                seen_offsets.add(offset)
                reconstructed[offset] = patch["after"]
            if "".join(reconstructed) != raw:
                raise ValueError("Glyph correction is not reversible")
            stop = audit["body_characters"]
            if manifest.get("version") == "a03-v8":
                expected_stop = len(raw) if boundary is None or i - 1 < boundary[0] else (boundary[1] if i - 1 == boundary[0] else 0)
                expected_evidence = [e for e in reference_evidence if e["page"] == i]
                if stop != expected_stop or audit.get("reference_heading_evidence") != expected_evidence:
                    raise ValueError("Reference cutoff or evidence mismatch")
            if (audit["page"] != i or audit["characters"] != len(raw)
                    or not 0 <= stop <= len(raw)
                    or audit["excluded_reference_characters"] != len(raw) - stop
                    or not raw.strip() or audit["empty_extraction"]):
                raise ValueError("Invalid page extraction: " + name + ":" + str(i))
            for key in ("blocks", "tables", "page_size"):
                if page[key] != audit[key]:
                    raise ValueError("Layout metadata mismatch: " + key)
            page_chunks = sorted(by_page[(name, i)], key=lambda c: c["provenance"]["char_start"])
            cursor = 0
            page_flags = set(audit["review_flags"])
            for c in page_chunks:
                p = c["provenance"]
                start, end = p["char_start"], p["char_end"]
                if (p["document_sha256"] != d["sha256"] or p["offset_basis"] != "extracted_page_text"
                        or not cursor <= start < end <= stop or raw[cursor:start].strip()
                        or c["text"] != raw[start:end]):
                    raise ValueError("Chunk span mismatch or uncovered content: " + c["chunk_id"])
                cursor = end
                used.add(c["chunk_id"])
                page_flags.update(c.get("structure", {}).get("review_flags", []))
            if raw[cursor:stop].strip():
                raise ValueError("Uncovered page body: " + name + ":" + str(i))
            if stop < len(raw):
                page_flags.add("reference_exclusion_review")
            flags.update(page_flags)
            count += len(page_chunks)
            rows.append({"source": name, "page": i, "body_chars": stop,
                         "excluded_chars": len(raw) - stop, "chunks": len(page_chunks),
                         "recommendation_candidates": len(audit["recommendation_candidates"]),
                         "table_candidates": len(audit["tables"]),
                         "flags": ";".join(sorted(page_flags)),
                         "decision": "PENDING", "reviewer": "", "notes": ""})
        if count != d["chunk_count"] or not count:
            raise ValueError("Document chunk count mismatch: " + name)
    if used != {c["chunk_id"] for c in chunks}:
        raise ValueError("Orphan or missing chunk")
    estimated_input = sum(math.ceil((len(prompt) + len(c["text"])) / 4) for c in chunks)
    return {"manifest_sha256": canonical_hash(manifest), "layout_sha256": layout_hashes,
            "prompt_sha256": sha(prompt.encode()), "page_count": len(rows),
            "chunk_count": len(chunks), "flags": dict(sorted(flags.items())),
            "request_estimate": {"first_attempt_calls": len(chunks),
                                 "max_calls_at_3_attempts": len(chunks) * 3,
                                 "approx_input_tokens_at_4_chars_per_token": estimated_input,
                                 "max_output_tokens_first_attempts": len(chunks)*4096},
            "pages": rows}


def make_review_packet(manifest, root, input_dir, prompt):
    packet = inventory(manifest, root, input_dir, prompt)
    packet_path, csv_path = root / "review_packet.json", root / "page_review.csv"
    if packet_path.exists() or csv_path.exists():
        if not (packet_path.exists() and csv_path.exists() and read(packet_path) == packet):
            raise ValueError("Existing review packet differs; use a fresh directory")
        return packet
    packet_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with csv_path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(packet["pages"][0]))
        writer.writeheader()
        writer.writerows(packet["pages"])
    return packet


def require_review(manifest, root, input_dir, prompt):
    """Recompute the packet and require a decision for every actual PDF page."""
    packet_path, csv_path = root / "review_packet.json", root / "page_review.csv"
    if not packet_path.exists() or not csv_path.exists():
        raise ValueError("Layout review required: generate the review packet first")
    current = inventory(manifest, root, input_dir, prompt)
    if read(packet_path) != current:
        raise ValueError("Layout review required: review packet is stale")
    blockers = {"rotated_content_unresolved", "glyph_alignment_unresolved",
                "unresolved_special_font_dollar"}
    blocked = [f'{r["source"]}:{r["page"]}' for r in current["pages"]
               if blockers.intersection(r["flags"].split(";"))]
    if blocked:
        raise ValueError("Unresolved clinical layout/glyph blockers: " + ", ".join(blocked))
    expected = {(r["source"], str(r["page"])): r for r in current["pages"]}
    seen = set()
    with csv_path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row.get("source"), row.get("page"))
            if key not in expected or key in seen:
                raise ValueError("Layout review required: unexpected or duplicate page")
            for field, value in expected[key].items():
                if field not in {"decision", "reviewer", "notes"} and row.get(field) != str(value):
                    raise ValueError("Layout review required: review metadata changed")
            if (row.get("decision") != "ACCEPT" or not row.get("reviewer", "").strip()
                    or not row.get("notes", "").strip()):
                raise ValueError("Layout review required: unresolved page " + ":".join(key))
            seen.add(key)
    if seen != set(expected):
        raise ValueError("Layout review required: missing page decisions")
    return sha(csv_path.read_bytes())


def main():
    from guideline_ingestion import PROMPT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--input-dir", type=Path, default=Path("datasets/diabetes_care"))
    args = parser.parse_args()
    packet = make_review_packet(read(args.output_dir / "manifest.json"),
                                args.output_dir, args.input_dir, PROMPT)
    print("REVIEW_SUMMARY", json.dumps({k: v for k, v in packet.items()
                                       if k not in {"pages", "layout_sha256"}}, sort_keys=True))


if __name__ == "__main__":
    main()
