# Offline research annotation workbench

**Research record (2026).** Offline review interface for the frozen pilot packet; the bundled source-page artifact is not distributed with this public edition.

With authorized access to the historical Actions artifact, open `ada-review.html` in a local browser. This is
a standalone HTML file with actual original PDF page images (40 pages), exact
50 frozen source chunks, their preceding/following native context and quality
flags. It requires no server, external calls or model inference. No prediction
pre-labels: independent human gold labels only.

For each chunk compare the original PDF and extracted text. Set three quality
judgments and ACCEPT only if all PASS; otherwise REJECT with specific notes.
Enter reviewer identity. Check adjacent original PDF pages separately when
needed. For accepted chunks select text within the read-only textarea,
choose an entity type and add the mention. Review all mentions and explicitly
mark gold COMPLETE with reviewer. Save draft JSON before closing; there is no
automatic persistence or cloud upload. Reopen the same workbench and load the
draft to continue. Export CSV and Gold JSON once complete. Original evidence
fields are fixed; the existing Python review gate independently verifies every
row and span. The UI is an aid, not the authority for release.

The original corpus-dependent CI generated the workbench from the immutable V8 packet and original
PDF bytes; tests JSON escaping, image completeness, line endings and JS syntax.
No browser interaction test or clinical assessment is implied by CI.
All decisions initially pending, all gold labels empty. The workbench does
not modify the full-corpus or subset gate. Source text selection offsets use
Unicode code points rather than UTF-16 indices. No commercial model costs.
Do not publish the bundled source pages; use locally for this research review.
