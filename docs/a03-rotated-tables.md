# Source-pinned rotated table reconstruction (V5)

**Research record (2026).** Targeted reconstruction of two rotated tables, not a generic table extraction algorithm. See the [final V8 decision](v8-primary-extraction-pilot.md) for the retained research baseline.

PR #12 confirmed 14/14 source-pinned glyph substitutions in Chapter 14 pages
2–3. Real corpus review summary flagged seven rotated-content pages and 85
pages with unresolved special-font dollars; those counts may overlap.

The upright images from run 47989297744 were used to calibrate row and column
boundaries for Table 14.1A and 14.1B. The original PDFs are unchanged.
We map raw character coordinates into a 90-degree upright frame and assign
character centers to a single caption, header, field cell, or footnote
region. Baseline grouping and horizontal order produce candidate cell strings.
A verified prior glyph ledger is applied only at matching coordinates.
Each cell retains a source bbox, line-level source bounds, character counts,
and correction offsets. The original flat extraction and generic table
candidates are preserved independently.

Scope: exact source SHA-256, exact pages 2 and 3, expected geometry. Grid
validation checks disease headers, six field labels, nonempty body cells,
caption and footnote presence, and correction accounting. CI also checks
that the sleep-apnea and PCOS reference cells are distinct. The 7 x 6 and
8 x 6 grids give 90 candidate disease-field cells. These checks do not prove
all cell transcriptions or clinical relationships are correct. No generic
rotated-table algorithm or annotation integration is claimed.

This change advanced the parser to a03-v5. Regeneration uses a fresh output directory. The
candidate is included in layout and manifest metadata, covered by the
existing review packet hashes. It is not injected into annotation text or
the deployed graph. The rotated-content hard blocker remains in force even
when targeted checks pass. Remaining rotated pages, unknown glyph mappings,
and all clinical cell approvals must be resolved separately. No LLM calls.
