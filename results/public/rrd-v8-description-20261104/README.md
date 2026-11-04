# Description-only correction and G1 result

**2026-11-04: G1 technical checks PASS, including the owner-authorized correction
of all three criterion descriptions.** The original bounded pilot and all raw
results remain unchanged. This is a local artifact revision, not a new GPU run,
model filter verdict, independent human annotation or scientific validation.
The owner's instruction explicitly retains the existing scoring and weights;
it does not authorize 49,000-reference generation, training or final-test access.

## What changed

The [separate release](../../../artifacts/rrd/releases/rrd-v8-description-v1/README.md)
binds exactly three descriptions to the existing evaluator catalog:

| Criterion | Corrected description / executable behavior | Weight (unchanged) |
|---|---|---:|
| Severity | `1 - abs(candidate_ordinal - reference_ordinal) / 3`, with none/low/medium/high = 0/1/2/3 | 0.1669533982726326 |
| Policy clauses | Set F1 over cited clause IDs; both empty = 1, exactly one empty = 0 | 0.16564439398412284 |
| Evidence | Set F1 over Unicode code-point positions; both empty = 1, exactly one empty = 0 | 0.13007461665753617 |

Evidence positions are the union of half-open Python Unicode spans `[start, end)`;
equivalent segmentations produce the same score. No text, span or answer changed.
The other four descriptions, all seven IDs, evaluator bindings, ranges and weights
are unchanged. Proposal-derived IDs retain alignment with the original score
columns. Only version, content hash and explicit revision provenance also change.
Original AI proposals and filter decisions are preserved; no revised description
is represented as a new Teacher proposal or rerun alignment decision.

- Original bank: `1e9fcae17b40bbe086d28ac4b934a624260ce95011f32352cc896fd5157fe6fa`.
- Revised bank: `7210a91e8558fac14a40f0e3bc9cc194251f8fd28aa90c23de8f60e2357534a2`.
- [Scoped authorization](../../../drafts/rrd-candidate-v8/description_revision_authorization_20261104.json)
  records the user's instruction without inventing a reviewer name or broader approval.

## Verification and remaining limits

[Local numerical replay](numerical_verification.json) recomputed all 548 score rows
and reproduced covariance/weighting within `1e-10`. The revised weights and all
548 weighted totals are exactly equal to the original values. All original ledger
hashes are unchanged. Fifty invalid responses remain zero-score construction rows.
The 86 severity, 59 clause and 107 evidence partial-score rows remain unchanged;
these counts can overlap and are not accuracy measurements.

The inherited [H100 evidence](../rrd-v8-batch-20261104/README.md) remains: 138 Teacher
records, 548 Student responses, 52 RRD calls, 10/10 routes and 14/14 categories,
seven retained criteria, maximum weight 0.209442 and top-three sum 0.542411.
Search stopped at 16 rejections with 12 queued candidates; it was not exhaustive.
This revision made **zero model calls and no new GPU allocation**. Historical
runtime, memory and billing measurements have not been remeasured.

The new bank hash must be used for future reference/cache identities. Do not rewrite
old reference records or locks to make them appear generated with this revision.
No canonical corpus promotion follows from G1. Shared-validation reassessment,
32 train-only smoke references, SFT/RL learning and interruption/resume, and offline
destination-H100 acceptance remain unexecuted. Final test stays sealed.

The later [development attempt](../rrd-v8-development-20261104/README.md) is a
separate run: its tokenizer preflight stopped before inference on a budget-profile
mismatch. It does not change this revision's numerical verification or G1 result.

## Reproduce without GPU

```bash
python scripts/revise_rrd_descriptions.py --verify artifacts/rrd/releases/rrd-v8-description-v1
# Requires the preserved private full bank; never use validation/test answers here.
python scripts/verify_rrd_revision_scores.py \
  --source <original-complete-bank-directory> \
  --revision artifacts/rrd/releases/rrd-v8-description-v1
```

The revision validator reconstructs the permitted changes rather than trusting
hashes alone; rehashed weight or unrelated-description changes are rejected.
See [verification](verification.json), [readiness](../../../RESEARCH_STATUS.md)
and [runbook](../../../configs/gpu_runbook.md) for the next bounded preparation steps.
