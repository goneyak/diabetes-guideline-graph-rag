# Lambda Local Testing

This document describes local development for the Lambda package after runtime and support assets were separated.

## Folder Layout

- `src/`: runtime Python handlers and support modules
- `examples/`: sample graph payloads used for local testing
- `docs/`: local testing and Neptune helper documents
Historical research notebooks and generated clinical graph assets are retained in the private research archive rather than this public tree.

## Start Local API Server

For an offline integration check, run `python packages/lambda/tests/local_e2e_smoke.py` from the repository root. For interactive chat, provide a compatible graph built from authorized material:

```bash
cd packages/lambda/src
python load_env.py python local_http_server.py --port 3001 --graph-file /absolute/path/to/graph.json
```

The historical `npm run lambda:test` command requires the original graph JSON, which is not distributed in the public repository. See the [setup guide](../../../docs/setup.md).

## Alternate Local Test Inputs

```bash
cd packages/lambda
npm run local:test:json
npm run local:test:sample
```

`local:test:json` uses `examples/sample-graph.json`.

`local:test:sample` uses the legacy `examples/sample-graph.csv`; its provenance is under review. These samples are for graph-format inspection, not evidence-grounded clinical chat.

## Local Endpoints

- `GET /health`
- `GET /api/graph?limit=100`
- `POST /api/chat`
- `POST /api/graph/query`
- `POST /api/graph/upload` (501; no ingestion service)

## Environment Variables

For live local chat, set `GEMINI_API_KEY` and explicitly configure an available `GEMINI_MODEL` in `packages/lambda/.env`. The historical model default is `gemini-1.5-pro`. Neptune settings (`NEPTUNE_ENDPOINT`, `NEPTUNE_PORT`) apply only to the separate experimental cloud loading path, not local chat or offline tests.

If `GEMINI_API_KEY` is missing after a graph is loaded, the chat endpoint returns `503` with `Server configuration error`. Set `GEMINI_MODEL` explicitly to a model available to your account; the historical default has not been live-validated.

## Notes

- This repository is a research and educational prototype.
- Responses should be interpreted as evidence-guided support output, not direct clinical deployment guidance.

## Legacy Neptune ingestion limitations

The S3 loader accepts validated legacy JSON label/properties records or the two-section CSV example. Node IDs and supplied edge IDs are native Gremlin IDs; missing edge IDs are deterministic. A sequential retry of the same record uses the same IDs. Property changes without an explicit edge ID can produce a new edge; existing conflicting IDs fail. No migration of historical records, transaction across a whole graph, concurrent retry guarantee or live Neptune integration is established. Schema v2 remains blocked; use local JSON for v2. A failed asynchronous S3 ingestion raises an exception rather than reporting a successful Lambda invocation. The local upload endpoint is not implemented and returns HTTP 501.

## Chat API status contract and cloud limitation (A08)

The current Chat Lambda does not load an in-memory graph from S3 or Neptune, and the CDK stack does not provision Gemini credentials. Deploying the stack does not make clinical retrieval operational. Do not expose it publicly as a clinical service; authentication, graph-source configuration, and a live integration check remain outstanding. Local mode explicitly loads the graph through local_http_server.py.

- 400: invalid JSON/message or malformed API Gateway base64 body.
- 413: message exceeds the existing 16,000-character limit.
- 503: graph unavailable or model credentials not configured; no inference attempted.
- 502: extraction/generation request or model response failed.
- 200: valid retrieval (including the existing evidence-insufficient response when no excerpt matches), or a generated answer with the existing graph visualization contract.

No model, retrieval ranking, ontology, corpus, or clinical claims have been changed. Live Gemini and Neptune behavior is not verified by mocked regression tests.

## Offline legacy Gremlin exporter (A09)

`python packages/lambda/src/graph_to_neptune.py --input <legacy-flat-graph.json> --output <new-review-file.txt>`

The exporter preflights IDs, types, references and property values, uses native element IDs, and emits creation-only Gremlin text. Missing legacy edge IDs are derived deterministically from the record; identical duplicates are rejected rather than silently dropped. Lists and dictionaries are JSON-encoded property strings, and nulls are omitted, as in the historical export convention. This does not constitute a lossless Neptune schema-v2 round trip. Schema v2 remains blocked for Neptune; use the original local JSON for provenance-preserving research. The command requires a new output path and never creates an S3 manifest. Historical Gremlin output is not Neptune bulk-loader CSV. Do not run the historical commands or replay creation-only statements into an existing database. No live parser/engine verification was performed; generated text is for review. Actual Neptune parser/engine compatibility still requires live verification. Historical clinical predicates are not validated claims.

### Direct execution (A09 follow-up)

The direct script is for explicitly reviewed creation-only statements against a fresh isolated test target; it is not a validated migration tool. It requires an explicit input, a TLS WebSocket endpoint, AWS credentials/region, and the `--execute-reviewed-script` acknowledgement. No credentials are resolved on import. It stops at the first failed or ambiguous statement without retries and reports confirmed, failed/unknown, and unsubmitted counts; reconcile target state before any further execution. The historical batch/retry options are intentionally removed. The test suite uses mocked credentials and remote calls only; do not infer live authentication or transaction guarantees.

A11: run `python packages/lambda/tests/local_e2e_smoke.py` from the repository root for the loopback cross-runtime integration test (synthetic PDF and mocked model, real graph serialization and frontend API client). See `docs/setup.md` for scope and limitations.
