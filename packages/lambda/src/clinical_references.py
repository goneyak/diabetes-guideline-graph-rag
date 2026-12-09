"""Conservative bibliography boundary candidates, with explicit table evidence."""
import re

REFERENCE = re.compile(r"(?im)^[ \t]*references[ \t]*$")
ENTRY = re.compile(r"(?m)^[ \t]*(\d{1,3})\.[ \t]+\S")
FIRST_ENTRY = re.compile(r"\s*1\.[ \t]+\S")


def enclosing_table(block, tables):
    if not block or not block.get("bbox"):
        return []
    a = block["bbox"]
    matches = []
    for table in tables:
        b = table.get("bbox")
        if not b or table.get("row_count",0)<2 or table.get("col_count",0)<2:
            continue
        if (b[0]-.5<=a[0] and b[1]-.5<=a[1]
                and a[2]<=b[2]+.5 and a[3]<=b[3]+.5):
            matches.append(table["table_index"])
    return sorted(matches)


def analyze_reference_boundary(pages):
    """Exclude only one supported late-document heading; leave conflicts untouched.

    A heading inside a detected multi-row table is classified as a table header
    only if it lacks immediate bibliography evidence. Ambiguous candidates are
    not silently discarded. Offsets refer to the unmodified extracted-page view.
    """
    evidence = []
    for i, page in enumerate(pages):
        raw = page["text"]
        for match in REFERENCE.finditer(raw):
            block = next((b for b in page.get("blocks",[])
                          if b["char_start"]<=match.start()<b["char_end"]),None)
            table_indexes = enclosing_table(block,page.get("tables",[]))
            following = raw[match.end():] + "\n" + (
                pages[i+1]["text"] if i+1<len(pages) else "")
            numbers = [int(m.group(1)) for m in ENTRY.finditer(following[:4000])]
            immediate = bool(FIRST_ENTRY.match(following))
            sequential = numbers[:2]==[1,2]
            late = i>=len(pages)//2
            if table_indexes and not immediate:
                classification="table_header_candidate"
            elif table_indexes:
                classification="ambiguous_table_and_bibliography"
            elif late and immediate and sequential:
                classification="bibliography_candidate"
            else:
                classification="ambiguous_heading"
            evidence.append({"page":i+1,"char_start":match.start(),
                "char_end":match.end(),"source_block_bbox":block.get("bbox") if block else None,
                "table_indexes":table_indexes,"immediate_entry_one":immediate,
                "initial_entry_numbers":numbers[:3],"late_document":late,
                "classification":classification})
    remaining=[e for e in evidence if e["classification"]!="table_header_candidate"]
    if not evidence:
        return None,"reference_heading_not_detected",evidence
    if len(remaining)>1:
        return None,"multiple_reference_heading_candidates",evidence
    if len(remaining)!=1 or remaining[0]["classification"]!="bibliography_candidate":
        return None,"ambiguous_reference_boundary",evidence
    e=remaining[0]
    return (e["page"]-1,e["char_start"]),"reference_boundary_candidate_review",evidence


def reference_boundary(pages):
    boundary,status,_=analyze_reference_boundary(pages)
    return boundary,status
