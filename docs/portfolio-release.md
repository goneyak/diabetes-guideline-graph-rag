# Portfolio release and evaluation plan

Status: public code edition already exists; release-rights review remains incomplete. Public main snapshot: `58c49b86c7285f9a37cdf0ab789470e8e27c9b74` (2026-12-09). This is a historical audit and future-research plan, not a certification. The current portfolio retains the original study and engineering maintenance; comparative retrieval research, expanded ontology work, and cloud deployment are outside its current development scope. Outstanding rights and safety checks remain applicable.

## P01 — Attribution and claims

- Original academic work: Georgia Tech Team #178, five-person project, documented in the historical report and poster.
- Confirm individual original responsibilities, subsequent maintenance contributions, collaborators' publication consent and licensing authority against original records and commit/PR history.
- Attribute AI-assisted changes accurately; review, testing and design decisions should be documented separately from generated implementation.
- Keep engineering verification distinct from clinical or retrieval efficacy. See [verification](verification.md).

## P02 — Rights and data isolation (release blocker)

The earlier private research tree contained 17 guideline PDFs, historical chunks and annotations, drug-label data, generated graphs and team deliverables. The December 9 audit snapshot contained 157 tracked files and excludes those corpus directories and original team materials. A sample graph CSV remains in `packages/lambda/examples/`; provenance and rights for code, documentation, fixtures and any embedded excerpts still require confirmation. This is a current-tree inventory, not a full-history or artifact clearance.

- Check article-level reuse terms, written permissions, attribution and restrictions for each source. Consult the publisher's [copyright and reuse policy](https://diabetesjournals.org/journals/pages/license) and [permissions page](https://diabetesjournals.org/journals/pages/reprints-and-permissions). Public accessibility does not establish permission to mirror articles or distribute derived corpora.
- Inspect chunks, labels, graph properties, generated scripts, notebook outputs, documents, image assets and Actions artifacts for copied text and third-party or team material; record source, terms and disposition.
- Until resolved, do not distribute additional corpus copies or claim a rights-cleared public release. The owner should consider restricting repository access promptly while review is ongoing. Existing public clones and forks cannot be recalled.
- Retain authorized research inputs outside the public tree. Replace public defaults with a clearly labeled synthetic corpus and graph; preserve local ingestion for separately acquired authorized inputs, without automatic downloads.
- Historical research workflows rely on real source files; the public edition has offline regression CI. Separate offline synthetic tests from opt-in authorized real-corpus checks, including artifact access and retention, before removing tracked inputs from the default branch. Do not report skipped real-corpus checks as passing.
- Prevent accidental re-addition of local research inputs using ignore rules and a tracked-path/fixture policy. Audit releases, branches, tags, artifacts, historical blobs and secret exposure. History rewriting, visibility changes and deletion of historical research records require explicit owner approval; a deletion commit alone does not remove earlier copies.

## P03 — Retrieval implementation (deferred proposals)

The current chat path performs typed exact lexical matching and disease aliases, then resolves source excerpts via graph edges. It does not establish an advantage over keyword search or implement clinically validated assertion reasoning.

- First benchmark the unchanged retrieval path.
- Build reusable typed identity, node-ID and adjacency indices. Maintain ordering, deduplication, excerpt boundaries, abstention and provenance; test indexed results against the original implementation including duplicates, missing nodes and legacy schemas.
- Measure cold index build, warm query latency, peak memory and parity. No model calls needed for deterministic retrieval tests.
- Evaluate intent routing only as a separate ablation; do not introduce clinical assertions from co-occurrence. Remove unused intent extraction only after checking API contracts and tests.

## P04 — Comparative evaluation protocol

Use the same authorized corpus, frozen queries, document/chunk IDs, relevance labels, candidate budget and splits for all retrieval methods. Separate entity extraction errors from retrieval errors by reporting controlled entity inputs and end-to-end runs separately.

| Arm | Purpose |
| --- | --- |
| BM25 | Lexical baseline |
| Dense retrieval | Semantic baseline, subject to model/resource approval |
| Hybrid | Lexical and dense fusion |
| Existing typed mention graph | Current graph retrieval baseline |
| Indexed/expanded graph | Proposed changes, with alias and traversal ablations |

Include exact-match, synonym, compositional, multi-evidence and unanswerable queries; synthetic queries establish mechanics only. Real-corpus labels require independent review, uncertainty handling and a leakage check. Report Recall@k, MRR, nDCG, per-category outcomes, latency, index cost and abstention. Fix tie handling and define denominators in advance. Keep identical generation conditions for any answer evaluation; evaluate citation support, factual correctness and abstention separately. Publish negative results and uncertainty. No clinical performance claims from synthetic data. Paid inference, model substitutions and material methodology changes require review.

## P05 — Runtime configuration and verification

The public setup requires explicit model configuration for live chat. Offline behavior and failure handling are covered by [verification](verification.md); paid inference and deployment remain outside the portfolio scope.

## P06–P07 — Outstanding release conditions

Provide a rights-cleared reproducible demo, architecture overview, verified benchmark results, clear limitations and confirmed personal contribution scope. Release requires rights/attribution clearance, current CI evidence, reproducibility, secret/dependency review (including historical exposure), and no unsupported medical claims. Do not publish patient-identifiable information. No clinical deployment is implied.

## P02a implementation checkpoint

The public edition has separate initial Git history and a corpus-excluded main tree. The default regression workflow is separated from historical corpus processing; research workflow definitions are preserved as inert text in [research-workflows](research-workflows/README.md). The initial public commit passed five engineering workflows; later documentation changes passed offline regression (see [verification](verification.md)). Rights clearance, standalone synthetic demo, other refs/artifact review and full-history secret/dependency checks remain open. No new real-corpus run is authorized.

## Public-edition checkpoint — December 12, 2026

Main `de012f2` contained 158 files and 31 Markdown documents. Offline regression run [48911732401](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48911732401) passed. The eight public branch-tip inventories contained no original PDF corpus, research notebooks, or original unified graph. This is a branch-tip inventory, not full-history, artifact or rights clearance. The original team repository remains private.
