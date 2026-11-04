# RRD v8 description revision v1

This is an owner-authorized description-only derivative of the complete real
`rrd-pilot-20261104-v8-batch-v1` bank. Severity, clause and evidence descriptions
now state their existing graded scores. No evaluator, weight, rubric ID, source
record or filter decision changed. It is not a new `rrd-build` execution.

- [rubric_bank.json](rubric_bank.json): revised executable bank for subsequent,
  separately authorized preparation; new bank hash and explicit source lineage.
- [original_rubric_bank.json](original_rubric_bank.json): byte-identical original.
- [original_construction_manifest.json](original_construction_manifest.json):
  byte-identical original ledger hashes; private query-bearing logs remain private.
- [authorization.json](authorization.json): scoped user instruction.
- [release.json](release.json): all four payload hashes and exact before/after text.
- [G1 result and numerical replay](../../../../results/public/rrd-v8-description-20261104/README.md).

```bash
python scripts/revise_rrd_descriptions.py --verify artifacts/rrd/releases/rrd-v8-description-v1
```

Source bank hash: `1e9fcae17b40bbe086d28ac4b934a624260ce95011f32352cc896fd5157fe6fa`.
Revised bank hash: `7210a91e8558fac14a40f0e3bc9cc194251f8fd28aa90c23de8f60e2357534a2`.
Do not change these snapshots in place or retag old references with the new hash.
The original complete ledger is still required for private score replay and handoff.
This scoped correction is not campaign approval or scientific performance evidence.
