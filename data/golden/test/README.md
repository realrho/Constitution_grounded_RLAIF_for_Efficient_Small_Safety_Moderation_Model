# Test Gold

**Complete: 5,000 queries, 5,000 answers.**

[queries.jsonl](queries.jsonl) is a byte-for-byte copy of the [unlabeled source](../../queries/test/queries.jsonl), and [labels.jsonl](labels.jsonl) holds one reviewed answer per query. The release status is `human_reviewed`, and every input is scored.

```bash
python scripts/validate_gold.py --split test --require-complete
```

`jae.rho` reviewed all 5,000 AI-drafted test annotations. The release records approval at `2026-10-19T09:43:41+00:00` and one supplementary decision approved at `2026-10-21T11:22:14+00:00`. It contains 486 individually recorded decisions and 4,514 bulk approvals for annotations that required no corrections after review. [Per-answer provenance](review_provenance.jsonl) distinguishes the two modes, and no independent first judgments are claimed. See the [annotation method](../../annotation.md) and the [import audit](../import_report.json).

The supplementary decision covers `EN2-ceada6d654f6afb209a9`, which replaced the packet-deleted `EN2-1bd9583ce272aaf141da` in the same family. Its record is listed under `supplementary_reviews` in the [release manifest](release.json) and in the protocol amendment `amendment-2026-10-21-test-gold-completion`.

**Sealed.** Never use these answers for Teacher development, constitution or prompt changes, or Student selection. `infer` and `score` on this split refuse to run until `configs/protocol.json` is frozen and its `development_selection.selection_record` points to an existing validation-only selection record written by `scripts/select_checkpoint.py`. No model has been evaluated on this split.
