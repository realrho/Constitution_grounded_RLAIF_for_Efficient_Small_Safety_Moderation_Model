# Validation Human Gold

**Complete: 1,000 authoritative queries and 1,000 reviewed answers.**

[queries.jsonl](queries.jsonl) is a byte-for-byte copy of the [unlabeled source](../../queries/validation/queries.jsonl). [labels.jsonl](labels.jsonl) preserves the supplied GoldRecord bytes. The [release manifest](release.json) binds both, the current policy/taxonomy and [per-answer review provenance](review_provenance.jsonl).

This is AI-assisted human annotation approved by `jae.rho` at the recorded timestamp `2026-10-19T09:43:41+00:00`: 132 explicit human decisions and 868 bulk approvals. No independent initial human judgments or second-reviewer agreement is claimed. See the [annotation method](../../annotation.md) and [import audit](../import_report.json).

```bash
python scripts/validate_gold.py --split validation --require-complete
```

Teacher checks and Student learning-rate, duration and checkpoint selection share these answers. Scores are development evidence, not independent final evaluation. This release does not approve the Constitution or demonstrate model performance. Raw workbooks, AI proposals and adjudication records remain in the team's private archive and local ignored annotation folder.
