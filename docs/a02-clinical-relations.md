# Clinical relation containment

**Implemented retrieval safeguard.** This note explains why the runtime uses source passages instead of inferred clinical predicates.

The legacy builder generated direct clinical predicates from entity-type pairs in a
shared chunk. A mention is not a treatment, diagnostic, causal, or other clinical
claim. The supported builder now retains Document -> Chunk -> Entity links only
for guideline data. No clinical assertion is inferred from co-occurrence.

The chat handler and local graph loader reject unsupported legacy predicates even
if a source_chunk exists. Explicit drug label section links remain visible as
section links, not verified clinical assertions. Chat retrieves full stored
guideline excerpts through MENTIONS and CONTAINS, prioritizes matched-entity
count with deterministic ties, includes source and chunk ID, and abstains without
a model call if no admissible excerpt exists. The prompt requires preservation of
negation, contraindications and conditions; it is not a guarantee of model behavior.

Trade-offs: existing direct treatment/disease navigation is deliberately removed.
Exact entity matching and the limited legacy Chapter 5 corpus still restrict
recall. The current budget skips oversized excerpts rather than truncating them.
Drug label evidence retrieval, semantic relation extraction and independent clinical
evaluation are deferred. The historical graph and any previously loaded Neptune data were not regenerated. The public edition excludes the original graph; Neptune remains a separate experimental path. Local CSV input that lacks the typed
structural schema is not accepted as clinical graph evidence.

Regression tests cover synthetic negation, contraindications and conditional statements with a mocked model. See [verification](verification.md) for test scope.
