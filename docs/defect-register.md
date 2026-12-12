# GP AI defect register

**Historical engineering audit log.** Entries preserve the findings and acceptance criteria at the time of their respective audits. For the current implementation and tested scope, see [architecture](architecture.md) and [verification](verification.md). Future research items are not commitments of the current portfolio.

Original audit: 2026-12-08. Public-edition update: 2026-12-12. Baseline: [2ccc00a](https://github.com/goneyak/graph-rag-llm-diabetes/tree/2ccc00a6b2f3a0939484adaf0a2ed7b285b3b152). Preserve archive/pre-audit-2026. PR #1 merged as 72eb8bb; merging does not imply validation. This register records the known A01–A03 findings and later engineering follow-up. Original-repository links require access to the private archive.

## Status and severity

- OPEN: observed defect, no accepted fix.
- PARTIAL: some mitigation implemented; acceptance criteria outstanding.
- IMPLEMENTED: candidate fix exists; tests or real-data verification outstanding.
- TESTED: relevant regression tests passed; integration/data checks remain.
- CLOSED: acceptance criteria met with linked test and data evidence; justified N/A allowed only for historical experiments.
- P0: clinical safety, material data loss or reproducibility blocker; P1: material quality/architecture; P2: documentation/experimental hygiene. Priorities are provisional engineering judgments, not clinical risk certifications.

For any future maintenance, reference defect IDs, record tests, and distinguish resolved issues from deferred research. Never replace the archived baseline or promote regenerated clinical data without review.

## Register

| ID | Priority | Evidence / defect | Status | Acceptance criteria |
|---|---|---|---|---|
| A01-01 | P1 | chat_handler.py: retrieval uses in-memory GRAPH_DATA; Neptune is a separate loading path | OPEN | Trace deployed request path; decide architecture; align docs and integration tests |
| A01-02 | P0 | Neptune graph_processor_handler expects label/properties while builder exports type/flat attributes; legacy Gremlin exporter does not preserve v2 schema | OPEN (v2 loading blocked) | Validate idempotent Neptune adapter, typed properties, edge IDs and evidence round-trip before enabling v2 |
| A02-01 | P0 | Drug ingestion: independently confirmed 28 omitted BoxedWarning records | TESTED (PR #3; CI 47959610178, 47959600659) | Independently recount input records; preserve all warning records and verify export/retrieval |
| A02-02 | P0 | Independently confirmed 2 omitted Ingredient records | TESTED (PR #3; CI 47959610178, 47959600659) | Recount, map ingredients and verify graph/export |
| A02-03 | P0 | unified_graph_builder.py: co-occurrence plus type rules imply TREATS/CAUSES/etc. without relation-level evidence | TESTED (PR #4; CI 47960050507) | Separate mentions/co-occurrence from verified claims; test negation, contraindications and context |
| A02-04 | P0 | DiGraph allows one edge per ordered pair; distinct relations may overwrite | TESTED (PR #5; CI 47974939424) | Preserve distinct relation identities through graph, serialization and runtime |
| A02-05 | P0 | source_chunk attribute may lose multiple evidence occurrences | TESTED (PR #5; CI 47974939424) | Preserve all source IDs and evidence; round-trip duplicate relation test |
| A02-06 | P0 | Legacy lexical IDs strip punctuation and truncate at 50 characters; distinct same-type entities can collapse | TESTED (PR #6; CI 47985867913) | Full-length type-scoped identities, preserve forms/categories, test punctuation/units and corpus collisions |
| A02-07 | P1 | Runtime exact lowercase first-hit matching lacks typed aliases and can discard matching nodes | TESTED (PR #6; CI 47985867913) | Explicit type-scoped query aliases, all matches retained, clinically reviewed retrieval evaluation |
| A03-01 | P0 | Notebook cells 10–12 concatenate pages and lose location | TESTED (PR #7; CI 47986556516) | Verify extracted-page offsets and all 17 actual PDFs; downstream provenance propagation |
| A03-02 | P1 | Notebook cell 11 lowercases entire text | IMPLEMENTED (PR #1) | Verify case-preserving extraction on real corpus |
| A03-03 | P1 | Notebook cells 10, 13–14 unsorted glob and index-based IDs; first-match lookup can misattribute duplicate chunks | IMPLEMENTED (PR #1) | Repeat preparation; compare stable IDs and duplicate-text attribution |
| A03-04 | P0 | Notebook cell 12 fixed two-sentence segmentation loses clinical context | PARTIAL (PR #7; corpus CI passed, clinical review pending) | Recommendation/table-aware extraction; validate cross-page conditions, grades and exceptions |
| A03-05 | P0 | Notebook includes references; chunks 881 and 911 demonstrate bibliographic content | PARTIAL (PR #1, #7 candidate) | Verify references boundaries and false exclusions in all chapters |
| A03-15 | P0 | Actual v3 output: numeric values and table cross-references detected as recommendation numbers; 81/661 candidates have a foreign chapter prefix | PARTIAL (PR #14: visual regions and chapter scope) | Validate against recommendation boxes, chapter-aware IDs and source-based gold examples; report precision/recall |
| A03-16 | P0 | Actual v3 output: rotated Table 14.1B merges separate disease headers; recommendation table rows become narrative chunks | PARTIAL (PR #12: detect and block rotated content) | Rotation-aware table extraction, preserve header-cell-footnote associations; compare against original table images |
| A03-17 | P0 | Actual v3 output: Chapter 14 page 2 glyph substitution: >= glyph rendered in published PDF becomes dollar sign in extracted text | PARTIAL (PR #12: source-pinned corrections) | Verify symbol mapping against rendered source and preserve comparisons, units and doses; never globally substitute dollar signs |
| A03-18 | P0 | Actual v3 output: Chapter 4 table References headers cause rejection of valid bibliography boundary at page 20 | PARTIAL (PR #16: geometry and sequential-entry detection) | Distinguish table headers and bibliography; preserve all clinical body text, review cutoff on every chapter |
| A03-06 | P0 | 911 tracked guideline JSON files, all named dc25s005; indices 0–911 except 850; notebook saved 6,823 raw chunks | PARTIAL (PR #7; 17 PDFs/323 pages/983 candidate chunks) | Verify chapter and page coverage; regenerate approved dataset and graph; do not equate file count with clinical coverage |
| A03-07 | P0 | Cell 14 saved logs 881–911 then JSONDecodeError stopped batch | IMPLEMENTED (PR #1) | Regression test failure isolation and resume; full annotation status with no unreviewed failures |
| A03-08 | P1 | Cell 13 uses user-query intent prompt on evidence text | IMPLEMENTED (PR #1) | Evaluate document classification against independently labeled evidence |
| A03-09 | P0 | Chunk 0 publication year as Duration; 881 study method as clinical exam; 911 disease as manifestation | PARTIAL (PR #1, #6 candidate) | Clinically reviewed labeled set and error metrics; surface-form match alone is insufficient |
| A03-10 | P2 | Four extraction calls per chunk in legacy notebook | IMPLEMENTED (PR #1) | Measure cost/quality of consolidated extraction on representative sample |
| A03-11 | P2 | Cell 15 empty/empty Jaccard returns 1, creating spurious similarity | OPEN (historical) | Fix if reused; otherwise document exclusion from supported runtime and retain original for audit |
| A03-12 | P2 | Cells 15–18 two-node graph, dummy GCN target 0.5, TF-IDF demo NameError | PARTIAL (PR #1) | Clearly separate research experiments from supported build; no unsupported clinical performance claims |
| A03-13 | P0 | PR #1 CI run 47956299269 failed before tests: Python 3.9 unavailable on Ubuntu 26.04 | CLOSED (PR #2; CI runs 47956806250, 47956800494) | Supported pinned runner/Python and successful unit tests; legacy 3.9 compatibility not established by 3.12 CI |
| A03-14 | P0 | New ingestion output not integrated; legacy builder drops new provenance fields | PARTIAL (PR #5 candidate) | Verify manifest and annotation completeness, graph schema round-trip, isolated output and retrieval tests |
| X-01 | P1 | Prior reports describe 957 vs 911 chunks and differing graph sizes; report counts not independently reproduced | OPEN | Rebuild from pinned inputs, explain differences and reconcile reports |
| X-02 | P0 | Original 80-question benchmark: reported 65% accuracy | HISTORICAL / DEFERRED | Preserve the original result; any new evaluation requires a separately defined benchmark and protocol |

## Original remediation sequence

1. Restore CI; record actual test results.
2. Audit graph builder at baseline; fix A02-01/02 independently with regressions.
3. Fix A02-03/04/05 and check serialization/runtime compatibility.
4. Validate ingestion layout/clinical semantics, regenerate in isolated output, integrate provenance.
5. Audit retrieval and architecture; reconcile independent evaluation and documentation.

## Evidence links

- [PR #1](https://github.com/goneyak/graph-rag-llm-diabetes/pull/1)
- [Failed CI run](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/47956299269)
- [Legacy notebook](https://github.com/goneyak/graph-rag-llm-diabetes/blob/2ccc00a6b2f3a0939484adaf0a2ed7b285b3b152/packages/lambda/notebooks/Med_Knowledge_Graph.ipynb)
- [Legacy graph builder](https://github.com/goneyak/graph-rag-llm-diabetes/blob/2ccc00a6b2f3a0939484adaf0a2ed7b285b3b152/packages/lambda/src/unified_graph_builder.py)
- [Legacy guideline JSON](https://github.com/goneyak/graph-rag-llm-diabetes/tree/2ccc00a6b2f3a0939484adaf0a2ed7b285b3b152/datasets/chunks/diabetes_care)
- [New ingestion design](a03-guideline-ingestion.md)

Prior-session counts and architecture observations must be rechecked before closure. A03-13 is closed for the Python 3.12 CI environment; other defects remain open for validation. PR #3 adds a full 57-drug / 484-record source-to-export regression. Runtime retrieval and clinical validation remain pending.

PR #4 removes all type-inferred guideline predicates, retains co-mentions through structural links, and filters unsupported legacy edges from chat/local graph views. Chat uses full stored source excerpts and abstains when none are available. This is a conservative containment fix, not a validated clinical relation extractor. Clinical answer quality, label retrieval, layout/provenance and downstream Neptune/frontend paths still require verification.

PR #5 adds versioned MultiDiGraph storage, stable directed-triple IDs, evidence deduplication, source/page provenance, strict chunk-file loading and non-overwriting JSON export. New ingestion manifests and clinical evidence are not yet verified for completeness. Neptune v2 import/export is blocked until adapter validation (A01-02). Entity normalization collisions within a type remain for the next audit. No historical graph was replaced.

PR #6 adds versioned full-length lexical identity, preserves original forms/categories, and introduces bounded disease query aliases without semantic merging. New annotation validation checks complete surface spans and rejects narrow known category errors. Legacy mentions are retained with review flags; flagged-only mentions are not new-graph retrieval anchors. These are conservative heuristics, not ontology mapping or a clinical adjudication process. Identity IDs change on regeneration; old graph artifacts are not migrated. Clinical semantic quality and drug-label retrieval remain pending.

PR #7 introduces PyMuPDF layout block extraction, candidate recommendation/grade boundaries, candidate table rows, conservative reference boundary detection, cross-page neighbor pointers, and a manifest-hash review gate before annotation. Actual reading order, table cells, clinical continuation and references require manual review; no automatic claim of clinical-grade parsing. Corpus CI runs without LLM or data promotion.

PR #7 corpus CI observed 17 PDFs, 323 pages, 983 candidate chunks, 661 recommendation candidates, 65 table candidates, 727557 excluded reference characters and no empty pages. 318 pages flagged for multi-column review; 16 pages have table captions without detected tables. These counts do not certify clinical coverage. PR #8 generates a hash-bound page review packet, checks exact extracted-body coverage and requires explicit per-page acceptance before annotation. No annotation or clinical approval was performed.

PR #8 actual corpus and review-packet CI passed ([run](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/47987179291)). Audit of artifact 16135059317 (manifest SHA-256 2ab2cd812fe553bdc150aa2436fa384bc945194291111694dda976b2e529aebd) confirmed A03-15 through A03-18; see [clinical layout audit](a03-layout-quality-audit.md). Page approvals remain pending. No model or graph promotion.

PR #11 diagnostic CI (47989297744) found all 14 target glyphs in AdvOT8817665d and dominant vertical line directions on Chapter 14 pp2–3. PR #12 applies location- and SHA-pinned one-character repairs only if every target aligns exactly to the extracted block. Original extracted text, repair ledger and direction counts are preserved. Rotated/unresolved glyph pages block full annotation; table structure remains unresolved. No approved regeneration or graph promotion.

PR #13 adds source-SHA-pinned visual grid reconstruction candidates for Chapter 14 pp2–3 (7 and 8 disease columns, six fields each). Original raw text, existing glyph ledger and original generic table outputs remain preserved. The existing rotated-content blocker remains active, as candidate grids are not clinically approved. Other rotated pages and unresolved special-font dollar occurrences remain open.

PR #13 corpus checks (47990939610) verified 42+48 nonempty candidate cells, 15 disease headers, 12 field labels and 14 glyph patches; no full clinical cell adjudication. PR #14 uses filled pink vector rectangles, exact source-line offsets, chapter scoping and red terminal grade evidence to constrain recommendation candidates. Rejected numeric markers stay in page text and are logged, and candidate intervals cannot consume intervening narrative. Incomplete recommendations remain flagged; recall and cross-page clinical reconstruction still require gold evaluation.

PR #14 actual corpus CI failed (47991597613): target Chapter 14 p4 accepted only 14.1–14.4 of the eight visible IDs, and 14.4 terminal grade was missed. Inspection of artifact 16137213397 against the source rendering shows two shaded third-column boxes missing from detected rectangles. V6 corpus 445 candidates (not a quality gain). PR #15 supplements only the two visually checked rectangles on the exact source hash/page, retains pink drawing diagnostics, and reruns the unchanged real-corpus gold check. General region recall and exact vector path cause remain unresolved. No annotation approval or model calls.

PR #15 main CI (47992304953) passed the unchanged 8-ID/7-grade target and all prior regression checks. V7: 957 chunks, 449 recommendation candidates, 190 rejected numeric candidates. PR #16 classifies table-contained References headings without immediate entry 1 separately, requires a single late-document heading with immediate entry 1 and sequential entries 1–2, and stores heading evidence plus recomputed cutoff checks. Chapter 4 p20 offset 4613 is the targeted correction. All 16 previous cutoff offsets must remain unchanged. Candidate exclusion is not clinical adjudication; full page review remains mandatory.

PR #17 reading-order changes were reverted as a complete change set after the failed unit/corpus checks and accidental merge. The stable V8 parser is retained as the native provenance baseline for the local Docling experimental prose corpus. PR #18 pilot succeeded; the later Docling intersection was not adopted. See the [final V8 decision](v8-primary-extraction-pilot.md). Original git history and archive are preserved.

## Existing runtime API audit

| ID | Priority | Defect | Candidate fix |
|---|---|---|---|
| A04-01 | P0 | Static PDF route accepts arbitrary file suffix; local server binds all interfaces | Known chapter allowlist, resolved path containment, loopback default |
| A04-02 | P1 | findNodes uses label instead of type; preview includes dangling edges | Match type and restrict preview edges |
| A04-03 | P1 | Malformed requests raise or return incorrect status; chat logs raw health questions | Request validation and sanitized logging |

Seven loopback/synthetic regression tests added. Live Gemini/AWS/Neptune and dependency compatibility remain unverified. No new parser/model/ontology work.

## Existing runtime setup audit

| ID | Priority | Defect | Candidate fix |
|---|---|---|---|
| A05-01 | P0 | load_env prints every environment value, including API keys | Remove value/argument logs; invalid lines report line number only |
| A05-02 | P0 | requirements installs google-generativeai while runtime imports google.genai; duplicate numpy and third-party uuid | Correct SDK, consolidate dependencies, Python 3.12-compatible pins |
| A05-03 | P1 | npm test discovers from src, not tests | Explicit test directory and pattern |
| A05-04 | P1 | graph processor creates S3 client at module import, requiring credential/metadata resolution | Lazy S3 client, preserve injection for local mocks |
| A05-05 | P0 | CDK runtime Python 3.9, graph processor points to absent index.handler, asset lacks third-party bundling | OPEN: deployment audit; no cloud deploy in this PR |

Runtime-install CI installs real SDKs, checks dependency consistency, runs all existing tests using the npm command, imports runtime modules without credentials, and exercises local HTTP startup and mocked S3 JSON smoke. Live Gemini model availability, Neptune compatibility and AWS deployment remain unverified. Historical exposed keys require rotation by owner; no secret values are read or printed by this change.

## Legacy Neptune loader audit

| ID | Priority | Defect | Candidate fix |
|---|---|---|---|
| A06-01 | P0 | hasNext().toList() calls list method on boolean; vertex property id is not T.id | Native Gremlin IDs and boolean existence checks |
| A06-02 | P1 | Edges use random/missing IDs and always add on retry | Preserve supplied IDs, deterministic missing IDs, verify existing label/endpoints |
| A06-03 | P1 | CSV blank-line separator missed; malformed graph can start writing | Strict legacy JSON/CSV preflight and actual sample tests |
| A06-04 | P1 | S3 keys not URL-decoded; errors returned rather than raised on asynchronous invocation | Decode key, honor version, propagate failures; local HTTP boundary handles errors |

Tests use real Gremlin SDK constants and mocked traversal/remote; no Neptune integration, concurrency or atomicity guarantee. Existing databases with incorrect historical IDs require separate migration. A01-02 v2 adapter remains blocked; direct Gremlin exporter and CDK packaging/handler/security remain open. This patch supports legacy scalar properties only and never promotes clinical data.

## CDK backend packaging audit

| ID | Priority | Defect | Candidate fix |
|---|---|---|---|
| A07-01 | P0 | Python 3.9 and nonexistent index.handler; source-only Lambda assets omit dependencies | 3.12 x86_64 and correct handlers; explicit minimal platform wheel packages |
| A07-02 | P1 | Neptune ingress allows any IPv4; graph Lambda shares DB SG | Separate processor SG; restrict DB ingress to processor SG |
| A07-03 | P1 | Graph bucket read-write granted though loader reads only; CORS wildcard with credentials; JS env loader prints secrets | Read-only grant, explicit public access block/encryption/TLS, disable credentialed wildcard CORS, redact logs |

Backend synth CI checks actual packaged imports and synthesized resources without deploying. A01-01 deployed chat graph provider/config and A01-02 v2 adapter remain open; no live cloud validation or change to Neptune IAM authentication/engine strategy. Historical Gremlin exporter remains separate. Do not deploy clinical or unreviewed data. Rebuild generated assets after source changes.

PR #29 CI observed package/import success but npm ci failed on renamed workspace links (run 48042756828); corrected lock workspace identifiers only. Next run 48043146831 installed dependencies but TypeScript failed to locate workspace-local @types/node due to inherited root-only typeRoots. Infrastructure tsconfig now includes both local and root type roots, explicitly selecting Node types. npm reported damaged-lockfile warnings and 31 audit findings (1 low, 22 moderate, 6 high, 2 critical) during scoped installation. Dependency audit/remediation remains open; no cloud deployment is recommended.


## A08–A11 merged engineering follow-up (2026-12-08)

| Range | PR | Status | Residual acceptance criteria |
| --- | --- | --- | --- |
| A08-01–05 | [#30](https://github.com/goneyak/graph-rag-llm-diabetes/pull/30) | TESTED | Actual cloud graph source and Gemini configuration remain open |
| A09-01–05 and direct execution | [#31](https://github.com/goneyak/graph-rag-llm-diabetes/pull/31), [#32](https://github.com/goneyak/graph-rag-llm-diabetes/pull/32) | TESTED | Live Neptune engine/parser, v2 lossless adapter and migration remain open |
| A10-01–09 | [#33](https://github.com/goneyak/graph-rag-llm-diabetes/pull/33) | TESTED | Browser interaction and actual upload service not implemented; no clinical claims |
| A11-01–05 | [#34](https://github.com/goneyak/graph-rag-llm-diabetes/pull/34) | TESTED | Real Gemini, AWS, browser and clinical validation remain open |

PR #34 passed five applicable workflows. The local cross-runtime check uses a synthetic PDF and mocked model, with real graph serialization and loopback HTTP/JS. See [verification](verification.md) for run links. A01-01 and A01-02 remain unresolved as cloud architecture/adapter acceptance criteria; clinical research approval is not implied by merging the engineering changes. A12 aligns public-facing documentation with this state.

## Public-edition maintenance (December 2026)

Public [PR #5](https://github.com/goneyak/diabetes-guideline-graph-rag/pull/5) added schema-v2 mention identity validation and passed four PR workflows. The original benchmark and graph inventory are retained in the [project overview](../README.md#original-team-research-2025); further retrieval comparison and ontology integration are deferred. See [verification](verification.md) for public CI evidence.
