# Test Human Gold

**4,999 reviewed answers retained; release completion is blocked against 5,000 authoritative queries.**

[queries.jsonl](queries.jsonl) is a byte-for-byte copy of the unchanged [unlabeled source](../../queries/test/queries.jsonl). [labels.jsonl](labels.jsonl) preserves the supplied answer bytes. The packet excludes `EN2-1bd9583ce272aaf141da` (original `violation` stratum; reviewer note: `delete this query`). The import does not change dataset allocation or manufacture its missing answer. The original 4,999-query packet snapshot is retained privately and hash-addressed in the [release manifest](release.json).

The release status is `blocked_query_alignment`. A separately authorized, versioned query-allocation revision or a reviewed answer for the original item must resolve the omission. Do not evaluate a silently reduced denominator.

```bash
python scripts/validate_gold.py --split test
# Expected: exit 2 and the unresolved query ID; scoring is unavailable.
python scripts/validate_gold.py --split test --require-complete
```

This is AI-assisted human annotation approved by `jae.rho` at the recorded timestamp `2026-10-19T09:43:41+00:00`: 485 explicit human decisions and 4,514 bulk approvals. [Per-answer provenance](review_provenance.jsonl) distinguishes these modes; no independent initial human judgments are claimed. See the [annotation method](../../annotation.md) and [import audit](../import_report.json). Raw drafts, workbooks and adjudication remain private.

Keep final-test answers out of Teacher development, policy/prompt tuning and Student selection. Resolve alignment and freeze development decisions before final inference/scoring. No model was evaluated during this import.
