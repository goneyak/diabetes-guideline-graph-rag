# A02-03: clinical relation containment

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
evaluation are deferred. The checked-in historical graph and deployed Neptune data
are not regenerated or altered; other consumers (Neptune queries, frontend sample
graphs) require separate audit before use. Local CSV input that lacks the typed
structural schema is not accepted as clinical graph evidence.

No clinical claim is considered verified by this change. Tests use synthetic
negation/contraindication/conditional statements and a mocked model; actual clinical
answer validity and recall remain unmeasured.
