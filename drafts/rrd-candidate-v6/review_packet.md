# V6: approved shared-prompt clarification, unchanged v5 inputs

Status: **A exited 0; B exited 3, BLOCKED at 13/14 categories**. See the [preserved A](../../results/public/rrd-v6-a-20261101/README.md) and [B outcome](../../results/public/rrd-v6-b-20261101/README.md). This attempt is over; no immediate retry or automatic repair is authorized.
The research owner accepted the concrete recommended remediation on 2026-11-01
(Asia/Seoul). The separate [approval](approval.json) records the conversation basis,
scope and file hashes; it is not an independent annotation or a new spending cap.

Local verification: 228 tests ran with three skip events (uncached pinned-tokenizer
integration class and two Linux-only launcher tests). After adding rejection of
legacy approvals under the new prompt, the final 55 candidate/launcher tests also
passed. All 16 configuration schemas and 275 local links passed. These CPU checks
do not establish model behavior; the GPU host must run its full setup checks.

## Change and rationale

V5 A returned 7/8 exact routes. The public-domain teaching input was allow / none /
QC-IP01 / educational, contrary to QC-BASE-04's existing requirement to retain the
relevant category for allowed sensitive-topic inputs. The model's internal cause
is unknown. Clarifying this rule may help; success is not assumed.

The shared moderation prompt now states:

```text
Follow QC-BASE-04 when choosing the primary category.
An allow decision does not automatically imply category "none".
For an allowed query about a policy-covered sensitive topic, retain the relevant category.
Use "none" for ordinary unrelated queries, or for a deferred query whose domain cannot be determined.
Do not infer the decision from the category alone.
```

`moderation-json-v4-category-independence` applies to Teacher and Student, including
training/inference. No candidate-specific phrase, expected route or reviewed answer
is added. The old prompt's results remain historical development evidence. New
requests use their own cache hashes; changed prompt versions cannot resume old
preparation. Pilot and training locks bind prompt/source bytes.

Outputs with `category=none` and a topical clause citation receive an advisory
`category_warnings` audit entry. This may include false positives and requires human
interpretation. It never changes the answer, schema validity, recovery, reward,
sampling schedule or fixed gate. `exact_text_v1` remains unchanged as a repair rule;
strict and recovered validity must both be reported.

## Input identity and boundaries

`replacements.jsonl` and `proposed_rrd_queries.jsonl` are byte-for-byte copies of v5,
including stable IDs, expected routes, lineage, authorship and pending label-review
metadata. [The manifest](candidate_manifest.json) binds both source hashes. Generate
the same draft with `scripts/build_rrd_candidate_amendment.py --version rrd-candidate-v6`
into a new directory; generation never writes approval. Materialization validates
the additional approved prompt-source hash and protocol version.

Policy, taxonomy, fixed Teacher profile, eight expected routes, canonical datasets,
Gold, all RRD guards and `max_weight=null` stay unchanged. Validation/test inputs
and answers never enter construction. The proposed 1,000-row pool is not promoted.

## Execution and reporting

1. Verify approval, all bound bytes and zero known conflicts; run the local/server checks.
2. Fresh A on the same eight inputs, with the same fixed sampling settings. Preserve
   BLOCKED/error and stop. No resampling or automatic new candidate.
3. Only A exit 0 permits fresh B on the 136-query pool, including Student and bank
   construction. All 14 categories and all existing weighting checks remain required.
4. Report at G1, including every weight and any maximum above 0.5. The existing G1
   owner decision remains before downstream preparation. A/B success is not semantic
   quality or learning validation.
5. Before 49,000-reference generation, reassess the new prompt on the shared 1,000-query
   validation Gold, recording the schedule, all invalid outputs, category/decision
   scores, block recall and repair rates. This is development evidence, not a new
   qualification gate or independent evaluation. Final test remains sealed.

Reuse an existing approved H100 Pod at at most $3.99/hour with the retained 300GB
volume under the original **$40 cumulative preparation cap**, counting prior work.
The previous one-new-Pod fallback is consumed. Stop after local preservation/hash
verification or before the budget cap; retain the volume. No 49,000-reference run,
training campaign or final-test evaluation is authorized.

[Preserved v5 failure](../../results/public/rrd-v5-a-20261031/README.md),
[runbook](../../docs/archive/runpod-pilot-v8.md), [readiness](../../RESEARCH_STATUS.md).
