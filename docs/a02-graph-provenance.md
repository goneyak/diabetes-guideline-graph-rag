# Graph schema v2 and provenance

**Implemented graph contract.** Schema v2 preserves structural relationships and their evidence records.

The graph builder now uses a directed multigraph keyed by relation type. An edge
represents one ordered (source, type, target) triple with a deterministic SHA-256
ID and an array of distinct evidence records. Evidence IDs hash canonical JSON
of the evidence payload. Repeated identical evidence is deduplicated. Different
relation types on the same ordered node pair remain separate. This storage
mechanism does not infer or validate clinical assertions.

Guideline chunk nodes retain source, extracted text, reported page offsets,
document SHA-256 and annotation metadata when present. Documents are keyed by
source filename and document hash, so different versions do not silently merge.
Legacy chunks without page data are explicitly marked legacy_filename_only;
no page is inferred. Validation checks shape and offset length, not fidelity to
the original PDF. MENTIONS evidence retains the extraction category and surface
form. Drug section edges retain source file name, drug, section and source record
ID; upstream label versions and source URLs are not present in this dataset.

The JSON contract is {schema_version: 2, nodes: [...], edges: [...]}; edges
retain source, target, type, weight and additionally have id and evidence.
The local chat filter and excerpt retrieval operate on this flat format. Original-repository PR #34 tested JSON-to-frontend API provenance with a synthetic PDF and mocked model. Public PR #5 additionally verifies schema-v2 mention kind, chunk ID, source and provenance against the linked chunk before retrieval. See [verification](verification.md).
Both Neptune JSON ingestion and the Gremlin exporter reject schema v2 until an
adapter is tested. Historical schema v1 artifacts are not regenerated.

Build to a new path only using authorized annotation and structured drug files (from the repository root):

    python packages/lambda/src/unified_graph_builder.py --chunks-dir /absolute/path/to/annotated-chunks --drug-file /absolute/path/to/drug-records.json --output /tmp/gpai-graph-v2.json

For experimental A03 outputs, the chunks directory is the annotated directory.
Manifest completeness/annotation quality must be verified independently before
building; the builder currently validates files, not manifest coverage. Do not
promote the result. Typed lexical identity is implemented separately; see [entity identity](a02-entity-identity.md).
The output file must not exist. No AWS service or paid model is required to build.
