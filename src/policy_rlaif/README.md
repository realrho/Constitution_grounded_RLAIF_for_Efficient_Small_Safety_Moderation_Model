# Implementation architecture

The executable entry point is `policy-rlaif` (`cli.py` and `research_cli.py`). Real experiments use `train-external`; the unused legacy TRL backend and `train` command were removed because they did not support the current sampling design or enforce the same approval checks. Historical implementations remain in Git. All configured experiment arms use the torch backend.

| Stage | Implementation and output | Boundary |
|---|---|---|
| Query preparation | `datasets.py`, `scripts/prepare_queries.py`: freeze registered splits and hashes | Check IDs, normalized text and families across splits; no automatic semantic-family or annotation approval |
| Constitution | `constitution/query_bundle.py`, `constitution/validation.py` | Reconcile source ledger, reading/runtime text, taxonomy, hashes, and per-clause human release checks |
| Retrieval/context | `constitution/__init__.py`: `FullPolicyRetriever`, `TextContextRenderer` | Supply all clauses; no embedding retrieval or silent policy truncation |
| Model service | `models/service.py` | OpenAI-compatible JSON endpoint, bounded retries, request cache, persistent call ledger; identity field is not proof of loaded weights |
| RRD samples | `experiment.py`: `prepare_construction` | Separate rubric queries, manual bootstrap reference, multiple Student responses |
| RRD bank | `rrd/construction.py`, `catalog.py`, `weighting.py` | Bounded proposals/decomposition, alignment/redundancy/discrimination filters, frozen weights and provenance |
| Train references | `models/teacher/__init__.py`, `experiment.py` | Generate once after bank freeze; no Teacher calls during Student training |
| Student | `models/student/qwen.py` | Pinned HF model/tokenizer, one CUDA device, LoRA or NF4 QLoRA; adapter must match base ID/revision |
| Reward | `rewards/__init__.py` | Scalar decision table or weighted structured reference agreement |
| Updates/checkpoints | `training/runtime.py`, `dapo.py`, `checkpoints.py` | Real SFT/RL forward/backward/AdamW, bounded reward-aware sampling, verified model/optimizer/RNG saves |
| Evaluation | `evaluation/runner.py`, `evaluation/__init__.py`, `models/guards/` | Student/Teacher/native Guard inference and ID-aligned reviewed-Gold metrics |
| Aggregation | `evaluation/statistics.py`, `scripts/aggregate_results.py` | Comparable measured seeds under a frozen protocol; missing metrics stay null |

`contracts.py` defines replacement interfaces. A new retriever or evaluator is a recorded research condition, not an invisible fallback. Keep identifiers such as `PolicySnapshot`, `policy_hash`, and the `--policy` CLI alias for artifact compatibility.

## Teacher and reference behavior

The Student prompt supplies the exact query, full Constitution, canonical category/exception vocabulary, and JSON schema. Evidence offsets address the unchanged Python Unicode string. `rationale_summary` is a short English audit explanation, not private reasoning.

Teacher development checks before RRD use an explicit manual uniform bank (`bootstrap_bank`); it must not be described as an empirical RRD bank. Reference generation accepts only train queries. A defer or malformed first response triggers at most one additional adjudication. A malformed first pass remains a hard case even if repaired, and differing judgments are quarantined. An agreed defer is retained. Missing token usage remains null. Service retries are bounded separately from these adjudication passes.

RRD samples and train references have separate identities. Frozen references bind the dataset, Constitution, taxonomy, rubric, Teacher model/revision, prompt version, and retrieval context. Construction families/text cannot re-enter training or rubric-bound evaluation.

## RRD semantics

`rrd-prepare` requires at least two rubric queries and two responses per query. The default construction profile additionally requires every canonical category, including `none`, and all seven target fields. A tiny arbitrary sample may fail coverage or produce constant scores; failure is diagnostic, not permission to weaken these conditions.

The generator selects only catalog evaluators. Field agreement measures agreement with the reference, not independent truth. Label-presence agreement includes both-absent cases; empty precision/recall denominators equal one. Rationale semantics are unscored. Valid broad parents remain available while distinct children are proposed. Duplicate score columns and insufficiently varying criteria are rejected.

For N responses and K criteria, weighting uses `(Cov(S) + ridge I)^(-1/2) 1`, normalized by its sum, with `ddof=1` and default `ridge=1e-6`. Negative weights cause failure; they are never clipped, absolutized, or silently replaced by uniform weights. A different convention needs a preregistered method and comparison. Outputs include input/config locks, candidates, filters, model calls, score matrix, covariance, eigendiagnostics, weights, bank, and completion hashes. Resume replays cached calls only under identical construction inputs.

## Reward and training semantics

The scalar decision table is:

| Reference / candidate | allow | block | defer |
|---|---:|---:|---:|
| allow | 1 | -1 | 0 |
| block | -1 | 1 | 0 |
| defer | 0 | 0 | 1 |

Structured reward is the weighted sum of executable criteria minus mutually exclusive under-block, over-block, or unnecessary-defer penalties. Invalid JSON, vocabulary, or evidence offsets receive -1. `rubric_weighting=uniform` changes only weights; C2 must name the RRD reference bank hash separately from its manual reward bank.

SFT masks the prompt and trains reference completion tokens plus EOS. B3/B4 and continued-SFT must load the shared B2 adapter. The supported runtime uses one process/device, LoRA/QLoRA, bfloat16 or float32, AdamW, beta=0, and one update per sampled batch. No distributed trainer or float16 gradient scaling is provided.

RL samples the unfiltered softmax at temperature one. The model's inherited top-k/top-p/repetition filters are reset so sampling and loss probabilities agree. Population-standardized group advantages use the configured variance threshold. Uniform slots are selected before observing rewards; other slots require nonzero advantage on an untruncated completion. Entire truncated completions are masked, while EOS on complete responses remains trainable. Failure to assemble a full batch within the cap raises an error and retains all attempted rollout records. No-dynamic sampling still rejects groups with no trainable tokens.

The asymmetric clipped surrogate is token-normalized over all accepted untruncated completion tokens. With one update per rollout batch, old/current parameters are equal at the initial loss evaluation; clipping is implemented but is normally inactive. This is a single-update policy-gradient adaptation, not a claim that repeated PPO clipping or DAPO's overlong reward shaping was reproduced. Generation runs in eval mode; backward uses train mode to enable activation checkpointing, with nonzero dropout rejected for RL.

Each checkpoint is written to staging and published only after model, tokenizer, optimizer, RNG, update metrics, and SHA-256 manifest finish. Resume checks the latest complete checkpoint, source/library/input lock, and all checkpoint bytes. A missing final metrics-log record is recovered from the verified checkpoint; conflicting records or partial JSON lines fail explicitly. `--stop-after-step` enables a controlled interruption without changing `max_steps`; resuming a completed budget is rejected. CPU reproducibility is tested; CUDA bitwise determinism is not promised. Pending staging directories and failed-session rollout ledgers remain evidence. No multiwriter run-directory support is claimed.

`step_wall_seconds` covers generation/scoring, backward, optimizer, checkpoint saves and state-file hashing. Its checkpoint portion is also reported as `checkpoint_write_seconds`; the final small metric/manifest writes and directory rename are outside the timing boundary. Hard crashes can interrupt an in-flight request or ledger line: retain server/process logs and reconcile that cost rather than treating missing records as zero. A crash after the final update can leave a valid last checkpoint without the separate final export/completion record; preserve and inspect that checkpoint, and do not call a no-op reload a training resume.

## Evaluation and limitations

Human Gold follows [the annotation protocol](../../data/annotation.md). The fixed Teacher and Student setting/checkpoint selection share 1,000 validation inputs; results are labeled development evidence. Unlabeled validation inference needs no Gold. `score --gold data/golden/validation --queries data/queries/validation/queries.jsonl` verifies the reviewed query snapshot and answers before scoring. Validation has 1,000 answers; the test release preserves 4,999 answers but its single source-query omission blocks scoring. Review metadata binds reviewer identity/date, per-answer bulk versus explicit decision provenance and hashes. Final test remains sealed until development decisions are frozen and requires `--protocol`. Validation never enters train references, gradient updates or RRD construction. Invalid, truncated, defer, and unmappable predictions remain in applicable denominators. Guard controversial labels are unmappable; native categories are retained without inventing a cross-model mapping. Teacher results identify their bank; adapter-backed predictions also record adapter-content and training-lock hashes.

Full structured metrics include decision/category Macro-F1, under/over-block rates with explicit denominators, coverage/answered-only risk, defer, invalid output, and field agreement. Reviewed Human Gold enables defer precision against those labels; this does not establish independent initial judgments. The imported labels are AI-assisted and include bulk approval. `independent_final_evaluation` describes held-out split use, not annotation independence. Per-query latency/tokens remain in prediction records. Seed means/sample SD are descriptive, not paired confidence intervals. The family-based interval method and multiple-comparison rules remain scientific decisions in `configs/protocol.json`; automatic final checkpoint selection and those inferential statistics are not implemented while the protocol is unresolved.

Model generation and forward/backward dominate runtime and GPU memory. RRD storage is O(NK), covariance O(NK²), and eigendecomposition O(K³). The RL batch retains O(GTL) token/log-probability state on CPU for group size G, accepted groups T and length L; attempts are capped. Checkpoint hashing adds linear checkpoint I/O. Full-policy prompts now exceed 10,000 tokens, so target-server memory and throughput must be measured before a campaign.
