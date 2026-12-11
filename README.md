# GP AI — Diabetes Guideline Q&A with Graph-RAG

**Evidence-grounded retrieval and knowledge engineering for clinical guidelines.**

GP AI is a research prototype that connects diabetes guideline passages to typed clinical entities, retrieves relevant evidence for a natural-language question, and presents a generated answer alongside an inspectable evidence subgraph.

The project explores how graph-based retrieval and source provenance can make guideline question answering more transparent.

[Architecture](docs/architecture.md) · [Quickstart](#quickstart) · [Evaluation](#evaluation-and-results) · [Verification](docs/verification.md)

`Python` · `Gemini` · `React` · `Cytoscape.js` · `AWS CDK (experimental)`

## Problem and research objective

Clinical guidelines contain recommendations whose interpretation depends on the disease, intervention, patient population and surrounding conditions. Finding the relevant passages is only part of the problem: a system must also preserve the context and identify where its evidence came from.

This project investigates whether a graph of typed clinical mentions can improve evidence retrieval over conventional text search while preserving source context and avoiding unsupported clinical relationships.

The implemented system is a conservative graph-retrieval baseline. Comparative retrieval effectiveness remains an open research question.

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

The runtime ranks eligible excerpts by matched entities and stable chunk identifiers, preserving full excerpt boundaries within a bounded context. It returns an evidence subgraph that can be inspected alongside the answer. This is a deterministic retrieval heuristic, not a validated clinical relevance ranking.

## Example workflow

*Illustrative synthetic scenario, not a recorded live-model result or clinical recommendation.*

| Step | Example |
| --- | --- |
| Question | Is Example Therapy recommended for Example Condition? |
| Entity extraction | Disease: Example Condition; medication: Example Therapy |
| Retrieval | Locate matching entity nodes and traverse to linked source chunks |
| Evidence | Synthetic passage: “Example therapy is not recommended.” |
| Response | Generate an answer constrained by the retrieved context and return the evidence subgraph |

When no eligible evidence is found, the runtime abstains. Model-service failures are reported separately. Citation instructions and abstention do not guarantee clinical correctness.

## Evaluation and results

### Original team research (2025)

The original Team #178 final report (Section 5) reports a question-answering benchmark using 80 text-only sample questions from the MRCP UK SCE in Endocrinology and Diabetes, excluding three image-based questions. Answers were scored against the official answer key.

| System | Reported accuracy |
| --- | ---: |
| GP AI (Graph-RAG with Gemini) | 65% |
| Gemini (no retrieval) | 65% |
| GPT-4 | 62.5% |

The reported result suggests that graph augmentation preserved aggregate accuracy relative to Gemini while providing inspectable retrieval context. It does not establish superiority over conventional RAG, clinical validity, or a passing result on the full professional examination. The original report and underlying project materials are retained privately; item-level predictions and scoring records have not been located for independent verification. These results have not been reproduced with the revised implementation.

The original team report also records a historical graph with 5,488 nodes and 39,929 edges. These are reported historical inventory counts, not a measurement of the revised schema-v2 graph.

### Subsequent engineering verification

| Evidence | Recorded result | Interpretation |
| --- | --- | --- |
| Engineering CI | 5 initial public-edition workflows passed | Installation, regression, frontend contract, CDK packaging and local integration checks |
| Parser benchmark | 5 engines × 24 targeted pages = 120 completed extractions | Execution coverage and discovery of layout, symbol and rotated-table issues |
| V8 extraction pilot | 936 candidate chunks; 420 eligible; 50 frozen review items | Historical research and review protocol; independent source review not established |
| Clinical assertion ontology | 13 candidate types; 7 Silver design cases | Schema design and test cases, not a gold extraction benchmark |

The offline integration test exercises real PDF extraction, graph serialization, local HTTP requests and the frontend API client with **mocked Gemini responses**. Historical real-corpus research counts are not independently reproduced by this public edition.

**Next research milestone:** compare the existing graph baseline with BM25, dense and hybrid retrieval using the same authorized corpus, frozen queries and independently reviewed relevance labels. Planned measures include Recall@K, MRR, nDCG, latency and abstention.

No comparative retrieval scores, independently verified clinical accuracy, live-model performance of the revised implementation or production latency have been established. See [verification records and CI links](docs/verification.md) and the [evaluation protocol](docs/portfolio-release.md#p04--comparative-evaluation-protocol).

## Project origin and engineering history

Originally developed as a five-member Georgia Tech academic project (Team #178). The original team deliverables and history are retained privately; this repository is a separate public code edition.

### My contribution

My focus in the original team project, as recorded in my project notes and CV, was healthcare-domain data and knowledge engineering:

- Processed ADA diabetes guidelines and DailyMed drug-label information for structured biomedical extraction.
- Designed biomedical entity categories, clinical intent taxonomies and schema-guided LLM extraction prompts.
- Contributed to the team's graph-based question-answering approach, including entity-based retrieval and source-linked evidence.

These are self-reported areas of contribution, not exclusive ownership of the shared implementation. The original report describes comparable overall effort across the five team members; the original Git history does not independently establish every individual's responsibilities.

### Subsequent engineering maintenance (2026)

The later repository audit and maintenance include document parsing and review protocols, typed graph identity and provenance, retrieval safeguards, API contracts, infrastructure packaging and regression testing. Clinical assertion modeling remains an exploratory extension. These are repository-level outcomes under subsequent maintenance, not claims of sole authorship or of newly validated clinical performance.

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

The original demo graph is excluded from this public edition. The historical command `npm run lambda:test` requires `packages/lambda/examples/unified_diabetes_graph.json` and will fail if that file is absent. A standalone synthetic browser demo is not yet provided.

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

## Limitations, data and licensing

- Research prototype; not clinically validated or intended for patient-specific decisions. Generated answers may contain unsupported claims.
- Independent source review, gold evaluation, live Gemini/browser testing and production performance validation remain outstanding.
- Cloud chat lacks a deployed graph provider and configured Gemini credentials. Schema-v2 Neptune import/export is blocked; browser upload is not implemented (HTTP 501).
- The 2025 guideline PDFs, derived chunks, annotations and graphs, structured drug-label records and original team deliverables are excluded. Obtain source materials under the applicable publisher terms.
- An [Apache-2.0 license file](LICENSE) is present, but rights over original team contributions, remaining fixtures and third-party material have not been fully confirmed. The code license does not grant rights to source materials. Verify permissions before redistribution or commercial use.

See the [release plan](docs/portfolio-release.md) for outstanding rights and validation gates.
