# Clinical parser benchmark protocol

**Research record (2026).** Protocol used for the [five-engine benchmark](a03-parser-benchmark-results.md), not a new evaluation commitment.

Fixed 24-page, risk-enriched sample of the 2025 ADA corpus. Selection based on
observed defects and review flags, plus three control pages. Not representative
of the full population. All engines receive the same original repository PDF
and page number; SHA-256 recorded. V3 block extraction is the reference engine,
not ground truth. Compare PyMuPDF sorted text, pdfplumber, pypdf and
PyMuPDF4LLM. Docling was evaluated in a separate [CPU pilot](docling-prose-candidates.md) because its dependencies and model downloads required a controlled environment.

The workflow produces original page renderings and per-engine raw outputs,
versions, extraction status, timings and diagnostic symbol counts. These are
not accuracy metrics. Human visual adjudication of defined targets is required
before scoring symbol/numeric preservation, recommendation boundaries, table
headers/cells, reading order or bibliography. Do not select a winner from raw
character count. No existing dataset is changed and no LLM is invoked.

Ground-truth scoring protocol: define the exact visible target per page before
examining candidate outputs; record page, region, transcription or expected
structure, and review status. Score only adjudicated targets, report numerator
and denominator and mark unscored targets separately. Compare tables as
header-cell relationships, not text occurrence alone. Use a separate holdout
sample for any subsequent tuned parser. No clinical page approvals.
