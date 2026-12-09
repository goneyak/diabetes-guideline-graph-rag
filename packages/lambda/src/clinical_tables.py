"""Source-pinned, coordinate-based reconstruction of two visually reviewed grids.

This produces candidates for clinical review, NOT approved evidence. Grid lines
are calibrated to the repository-rendered 90-degree images (1.6 px/pt).
Only the exact Chapter 14 PDF is eligible; other rotated pages stay blocked.
"""
from clinical_glyphs import SOURCE_SHA256

SCALE = 1.6
GRIDS = {
    2: {"id": "14.1A", "x": [45, 168, 305, 443, 582, 725, 859, 1004, 1143],
        "y": [166, 188, 226, 314, 386, 489, 562, 776],
        "caption_y": 140, "footnote_y": 824,
        "headers": ["Thyroid disease", "Celiac disease", "Hypertension",
                    "Nephropathy", "Retinopathy", "Neuropathy", "Dyslipidemia"]},
    3: {"id": "14.1B", "x": [40, 168, 309, 426, 549, 656, 780, 908, 1015, 1139],
        "y": [128, 191, 230, 334, 405, 508, 581, 779],
        "caption_y": 100, "footnote_y": 827,
        "headers": ["Hypertension", "Nephropathy", "Neuropathy", "Retinopathy",
                    "Dyslipidemia", "Metabolic dysfunction–associated steatotic liver disease",
                    "Obstructive sleep apnea",
                    "Polycystic ovary syndrome (for adolescent female individuals)"]},
}
ROW_NAMES = ["Corresponding recommendations", "Method", "When to start",
             "Follow-up frequency", "Goal", "Treatment"]


def rotate_box(b, height):
    """Original PDF coordinate bbox -> upright clockwise 90-degree bbox."""
    return [height-b[3], b[0], height-b[1], b[2]]


def source_box(b, height):
    return [b[1], height-b[2], b[3], height-b[0]]


def rounded(b):
    return [round(float(v), 3) for v in b]


def compact(s):
    return "".join(s.casefold().split())


def locate(edges, point):
    return next((i for i in range(len(edges)-1)
                 if edges[i] <= point < edges[i+1]), None)


def make_cell(chars, rect, height):
    """Reassemble lines using upright baseline and x position; preserve provenance."""
    groups = []
    for ch in sorted(chars, key=lambda c: (c["baseline"], c["upright_bbox"][0])):
        if groups and abs(ch["baseline"] - groups[-1][0]["baseline"]) <= 1.5:
            groups[-1].append(ch)
        else:
            groups.append([ch])
    lines = []
    for group in groups:
        group.sort(key=lambda c: c["upright_bbox"][0])
        text = ""
        previous = None
        for ch in group:
            if (previous and text and not text[-1].isspace()
                    and not ch["text"].isspace()
                    and ch["upright_bbox"][0]-previous["upright_bbox"][2] > 1.0):
                text += " "
            text += ch["text"]
            previous = ch
        bounds = [min(c["source_bbox"][0] for c in group),
                  min(c["source_bbox"][1] for c in group),
                  max(c["source_bbox"][2] for c in group),
                  max(c["source_bbox"][3] for c in group)]
        lines.append({"text": text.strip(), "source_bbox": rounded(bounds),
                      "source_character_count": len(group)})
    return {"text": "\n".join(l["text"] for l in lines if l["text"]),
            "source_bbox": rounded(source_box(rect, height)),
            "upright_bbox": rounded(rect), "lines": lines,
            "source_character_count": len(chars),
            "glyph_correction_offsets": sorted(c["offset"] for c in chars
                                               if c["offset"] is not None)}


def reconstruct_rotated_table(rawdict, source_hash, page_number, width, height, patches):
    if source_hash != SOURCE_SHA256 or page_number not in GRIDS:
        return None
    grid = GRIDS[page_number]
    if abs(width-593.972) > .03 or abs(height-782.986) > .03:
        return {"status": "unresolved", "table_id": grid["id"],
                "validation_errors": ["unexpected_page_size"]}
    xs, ys = ([v/SCALE for v in grid[k]] for k in ("x", "y"))
    top, bottom = grid["caption_y"]/SCALE, grid["footnote_y"]/SCALE
    cells = [[[] for _ in range(len(xs)-1)] for _ in range(len(ys)-1)]
    caption, footnote, errors = [], [], []
    ignored, outside, assigned = 0, 0, 0
    for block in rawdict.get("blocks", []):
        for line in block.get("lines", []):
            direction = line["dir"]
            for span in line["spans"]:
                for ch in span["chars"]:
                    raw = ch["c"]
                    b = list(ch["bbox"])
                    box = rotate_box(b, height)
                    cx, cy = (box[0]+box[2])/2, (box[1]+box[3])/2
                    if not (xs[0] <= cx < xs[-1] and top <= cy < bottom):
                        outside += 1
                        continue
                    if abs(direction[0]) > .1 or direction[1] > -.9:
                        if raw.strip():
                            ignored += 1
                        continue
                    matches = [p for p in patches if p["before"] == raw
                               and p["font"] == span["font"]
                               and all(abs(x-y) <= .02 for x,y in zip(p["bbox"],b))]
                    if len(matches) > 1:
                        errors.append("ambiguous_glyph_ledger_match")
                    patch = matches[0] if len(matches) == 1 else None
                    record = {"text": patch["after"] if patch else raw,
                              "source_bbox": b, "upright_bbox": box,
                              "baseline": ch["origin"][0],
                              "offset": patch["offset"] if patch else None}
                    if cy < ys[0]:
                        caption.append(record)
                    elif cy >= ys[-1]:
                        footnote.append(record)
                    else:
                        row, col = locate(ys,cy), locate(xs,cx)
                        if row is None or col is None:
                            errors.append("unassigned_grid_character")
                            continue
                        cells[row][col].append(record)
                    assigned += 1
    result = [[make_cell(c, [xs[j],ys[i],xs[j+1],ys[i+1]], height)
               for j,c in enumerate(row)] for i,row in enumerate(cells)]
    title = make_cell(caption,[xs[0],top,xs[-1],ys[0]],height)
    notes = make_cell(footnote,[xs[0],ys[-1],xs[-1],bottom],height)
    expected_headers = [compact(s) for s in grid["headers"]]
    observed_headers = [compact(c["text"]) for c in result[0][1:]]
    if observed_headers != expected_headers:
        errors.append("header_transcription_mismatch")
    if [compact(row[0]["text"]) for row in result[1:]] != [compact(s) for s in ROW_NAMES]:
        errors.append("row_label_transcription_mismatch")
    if any(not c["text"].strip() for row in result[1:] for c in row[1:]):
        errors.append("empty_expected_body_cell")
    if compact("Table "+grid["id"]) not in compact(title["text"]):
        errors.append("caption_mismatch")
    if not notes["text"].strip():
        errors.append("missing_footnote")
    all_regions = [title,notes] + [c for row in result for c in row]
    offsets = sorted(n for c in all_regions for n in c["glyph_correction_offsets"])
    if offsets != sorted(p["offset"] for p in patches):
        errors.append("glyph_ledger_coverage_mismatch")
    if ignored:
        errors.append("unexpected_text_direction_inside_grid")
    if sum(c["source_character_count"] for c in all_regions) != assigned:
        errors.append("character_accounting_mismatch")
    return {"status": "candidate" if not errors else "unresolved",
            "table_id": grid["id"], "source_sha256": source_hash,
            "page": page_number, "rotation_degrees": 90,
            "method": "source_pinned_visual_grid_v1",
            "caption": title, "footnote": notes, "grid": result,
            "column_count": len(grid["headers"]), "field_count": len(ROW_NAMES),
            "assigned_characters": assigned, "outside_grid_characters": outside,
            "unexpected_direction_characters": ignored,
            "validation_errors": sorted(set(errors)),
            "requires_clinical_review": True}
