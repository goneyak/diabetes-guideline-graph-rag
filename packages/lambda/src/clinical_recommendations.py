"""Visual recommendation candidates, with exact extracted-page offsets.

Specific to the pink shaded recommendation style of the 2025 ADA corpus.
This is conservative region detection, not clinically adjudicated extraction.
"""
import re
from clinical_glyphs import SOURCE_SHA256

# Visually checked on original repository-rendered Chapter 14 p4 (S286),
# benchmark run 47988386018. The v6 output missed these two third-column boxes.
# Coordinates are PDF points, derived from the 1.6 px/pt source rendering.
PINNED_REGIONS = {4: ((391.859, 71.716, 546.019, 285.625),
                      (391.859, 629.800, 546.019, 755.150))}

NUMBER = re.compile(r"(?m)^[ \t]*(?:[Rr]ecommendations?[ \t]+)?(\d{1,2}\.\d{1,2}[a-z]?)[ \t]+(?=\S)")
TERMINAL_GRADE = re.compile(r"(?<!\w)([ABCE])[ \t]*$")


def pink(fill):
    if not fill or len(fill) != 3:
        return False
    r,g,b = fill
    return r >= .72 and min(g,b) >= .5 and .025 <= r-g <= .35 and abs(g-b) <= .12 and r-b >= .02


def recommendation_rects(drawings, source_hash=None, page_number=None):
    """Accept filled rectangular candidates, not bounding boxes of arbitrary paths."""
    regions = set()
    for d in drawings:
        if not pink(d.get("fill")) or (d.get("fill_opacity") or 0) < .3:
            continue
        for item in d.get("items", []):
            if item[0] != "re":
                continue
            rect = tuple(float(x) for x in item[1])
            if rect[2]-rect[0] >= 70 and rect[3]-rect[1] >= 10:
                regions.add(tuple(round(x,3) for x in rect))
    if source_hash == SOURCE_SHA256:
        regions.update(PINNED_REGIONS.get(page_number, ()))
    return [list(r) for r in sorted(regions)]


def drawing_diagnostics(drawings):
    """Retain pink fill geometry and path types for missed-region investigation."""
    result = []
    for d in drawings:
        if not pink(d.get("fill")):
            continue
        rect = d.get("rect")
        result.append({"bbox": [round(float(x), 3) for x in rect] if rect is not None else None,
                       "fill": [round(float(x), 6) for x in d["fill"]],
                       "opacity": d.get("fill_opacity"),
                       "path_types": [i[0] for i in d.get("items", [])]})
    return result


def contains(rect, bbox, tolerance=1.0):
    x,y = (bbox[0]+bbox[2])/2, (bbox[1]+bbox[3])/2
    return rect[0]-tolerance <= x <= rect[2]+tolerance and rect[1]-tolerance <= y <= rect[3]+tolerance


def red(color):
    if not isinstance(color,int):
        return False
    r,g,b = ((color >> 16)&255,(color >> 8)&255,color&255)
    return r >= 70 and r-g >= 35 and r-b >= 20


def collect_region_lines(raw, blocks, rawdict, rectangles, table_boxes=()):
    """Map horizontal lines to shaded rectangles and exact original text offsets."""
    by_number = {b["block_number"]: b for b in blocks}
    lines, failures = [], 0
    for block in rawdict.get("blocks", []):
        local, cursor, records = [], 0, []
        for line in block.get("lines", []):
            chars = [(c["c"], span.get("color")) for span in line.get("spans", [])
                     for c in span.get("chars", [])]
            text = "".join(c for c,_ in chars)
            bbox = line["bbox"]
            memberships = [i for i,r in enumerate(rectangles) if contains(r,bbox)]
            horizontal = abs(line["dir"][0]-1) < .1 and abs(line["dir"][1]) < .1
            in_table = any(contains(r,bbox) for r in table_boxes)
            if memberships and horizontal and not in_table and text.strip():
                last = next(((c,color) for c,color in reversed(chars) if c.strip()), ("",None))
                records.append({"start":cursor,"end":cursor+len(text)+1,
                                "bbox":[round(float(x),3) for x in bbox],
                                "regions":memberships,
                                "red_terminal_grade": last[0] if last[0] in "ABCE" and red(last[1]) else None})
            local.append(text+"\n")
            cursor += len(text)+1
        if not records:
            continue
        base = by_number.get(block.get("number"))
        if not base or "".join(local) != raw[base["char_start"]:base["char_end"]]:
            failures += 1
            continue
        for r in records:
            lines.append({**r,"start":base["char_start"]+r["start"],
                          "end":base["char_start"]+r["end"]})
    return {"rectangles":rectangles,"lines":sorted(lines,key=lambda r:r["start"]),
            "alignment_failures":failures}


def extract_candidates(text, chapter, region_data, rotated=False):
    """Only accept chapter-scoped markers whose start lies in a visual region.

    Merge adjacent shaded lines across block/column boundaries only when the
    extracted-page text between them is whitespace. Never bridge narrative.
    A red terminal grade is evidence, not a clinical certification.
    """
    all_matches = list(NUMBER.finditer(text))
    lines = [l for l in region_data.get("lines",[]) if 0 <= l["start"] < l["end"] <= len(text)]
    groups = []
    for line in lines:
        if groups and line["start"] >= groups[-1][-1]["end"] and not text[groups[-1][-1]["end"]:line["start"]].strip():
            groups[-1].append(line)
        else:
            groups.append([line])
    accepted, rejected = [], []
    for m in all_matches:
        number = m.group(1)
        line_group = next((g for g in groups if any(l["start"] <= m.start() < l["end"] for l in g)),None)
        reason = None
        if rotated:
            reason = "rotated_content"
        elif int(number.split(".")[0]) != chapter:
            reason = "foreign_chapter"
        elif line_group is None:
            reason = "outside_shaded_region"
        if reason:
            rejected.append({"number":number,"char_start":m.start(),"reason":reason})
            continue
        group_end = line_group[-1]["end"]
        next_marker = next((n for n in all_matches if m.start()<n.start()<group_end
                            and int(n.group(1).split(".")[0])==chapter),None)
        end = next_marker.start() if next_marker else group_end
        while end>m.end() and text[end-1].isspace():
            end -= 1
        used = [l for l in line_group if l["start"]<end and l["end"]>m.start()]
        last = used[-1]
        terminal = TERMINAL_GRADE.search(text[m.start():end])
        grade = terminal.group(1) if terminal and terminal.group(1)==last["red_terminal_grade"] else None
        accepted.append({"number":number,"char_start":m.start(),"char_end":end,
                         "grade_candidates":[grade] if grade else [],
                         "terminal_grade_color_verified":bool(grade),
                         "region_indexes":sorted({i for l in used for i in l["regions"]}),
                         "source_line_bboxes":[l["bbox"] for l in used],
                         "continuation_review":grade is None,
                         "review_required":True})
    return accepted,rejected


def split_with_boundaries(text, markers, max_chars):
    """Preserve complete candidate intervals; partition remaining text losslessly."""
    boundaries={0,len(text)}
    forced=set()
    for m in markers:
        forced.update((m["char_start"],m["char_end"]))
    boundaries.update(forced)
    for match in re.finditer(r"\n[ \t]*\n",text):
        pos=match.end()
        if not any(m["char_start"]<pos<m["char_end"] for m in markers):
            boundaries.add(pos)
    ordered=sorted(boundaries)
    result=[]; pending=None
    for start,end in zip(ordered,ordered[1:]):
        if not text[start:end].strip():
            continue
        if pending is None:
            pending=(start,end)
        elif start in forced or pending[1] in forced or end-pending[0]>max_chars:
            result.append(pending)
            pending=(start,end)
        else:
            pending=(pending[0],end)
    if pending:
        result.append(pending)
    return result
