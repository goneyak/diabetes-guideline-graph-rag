# A03: clinical document layout preparation (v3)

Use a fresh output directory. Install the pinned PyMuPDF version used by CI:

    python -m pip install pymupdf==1.26.5
    python packages/lambda/src/guideline_ingestion.py prepare --output-dir /tmp/gpai-layout-audit
    python packages/lambda/tests/report_layout_corpus.py /tmp/gpai-layout-audit

The manifest keeps page-bounded exact extracted text offsets, candidate recommendation
numbers and trailing grade letters, PDF block bounding boxes, candidate table rows
and headers, and neighboring chunk links at page boundaries. The layout directory
retains extracted page text and table cells, including candidate reference pages.
The graph builder keeps chunk structure metadata. Table cells are not injected
into clinical prompts or treated as validated claims.

The original PDF content-stream block order is retained, not claimed to be correct
visual column order. The parser does not infer cross-page clinical meaning; links
are review/navigation hints, not joined claims. Tables and recommendation grades
are heuristic candidates; verify against rendered original pages. The reference
cutoff requires a unique heading in the latter half of a document plus at least
two numbered bibliography lines nearby. It may still be wrong; uncertain boundaries
are not removed. Review candidate exclusions and all layout flags.

Annotation is blocked for v3 layout manifests until explicit human review; the
error prints the SHA-256 for the current manifest. After independently approving
the layout (or correcting the parser and regenerating), use the existing annotate
command with --reviewed-manifest-sha256 HASH. This is an explicit review gate,
not an automated quality certification. No paid API is invoked by CI.
A03-04/05 remain partial until clinical layout review is completed.
