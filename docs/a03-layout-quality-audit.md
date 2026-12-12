# Clinical layout quality audit (V3)

**Research record (2026).** Baseline defect discovery, December 8, 2026. The targeted repairs are documented separately. See the [final V8 decision](v8-primary-extraction-pilot.md) for the retained research baseline.

Date: 2026-12-08. Audit target: PR #8 CI artifact 16135059317, run
47987179291. Manifest canonical SHA-256:
2ab2cd812fe553bdc150aa2436fa384bc945194291111694dda976b2e529aebd.

Inputs: manifest.json (983 chunks), 17 layout JSON files, page_review.csv,
review_packet.json. All extracted artifacts were inspected programmatically.
Representative Chapter 14 pages 2–4 were compared with the published 2025
article and a public copy's rendered pages. The repository PDF bytes were not
independently rendered or compared byte-for-byte to that public copy in this
audit. This is defect discovery, not page approval or a representative estimate
of clinical error rate.

## Quantitative observations

- 17 files, 323 pages, 983 candidate chunks.
- 661 recommendation candidates; 81 have a numeric prefix other than the
  source chapter number. This is a screening signal, not 81 adjudicated false
  positives. 123 have no grade candidate; 18 have multiple grade candidates.
- 50 chunks under 100 characters; 21 over 5000 characters; maximum 6998.
- 65 table candidates. Of 16 caption-without-table flags, some are ordinary
  narrative table references, so 16 is not a confirmed missing-table count.
- Chapter 4 has three standalone References matches (PDF pages 8, 9, 20);
  pages 8 and 9 contain table headers. Pages 21–27 retain 20 chunks totaling
  64,103 text characters; no reference exclusion was applied in this chapter.

## Confirmed representative failures

| ID | Source (PDF page, 1-based) | Observation | Consequence |
|---|---|---|---|
| A03-15 | dc25s006.pdf p2 | Numeric table value 7.0 (5.5–8.5) emitted as a recommendation ID | False clinical recommendation candidate |
| A03-15 | dc25s014.pdf p1–3 | 14.1B narrative table reference and 14.29 / 14.43 etc. table cross-references emitted as recommendation candidates | False boundaries and fragmented tables |
| A03-04/15 | dc25s014.pdf p4 (S286) | 14.1 candidate chunk 1779 chars; its grade B ends near character 313; unrelated narrative begins at 316 and persists until the next recommendation | Recommendation/explanation conflation |
| A03-16 | dc25s014.pdf p2–3 (S284–S285) | Full-page rotated tables 14.1A and 14.1B; detected header for 14.1B combines PCOS and obstructive sleep apnea | Header/cell association not reliable |
| A03-17 | dc25s014.pdf p2 (S284) | Published comparison symbol greater-than-or-equal-to is rendered as dollar sign in extracted text (e.g. puberty or $11 years old) | Threshold semantics corruption |
| A03-18 | dc25s004.pdf p8,9,20 | Table column headers References mistaken for bibliography boundary candidates | Entire bibliography retained |

Published cross-checks:
- https://diabetesjournals.org/care/article-pdf/48/Supplement_1/S283/791491/dc25s014.pdf
- https://sentucuman.com.ar/docs/14ADA2025.pdf (rendered pages 2–4)
- https://diabetesjournals.org/care/article-pdf/48/Supplement_1/S59/791510/dc25s004.pdf

## Remediation plan at the time of the audit

1. Extract page spans with font, direction and coordinates; distinguish body,
   recommendation boxes, tables and margin artifacts. Compare extracted glyphs
   against actual rendered source; flag ambiguous values, do not replace
   every dollar sign.
2. Use chapter-specific recommendation identifiers with visual block evidence,
   not decimal regex alone. Separate grade and narrative boundaries.
3. Handle rotated tables separately. Preserve disease/header/row/cell and
   footnote identity. Quarantine unverified table evidence from annotation;
   do not silently discard it.
4. Detect bibliography only after ruling out table-header matches; retain
   evidence for cutoffs and independently review all 17 documents.
5. Re-run no-LLM corpus CI; adjudicate representative examples and regression
   fixtures, then review every page before approval. Report measured error
   rates only after a defined labeled sample.
6. Pilot annotation only after reviewed evidence exists; no paid call yet.

The 983 V3 candidates were a diagnostic corpus. Later parser changes do not replace the source-review requirement.
