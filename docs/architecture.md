# System architecture

[Project overview](../README.md) · [Setup](setup.md) · [Verification](verification.md) · [Documentation index](README.md)

## 1. Separate research, local runtime and cloud paths

```mermaid
flowchart TD
    subgraph Offline["Offline research and review"]
        PDF["17 guideline PDF files"] --> Prep["guideline_ingestion.py prepare"]
        Prep --> V8["V8 manifest + exact page spans"]
        V8 --> Gate["Full-corpus or research subset review gate"]
        Gate --> Research["Independent gold / mention baseline / assertion candidates"]
        Research -. "No automatic graph promotion" .-> Builder["unified_graph_builder.py"]
        Drug["Structured historical drug records"] --> Builder
        OldChunks["Historical chunk annotations"] --> Builder
        Builder --> V2["Schema v2 JSON (new output only)"]
    end
    subgraph Local["Implemented local runtime"]
        Legacy["Historical demo JSON"] --> Load["local_http_server.py"]
        V2 --> Load
        UI["React Chat"] --> API["POST /api/chat"]
        Load --> API
        API --> Extract["Gemini entity extraction"]
        Extract --> Match["Typed lexical lookup"]
        Match --> Evidence["CONTAINS + MENTIONS traversal"]
        Evidence --> Gen["Gemini answer prompt"]
        Evidence --> Graph["Selected evidence subgraph"]
        Gen --> Response["HTTP JSON"]
        Graph --> Response
        Response --> UI
    end
    subgraph Cloud["Experimental cloud infrastructure"]
        S3["S3 legacy JSON / CSV"] --> Lambda["Graph processor Lambda"]
        Lambda --> Neptune["Neptune"]
        APIGW["API Gateway"] --> ChatLambda["Chat Lambda: graph unavailable"]
        CF["S3 / CloudFront"] --> APIGW
    end
```

The experimental chat Lambda has no configured Neptune graph provider. Do not infer one from the presence of both CDK stacks. Schema v2 is not supported by the Neptune loader. The local runtime uses a flat in-memory graph, not vector search or a remote graph database.

## 2. Local graph contract

| Record | Key fields |
| --- | --- |
| Document | Stable ID, source filename, document SHA-256 when available |
| Chunk | Original text, source, page, extracted-page offsets, annotation and structure metadata when available |
| Entity | Type-scoped identity key, name, surface forms and categories |
| Edge | Stable ID, source, target, type, weight, evidence records |
| Evidence | Stable ID, chunk or drug-label-section source, review flags and location where available |

`CONTAINS` links Document → Chunk; `MENTIONS` links Chunk → typed Entity. Historical filename-only provenance is marked explicitly when rebuilding from legacy annotations. Drug-label section records remain distinct from guideline mentions; drug retrieval is not enabled in chat. Clinical assertion candidates are separate, review-required structures, not automatic clinical predicates.

The runtime uses a conservative safe graph view. Only supported structural or typed drug-label-section edges are exposed; guideline context uses eligible mentions and a unique document source. Schema-v2 mentions must carry eligible evidence whose kind, chunk ID, source and provenance match the linked chunk; conflicting document hashes are excluded. Excerpts are ranked by distinct matched entities and stable chunk ID, bounded to eight chunks and 12,000 source characters by default without truncating individual excerpts. This is a deterministic retrieval heuristic, not a validated relevance ranking.

## 3. API contract

| Endpoint | Behavior |
| --- | --- |
| GET /health | Process liveness, not model readiness |
| GET /api/graph | Bounded preview with endpoint-consistent edges |
| POST /api/graph/query | Typed node lookup or connections |
| POST /api/chat | Answer plus optional evidence subgraph |
| GET /diabetes_care/<chapter>.pdf | Local allowlisted source document |
| POST /api/graph/upload | 501: not implemented |

Chat returns 400/413 for invalid or oversized messages, 503 for missing graph/model configuration, 502 for model service failure, and 200 for a valid answer or evidence-insufficient abstention. Frontend validates configured endpoints and response shape, and displays graph details via React text rather than raw HTML. PDF links require explicit document identity and the local source route.

## 4. Deployment boundary

CDK defines frontend hosting, API Gateway/chat Lambda and separate S3/graph processor/Neptune infrastructure. CI verifies backend asset packaging and synthesis; it does not deploy AWS resources. The legacy loader checks scalar properties and references; direct Gremlin text export is creation-only and review-only. No verified v2 round trip, migration, cloud authentication, or clinical production architecture exists. See [local testing](../packages/lambda/docs/local-testing.md).
