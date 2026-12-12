# Future research: retrieval evaluation

Proposed next steps for benchmarking and extending the retrieval path. These are research proposals, not features of the current code.

## Retrieval implementation

The current chat path performs typed exact lexical matching and disease aliases, then resolves source excerpts via graph edges. It does not establish an advantage over keyword search or implement clinically validated assertion reasoning.

- First benchmark the unchanged retrieval path.
- Build reusable typed identity, node-ID and adjacency indices. Maintain ordering, deduplication, excerpt boundaries, abstention and provenance; test indexed results against the original implementation including duplicates, missing nodes and legacy schemas.
- Measure cold index build, warm query latency, peak memory and parity. No model calls needed for deterministic retrieval tests.
- Evaluate intent routing only as a separate ablation; do not introduce clinical assertions from co-occurrence. Remove unused intent extraction only after checking API contracts and tests.

## Comparative evaluation protocol

Use the same authorized corpus, frozen queries, document/chunk IDs, relevance labels, candidate budget and splits for all retrieval methods. Separate entity extraction errors from retrieval errors by reporting controlled entity inputs and end-to-end runs separately.

| Arm | Purpose |
| --- | --- |
| BM25 | Lexical baseline |
| Dense retrieval | Semantic baseline, subject to model/resource approval |
| Hybrid | Lexical and dense fusion |
| Existing typed mention graph | Current graph retrieval baseline |
| Indexed/expanded graph | Proposed changes, with alias and traversal ablations |

Include exact-match, synonym, compositional, multi-evidence and unanswerable queries; synthetic queries establish mechanics only. Real-corpus labels require independent review, uncertainty handling and a leakage check. Report Recall@k, MRR, nDCG, per-category outcomes, latency, index cost and abstention. Fix tie handling and define denominators in advance. Keep identical generation conditions for any answer evaluation; evaluate citation support, factual correctness and abstention separately. Publish negative results and uncertainty. No clinical performance claims from synthetic data. Paid inference, model substitutions and material methodology changes require review.
