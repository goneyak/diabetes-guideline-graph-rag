# Visual recommendation region candidates (V6)

**Research record (2026).** V6 introduced geometry-based recommendation candidates. The [V7 regression repair](a03-recommendation-regression.md) addresses a targeted omission.

The V3 regex treated decimals and table cross-references as recommendation
IDs and could absorb subsequent narrative until the next numbered marker.
The original repository-rendered Chapter 14 page 4 shows pink recommendation
boxes, some continuing at the top of the next column. Red grade letters are
visible at the ends of completed recommendations. The 14.8 recommendation
continues onto the next page.

V6 used pink filled vector rectangles, horizontal lines with exact raw block
alignment, table-region exclusion, and source-chapter number checks. Candidate
regions can span contiguous extracted text across adjacent boxes only when
no intervening non-whitespace text exists. Red terminal grade letters are
recorded as evidence; incomplete or uncertain candidates are review-flagged.
No cross-page joining is done. Rejected numeric patterns remain in the text
and are logged with reasons. Candidate start/end offsets define hard chunk
boundaries; the original extracted body coverage gate remains active.

The focused CI check uses visually inspected page 4 (14.1–14.8, seven visible
terminal grades, 14.8 incomplete), verifies the narrative does not enter 14.1
or 14.6, and rejects rotated table cross-references and the Chapter 6 7.0
numeric example. Whole-corpus counts are diagnostic, not recall or precision
estimates. Rectangular shading, typography, content-stream order and generic
table detection may differ across pages. This is a style-specific candidate
filter, not a general recommendation detector. All page approvals and
existing glyph/rotation blockers remain in force. No model calls.
