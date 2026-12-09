"""Layout evidence extraction for review, not validated clinical interpretation."""
import re
import hashlib
from clinical_glyphs import analyze_glyphs
from clinical_tables import reconstruct_rotated_table
from clinical_recommendations import recommendation_rects, collect_region_lines, drawing_diagnostics, PINNED_REGIONS
from clinical_glyphs import SOURCE_SHA256
from clinical_references import reference_boundary
from pathlib import Path

RECOMMENDATION = re.compile(r"(?im)^[ \t]*(?:recommendations?[ \t]+)?(\d{1,2}\.\d{1,2}[a-z]?)\s+(?=\S)")
GRADE = re.compile(r"(?m)(?:[.!?;]\s*|[ \t]+)([ABCE])[ \t]*$")
REFERENCE = re.compile(r"(?im)^[ \t]*references[ \t]*$")
TABLE_CAPTION = re.compile(r"(?im)^[ \t]*table[ \t]+\d+(?:\.\d+)?[a-z]?\b")
BIBLIO = re.compile(r"(?m)^[ \t]*\d{1,3}\.[ \t]+\S")


def inspect_pdf(path):
    """Return exact extracted block text, bbox mapping, and candidate table cells.

    Keep PDF text-block order; do not claim visual reading order is proven.
    Table cells are separate review metadata, not rewritten into source text.
    """
    import pymupdf

    pages = []
    source_hash = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    with pymupdf.open(Path(path)) as doc:
        for page in doc:
            parts, blocks = [], []
            offset = 0
            for block in page.get_text("blocks", sort=False):
                if block[6] != 0 or not block[4].strip():
                    continue
                text = block[4]
                if parts:
                    parts.append("\n")
                    offset += 1
                blocks.append({"bbox": [round(float(x), 3) for x in block[:4]],
                               "char_start": offset, "char_end": offset + len(text),
                               "block_number": int(block[5])})
                parts.append(text)
                offset += len(text)
            raw = "".join(parts)
            rawdict = page.get_text("rawdict", sort=False)
            glyph = analyze_glyphs(raw, blocks, rawdict, source_hash, page.number + 1)
            rotated = reconstruct_rotated_table(rawdict, source_hash, page.number + 1,
                page.rect.width, page.rect.height, glyph["glyph_corrections"])
            flags = list(glyph["review_flags"])
            if rotated is not None:
                flags.append("rotated_table_candidate_review")
            # Multi-column layout is a candidate, not an automatically corrected order.
            left = any(b["bbox"][2] <= page.rect.width * .55 for b in blocks)
            right = any(b["bbox"][0] >= page.rect.width * .45 for b in blocks)
            if left and right:
                flags.append("multi_column_reading_order_review")
            tables = []
            try:
                for index, table in enumerate(page.find_tables().tables):
                    rows = table.extract()
                    tables.append({"table_index": index,
                                   "bbox": [round(float(x), 3) for x in table.bbox],
                                   "rows": [[None if c is None else str(c) for c in row]
                                            for row in rows],
                                   "row_count": table.row_count,
                                   "col_count": table.col_count,
                                   "header": [None if x is None else str(x)
                                              for x in table.header.names]})
                if tables:
                    flags.append("table_structure_review")
                if TABLE_CAPTION.search(raw) and not tables:
                    flags.append("table_caption_without_detected_table")
            except Exception as exc:
                flags.append("table_detection_error:" + type(exc).__name__)
            drawings = page.get_drawings()
            rectangles = recommendation_rects(drawings, source_hash, page.number + 1)
            region_data = collect_region_lines(raw, blocks, rawdict, rectangles,
                [t["bbox"] for t in tables if t["row_count"] >= 2 and t["col_count"] >= 2])
            region_data["drawing_diagnostics"] = drawing_diagnostics(drawings)
            region_data["source_pinned_regions"] = [list(r) for r in PINNED_REGIONS.get(page.number + 1, ())] if source_hash == SOURCE_SHA256 else []
            if region_data["source_pinned_regions"]:
                flags.append("source_pinned_recommendation_regions_review")
            if region_data["alignment_failures"]:
                flags.append("recommendation_region_alignment_review")
            if not raw.strip():
                flags.append("empty_text_review")
            pages.append({"text": glyph["text"], "raw_text": raw,
                          "glyph_corrections": glyph["glyph_corrections"],
                          "direction_counts": glyph["direction_counts"],
                          "rotated_table_candidate": rotated,
                          "recommendation_regions": region_data,
                          "blocks": blocks, "tables": tables,
                          "review_flags": flags,
                          "page_size": [round(page.rect.width, 3), round(page.rect.height, 3)]})
    return pages


def recommendation_markers(text):
    result = []
    matches = list(RECOMMENDATION.finditer(text))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        grades = GRADE.findall(text[match.end():end])
        result.append({"number": match.group(1), "char_start": match.start(),
                       "char_end": end, "grade_candidates": sorted(set(grades)),
                       "review_required": True})
    return result


def split_spans(text, max_chars=5000):
    """Prefer explicit recommendation starts and blank-line blocks.

    Never split the candidate interval starting at a recommendation marker.
    Oversize intervals stay intact and require review.
    """
    starts = {0, len(text)}
    markers = recommendation_markers(text)
    if markers:
        first = markers[0]["char_start"]
        starts.update(m["char_start"] for m in markers)
        # Avoid splitting the candidate recommendation intervals on paragraphs.
        starts.update(m.end() for m in re.finditer(r"\n[ \t]*\n", text[:first]))
    else:
        starts.update(m.end() for m in re.finditer(r"\n[ \t]*\n", text))
    bounds = sorted(starts)
    result, pending = [], None
    for a, b in zip(bounds, bounds[1:]):
        if not text[a:b].strip():
            continue
        if pending is None:
            pending = (a, b)
        elif b - pending[0] > max_chars or a in {m["char_start"] for m in markers}:
            result.append(pending)
            pending = (a, b)
        else:
            pending = (pending[0], b)
    if pending:
        result.append(pending)
    return result
