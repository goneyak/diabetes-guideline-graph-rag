# Dataset review and annotation gate

**Research record (2026).** The figures below describe an early corpus run; they are not current V8 inventory counts. See the [final V8 decision](v8-primary-extraction-pilot.md) for the retained research baseline.

Original-repository PR #7 real-corpus CI ([run](https://github.com/goneyak/graph-rag-llm-diabetes/actions/runs/47986556516)):
17 PDF files, 323 pages, 983 candidate chunks, 661 recommendation candidates,
65 table candidates, 727557 excluded reference characters, zero empty pages.
These are extraction results, not verified clinical coverage. 318 pages were
flagged for column reading order, 16 for undetected tables despite a caption.

For separately authorized corpus research, run from the repository root with a fresh output directory:

    python packages/lambda/src/guideline_ingestion.py prepare --input-dir /absolute/path/to/authorized-pdfs --output-dir /tmp/gpai-review
    python packages/lambda/src/dataset_review.py --input-dir /absolute/path/to/authorized-pdfs --output-dir /tmp/gpai-review

The review packet binds PDF bytes, manifest, page layout file hashes and prompt.
It verifies exact extracted-body character coverage (whitespace gaps permitted),
chunk identities and page counts. Review every original page against its layout
and chunks, especially column order, recommendation grades, table cells, page
continuations and exclusions. Complete page_review.csv with ACCEPT, reviewer,
and notes only after checking. If a page is wrong, correct the parser and
regenerate in a new directory rather than approving it. The packet cannot
independently certify the reviewer or clinical correctness.

No Bedrock call is permitted through the production annotation CLI until the
packet and every page decision pass validation. The original manifest hash
approval is still required. Annotation configuration binds the review CSV hash.

The review summary estimates one call per chunk and a maximum of three attempts
per chunk; approximate input tokens use four characters per token (not a model
tokenizer); max output uses the configured 4096 tokens per attempt. This is not
a price quote. Use the selected model's actual pricing and token accounting
before spending; run a representative pilot before full annotation. CI uses no
model, leaves all review decisions PENDING, and uploads the review packet with
the layout artifact. Existing graph and old annotated data are unchanged.
