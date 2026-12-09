# GP AI — Diabetes Guideline Q&A with Graph-RAG

A diabetes guideline research assistant that retrieves evidence through typed clinical entity mentions, then presents source excerpts, an LLM-generated response and an inspectable evidence subgraph. The goal is to make the retrieval path visible, rather than treating a generated answer or a graph edge as clinical evidence on its own.

**Research question:** Can a graph of typed mentions improve evidence retrieval over conventional text search without turning entity co-occurrence into unsupported clinical claims? The current implementation establishes a conservative retrieval baseline; comparative retrieval and clinical accuracy have not yet been measured.

**Project origin:** Georgia Tech, Team #178 (Jad Mokdad, Mehul Goenka, Huu Khue Pham, Sriya Shabadu and Goyeun Yun). This public code edition is distinct from the original team deliverables and history, which are preserved privately. The capabilities described here are collaborative project outcomes; the [verification record](docs/verification.md) distinguishes subsequent engineering work. Individual task ownership has not been independently established.

## What the system demonstrates

- **Evidence retrieval:** typed lexical matching, disease alias expansion and graph traversal from entity mentions to source excerpts.
- **Traceability:** document hashes and character offsets in the schema-v2 research graph, with evidence links and an inspectable subgraph.
- **Conservative clinical semantics:** a mention is not proof of treatment, causality or diagnosis; no-evidence cases abstain.
- **Engineering verification:** response validation, regression tests and a local cross-runtime integration check using a synthetic PDF and mocked model responses.

[Architecture](docs/architecture.md) · [Setup](docs/setup.md) · [Verification](docs/verification.md) · [Data rights and release plan](docs/portfolio-release.md)

Research prototype, not clinically validated or intended for patient-specific decisions. The [public edition excludes the source corpus and derived graphs](#data-not-included).

## Evaluation status

| Evidence | What it establishes |
| --- | --- |
| Five applicable CI workflows passed on the recorded integration PR | Offline engineering and cross-runtime contract checks, not clinical accuracy |
| Five parsers completed 120 targeted page extractions | Parser execution coverage, not extraction accuracy |
| 50 frozen review candidates | A review protocol; no completed independent source review established |

No measured comparative retrieval performance, clinical answer accuracy, live-model performance or production latency is claimed. Detailed experiment counts and evidence links are retained in [verification](docs/verification.md). The [portfolio release plan](docs/portfolio-release.md) defines the benchmark and release gates.

## Knowledge engineering decisions

**Mentions are not clinical assertions.** A guideline chunk mentioning a disease and a drug does not establish that the drug treats the disease. The runtime follows typed MENTIONS and CONTAINS edges to recover excerpts; the experimental clinical assertion ontology remains separate and review-required.

**Make evidence inspectable.** The schema-v2 graph uses deterministic typed identities, document hashes and source locations. Context selection excludes malformed or conflicting provenance, ranks excerpts deterministically, and returns a bounded evidence subgraph. This prioritises traceability over an unverified semantic relevance claim.

**Separate research candidates from runtime evidence.** Parser experiments and annotation candidates are not automatically promoted into the chat graph. The local runtime abstains when evidence is absent; upstream model errors remain distinct from evidence-insufficient responses. The [architecture](docs/architecture.md) explains these boundaries.

## Architecture

```mermaid
flowchart LR
    subgraph Research["Offline research path"]
        A["Guideline PDFs"] --> B["Layout-aware extraction"]
        B --> C["Source review gate"]
        C --> D["Independent mention labels / extraction research"]
        D -. "Promotion requires review" .-> E["Graph builder"]
        F["Structured drug-label records"] --> E
        E --> G["Schema v2 local JSON"]
    end
    H["Historical graph JSON"] --> I["Local HTTP API"]
    G --> I
    J["React question"] --> I
    I --> K["Gemini entity / intent extraction"]
    K --> L["Typed lexical graph lookup"]
    L --> M["Source excerpt selection"]
    M --> N["Gemini answer generation"]
    M --> O["Evidence subgraph"]
    N --> P["React answer"]
    O --> P
```

The local demo expects a graph JSON at `packages/lambda/examples/unified_diabetes_graph.json`, which is not distributed here (see [Data not included](#data-not-included)); a schema-v2 graph can be built separately without overwriting it. The new V8 research artifacts are not promoted into that demo. The cloud CDK stacks and legacy Neptune loader are separate experimental paths, not the current chat retrieval backend.

## Implementation scope

| Area | Repository capability |
| --- | --- |
| Document processing | Page-bounded extraction, layout analysis, source-pinned corrections and regression checks |
| Graph modeling | Typed lexical identities, deterministic IDs, directed multigraph, deduplicated edge evidence and provenance |
| Clinical semantics | Separate experimental assertion-candidate ontology for modality, conditions, evidence grades and sequence |
| Retrieval | Exact typed lexical matches and disease alias expansions; bounded excerpts linked through CONTAINS and MENTIONS |
| Answer safety | No-evidence abstention, distinct upstream errors, untrusted-excerpt instructions and exclusion of unsupported legacy predicates |
| Application | Python HTTP/Lambda handlers, React/Cytoscape interface and cross-runtime CI |

The assertion-candidate ontology and mention baseline are separate research modules, not validated runtime clinical relation retrieval.

## Quickstart

Use **Python 3.12 and Node.js 22**. Commands below run from the repository root; activate the virtual environment before installing Python dependencies.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r packages/lambda/src/requirements.txt
python -m pip check
npm ci --workspace packages/frontend --include-workspace-root=false
```

On Windows, activate the virtual environment using the appropriate shell command. For a no-credential integration check:

```bash
python packages/lambda/tests/local_e2e_smoke.py
```

To use real local chat, create `packages/lambda/.env` from its example and set `GEMINI_API_KEY` and `GEMINI_MODEL` to a model actually available to your account. Real chat uses paid/provider inference where applicable; no model calls are made by the offline integration test. Keep secrets out of frontend variables and version control.

In separate terminals:

```bash
npm run lambda:test
```

```bash
npm --prefix packages/frontend start
```

Open the frontend URL printed by the development server. The default runtime config targets `http://localhost:3001/api/chat`; backend health is at `http://localhost:3001/health`. Without credentials, the server can start and chat returns a configuration error rather than pretending to answer.

See [setup](docs/setup.md) for a separate schema-v2 graph, frontend configuration, tests and offline CDK packaging. Do not deploy the cloud stacks as an operational clinical service.

## Verification

```bash
python -m unittest discover -s packages/lambda/tests -p 'test_*.py'
CI=true npm --prefix packages/frontend test -- --watchAll=false --runInBand
node --test packages/frontend/tests/env-loader.test.cjs
npm --prefix packages/frontend run build
python packages/lambda/tests/local_e2e_smoke.py
```

The initial public edition passed runtime installation, frontend, backend CDK and local integration checks; subsequent documentation commits passed offline regression. Historical real-corpus checks are not current public-edition evidence. See [verification](docs/verification.md) for exact commits and remaining gaps. A passing workflow is not proof of clinical correctness.

## Repository map

| Path | Role |
| --- | --- |
| [packages/lambda/src](packages/lambda/src) | Ingestion, identity, ontology, graph builder, retrieval and HTTP/Lambda code |
| [packages/lambda/tests](packages/lambda/tests) | Regression, parser benchmark and local integration tests |
| [packages/frontend](packages/frontend) | React chat, graph visualization and API contract |
| [packages/infrastructure](packages/infrastructure) | Experimental AWS CDK stacks |
| [docs](docs) | Architecture, experiments, review protocols and defect register |
| [packages/lambda/examples](packages/lambda/examples) | Historical local demo and legacy loader samples |

## Data not included

The following are excluded from this public edition and kept privately: the 2025 diabetes guideline PDFs, the text chunks, annotations and graph JSON derived from them, structured drug-label records, the original team report, poster and notebook. Obtain guideline documents from the publisher under its terms and build your own graph with the ingestion and graph-builder code. Offline tests use synthetic fixtures and run without these materials. Documents under `docs/` may still refer to file names from the original corpus as research records.

## Limitations

- The historical demo is not a clinically reviewed release. New research output requires source review and independent evaluation before promotion.
- The model may still produce unsupported claims; citation instructions do not constitute automatic clinical verification.
- Cloud chat has no connected deployed graph provider or configured Gemini credentials. Schema-v2 Neptune import/export remains intentionally blocked.
- Browser upload is not implemented; the local upload endpoint returns HTTP 501. Live browser, Gemini, Neptune, AWS security and performance validation remain outstanding.

## License and source material

The repository includes an [Apache-2.0 license file](LICENSE); the scope of rights over original team contributions still requires confirmation. Third-party guideline PDFs, drug-label material, excerpts and original project materials may be subject to separate rights and attribution requirements. The code license is not a grant of rights over those materials; verify applicable permissions before redistribution or commercial use. See the [release blockers](docs/portfolio-release.md).
