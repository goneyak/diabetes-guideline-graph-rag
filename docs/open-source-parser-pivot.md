# Open-source parsing pivot

Decision: use open-source CPU-capable parsing; do not call paid LLM APIs.
V8 main (575b9c3) remains the comparison baseline. PR #17 failed CI and
is intentionally not a dependency of this experiment. Existing provenance,
source hashes, annotation gates and graph safety work are retained.

This pilot uses Docling 2.148.0 with the standard layout/table pipeline,
CPU only, two threads, OCR off and remote services disabled. Initial model
weights/dependency downloads require internet; document conversion is local
to the CI runner. No external inference service is used. The standard
GitHub-hosted runner can consume repository Actions minutes, depending on
the account quota. The job is capped at 20 minutes and six pages.

The six pages come from the previous fixed benchmark, not an independent
holdout. The script exports original page renderings, native extracted text,
Docling Markdown and full structured JSON, input SHA-256, dependency
versions, status, runtime and descriptive symbol/table counts.
Counts are NOT accuracy or clinical approval. Inspect actual output,
especially the 14 known comparison glyphs, rotated disease headers,
the eight recommendation IDs and seven grades, and the Chapter 4
bibliography boundary before selecting the parser.

If the pilot is adequate, run an independent small holdout and integrate
one parser rather than maintaining many page-specific patches. Uncertain
tables or fragments may be excluded from the experimental graph with
explicit coverage accounting. Do not knowingly alter clinical numbers,
units, negation or qualifiers. Keep the existing full-corpus annotation
gate unchanged until a separately reviewed subset release path is designed.
No annotation or graph changes in this PR. OCR is deferred unless the native
text pilot shows it is necessary. No full-corpus run or quality guarantee.

Official references:
- https://docling-project.github.io/docling/usage/advanced_options/
- https://pypi.org/project/docling/2.148.0/
