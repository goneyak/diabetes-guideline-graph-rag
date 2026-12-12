# Clinical parser benchmark — observed results

**Research record (2026).** Five-engine execution comparison on a fixed 24-page sample. See the [final V8 decision](v8-primary-extraction-pilot.md) for the retained research baseline.

Run [47988386018](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/47988386018), artifact [16135287611](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/47988386018/artifacts/16135287611). All 120 extractions completed across the 24 risk-enriched pages. Versions are pinned in the benchmark workflow. Timings are from a single CI run.

| Engine | Pages OK | Seconds | Characters |
|---|---:|---:|---:|
| V3 blocks | 24 | 0.084 | 141003 |
| PyMuPDF sorted | 24 | 0.917 | 436977 |
| pypdf | 24 | 1.786 | 141386 |
| pdfplumber | 24 | 5.639 | 132281 |
| PyMuPDF4LLM | 24 | 18.100 | 119900 |

## Visual spot-check of original repository page renderings

The benchmark artifact contains rendered original repository pages. The visual
check below used Chapter 14 PDF pages 2–3, and Chapter 4 PDF page 20.
No claim of a comprehensive 24-page clinical gold evaluation is made.

- Chapter 14 p2 (Table 14.1A): 9 visible greater-than-or-equal signs; p3
  (Table 14.1B): 5. V3, sorted PyMuPDF, pypdf and pdfplumber each output
  14 dollar signs and no greater-than-or-equal signs across both pages.
  PyMuPDF4LLM outputs neither sign: its outputs are only 84 and 95 characters
  (page header/footer), omitting the table body.
- Both pages report PDF page rotation=0 despite visually rotated content.
  pdfplumber detects one table per page, but extracts reversed strings and
  merges separate disease headers (p3 PCOS and obstructive sleep apnea).
  pypdf and V3 retain much of the text without reconstructing table cells.
  Sorted PyMuPDF adds large amounts of layout whitespace.
- Chapter 4 p20: source image contains three columns, with References beginning
  partway down the rightmost column. V3 and pypdf text place the bibliography
  after the body. Sorted PyMuPDF and pdfplumber mix column text; PyMuPDF4LLM
  places bibliography before other body text. A standalone heading is not
  sufficient to determine correct exclusion in arbitrary extracted order.

## Decision at the time of the benchmark

Do not replace the production parser on these results. No candidate passes
the targeted symbol and rotated-table checks. V3 remains a baseline, not an
approved production parser. Investigate font mapping and content direction
before considering correction; never replace all dollar signs globally.
Test rotation-normalized extraction using the same PDF bytes and explicitly
review table headers/cells and comparison symbols. Docling had not yet been tested at this stage. Its subsequent [CPU pilot](docling-prose-candidates.md) and the final V8 decision are documented separately. Full recommendation/reading-order gold metrics remain pending.

The follow-up diagnostics workflow inspects actual text line directions and
font/character occurrences and tests a rotation-normalized single-page copy
without modifying the source PDFs. Its output is diagnostic only, not
clinically approved data. No LLM calls or annotation approval.
