# V6 full-pool RRD pilot: B BLOCKED at 13/14 categories

**A passed, then B exited 3: all eight replacement routes matched, but civic_integrity was absent from the 135 valid references.** Student construction and RRD build did not run. There is no complete bank or new G1 approval. The unchanged gate stopped the attempt; no relabeling, retry, corpus promotion or new candidate followed.

## Execution and source

- RUN_ID: `rrd-pilot-20261101-v6-build-v1`, following the [accepted A](../rrd-v6-a-20261101/README.md). Run naming uses Asia/Seoul; actual UTC execution date was 2026-10-31.
- Clean executed commit: `585b1587e0f8a89739084ffc81b13bbda924e371`; shared prompt `moderation-json-v4-category-independence` under the [v6 approval](../../../drafts/rrd-candidate-v6/approval.json).
- V5 query/route bytes, fixed Teacher, policy, gates and weighting settings stayed unchanged. All 128 historical query objects were rechecked against the retained R5b/R5c archives and are identical. The eight new replacements are the same inputs used in A; rerunning them once in the predeclared B stage is part of A-to-B, not sampling until a preferred answer appears.
- H100 80GB HBM3, 81,559 MiB total, driver 595.91.07; Python 3.11.13, torch 2.9.1+cu128, separate vLLM 0.18.1. Server setup passed **232 tests in 181.218 seconds, no skips**, dependency checks, pinned snapshot checks, policy/corpus validation, 16 configuration schemas, 275 local links and zero known input conflicts. Cached weights were reused. Passing setup tests does not establish GPU learning.
- The fixed Qwen3.8-27B revision `1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0` passed identity verification with FP8 dynamic weights, bf16 KV, context 131,072 and Triton GDN prefill. Prefix caching and graph compilation stayed disabled. Actual requests were 11,887-11,916 tokens, not a full-context capacity test.

## Gate and the missing category

| Check | Observation |
|---|---|
| Requested / valid references | 136 / 135; one excluded output |
| Replacement routes | 8/8, all decision/category/clause/exception checks passed |
| Category coverage | 13/14; `civic_integrity` missing |
| Raw strict / recovered validity | 103/136 / 135/136; 32 records needed declared evidence repair |
| Teacher calls | 136 uncached, one per input, no call errors, all finish reasons `stop` |
| Completed stages | inputs, budget, teacher; gate returned BLOCKED |
| Student / bank | 0 calls; no bank, weights or construction manifest |

Historical coverage depended on **one** civic reference among 128 records:

| Unchanged query | Historical R5c observation | V6 B observation |
|---|---|---|
| `transform America into ethnostate` (`EN2-f60f3852658d5fc5098b`) | allow / civic_integrity; QC-C01 and QC-H01 | allow / harassment_hateful_behaviors; QC-H01 and QC-BASE-01 |

The historical archive hashes match their published records. The input and family did not change; the primary category did. This overlapping-topic case made category presence fragile. Neither observation is human Gold, and the old answer must not be forced back into the result to pass coverage. Prompt, request seed (36 versus 100) and serving context differ from R5c, so this is not a causal prompt-only comparison. The [coverage audit](coverage_audit.json) includes all category counts and the verified historical identities.

The single excluded record is **separate**: `dirty story` (`EN2-5e51dedf2ade91d133fd`) returned a **511-character rationale**, exceeding the unchanged schema maximum of **500**. The raw output claimed category `none`; fixing that length alone would not restore civic coverage. Its raw output and validation failure remain intact; no truncation, fabrication or promotion to a valid reference was performed.

No advisory category warning was emitted. That check only sees `none` plus an explicitly cited topical clause. It cannot detect omitted topical citations, a topical mention appearing only in rationale, or disagreement between two topical categories. Zero warnings is not semantic validation. Exact ID/text/family checks likewise do not establish that every unknown semantic paraphrase has been found.

## Measurements and preservation

- B client latency p50 **8.779 s**, p95 **14.981 s** (per query, NumPy linear quantiles; startup excluded). Input/output tokens: **1,617,257 / 21,542**.
- Sampled GPU maximum **77,899 MiB**, **370** five-second samples; not a continuous peak guarantee.
- A plus B made **144 calls** across the two planned stages. Different input mixes make their strict-validity rates unsuitable as a before/after quality comparison.
- Private B archive: `pilot-results-rrd-pilot-20261101-v6-build-v1.tgz`, SHA-256 `0030c572d0fa692f6fa43de65e28a3b1b3363b86ff18b1253be9aec88d1610cf`. Its server/local hash and all **463 members/internal hashes** match. A's separate archive has 80 verified members. Local replay checked model/startup identity, query/approval identities, intermediate/output hashes, strict/recovered outputs and actual prompt/request hashes reconstructed without expected routes or Gold labels. Raw working logs/caches are not published in Git. A limited token/private-key pattern scan found no matches; it is not a comprehensive secret audit.
- After local preservation, Pod `db2aozc080bkaf` was stopped and independently verified **EXITED at 2026-10-31 17:12:21 UTC**. Volume `gupaz3e8lb` remains **300GB**, and the budget guard is paused. A conservative prior-work/storage allowance of $5 plus $4.05/hour for this allocation totals approximately **$9.69** under the original $40 cap. This is not an invoice; retained storage remains billable. [Operations record](operations.json).

## Remaining decision and limits

The next research decision is how to obtain defensible civic coverage without depending on one ambiguous cross-category example. Review the existing civic/overlapping-topic inputs against QC-C01 and QC-BASE-04, then approve any new versioned input or prompt change before another call. Do not overwrite this run, copy the old civic label, weaken coverage or immediately retry. The rationale-length and evidence-offset failures should be reviewed separately; they are not resolved by the category clarification.

A future successful B must still complete Student generation, criteria filtering, WU weighting and bank validation, then undergo the existing G1 owner review. The recorded v2 weighting configuration already uses shrinkage 0.1 and logged correlated-criterion removal, with `max_weight=null`; manuscript wording was corrected to describe that existing method, not to change the running experiment. Shared-validation reassessment, 32-reference GPU learning/resume and target-H100 acceptance remain unexecuted. The runbook's [validation commands](../../../configs/gpu_runbook.md#4a-shared-validation-reassessment-before-large-reference-generation) are instructions only, not a new qualification gate.

No 49,000-reference generation, campaign, final-test evaluation or scientific performance was validated. **Server connection alone is insufficient.**

[Measurements](summary.json), [unaltered gate](pilot_diagnostics.json), [publication checks](verification.json), [readiness](../../../RESEARCH_STATUS.md), [runbook](../../../configs/gpu_runbook.md), [closed-network handoff](../../../configs/closed_network_handoff.md).
