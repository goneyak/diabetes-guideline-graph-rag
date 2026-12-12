# Docling prose-only experimental corpus

**Research record (2026).** This experiment explored Docling layout assistance. The later intersection filter was not adopted. See the [final V8 decision](v8-primary-extraction-pilot.md) for the retained research baseline.

PR #18 pilot run 47996432369 succeeded on all six pages, total measured
conversion/render time 18.421 seconds including initialization. Artifact
16139891253 was inspected: Docling JSON retains original page numbers,
item refs, bbox provenance and an orig field with enumeration markers.
Chapter 4 p20 References appears as a section header after narrative.
Chapter 14 p2/p3 tables have 8x6 and 9x6 detected grids (rotated orientation)
and reproduce all 14 erroneous dollar glyphs. Chapter 14 p4 separates
14.2/14.3/14.7/14.8 into list items, splits 14.4 and merges 14.5/14.6.
Successful conversion is not clinical accuracy.

Experimental decision at this stage: use Docling for prose block structure, with native V8 extracted-page spans as source text. Exclude
complex table/rotated pages conservatively and ambiguous glyphs, partial
or merged known recommendations, headers and non-prose, unaligned or
duplicate text. Match only whitespace-insensitively (no numeric or
punctuation normalization), preserve exact native substring. Do not
invent list markers: use Docling orig. The V8 bibliography cutoff remains
a conservative candidate, not independently adjudicated gold.

Separate experimental corpus conversion requests 17 documents through
their last candidate body page. Output candidate manifest, raw Docling
JSON and rejection records; report source-span coverage and omissions
per document. This is not an approved dataset, no annotation calls and
no graph changes. The existing full-corpus approval gate remains intact.
Incomplete passages and typography can still evade these checks.
The pilot is CPU-only, no remote inference; Actions minutes and initial
model downloads still apply. Job capped at 25 minutes. The later 50-candidate pilot used V8 rather than the Docling intersection.
