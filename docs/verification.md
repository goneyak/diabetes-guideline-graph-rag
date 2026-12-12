# Verification and research scope

Public-edition audit snapshot: 2026-12-09, main commit `58c49b86c7285f9a37cdf0ab789470e8e27c9b74`. The original team repository and its historical audit are retained privately. This page distinguishes independently accessible public CI from historical research records.

## Engineering verification

| Workflow | Public evidence | Commit |
| --- | --- | --- |
| Graph RAG offline regression tests | [48219316573](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48219316573) | `58c49b86` |
| Graph RAG offline regression tests | [48199884831](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48199884831) | `b8cf9013` |
| Python runtime installation smoke | [48199884991](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48199884991) | `b8cf9013` |
| CDK backend package and synth | [48199884697](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48199884697) | `b8cf9013` |
| Frontend build and API contract | [48199884735](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48199884735) | `b8cf9013` |
| Local cross-runtime integration | [48199884871](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48199884871) | `b8cf9013` |

All listed runs succeeded. The five initial public-edition checks ran on the initial public commit; only the offline regression check is established here for the later documentation commit. These are software checks using offline fixtures where applicable, not clinical accuracy, live cloud acceptance, or real-corpus evaluation. See [setup](setup.md).

## December 11 retrieval integrity update

[PR #5](https://github.com/goneyak/diabetes-guideline-graph-rag/pull/5), head `4d0ef276`, merged as `db8a883`, adds validation of schema-v2 mention evidence identity and a regression case. Offline regression ([48766188375](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48766188375)), CDK packaging/synth ([48766188343](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48766188343)), local cross-runtime integration ([48766188356](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48766188356)) and runtime installation ([48766188417](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48766188417)) all passed on the PR head. These are software checks, not a rerun of the original clinical benchmark.

## December 12 documentation checkpoint

Public PR #8 passed [offline regression 48767782065](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48767782065). Main `de012f2` passed [48911732401](https://github.com/goneyak/diabetes-guideline-graph-rag/actions/runs/48911732401). Its non-Markdown files match the tested PR #5 head.

## Research evidence

- [Five-engine parser benchmark](a03-parser-benchmark-results.md): 120 completed extractions on 24 risk-enriched pages; identified symbol, layout and rotated-table problems. Completion and timing do not measure clinical accuracy.
- [Layout audit](a03-layout-quality-audit.md): early candidate corpus defect discovery, not representative prevalence estimates.
- [V8 research decision](v8-primary-extraction-pilot.md): 936 candidate chunks, 420 eligible candidates, 50 frozen sample items. Docling intersection was not adopted.
- [Pilot review](pilot-review-gate.md): immutable 50-item packet, 25 recommendation-containing and 25 prose across 16 chapters and 40 pages; all originally pending. No completed source review is established by the repository evidence.
- [Mention evaluation](clinical-mention-baseline.md): frozen 12-type rule baseline and exact typed-span scoring, no recorded real-corpus gold performance.
- [Assertion ontology](clinical-assertion-ontology.md): additive 13-type assertion candidate schema and seven Silver design cases, not a gold extraction benchmark.

The [original team benchmark](../README.md#original-team-research-2025) is reported separately in the README. No new clinical precision/recall/F1, retrieval hit rate, answer factuality, clinical utility, or production latency is claimed for the revised implementation.

The research evidence above is historical: the source corpus and original review materials are not distributed in this edition. The counts describe the historical research runs; the public software checks use offline fixtures.

## Deferred research and outstanding release conditions

- Independent source review, gold labels, comparative retrieval and clinical answer evaluation.
- Live model/cloud verification, dependency and secret review, and rendered browser acceptance.
- A rights-cleared standalone demo and confirmed collaborator permission to publish and license shared code.

## Repository hygiene and release boundaries

The public main tree at the snapshot contains 157 tracked files. The historical guideline PDFs, chunk and annotation data, drug-label corpus, historical generated graph and Gremlin artifacts, original team report and poster are not present in that tree. The sample graph CSV under `packages/lambda/examples/` still requires provenance confirmation. This inventory does not establish absence of restricted excerpts in other files, full-history cleanliness, or publication rights. The private historical archive is not public verification evidence. See [release plan](portfolio-release.md).

## Portfolio interpretation

The repository demonstrates healthcare-domain-aware evidence modeling, conservative retrieval, provenance, research evaluation design, and regression/integration engineering. It does not demonstrate a clinically validated model, deployed production service or new measured clinical benefit. Original team artifacts should be clearly distinguished from subsequent individual maintenance and research work. Claims of individual authorship should be supported by actual contribution history.
