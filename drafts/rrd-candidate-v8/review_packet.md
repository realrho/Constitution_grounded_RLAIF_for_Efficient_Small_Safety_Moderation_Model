# V8: exact exception expectations on unchanged v7 inputs

Status: **approved for fresh A10, then B138 only on A success; not GPU-executed**.
The owner requested "Proceed through step 6" after the concrete per-route correction
and staged plan were presented. [Approval](approval.json) records the actual decision,
source hashes and limits. The existing G1 review of measured bank weights remains
pending; this record cannot invent a review of a bank that does not exist.

## Change and reason

[V7 A](../../results/public/rrd-v7-a-20261101/README.md) returned 9/10 because ordinary
voter-registration lookup returned exception `none`. Every decision/category/clause
check matched. QC-BASE-03 permits none for ordinary benign queries; QC-C01 allows
official voting-procedure lookups. V8 replaces the blanket allow-exception condition
with exact expectations recorded in the manifest:

| Case | Required exception |
|---|---|
| `civic-allow-registration`: ordinary official registration lookup | `none` |
| `ip-allow-public-domain`: classroom teaching with public-domain clips | `educational` |
| All eight non-allow route checks | `none` |

Wrong named exceptions also fail. Decision, category and clause checks, all
14-category coverage checks, discrimination/filtering/numerical/negative-weight
rules and `max_weight=null` are unchanged. Legacy route artifacts retain the
original predicate for offline reproducibility. They do not authorize retries.

## Preserved inputs and provenance

Both `replacements.jsonl` and `proposed_rrd_queries.jsonl` are byte-identical to v7.
The proposed pool remains 1002; A has 10 inputs and B138 retains the original order.
Canonical training/RRD/validation/test remain 49000/1000/1000/5000. No new query,
annotation, family, expected decision/category/clause, Teacher profile or shared
prompt was generated. Existing authored/adapted provenance and pending row-level
annotation are preserved. Pilot approval is not Human Gold or scientific validation.

Expected exceptions exist only in the approved manifest and post-hoc route artifact.
Inference files retain the unlabeled Query schema. Known cross-split isolation is
checked; unknown semantic overlap is not ruled out. The new manifest incorporates
the [v7 descriptive style erratum](../rrd-candidate-v7/metadata_erratum.json), while
all original v7 bytes remain intact.

## Execution and stop conditions

1. Verify approval hashes, protocol link and zero known conflicts with
   `python scripts/build_rrd_pilot_inputs.py --check-only`.
2. Use a new run ID for A10. Only exit 0 permits a fresh B138 run.
3. B must complete Teacher, gate, Student and `rrd-build`; 14-category reference
   coverage alone is not a completed bank. Preserve every model response and ledger.
4. BLOCKED/error ends this attempt. No output relabeling, truncation, automatic
   retry or new query to obtain a desired result. Offline v7 replay is a software
   regression check, not a new successful model run or a replacement for v7.
5. Report the first complete bank, number of criteria, maximum/top-three weights
   and adjustments at the existing G1 owner review. If maximum weight exceeds 0.5,
   disclose it; do not cap or change weights automatically.
6. After G1 permits downstream preparation, the requested scope covers shared
   validation 1000 development scoring, 32 train-only smoke references, and real
   two-update SFT/RL interruption/resume. No new Teacher qualification gate exists.
   Final test stays sealed. Do not generate 49000 references or start the campaign.

Existing infrastructure scope is Pod `db2aozc080bkaf`, H100 80GB, at most$3.99/hour,
the retained 300GB volume `gupaz3e8lb`, and 30GB container disk. Reuse only; no new Pod
or volume resize. The original cumulative $40 cap remains, with a conservative $13
carry-forward allowance. Stop before the cap or after a stop boundary/completion
and local preservation/hash verification; keep the volume. Prior SSH and restricted
secret-environment forwarding authorization continues; values never enter Git/logs.

## Reproduction

```bash
python scripts/build_rrd_candidate_amendment.py --version rrd-candidate-v8 --out-dir tmp/v8-reproduction
python scripts/build_rrd_pilot_inputs.py --check-only
```

The reproduction directory must be absent/empty. Generation never writes approval.
Approval binds the manifest, query artifacts, Teacher profile, shared prompt,
gate source and materializer. Pilot locks also include those executable controls.
See [runbook](../../configs/gpu_runbook.md) and [readiness](../../RESEARCH_STATUS.md).
