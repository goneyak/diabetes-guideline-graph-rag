# Local setup and verification

This guide covers local setup for the Graph-RAG diabetes prototype monorepo.

## 1. Prerequisites

- Node.js 22 (frontend and CDK CI)
- npm 9+
- Python 3.12 (supported local CI runtime)
- AWS CLI and credentials only for separately authorized cloud experiments

## 2. Initialize Environment Files

```bash
cp .env.example .env
cp packages/infrastructure/.env.example packages/infrastructure/.env
cp packages/lambda/.env.example packages/lambda/.env
cp packages/frontend/.env.example packages/frontend/.env
```

For real local chat, configure `GEMINI_API_KEY` and an available `GEMINI_MODEL` in `packages/lambda/.env`. No AWS credentials are required for offline tests or local graph browsing. AWS account configuration is relevant only to the experimental cloud path.

## 3. Install Dependencies

```bash
npm ci --workspace packages/frontend --include-workspace-root=false
python -m venv .venv
# Activate the virtual environment for your shell.
python -m pip install -r packages/lambda/src/requirements.txt
python -m pip check
npm --prefix packages/lambda test
```

## 4. Local Development Flow

For a self-contained offline check, run `python packages/lambda/tests/local_e2e_smoke.py` from the repository root after installing the dependencies above.

For interactive local chat, supply a compatible graph JSON built from authorized material. Configure Gemini in the Lambda environment, then start the backend from the repository root:

```bash
cd packages/lambda/src
python load_env.py python local_http_server.py --port 3001 --graph-file /absolute/path/to/graph.json
```

From a second terminal at the repository root, run `npm --prefix packages/frontend start`. Verify backend liveness at `http://localhost:3001/health`.

The historical `npm run lambda:test` command expects the original graph at `packages/lambda/examples/unified_diabetes_graph.json`, which is excluded from the public tree. It is not the default public quickstart.

## 5. Build Frontend

```bash
npm --prefix packages/frontend run build
```

## 6. Optional CDK packaging and synthesis (research only)

Before synthesis or any deployment, build the Python 3.12 Linux x86_64 assets and the frontend:

```bash
npm ci --workspace packages/frontend --workspace packages/infrastructure --include-workspace-root=false
python packages/lambda/scripts/package_lambda.py
npm --prefix packages/frontend run build
npm --prefix packages/infrastructure run build
npm run synth
```

Rebuild the Lambda assets after runtime source/dependency changes. Generated assets are ignored by Git; synthesis fails rather than using an unbundled source directory. The backend-only CI checks real packaged SDK imports and CDK synthesis. Cloud deployment remains experimental: the chat Lambda has no deployed graph provider or configured Gemini credential, the v2 Neptune adapter is blocked, and live engine/authentication compatibility is unverified. No AWS resources are created by the CI.

## 7. Useful Commands

```bash
npm run smoke
npm --prefix packages/lambda test
python packages/lambda/tests/local_e2e_smoke.py

# Optional sample graph inspection (not a clinical Q&A dataset):
npm --prefix packages/lambda run local:test:json
```

## Local API boundaries

The local server defaults to 127.0.0.1; --host explicitly overrides it for trusted development environments. It is not a production authenticated server. PDF access is restricted to the 17 chapter filenames. Graph preview limit is 1–10000; request bodies are limited to 64 KiB and chat messages to 16000 characters. Invalid input returns 400 or 413. Preview edges must reference returned nodes.

## Runtime configuration and limitations

The environment loader no longer prints variable values or command arguments. If a key has previously appeared in local/CI logs, rotate it and review log access. The local graph server can start without AWS credentials or Gemini credentials; real chat requires a valid provider key and available configured model. Python 3.12 dependency installation, real SDK imports, local HTTP startup and mocked S3 JSON smoke are checked in CI. Backend CDK packaging and synthesis are checked separately in CI. Live cloud calls, authentication and runtime wiring remain outstanding. Python transitive dependencies are not fully locked.

## Frontend contract (A10)

The frontend requires an explicit, full chat endpoint URL. A build-time `REACT_APP_API_ENDPOINT` overrides runtime configuration; otherwise `/runtime-config.json` is used. Local development uses `http://localhost:3001/api/chat`; a non-loopback page cannot use a loopback endpoint, and remote endpoints must use HTTPS. For a cloud build, omit the local build-time override so deployment runtime configuration can be used. No request is sent if configuration is absent/invalid. Use only trusted configuration and never enter identifiable patient data. The UI distinguishes 502 model errors and 503 service unavailability from a successful answer with insufficient evidence.

Graph records are rendered as React text, preserving original node/edge attributes for inspection. Source links are restricted to local chapter PDFs through explicit graph document provenance, not inferred from arbitrary chunk IDs. The upload screen is reference-only because no real browser ingestion endpoint exists; the local endpoint explicitly returns HTTP 501 rather than simulating upload success. The small legacy sample graphs illustrate graph file formats; they are not clinical evidence or an approved Q&A corpus.

Only public `REACT_APP_*` dotenv settings are passed from the frontend file; root dotenv values are not copied wholesale or printed. Do not place secrets in public frontend variables. Run `CI=true npm --prefix packages/frontend test -- --watchAll=false --runInBand` and `npm --prefix packages/frontend run build` for offline frontend validation. Real cloud/Gemini/Neptune and browser end-to-end behavior remain unverified.

## Local cross-runtime integration (A11)

Run `python packages/lambda/tests/local_e2e_smoke.py` with Python dependencies and Node 22 installed. The test creates a synthetic PDF, extracts text with PyMuPDF, exports schema-v2 graph JSON, reloads it through the real local API, and calls the actual frontend API module via Node native fetch. It checks provenance and source file SHA-256 across the response, evidence links, no-match abstention, model failure status, and unsupported upload. Only Gemini responses are fixtures; the HTTP server and client run on loopback. This is a cross-runtime contract test, not a rendered-browser test, clinical accuracy evaluation, or live cloud integration. No corpus artifact is modified.

## Optional schema-v2 local graph

Build a separate graph from your own authorized annotation and structured drug files (not included in this repository). This is not a reviewed clinical release:

```bash
python packages/lambda/src/unified_graph_builder.py --chunks-dir /absolute/path/to/annotated-chunks --drug-file /absolute/path/to/drug-records.json --output /tmp/gpai-graph-v2.json
cd packages/lambda/src
python load_env.py python local_http_server.py --port 3001 --graph-file /tmp/gpai-graph-v2.json
```

The output must not exist. For a cloud build, avoid compiling local endpoint overrides into the frontend. See [verification](verification.md) for the tested scope and remaining blockers.
