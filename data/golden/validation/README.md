# Validation Human Gold

**Pending human annotation: 1,000 inputs, zero reviewed answers.**

Authoritative unlabeled inputs: [queries](../../queries/validation/queries.jsonl).
The [release manifest](release.json) binds their byte hash and count. No query snapshot or label records are published here yet.

Follow the [annotation protocol](../../annotation.md). On completed human review, place the exact approved `queries.jsonl` snapshot beside `labels.jsonl`, retain stable query IDs and embedded query text, and record artifact hashes, reviewers, review date and the policy hash in `release.json` with `status=human_reviewed`. `validate_gold.py --split validation --require-complete` checks identity and answer provenance before scoring. Gold files are ignored until an intentional reviewed release.

Teacher checks and Student setting/checkpoint selection share these answers. Report all such scores as development evidence; they are not independent final evaluation.
