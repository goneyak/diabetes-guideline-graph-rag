# Research extraction pilot review gate

**Research record (2026).** Defines the frozen sample and explicit review process. This is separate from the supported local chat runtime.

PR #21 merged; actual pilot run 48004778563 passed with 50 candidates,
25 recommendation-containing and 25 prose, 16 chapters and 40 pages.
Packet digest c534b0beacd6a5322dd04576b6a9b7ecf09602fcbe21ab1352769db1e7d6a5ba.
No accepted clinical review yet. Chapter 11 is not represented.

For separately authorized review, obtain the historical pilot artifact if still retained. In pilot-review.csv,
compare each chunk against its original PDF page, not just native extracted text.
Read preceding/following context and adjacent pages if necessary.
For text_integrity, semantic_completeness and clinical_fidelity use
PASS, FAIL or UNCERTAIN. Accept only if all three PASS; otherwise REJECT.
Supply reviewer identity and specific notes. All 50 decisions must be completed.
Do not change evidence fields or the original packet. A reviewer may reject
any number of chunks; rejected chunks never enter the research extraction set.
This review assesses source fidelity and context, not current clinical validity.

Example release command after real human review:
```bash
python packages/lambda/src/pilot_review_gate.py \
  --baseline /path/to/v8-layout-audit \
  --packet /path/to/pilot-manifest.json \
  --review /path/to/reviewed-pilot-review.csv \
  --output /path/to/reviewed-pilot-release.json
```
The gate binds immutable packet, baseline, PDF bytes, exact source spans,
and CSV evidence. It rejects pending, inconsistent, altered or duplicate rows.
The output is a new research-only subset, not a production manifest or
clinical approval. Review identity is self-reported, not authentication.
CI verifies the actual pending packet is blocked; test approvals are synthetic
fixtures only. No clinical review is fabricated. No model calls and no
graph changes. The existing full-corpus annotation gate remains unchanged.

The later [mention baseline](clinical-mention-baseline.md) and [assertion schema](clinical-assertion-ontology.md) preserve span-based evaluation design and explicit assertion context. Further evaluation is deferred; co-occurrence does not establish clinical facts.
