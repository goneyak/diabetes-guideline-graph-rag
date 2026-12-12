# Decision: V8 primary, Docling optional

**Final parser research decision (2026).** V8 is retained as the native extraction baseline; Docling artifacts are optional review aids. This does not promote the pilot into the runtime graph.

Retain PyMuPDF V8 as the primary native-text baseline. Retain all 936 chunks
and existing provenance; optional Docling artifacts are layout review aids,
not a filter or a release requirement. PR #20's replay succeeded but its
unit suite failed and its intersection-based subset retains only 34.23%
of native body characters. Do not merge that approach. No new custom parser
refinements are required for this limited research pilot.

The experiment froze a 50-chunk sample using the actual immutable V8
manifest from run 47993025164. Canonical manifest digest, PDF hashes,
layout identity and selected source spans are checked. Exclude pages
with unresolved glyph/rotation/table flags, chunks containing dollar
glyphs, oversized and short fragments, and incomplete known recommendations
from the sample ONLY. There are 420 eligible candidates, not approved data.
Sample by chapter round-robin, deterministic SHA-based ordering,
25 recommendation-containing chunks and 25 prose chunks, across 16 chapters
and 40 pages, 66,968 characters. Chapter 11 has no eligible candidate.
This is a targeted engineering sample, not representative validation.
Multiple exclusion reasons can overlap. V8 extraction is not clinical gold.

The artifact contains exact selected chunks, provenance and source context,
a review CSV with all decisions pending, and summary. No annotation or graph
promotion. Full-corpus review gate remains unchanged. The later [subset review gate](pilot-review-gate.md) verifies reviewer decisions and source integrity before extraction. The [mention baseline](clinical-mention-baseline.md) retains the evaluation design; further experimentation is deferred.
No paid APIs. Artifact replay requires Actions retention.
