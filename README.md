# GP AI — Diabetes Guideline Q&A with Graph-RAG

**Evidence-grounded retrieval and knowledge engineering for clinical guidelines.**

GP AI is a research prototype that connects diabetes guideline passages to typed clinical entities, retrieves relevant evidence for a natural-language question, and presents a generated answer alongside an inspectable evidence subgraph.

Originally developed at Georgia Tech in 2025 (Team #178), GP AI combines clinical knowledge modeling, graph-based retrieval and source-linked answer generation. This public code edition retains the original research results and subsequent engineering improvements.

[Architecture](docs/architecture.md) · [Quickstart](#quickstart) · [Evaluation](#evaluation-and-results) · [Documentation](docs/README.md)

`Python` · `Gemini` · `React` · `Cytoscape.js` · `AWS CDK (experimental)`

## Research highlights

| Original graph | Evaluation benchmark | Graph-RAG accuracy |
| ---: | ---: | ---: |
| **5,488 nodes / 39,929 edges** | **80** text-only questions | **65%** |
| Typed clinical mentions and linked sources | MRCP UK SCE sample questions | Matched Gemini's reported aggregate score |

The 2025 team prototype paired generated answers with inspectable evidence graphs. Subsequent engineering work focuses on reproducible document extraction, graph identity, provenance and retrieval contracts.

## Problem and research objective

Clinical guidelines contain recommendations whose interpretation depends on the disease, intervention, patient population and surrounding conditions. Finding the relevant passages is only part of the problem: a system must also preserve the context and identify where its evidence came from.

This project investigates whether a graph of typed clinical mentions can improve evidence retrieval over conventional text search while preserving source context and avoiding unsupported clinical relationships.

The implemented baseline combines typed lexical matching with graph traversal to retrieve source-linked evidence.

## System architecture

```mermaid
flowchart TD
    subgraph Offline["Offline knowledge engineering"]
        A["Guideline PDFs"] --> B["Layout-aware document extraction"]
        B --> C["Source review and annotation research"]
        C -. "Review required before promotion" .-> D["Graph builder"]
        F["Historical annotations and structured records"] --> D
        D --> E["Graph JSON · schema v2"]
    end
    subgraph Runtime["Local Graph-RAG runtime"]
        Q["User question"] --> G["Gemini entity extraction"]
        G --> H["Typed lexical matching and alias expansion"]
        E --> H
        J["Compatible historical graph JSON"] --> H
        H --> I["Graph traversal and source excerpt selection"]
        I --> K["Gemini answer generation"]
        I --> L["Evidence subgraph"]
        K --> M["React chat interface"]
        L --> M
    end
```

The local runtime uses an in-memory graph rather than vector search or a remote graph database. The experimental AWS CDK infrastructure and legacy Neptune loader are separate from the implemented chat path; Neptune is not connected to the deployed chat Lambda. New V8 extraction and assertion-ontology research outputs are not automatically promoted into the runtime graph.

## Key engineering decisions

| Component | Approach |
| --- | --- |
| Document intelligence | Page-bounded extraction, layout and table handling, source-pinned corrections and parser regression checks |
| Knowledge representation | Type-scoped entity identities, deterministic IDs, directed multigraph and deduplicated evidence |
| Evidence retrieval | Typed lexical matching, disease alias expansion and traversal through structural graph edges |
| Provenance | Document hashes, page locations and character offsets where available; conflicting or malformed provenance excluded |
| Answer generation | Bounded source excerpts, no-evidence abstention and separate handling of upstream model failures |
| Application | Python HTTP/Lambda handlers, React/Cytoscape visualization and cross-runtime contract testing |

### Mentions are not clinical assertions

A passage mentioning a disease and a medication does not establish a treatment relationship. For example, a statement that an intervention is *not recommended* must not become a positive treatment edge.

The runtime therefore retrieves the original text through explicit structural relationships:

```mermaid
flowchart LR
    D["Document"] -->|CONTAINS| C["Source chunk"]
    C -->|MENTIONS| A["Disease entity"]
    C -->|MENTIONS| B["Medication entity"]
```

An experimental [clinical assertion ontology](docs/clinical-assertion-ontology.md) separately models candidate assertions, including modality, eligibility conditions, evidence grades and treatment sequence. It is not yet part of runtime retrieval.

### Traceability before inference

The runtime ranks eligible excerpts by matched entities and stable chunk identifiers, preserving full excerpt boundaries within a bounded context. It returns an evidence subgraph that can be inspected alongside the answer. The deterministic ranking makes the retrieval path inspectable.

## Example workflow

*Illustrative synthetic scenario, not a recorded live-model result or clinical recommendation.*

| Step | Example |
| --- | --- |
| Question | Is Example Therapy recommended for Example Condition? |
| Entity extraction | Disease: Example Condition; medication: Example Therapy |
| Retrieval | Locate matching entity nodes and traverse to linked source chunks |
| Evidence | Synthetic passage: “Example therapy is not recommended.” |
| Response | Generate an answer constrained by the retrieved context and return the evidence subgraph |

When no eligible evidence is found, the runtime abstains; upstream model failures are reported separately.

## Evaluation and results

### Original team research (2025)

The 2025 team report (Section 5) describes a benchmark of 80 text-only MRCP UK SCE Endocrinology and Diabetes sample questions, excluding three image-based items. Answers were scored against the official key.

| System | Reported accuracy |
| --- | ---: |
| GP AI (Graph-RAG with Gemini) | 65% |
| Gemini (no retrieval) | 65% |
| GPT-4 | 62.5% |

GP AI matched Gemini's reported aggregate accuracy while adding inspectable retrieval context. The benchmark describes the 2025 research prototype.

The original research graph contained a reported **5,488 nodes and 39,929 edges**.

### Subsequent engineering verification

| Evidence | Recorded result | Interpretation |
| --- | --- | --- |
| Engineering CI | Five initial workflows and subsequent retrieval regression checks passed | Installation, regression, frontend contract, CDK packaging and local integration checks |
| Parser benchmark | 5 engines × 24 targeted pages = 120 completed extractions | Execution coverage and discovery of layout, symbol and rotated-table issues |
| V8 extraction pilot | 936 candidate chunks; 420 eligible; 50 frozen review items | Targeted extraction sample and review protocol |
| Clinical assertion ontology | 13 candidate types; 7 Silver design cases | Schema design and test cases, not a gold extraction benchmark |

The offline integration test exercises real PDF extraction, graph serialization, local HTTP requests and the frontend API client with **mocked Gemini responses**. The original research corpus is maintained separately from the public code edition.

**Future research:** the [comparative evaluation protocol](docs/portfolio-release.md#p04--comparative-evaluation-protocol) describes possible retrieval comparisons and metrics.

See [verification records and CI links](docs/verification.md) for the software test scope.

## Project origin and contributions

Originally developed as a five-member Georgia Tech academic project (Team #178). The original team deliverables and history are retained privately; this repository is a separate public code edition.

### My contribution

My focus in the original team project was healthcare-domain data and knowledge engineering:

- Processed ADA diabetes guidelines and DailyMed drug-label information for structured biomedical extraction.
- Designed biomedical entity categories, clinical intent taxonomies and schema-guided LLM extraction prompts.
- Contributed to the team's graph-based question-answering approach, including entity-based retrieval and source-linked evidence.

This was collaborative work; the original report credits comparable overall effort across the five team members.

### Subsequent engineering maintenance (2026)

The later repository audit and maintenance include document parsing and review protocols, typed graph identity and provenance, retrieval safeguards, API contracts, infrastructure packaging and regression testing. Clinical assertion modeling remains an exploratory extension. These are repository-level engineering outcomes.

## Quickstart

### 1. Run the offline integration check

Use **Python 3.12 and Node.js 22**. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r packages/lambda/src/requirements.txt
python -m pip check
npm ci --workspace packages/frontend --include-workspace-root=false
python packages/lambda/tests/local_e2e_smoke.py
```

On Windows, use the appropriate virtual environment activation command. The integration script generates its own synthetic PDF and graph; no Gemini API key, AWS account or original guideline corpus is needed. It is an automated integration check, not an interactive browser demo.

### 2. Run interactive local chat with your own graph

Interactive chat requires a compatible graph JSON and Gemini credentials. The original demo graph is not distributed in this public edition.

Prepare a compatible graph JSON using authorized source material, following [the setup guide](docs/setup.md#optional-schema-v2-local-graph). Create `packages/lambda/.env` from its example and set `GEMINI_API_KEY` and `GEMINI_MODEL` to a model available to your account. Keep credentials out of frontend variables and version control.

Start the backend with an explicit graph path:

```bash
cd packages/lambda/src
python load_env.py python local_http_server.py --port 3001 --graph-file /absolute/path/to/graph.json
```

In another terminal, from the repository root:

```bash
npm --prefix packages/frontend start
```

Open the frontend URL printed by the development server. The default chat endpoint is `http://localhost:3001/api/chat`; process liveness is at `http://localhost:3001/health`. Live chat requires provider credentials and may incur inference charges.

For regression tests, frontend builds and experimental CDK packaging, see [setup](docs/setup.md) and [verification](docs/verification.md).

## Repository map

| Path | Purpose |
| --- | --- |
| [packages/lambda/src](packages/lambda/src) | Document ingestion, graph modeling, ontology, retrieval and API |
| [packages/lambda/tests](packages/lambda/tests) | Regression tests, parser benchmark and local integration |
| [packages/frontend](packages/frontend) | React chat interface and graph visualization |
| [packages/infrastructure](packages/infrastructure) | Experimental AWS CDK stacks |
| [packages/lambda/examples](packages/lambda/examples) | Small sample graph files |
| [docs](docs) | Architecture, research experiments, evaluation and release records |

## Research scope, data and licensing

- Clinical guideline research prototype, not a patient-specific decision tool. The historical benchmark evaluates question answering; comparative retrieval effectiveness and clinical validity remain open.
- The current offline integration verifies extraction, retrieval, API and frontend contracts with mocked Gemini. The local chat path uses an authorized graph and provider credentials; cloud integration, Neptune schema-v2 import/export and browser upload are not complete.
- Original 2025 source PDFs, derived data, drug-label records and team deliverables are retained outside this public edition. Use publisher-authorized materials for new graphs.
- An [Apache-2.0 license file](LICENSE) is present; rights over team contributions, remaining fixtures and third-party material require confirmation before redistribution or commercial use.

See the [release plan](docs/portfolio-release.md) and [verification records](docs/verification.md) for technical and rights boundaries.
