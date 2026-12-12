# Guideline ingestion: initial remediation

**Historical remediation note (initial ingestion baseline).** For the current V8 research decision, see [V8 primary extraction](v8-primary-extraction-pilot.md). The historical notebook is retained privately for audit evidence. Do not treat its saved
outputs as a reproducible build. The supported ingestion entry point is
`packages/lambda/src/guideline_ingestion.py`.

From the repository root (Python 3.12, install requirements from packages/lambda/src/requirements.txt in an isolated environment; preparation uses PyMuPDF and does not use AWS):

```bash
python packages/lambda/src/guideline_ingestion.py prepare --input-dir /absolute/path/to/authorized-pdfs --output-dir /tmp/gpai-research
python -m unittest discover -s packages/lambda/tests -p 'test_guideline_ingestion.py'
```

Review manifest.json before paid annotation: all 17 expected source files,
page extraction coverage, reference-heading exclusions, oversized blocks,
source hashes, page offsets and chunk IDs. Empty extraction blocks annotation.
This original remediation note describes the initial baseline; the later V8 layout-aware parser is the primary research candidate. Cross-page recommendations, layout quality and reference detection still require clinical review. See [V8 decision](v8-primary-extraction-pilot.md).

The example below requires authorized source PDFs, completed layout review, the matching manifest digest, and a reviewed dataset packet. Annotation calls Bedrock and may incur charges; it is not part of the current portfolio scope. Use AWS's normal credential chain and an accessible Anthropic Bedrock model ID only for separately approved research:

```bash
python packages/lambda/src/guideline_ingestion.py annotate --input-dir /absolute/path/to/authorized-pdfs --output-dir /tmp/gpai-research --model-id YOUR_MODEL_ID --reviewed-manifest-sha256 REVIEWED_MANIFEST_SHA256
```

Annotation uses a document-evidence classification prompt (not a user-query
intent prompt) with legacy-compatible topic names and 18 entity categories.
One call per attempt; strict JSON/schema and verbatim surface-form validation.
Failure records are isolated; rerunning resumes validated cached results.
Model, prompt and manifest identities must match. Review annotation_status.json
and require zero failed chunks before considering downstream integration.

No existing 911 chunks or graph output are replaced. Generated JSON retains
legacy text/source/intent/entities fields plus stable IDs and page provenance.
The current schema-v2 graph builder preserves page provenance and annotation metadata for supplied records; do not promote new output until manifest completeness, relation validity and clinical review pass. Surface-form grounding is not proof of correct clinical semantics.
The original notebook's similarity/GCN/RAG experiments are historical only;
they are not invoked by this pipeline. No live annotation run or full data
regeneration is claimed by this change.
