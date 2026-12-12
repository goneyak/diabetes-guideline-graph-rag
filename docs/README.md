# GP AI documentation

[Project overview](../README.md)

## Start here

| Document | Purpose |
| --- | --- |
| [System architecture](architecture.md) | Data preparation, graph contract, retrieval, application and cloud boundaries |
| [Setup guide](setup.md) | Offline tests and local chat with an authorized graph |
| [Lambda local testing](../packages/lambda/docs/local-testing.md) | API contract and experimental Neptune tools |
| [Verification](verification.md) | Software test evidence and research scope |

## Knowledge engineering

- [Clinical relation containment](a02-clinical-relations.md)
- [Entity identity](a02-entity-identity.md)
- [Graph schema and provenance](a02-graph-provenance.md)

## Research records (historical)

These records describe sequential parser experiments and exploratory knowledge modeling. The final V8 decision supersedes earlier parser proposals. Use the setup guide for the supported public runtime.

| Topic | Documents |
| --- | --- |
| Final parser decision | [V8 primary extraction](v8-primary-extraction-pilot.md) |
| Parser experiments | [Protocol](a03-parser-benchmark.md), [results](a03-parser-benchmark-results.md), [layout audit](a03-layout-quality-audit.md), [Docling pivot](open-source-parser-pivot.md), [Docling candidates](docling-prose-candidates.md) |
| Ingestion and layout history | [Initial remediation](a03-guideline-ingestion.md), [layout](a03-clinical-layout.md), [review gate](a03-dataset-review.md) |
| Focused parser repairs | [Glyphs](a03-glyph-integrity.md), [rotated tables](a03-rotated-tables.md), [recommendation regions](a03-recommendation-regions.md), [regression repair](a03-recommendation-regression.md), [reference boundaries](a03-reference-boundaries.md) |
| Annotation research | [Pilot gate](pilot-review-gate.md), [workbench](pilot-annotation-workbench.md), [mention baseline](clinical-mention-baseline.md) |
| Exploratory extension | [Clinical assertion ontology](clinical-assertion-ontology.md) — candidate schema, not integrated into runtime retrieval |

## Engineering history and release boundaries

- [Defect register](defect-register.md) — historical audit log
- [Portfolio release and evaluation plan](portfolio-release.md) — rights review and deferred research proposals
- [Archived workflow definitions](research-workflows/README.md) — inactive corpus-dependent experiments

The original 2025 study results and individual contribution are summarized in the [project README](../README.md#original-team-research-2025). Clinical source files and the original team deliverables are retained outside the public code edition.
