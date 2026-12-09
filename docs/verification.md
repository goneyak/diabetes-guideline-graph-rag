# Verification and remaining limitations

Audit snapshot: 2026-12-08, baseline of this documentation update [4b3f345](https://github.com/goneyak/graph-rag-llm-diabetes/commit/4b3f345143bc57ab509e9cbc1d3610d04a5d3f73). Evidence below distinguishes measured checks from claims not established by testing.

## Engineering verification

PR [#34](https://github.com/goneyak/graph-rag-llm-diabetes/pull/34) was merged after all five applicable workflows passed on head `c11fd37910f594ab5d036c609eee35ef16210e9a`.

| Workflow | Evidence | Scope |
| --- | --- | --- |
| Graph RAG regression | [48060953548](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/48060953548) | Unit tests and targeted real-corpus parser checks |
| Python runtime installation | [48060953717](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/48060953717) | Installed SDKs, pip check, imports, local server smoke |
| CDK backend package and synth | [48060953537](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/48060953537) | Lambda packaging/import and backend synthesis, no deploy |
| Frontend build and API contract | [48060953631](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/48060953631) | Node 22, frontend tests/build |
| Local cross-runtime integration | [48060953682](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/48060953682) | Actual PDF extraction (synthetic source), graph serialization, loopback HTTP, JS API module and PDF digest; Gemini mocked |

These are passing PR checks, not live-system acceptance tests or medical performance measures. See [setup](setup.md) for commands.

## Research evidence

- [Five-engine parser benchmark](a03-parser-benchmark-results.md): 120 completed extractions on 24 risk-enriched pages; identified symbol, layout and rotated-table problems. Completion and timing do not measure clinical accuracy.
- [Layout audit](a03-layout-quality-audit.md): early candidate corpus defect discovery, not representative prevalence estimates.
- [V8 research decision](v8-primary-extraction-pilot.md): 936 candidate chunks, 420 eligible candidates, 50 frozen sample items. Docling intersection was not adopted.
- [Pilot review](pilot-review-gate.md): immutable 50-item packet, 25 recommendation-containing and 25 prose across 16 chapters and 40 pages; all originally pending. No completed source review is established by the repository evidence.
- [Mention evaluation](clinical-mention-baseline.md): frozen 12-type rule baseline and exact typed-span scoring, no recorded real-corpus gold performance.
- [Assertion ontology](clinical-assertion-ontology.md): additive 13-type assertion candidate schema and seven Silver design cases, not a gold extraction benchmark.

No clinical precision/recall/F1, retrieval hit rate, answer factuality, clinical utility, or production latency result is claimed without a corresponding validated dataset and run.

## Audit disposition

| Area | Merged evidence | Unresolved |
| --- | --- | --- |
| A01–A03 data and research | [Defect register](defect-register.md), [#25](https://github.com/goneyak/graph-rag-llm-diabetes/pull/25) | Source review, gold labels, clinical validation, release |
| A04–A07 runtime/infrastructure | [#26](https://github.com/goneyak/graph-rag-llm-diabetes/pull/26)–[#29](https://github.com/goneyak/graph-rag-llm-diabetes/pull/29) | Live cloud and credentials, dependency audit |
| A08 chat | [#30](https://github.com/goneyak/graph-rag-llm-diabetes/pull/30) | Real Gemini model and cloud graph provider |
| A09 graph export / direct execution | [#31](https://github.com/goneyak/graph-rag-llm-diabetes/pull/31), [#32](https://github.com/goneyak/graph-rag-llm-diabetes/pull/32) | Live Neptune parser/engine and v2 adapter |
| A10 frontend | [#33](https://github.com/goneyak/graph-rag-llm-diabetes/pull/33) | Rendered browser E2E, real upload not implemented |
| A11 integration | [#34](https://github.com/goneyak/graph-rag-llm-diabetes/pull/34) | Live model, cloud, clinical quality and performance |

## Repository hygiene and release blockers

The current tree contains no tracked .env or obvious key-file names (filename inventory only, not a secret scan of file contents or history). Previous audit found environment logging and npm audit findings; rotate previously exposed credentials and perform a dedicated secret/dependency review. Historical generated artifacts are retained rather than deleting evidence or rewriting Git history. Their sizes include approximately 19 MB drug JSON, 26 MB Gremlin text and 28 MB historical graph JSON. Do not execute historical Gremlin examples or treat historical relation visualizations as verified clinical statements. Third-party material and original team-project attribution/rights need review before portfolio redistribution.

## Portfolio interpretation

The repository demonstrates healthcare-domain-aware evidence modeling, conservative retrieval, provenance, research evaluation design, and regression/integration engineering. It does not demonstrate a clinically validated model, deployed production service or new measured clinical benefit. Original team artifacts should be clearly distinguished from subsequent individual maintenance and research work. Claims of individual authorship should be supported by actual contribution history.
