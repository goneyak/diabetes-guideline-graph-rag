# A03-17 source-pinned glyph integrity

PR #11 diagnostic run 47989297744: 14 visually identified greater-than-or-equal
glyphs in Chapter 14 p2–3 were extracted as dollar signs, all from
AdvOT8817665d. The page rotation field was zero while the predominant line
direction was vertical. The 90-degree trial improved text orientation but did
not establish cell/header accuracy, nor fix the glyphs.

This change pins exactly those 14 coordinates to the original document SHA-256,
page, font and original character. All expected matches must align to the exact
rawdict/block string before any patch on that page is applied. Other documents,
fonts, dollar signs and unverified locations are not automatically changed.
A one-character replacement preserves page offsets. Layout JSON retains raw_text
and corrected text plus a reversible ledger; the manifest and chunk structure
also preserve correction records. Table cells remain the original candidate
extraction (not corrected and not approved).

The pipeline version advances to a03-v4; regenerate into a new directory.
The extracted_page_text offset basis refers to the corrected text view with
a one-to-one mapping back to raw_text. Corpus CI asserts the exact 9+5
substitutions. This is a local repair, not a general font decoding algorithm.
Unknown special-font dollar occurrences, unresolved alignment, and pages with
majority vertical text block production annotation even with accepted review
rows. Fix or explicitly design a validated table reconstruction path before
lifting that block. No PDF bytes, historical artifacts, or deployed graph change.
