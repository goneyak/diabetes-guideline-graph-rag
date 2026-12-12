# Entity identity and quality controls

**Implemented knowledge-modeling safeguard.** Identity normalization and query expansion are separate operations.

Lexical identity v1 hashes the full type and normalized text. NFC and whitespace
normalization preserve punctuation, full length and numeric values. ASCII case
folding is limited to named categories; quantity/attribute values and medication
expressions with numbers, slash, percent or plus signs preserve case. Different
types, formulations, concentrations, salts and combination names are not merged
automatically. The original surface forms and extraction categories remain on
nodes and mention evidence. IDs change on rebuild; there is no in-place migration.

The small explicit disease alias table expands query matching (type 1 and type 2
diabetes, CKD). It does not merge concepts or map to SNOMED CT, RxNorm or other
terminology systems. Drug labels and medication mentions remain separate.
Exact lexical matching can still miss synonyms; alias quality needs evaluation.

New ingestion a03-v2 validates full surface spans rather than substring matches
and rejects narrow known errors (bare year as duration, research design as
clinical examination, glucose metabolism as disease). Disease/manifestation
overlap is a review flag only. Legacy mentions are preserved with flags,
including unmatched surface forms; flagged-only new-graph mentions are excluded
as retrieval anchors. Older graph exports lack these flags. The checks are
heuristic, not proof of clinical validity. Regenerate into a fresh directory
because the ingestion version and annotation configuration changed.

The change preserves existing artifacts and does not promote new annotations into the runtime graph. See [graph provenance](a02-graph-provenance.md) for the rebuild contract.
