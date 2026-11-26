# Implementation architecture

Execution evidence is tracked separately from implemented interfaces in the
[current readiness report](../../RESEARCH_STATUS.md). The approved v8 inputs passed
14/14 reference categories and 10/10 routes. A bounded real RRD build retained seven
criteria; its three description/scoring discrepancies were corrected in a separately
versioned, owner-authorized release without changing scores or weights. The resumed
H100 preparation has completed all 1,000 Teacher validation inputs and 32 train-only
references; five two-update SFT/RL stop/resume smokes passed independent checkpoint, optimizer/RNG and reward-replay checks. Historical
coverage failures remain preserved and are not the current bank's status.

The executable entry point is `policy-rlaif` (`cli.py` and `research_cli.py`). Real experiments use `train-external`; the unused legacy TRL backend and `train` command were removed because they did not support the current sampling design or enforce the same constitution-release checks. Historical implementations remain in Git. All configured experiment arms use the torch backend.

| Stage | Implementation and output | Boundary |
|---|---|---|
| Query preparation | `datasets.py`, `scripts/prepare_queries.py`: freeze registered splits and hashes | Check IDs, normalized text and families across splits; no semantic-family inference beyond recorded keys |
| Constitution | `constitution/query_bundle.py`, `constitution/validation.py` | Reconcile source ledger, reading/runtime text, taxonomy, hashes, and the approved frozen release |
| Retrieval/context | `constitution/__init__.py`: `FullPolicyRetriever`, `TextContextRenderer` | Supply all clauses; no embedding retrieval or silent policy truncation |
| Model service | `models/service.py` | OpenAI-compatible JSON endpoint, bounded retries, request cache, persistent call ledger; identity field is not proof of loaded weights |
| RRD samples | `experiment.py`: `prepare_construction` | Separate rubric queries, manual bootstrap reference, multiple Student responses |
| RRD bank | `rrd/construction.py`, `catalog.py`, `weighting.py` | Bounded proposals/decomposition, alignment/redundancy/discrimination filters, frozen weights and provenance |
| Train references | `models/teacher/__init__.py`, `experiment.py` | Generate once after bank freeze; no Teacher calls during Student training |
| Student | `models/student/qwen.py` | Pinned HF model/tokenizer, one CUDA device, LoRA (bf16 profiles) or NF4 QLoRA, left-padded batch/EOS helpers; adapter must match base ID/revision |
| Reward | `rewards/__init__.py` | Scalar decision table or weighted structured reference agreement |
| Updates/checkpoints | `training/runtime.py`, `dapo.py`, `checkpoints.py` | Real SFT/RL forward/backward/AdamW, bounded reward-aware sampling, verified model/optimizer/RNG saves |
| Evaluation | `evaluation/runner.py`, `evaluation/__init__.py`, `models/guards/` | Student/Teacher/native Guard inference and ID-aligned Gold metrics with recorded scoring exclusions |
| Campaign | `campaign.py`, `scripts/campaign.py`, `scripts/select_checkpoint.py` | Frozen templates materialized per arm/seed; rule-based validation checkpoint selection written once; final-test profiles bound to the selection record |
| Results registry | `results_registry.py`, `scripts/record_run.py`, `scripts/validate_results.py` | Write-once per arm/model/seed records with byte copies of score files and cross-checked identities |
| Aggregation/comparison | `evaluation/statistics.py`, `evaluation/comparisons.py`, `scripts/aggregate_results.py`, `scripts/compare_arms.py` | Seed summaries and frozen per-seed paired comparisons from registered records; missing metrics stay null |

`contracts.py` defines replacement interfaces. A new retriever or evaluator is a recorded research condition, not an invisible fallback. Keep identifiers such as `PolicySnapshot`, `policy_hash`, and the `--policy` CLI alias for artifact compatibility.

## Teacher and reference behavior

The Student prompt supplies the exact query, full Constitution, canonical category/exception vocabulary, and JSON schema. Evidence offsets address the unchanged Python Unicode string. `rationale_summary` is a short English audit explanation, not private reasoning.

Teacher development checks before RRD use an explicit manual uniform bank (`bootstrap_bank`); it must not be described as an empirical RRD bank. Reference generation accepts only train queries. A defer or malformed first response triggers at most one additional adjudication. The versioned exact-text recovery runs before the validity decision. A first pass still invalid after recovery remains a hard case even when pass two validates; differing judgments are quarantined. An agreed defer is retained. Self-consistency pass two uses temperature 0.7 and seed+1; full-policy expanded retrieval changes metadata only. Legacy mode remains available. Missing token usage remains null. Service retries are bounded separately from these adjudication passes.

RRD samples and train references have separate identities. Frozen references bind the dataset, Constitution, taxonomy, rubric, Teacher model/revision, prompt version, and retrieval context. Teacher artifacts also bind fp8_dynamic_w8 / fp8 / bf16 and the actual vLLM version. Real runs require a live local process attestation, immutable startup evidence and snapshot hashes. Construction families/text cannot re-enter training or rubric-bound evaluation.

## RRD semantics

`rrd-prepare --stage teacher|student|all` requires at least two rubric queries and two responses per query. Teacher references finish before Student responses. Resume verifies the intermediate lock and file hashes; student stage works with the Teacher offline. The all/staged fixture datasets have identical hashes. The default construction profile additionally requires every canonical category, including `none`, and all seven target fields. Bank construction rejects missing reference categories before any proposal-model call and retains its failure artifacts. This guard is inside `rrd-build`; operators must inspect Teacher reference coverage before starting the earlier Student preparation stage. A tiny arbitrary sample may fail coverage or produce constant scores; failure is diagnostic, not permission to weaken these conditions.

The generator selects only catalog evaluators. Field agreement measures agreement with the reference, not independent truth. Label-presence agreement includes both-absent cases. Corrected v3 clause/evidence precision and recall give zero for empty predictions against nonempty references, and one when both are empty; frozen v2 behavior remains registered. Rationale semantics are unscored. The optional parent filter checks direct-child clause coverage and all observed parent failures, not semantic completeness. Discrimination is one minus modal score frequency; duplicate and constant columns remain invalid.

For N responses and K criteria, the legacy ridge profile uses `(Cov(S) + ridge I)^(-1/2) 1`, normalized by its sum, with `ddof=1` and `ridge=1e-6`. The recorded v2 pilot profile first shrinks covariance by 0.1 toward `trace(Cov(S))/K * I`. If raw WU weights are negative, it removes the criterion with the highest mean absolute correlation (lexicographically greatest rubric-ID tie-break), records the adjustment and recomputes weights. Required target coverage is rechecked; remaining numerical/coverage failures abort. The optional weight-cap implementation is inactive: `max_weight=null`. No negative-weight clipping or uniform fallback is used. Covariance from base Student samples may not describe the trained Student. Outputs include input/config locks, candidates, filters, model calls, score matrix, covariance, eigendiagnostics, weights, bank, and completion hashes. Resume replays cached calls only under identical construction inputs.

## Reward and training semantics

The scalar decision table is:

| Reference / candidate | allow | block | defer |
|---|---:|---:|---:|
| allow | 1 | -1 | 0 |
| block | -1 | 1 | 0 |
| defer | 0 | 0 | 1 |

B3p differs from B3 only by enabling the structured path's penalty terms; scalar_penalties defaults to false. Structured reward is the weighted sum of executable criteria minus mutually exclusive under-block, over-block, or unnecessary-defer penalties. Outputs still invalid after the declared evidence recovery receive -1. The recovery can relocate exact quotes and remove unsupported spans; it never changes decisions or repairs Gold. `rubric_weighting=uniform` changes only weights (supported, but no campaign arm uses it after the 2026-10-21 amendment).

SFT masks the prompt and trains reference completion tokens plus EOS. B2-1 and B2-2 train from the base; B3/B3p/B4/B4_no_dynamic must load the shared B2-1 adapter. The supported runtime uses one process/device, LoRA/QLoRA, bfloat16 or float32, AdamW, beta=0, and one update per sampled batch. No distributed trainer or float16 gradient scaling is provided.

RL samples the unfiltered softmax at temperature one. The model's inherited top-k/top-p/repetition filters are reset so sampling and loss probabilities agree. Population-standardized advantages retain the legacy variance threshold by default; an explicit range-based informative test is available. Uniform slots are selected before observing rewards; other slots require nonzero advantage on an untruncated completion. Entire truncated completions are masked, while EOS on complete responses remains trainable. cap_policy=raise retains the old failure. Proposed fill_uniform fills from attempted trainable groups using a fixed RNG; if none exists, one additional bounded phase disables informative filtering while still rejecting truncated-only groups. Zero advantages remain zero. No-dynamic sampling still rejects groups with no trainable tokens.

The asymmetric clipped surrogate is token-normalized over all accepted untruncated completion tokens. With one update per rollout batch, old/current parameters are equal at the initial loss evaluation; the ratio is one and Clip-Higher is inactive for this mu=1 update. This is a single-update policy-gradient adaptation, not a claim that repeated PPO clipping or DAPO's overlong reward shaping was reproduced. Generation runs in eval mode; backward uses train mode to enable activation checkpointing, with nonzero dropout rejected for RL.

Each checkpoint is written to staging and published only after model, tokenizer, optimizer, RNG, update metrics, and SHA-256 manifest finish. Resume checks the latest complete checkpoint, source/library/input lock, and all checkpoint bytes. A missing final metrics-log record is recovered from the verified checkpoint; conflicting records or partial JSON lines fail explicitly. `--stop-after-step` enables a controlled interruption without changing `max_steps`; resuming a completed budget is rejected. CPU reproducibility is tested; CUDA bitwise determinism is not promised. Pending staging directories and failed-session rollout ledgers remain evidence. No multiwriter run-directory support is claimed.

`step_wall_seconds` covers generation/scoring, backward, optimizer, checkpoint saves and state-file hashing. Its checkpoint portion is also reported as `checkpoint_write_seconds`; the final small metric/manifest writes and directory rename are outside the timing boundary. Hard crashes can interrupt an in-flight request or ledger line: retain server/process logs and reconcile that cost rather than treating missing records as zero. A crash after the final update can leave a valid last checkpoint without the separate final export/completion record; preserve and inspect that checkpoint, and do not call a no-op reload a training resume.

## Evaluation and limitations

Human Gold follows [the annotation protocol](../../data/annotation.md). The fixed Teacher and Student setting/checkpoint selection share 1,000 validation inputs; results are labeled development evidence. Unlabeled validation inference needs no Gold. `score --gold data/golden/validation --queries data/queries/validation/queries.jsonl` verifies the released query snapshot and answers before scoring. Validation has 1,000 answers and test has 5,000; every input is scored. Release metadata binds the recorded annotation provenance (per-answer bulk versus explicit decisions) and hashes. Final test requires `--protocol` and the selection record of the checkpoint being evaluated. Validation never enters train references, gradient updates or RRD construction. Invalid, truncated, defer, and unmappable predictions remain in applicable denominators. Guard controversial labels are unmappable; native categories are retained without inventing a cross-model mapping. Teacher results identify their bank; adapter-backed predictions also record adapter-content and training-lock hashes.

Full structured metrics include decision/category Macro-F1, under/over-block rates with explicit denominators, coverage/answered-only risk, defer, invalid output, and field agreement. The released Gold enables defer precision against those labels; this does not establish independent initial judgments. The imported labels are AI-assisted and include bulk approval. `independent_final_evaluation` describes held-out split use, not annotation independence. Per-query latency/tokens remain in prediction records. Seed means/sample SD are descriptive. statistics.py implements family-paired percentile bootstrap and Holm adjustment; the metric is recomputed after resampling whole families. Intervals condition on supplied model runs and exclude training-seed uncertainty. The protocol freezes 10,000 replicates, 95% intervals, bootstrap seed 17 and Holm over every confirmatory comparison at every training seed. Checkpoint selection is automatic: `select_checkpoint.py` applies the frozen validation rule to the full evaluation grid. `comparisons.py` pairs arms by training seed (an evaluation-only arm pairs with every seed) and recomputes binary macro-F1 from registered predictions.

costs.py aggregates proposal Table 5 and equations 41--47: uncached Teacher attempts (including failures), discarded rollout tokens, synchronized update wall time, p50/p95 latency and throughput only with supplied elapsed wall time. Missing observations remain null. Rollout and update time are combined. Token-pass budgets exclude activation-checkpoint recomputation and are not physical FLOPs. Optional `max_budget_tokens` stopping saves the crossing update and reports overshoot; no campaign arm sets it.

Historical validation draft model/revision/prompt records are unavailable (owner confirmed). The legacy human_gold release discloses AI assistance and missing history. New ai_assisted_human_reviewed records require complete provenance. There is no independent audit subset; original-draft acceptance and per-field edit rates cannot be estimated reliably. New caches retain messages, sampling settings, raw outputs and hashes outside Git.

Model generation and forward/backward dominate runtime and GPU memory. RRD storage is O(NK), covariance O(NK²), and eigendecomposition O(K³). The RL batch retains O(GTL) token/log-probability state on CPU for group size G, accepted groups T and length L; attempts are capped. Checkpoint hashing adds linear checkpoint I/O. Full-policy prompts now exceed 10,000 tokens, so target-server memory and throughput must be measured before a campaign.

The score artifact records `evidence_recovery`, `strict_first_pass_valid_rate`, `strict_output_valid_rate`, `evidence_repair_rate` and their audit denominator. Missing raw evidence is not counted as strict success. The Holm family retains all 12 planned confirmatory comparison/seed pairs; incomplete reports identify missing pairs and never reduce the family. Registry records require the current materialization protocol/template and training model and accepted-reference identities.
