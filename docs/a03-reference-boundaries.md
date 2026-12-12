# Bibliography boundary detection (V8)

**Research record (2026).** V8 retained conservative bibliography boundary candidates and source offsets.

V7 main CI passed (47992304953). Inspection of the actual V7 artifact
16137334128 showed three standalone References matches in Chapter 4:
PDF p8 offset 227, p9 offset 4016, and p20 offset 4613. The first two
blocks are wholly inside the detected Table 4.3 regions; neither starts
a sequential bibliography. The third starts immediately with reference 1
and is followed by reference 2, in the latter half of the document.
The original repository-rendered p20 in benchmark run 47988386018
also places the bibliography after the clinical narrative.

V8 classifies table-contained headings without immediate entry 1 as
table-header candidates. Other conflicting headings remain ambiguous.
A unique late heading with immediate entry 1 and initial sequential
entries 1 and 2 is a bibliography-boundary candidate. No content is
removed for ambiguous or multiple remaining headings. For every heading
store exact offsets, source block bbox, detected table IDs, initial
entry numbers and classification. The full layout retains the original
text, including the excluded bibliography. Review packet generation
recomputes the boundary and checks the recorded evidence and cutoff.

The original corpus regression required the exact 16 previous boundary offsets to stay unchanged,
and Chapter 4 to start exclusion at p20 offset 4613, excluding 67,078
characters while preserving all earlier pages, including table headers.
The 16 baseline offsets are regression fixtures, not independently
adjudicated gold labels. The source-pinned recommendation, glyph and
rotated-table tests and extracted-body coverage checks remain active.
No page approval or LLM invocation. Content-stream reading order may
still misplace text; all exclusion pages require visual review.
