"""Conservative, source-pinned glyph patches and rotated-content detection.

These corrections are specific to visually checked locations in ADA 2025 Ch14.
No inference from the character alone, and no global replacement.
"""
from collections import Counter

SOURCE_SHA256 = "af94b9f093b17c58337b06085ba18261f3d6ae769f1ca1593db3685bdfd4d717"
FONT = "AdvOT8817665d"
# Original repository-rendered pages in benchmark run 47988386018; coordinates
# from rawdict in diagnostic run 47989297744. PDF points, unrotated source.
TARGETS = {
    2: [
        (200.216, 378.457, 207.190, 384.266),
        (200.216, 289.562, 207.190, 295.371),
        (200.217, 205.600, 207.191, 211.410),
        (230.152, 125.778, 237.126, 131.587),
        (329.765, 489.463, 336.739, 495.272),
        (394.503, 473.813, 401.477, 479.622),
        (434.358, 447.620, 441.332, 453.430),
        (454.314, 440.477, 461.288, 446.286),
        (464.235, 459.129, 471.209, 464.938),
    ],
    3: [
        (341.665, 660.900, 348.639, 666.710),
        (406.408, 645.253, 413.382, 651.063),
        (446.263, 619.061, 453.237, 624.870),
        (466.220, 611.917, 473.193, 617.726),
        (476.141, 641.851, 483.115, 647.660),
    ],
}


def analyze_glyphs(raw, blocks, rawdict, source_hash, page_number):
    """Return text, reversible patch ledger, direction counts, review flags.

    A patch is applied only if all expected positions match and every affected
    rawdict block aligns exactly with the original extracted block string.
    If alignment is ambiguous, the entire page remains unmodified.
    """
    counts = Counter()
    flags = []
    patches = []
    observed = []
    locations = {b["block_number"]: b for b in blocks}
    targets = TARGETS.get(page_number, []) if source_hash == SOURCE_SHA256 else []
    for block in rawdict.get("blocks", []):
        chars = []
        candidates = []
        for line in block.get("lines", []):
            direction = tuple(round(x, 3) for x in line["dir"])
            for span in line["spans"]:
                for ch in span["chars"]:
                    value = ch["c"]
                    counts[direction] += len(value)
                    if value == "$" and span["font"] == FONT:
                        bbox = tuple(ch["bbox"])
                        match = [i for i, t in enumerate(targets)
                                 if all(abs(x-y) <= .02 for x,y in zip(t,bbox))]
                        observed.append((block.get("number"), match))
                        if len(match) == 1:
                            candidates.append((len(chars), match[0], bbox))
                    chars.extend(value)
            chars.append("\n")
        if not candidates:
            continue
        b = locations.get(block.get("number"))
        if not b or "".join(chars) != raw[b["char_start"]:b["char_end"]]:
            flags.append("glyph_alignment_unresolved")
            continue
        for offset, target_index, bbox in candidates:
            pos = b["char_start"] + offset
            if raw[pos:pos+1] != "$":
                flags.append("glyph_alignment_unresolved")
                continue
            patches.append({"offset": pos, "before": "$", "after": "≥",
                            "font": FONT, "bbox": [round(x,3) for x in bbox],
                            "target_index": target_index,
                            "document_sha256": source_hash, "page": page_number,
                            "basis": "visually_checked_repository_render"})
    if targets:
        if (len(patches) != len(targets)
                or {p["target_index"] for p in patches} != set(range(len(targets)))
                or len({p["offset"] for p in patches}) != len(targets)
                or "glyph_alignment_unresolved" in flags):
            flags.append("glyph_alignment_unresolved")
            patches = []
    if len(observed) != len(patches):
        flags.append("unresolved_special_font_dollar")
    total = sum(counts.values())
    vertical = sum(n for (x,y),n in counts.items() if abs(y) > .9 and abs(x) < .1)
    if total and vertical / total > .5:
        flags.append("rotated_content_unresolved")
    output = list(raw)
    for patch in patches:
        output[patch["offset"]] = patch["after"]
    if patches:
        flags.append("source_pinned_glyph_corrections_review")
    return {"text": "".join(output), "glyph_corrections": sorted(patches, key=lambda p:p["offset"]),
            "direction_counts": [{"direction": list(d), "characters": n}
                                 for d,n in sorted(counts.items())],
            "review_flags": sorted(set(flags))}
