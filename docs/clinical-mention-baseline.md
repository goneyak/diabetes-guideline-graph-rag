# Local entity extraction baseline (research only)

PR #22 merged; real source review remains 0/50. This PR implements a
zero-dependency dictionary/regular-expression baseline, not a trained
NER model. No external inference or GPU. All 12 types and the limited
lexicon are frozen for this baseline. Some types have no rules yet;
that is intentional and must appear as missed gold mentions, not be
removed from scoring. Numeric patterns are deliberately narrow and can
still confuse clinical context; no output asserts a clinical relation,
dose recommendation, negation or diagnosis. Do not build a clinical KG
from unreviewed mentions.

Schema: each mention has type, start, end and surface. Offsets are
zero-based Unicode Python character positions within the exact original
chunk, end exclusive. The prediction record retains chunk identity,
digest and native page provenance. Same-type overlapping lexical hits
choose the longest; different-type overlaps are allowed. No terminology
code mapping or relation inference yet. Gold labels are independently
annotated; COMPLETE plus reviewer permits an explicitly empty list.
PENDING is never treated as negative. Exact typed-span micro and
per-type precision, recall and F1; undefined ratios are null. Synthetic
tests demonstrate metric correctness, not real accuracy.

First complete the source-fidelity review in the PR #21 CSV, following
the PR #22 gate. Then annotate accepted chunks independently in the blank
gold JSON template, using the chunk ID and original text from the pilot
packet. See TYPES in clinical_mentions.py. Mark each accepted chunk
COMPLETE only after checking all entity mentions. Reject uncertain source
chunks in the CSV; rejected chunks are not scored. The gold template
contains no predictions, to reduce anchoring. Gold review and source
review are separate judgments.

Run with baseline, packet, reviewed CSV, and optionally --gold with the
completed labels. --prepare-gold only produces the blank template and
never calls extraction. The extraction CLI recomputes the subset release
from the actual immutable source packet and CSV. No predictions are
permitted while source review is pending. This is research-only; no graph
promotion. CI verifies synthetic offsets/metrics and real pending block.

Next compare a locally runnable pretrained biomedical NER (disease and
medication benchmark first) against the same gold spans; choose a model
after checking license, CPU runtime and supported label mapping.
Do not assume an external model covers all 12 categories. Keep the
existing V8 parser and full-corpus gate unchanged.
