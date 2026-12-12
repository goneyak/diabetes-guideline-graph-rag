# Clinical assertion ontology — seven design decisions

**Exploratory research extension (December 2026).** The seven modeling principles define a candidate schema, not a clinical knowledge graph or approved extraction dataset.
The [V1 mention baseline](clinical-mention-baseline.md) and gold format remain frozen for reproducibility.
V2 is an additive assertion-candidate schema with 13 mention types.

| Decision | Design | Focused source |
| --- | --- | --- |
| Exam load not drug dose | ExaminationAttribute with EXAM_ATTRIBUTE claim | 2.1a |
| Prior therapy and eligibility | evidence-bound AND/OR condition tree | 12.13 |
| Negative recommendation distinct from contraindication | modality enum | 16.10 |
| Abbreviations and shared modifiers | concept_links, exact original span | 4.19 |
| Grade per clinical assertion | grade value plus source span; A/B/B in 6.1, AND_OR group | 6.1 |
| Compound disease expressions | one original span, multiple reviewable concept links | 12.8 |
| Conditional addition | ADD_IF_NEEDED sequence and explicit goal condition | 15.15 |

Each candidate has source chunk hash, exact native character offsets,
source document/page provenance, evidence, assertion arguments,
polarity of conditions, modality and nullable grade. No inferred causal
or contraindication edges. A source span match verifies grounding only;
clinical correctness, terminology equivalence, grade scope, and condition
interpretations remain review-required. In particular the 6.1 earlier grades
are anchored in the actual text; the legacy V8 metadata captures only
the terminal B. Shared terminal grades are provisional semantic assignments.
Source interpretation for 12.8 follow-up monitoring is not fully modeled
in this focused fixture. For 2.1a the fixture exercises exam load only,
not all diagnostic alternatives. 15.15 does not infer that lifestyle
alone always suffices, nor a mandatory failure criterion.

The seven hand-authored design fixtures are grounded to the frozen real
pilot and verified in CI, not an automatically extracted comprehensive
annotation set. They are Silver design cases, distinct from independently reviewed gold labels.
Schema validation guards exact spans, references, missing grades where
provided, review status and ordering cycles; it is not a clinical reviewer.
No clinical graph writes, no paid API, no changes to V8 or the prior
approval gate. The portfolio retains this design and its validation cases as an exploratory extension; automatic extraction and runtime integration are outside its current scope.
