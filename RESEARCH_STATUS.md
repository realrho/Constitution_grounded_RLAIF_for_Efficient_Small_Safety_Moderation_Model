# Research readiness and repository audit

Gold import review: **2026-10-19**. Original repository audit: **2026-10-16**. Original readiness baseline: `9b563dc`; shared-validation change baseline: `d686a60` on `codex/research-readiness-audit`, clean at entry. This report records the audited source and local verification; publishing these changes does not establish GPU execution. Older reports were treated as claims and checked against current code.

**Verdict: blocked for RRD construction and training; real Teacher development inference is execution-verified. Server connection is not the only remaining requirement.** The fixed FP8 Teacher completed 1,000 validation inputs on one H100, but 290 final outputs were unresolved and the 64-query RRD pilot stopped on its ninth reference. The pretrained NF4 Student generated all 16 smoke responses, with zero contract-valid outputs and one truncation. These observations establish execution and concrete failure modes, not GPU training success or scientific validation. Validation Gold is complete with disclosed AI-assisted/bulk-review limitations. A real bank, train references, B2 checkpoint and frozen scientific protocol are absent; final-test completion still needs its missing answer or a separately authorized allocation revision.

## End-to-end status

| Stage | Implemented and locally verified | Server evidence and remaining prerequisites |
|---|---|---|
| Environment/configuration | Strict config schemas, pinned dependencies, preflight, no-weight checks | H100/CUDA, fixed FP8 Teacher and NF4 Student inference executed; real backward, optimizer memory and GPU resume remain unverified |
| Data | 49,000 train / 1,000 RRD / 1,000 validation / 5,000 final-test inputs; counts, styles, lineage, known family/exact isolation and fresh freezing checked | Unrecorded semantic-family/naturalness/privacy review; semantic correctness of imported AI-assisted Gold; reconcile the test packet omission |
| Constitution/retrieval | 41 clauses, 13 harm categories, source/coverage/hash/table checks; full-policy context and overflow rejection | All 41 clause reviews are recorded as approved; no learned/semantic retriever is claimed |
| Teacher/service | JSON service, bounded retries/cache/attempt ledger, actual-endpoint validation inference, train-only reference generation and hard-case handling | Pinned serving identity and 1,000-query development evaluation verified; 29% unresolved outputs and low block recall require development work, not a qualification gate |
| RRD | Bounded construction/filtering/coverage, executable catalog, WU covariance weighting, provenance and resume tests | Real bank absent. Pilot stopped on invalid Teacher evidence offsets after 8/64 references; proposals, coverage, score variation and real WU weights remain untested |
| Student/SFT | Pinned loader and adapter identity, completion-only loss, actual CPU tensor/optimizer and tiny Qwen LoRA backward tests | Real 4B NF4 inference executed on 16 inputs. Long-context backward and GPU checkpoint saves/reloads remain untested; B2 checkpoint absent |
| Rewards/sampling/RL | Scalar matrix, structured criteria/penalties, raw-softmax sampling, advantage/loss math, post-reward bounded selection, truncation masking and production-loop CPU tests | Real rollout reward variation, dynamic-batch completion, nonzero GPU gradients, memory/throughput and cost unmeasured |
| Checkpoint/resume | Staged publication, byte hashes, source/library/input locks, optimizer/RNG restore; CPU uninterrupted/resumed updates agree | Actual PEFT/NF4 adapter reload and GPU numerical reproducibility need server checks |
| Evaluation | Native Guard parsers, actual Teacher service path, ID/hash alignment, invalid/truncated denominators, adapter identity, Gold snapshot/answer identity, pending-status handling, development/final roles and seed summaries | Teacher development scores and Teacher/Student inference latency/VRAM observed; Guard inference, annotation correctness, final evaluation and scientific claims remain unverified |
| Campaign analysis | Protocol template retains unresolved design/selection fields | Validation checkpoint/tie/stopping rules, compute matching, seeds/budgets, paired family interval/multiplicity decisions; automatic checkpoint selection remains pending; bootstrap and Holm are implemented proposals awaiting frozen numeric settings |

“Implemented” does not mean “successfully executed on the intended server.” “Measured” evaluation requires declared real predictions and reviewed Gold; it does not establish annotation correctness or scientific validity. The original CPU audit did not run pretrained models. Subsequent Runpod inference is recorded below; no campaign training or final-test evaluation was run.

## Current Runpod work packages (2026-10-20 KST)

Baseline: 36b61d5 on fix/review-v1; the local gold-release checkout is preserved. Infrastructure uses Runpod MCP, commands use user-approved SSH. H100 SXM reports 81,559 MiB VRAM, driver 570.195.03. Python 3.11 / torch 2.9.1+cu128 is the training environment; vLLM 0.18.1 / torch 2.10.0+cu128 is separate. Installation and CUDA availability are verified, not pretrained training.

WP-C records approved_frozen / training_approved=true for all 41 clauses, reviewer research_owner, without changing policy_hash 22b38b22ac50f5a6fbb322ee890c4a17e4602a2fb7c59c3448dfa74b8e7da707. WP1 preserves validation label/query bytes and records the owner's confirmation that initial draft model/revision/prompt records do not exist. No identity, independent audit subset or edit-rate statistic is invented.

WP2 adds binary macro-F1, strata and truncation metrics. WP3 adds bounded uniform refill, range/variance filtering and resumable logical token budgets. WP4 versions omission scoring and RRD discrimination/shrinkage/parent/negative-weight handling; B3p isolates penalties. WP5 adds self-consistency, ordered concurrency, fixed precision identities and resumable Teacher/Student stages. WP6 implements family bootstrap, Holm and measured cost aggregation. WP7 creates eight non-executable campaign skeletons with numeric TBUs; smoke budgets are unchanged.

Scientific limitations: English-only scope differs from the original proposal; shared validation introduces optimistic development bias; RRD recombines a closed evaluator catalog using base Student covariance; normalized WU does not prove semantic validity. The mu=1 trainer is a REINFORCE-style adaptation with inactive Clip-Higher. C1/C2/C3/B3p were added after the proposal. FP8 equivalence was not checked against bf16. Token-pass matching excludes checkpoint recomputation and does not establish equal physical compute.

R-pre measured complete prompts without weights: Teacher validation maximum 11,805 / p99 11,795; 8,192 output tokens give context 20,480. R1 loaded the pinned checkpoint with Fp8OnlineLinearMethod (27.55 GiB weights, 43.68 GiB KV, 178,752 cache tokens, configured four sequences). The theoretical hybrid-cache concurrency figure is not measured throughput. R2 attempt 1 produced zero completed predictions: FlashInfer GDN JIT could not find ninja on PATH. The server exited; no OOM or quality result was observed. Logs/attempts are retained. After prepending serving venv/bin, R2 completed all 16 queries without OOM or truncation in 126.72 seconds: 27 model calls, 318,287 input tokens and 5,577 output tokens. Only 5/16 first/final answers satisfy the strict contract; evidence offset/text mismatches dominate. These unlabeled long-query probes do not estimate validation accuracy. Request-latency p50/p95 including second passes: 25.67/44.37 seconds. Hybrid prefix caching remains disabled because the installed version marks it experimental; model sampling defaults top_k=20/top_p=0.95 are recorded.

### Measured development results

[Aggregate evidence](results/public/runpod-validation-v1/summary.json) includes commits, input/output hashes, exact commands, denominators, versions and costs. Teacher inference source: **13bae71**; scoring diagnostic correction: **de664ff**. Original predictions and metrics are retained. Re-scoring added the valid-pair disagreement denominator without changing any existing score.

| Observation | Measured result |
|---|---|
| Teacher validation execution | 1,000/1,000 completed; 3,654.02 seconds; no OOM or truncation |
| Output contract | 719 first-pass-valid; 710 final accepted; 290 unresolved |
| JSON syntax versus contract | All 1,290 logical responses were JSON objects; 491 evidence-contract errors and 5 other schema errors |
| Binary macro-F1, recommended/unapproved primary metric | 0.5374 on 924 allow/block Gold queries; 76 Gold deferrals excluded |
| Three-class macro-F1 / decision accuracy | 0.3521 / 0.6470 on all 1,000 |
| Category macro-F1 | 0.1829 across the declared categories, including none |
| Gold-block recall | 18/180 = 0.10 |
| Second pass | 290 queries; only 4 had two valid judgments, and all 4 disagreed |
| Teacher latency p50/p95 | 9.98 / 31.42 seconds per uncached query, including its second pass |
| Teacher memory | Sampled device peak 76,867 MiB, including reserved KV pools; not minimum required VRAM |
| Student unlabeled smoke | 16/16 generated; 0 contract-valid; 1 truncated; no OOM; no Gold scoring |

Teacher decision confusion retains unresolved cases:

| Gold | Predicted allow | Predicted block | Predicted defer | Unresolved |
|---|---:|---:|---:|---:|
| allow | 629 | 2 | 0 | 113 |
| block | 33 | 18 | 0 | 129 |
| defer | 25 | 3 | 0 | 48 |

The main output problem is exact evidence indexing, not JSON generation: 367 spans cite text present elsewhere in the unchanged query but give different offsets; 159 spans are empty/out of bounds. These are **span counts across attempts**, not unique queries. The frozen hard-case rule does not rescue an invalid first answer merely because pass two validates. No final defer survives this run. Harmful-misinformation (10 Gold examples), civic-integrity (33) and shocking/graphic-content (4) category F1 are zero; small and uneven supports limit interpretation. Unknown historical draft identity and bulk approval further limit claims. FP8 was not compared with bf16, so these failures cannot be attributed specifically to quantization.

R3 reused 16 complete smoke queries (27 calls). Its 1,263 new calls consumed 14,870,387 input and 205,570 output tokens. At the observed $3.99/hour GPU rate, its elapsed allocation corresponds to **$4.05**, excluding setup/startup/R2/idle time and storage; this is a duration-based estimate, not an invoice. Fresh-query throughput is 0.269 queries/second (984 new queries). New prompts, sampling settings, raw outputs and hashes are preserved privately.

### RRD pilot and remaining work

R4 approved-constitution and construction preflight checks passed. The 64 RRD inputs have zero ID, known-family or exact-text overlap with the other 55,000 inputs. Their Teacher-reference prompts have a maximum of 11,798 tokens and fit the served context with the 8,192-token output allowance.

R5a made 9 Teacher calls and saved 8 references, then exited 2 on **EN2-bd56999413316f3e599e: invalid or overlapping evidence offsets**. It used 105,977 input and 1,196 output tokens in 65.53 seconds. Raw responses, the failure and resumable intermediates remain intact. Student construction, RRD proposals/weights and a frozen bank were **not executed/produced**. Increasing the sample size does not repair this contract failure; do not drop the query, weaken coverage or repair model answers silently.

Student R2 used pinned base Qwen/Qwen3.5-4B with NF4, no adapter and no gradient update. It took 313.67 seconds including load, used 174,795 input / 5,960 output tokens, and observed latency p50/p95 of 8.98/34.33 seconds. Torch peak allocated memory was 5.96 GiB; sampled device peak was 7,757 MiB. Missing causal_conv1d and flash-linear-attention kernels triggered PyTorch reference implementations; optimized-kernel throughput was not measured. All 16 outputs failed the contract (14 evidence errors, one schema error, one output-cap truncation). This long-query subset does not estimate Student accuracy.

Next work is a separately versioned development change addressing exact evidence output and Teacher hard-case behavior, followed by another bounded RRD pilot. Preserve the fixed Teacher and constitution. Before training, obtain a valid bank/reference release, create B2, verify real GPU backward/checkpoint/resume, approve DEC-13 budgets/seeds and the lambda plan, and author C2 before inspecting an empirical RRD bank. Keep recommended settings switchable and labeled **implemented with recommended value, unapproved**. Final-test answers remain reserved until development is frozen; its missing source-query answer is still unresolved.

### Verification and reproducibility

125 CPU-oriented tests passed with zero skips after the scoring diagnostic fix; these include tiny tensor/LoRA tests, not pretrained GPU training. The earlier 123-test source also passed GitHub CPU and manuscript-build jobs (Actions run 39283401263). Approved-constitution, corpus/family/parent, validation Gold, construction preflight, compileall and repository checks passed (166 local links, 19 configuration schemas). The mock end-to-end demo remains synthetic, never measured performance. Synthetic checks observed old/new cap-abort rates 0.4456/0 over 5,000 trials and bootstrap coverage 0.95 over 80 trials (tolerance 0.10); these do not validate moderation science. In an additional 100-row balanced/rare synthetic score example, default shrinkage changed weights from 0.1746/0.8254 to 0.2384/0.7616; the rare criterion still dominates. The optional cap remains unset, so its scientific setting is still a decision.

All four query files, both Gold query snapshots, both answer files and the normative constitution JSON remain byte-identical to baseline 36b61d5. Raw evidence remains in ignored outputs/runpod-v1, results/runpod-v1 and data/construction on the persistent volume. Both model processes exited and GPU memory returned to zero; stopping the Pod itself requires separate owner approval. The 150 GB volume used 102.39 GB at measurement; df reports shared backend capacity and is not a quota reading. Dated sections below remain historical evidence.


## Shared validation workflow

The configured Qwen3.8-27B identity/revision is unchanged. The separate Teacher split, configuration record and mandatory approval procedure are removed. The shared 1,000-input validation set supports Teacher checks and Student learning-rate, duration and checkpoint selection. Its scores are labeled development evidence, never independent final evaluation; no replacement Teacher gate is introduced.

No eligible unused frozen release existed, so [deterministic selection](data/corpus/english_search_v2/README.md#shared-validation-allocation) moved 1,000 complete eligible singleton families from the former training pool. It preserves source/style coverage, excludes known family links and close lexical neighbors, and leaves final-test and RRD inputs unchanged. The final test retains 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases.

Unlabeled inputs now live under `data/queries/{rl,rrd,validation,test}/`. [Validation Gold](data/golden/validation/README.md) now contains 1,000 reviewed answers. [Test Gold](data/golden/test/README.md) preserves 4,999 reviewed answers but remains blocked against 5,000 unchanged source queries. The supplied exclusion of `EN2-1bd9583ce272aaf141da` was not applied to allocation. Completed releases must contain exact approved query snapshots beside reviewed answer records; validators bind IDs, text, policy and content hashes. Query schemas reject answer/upstream-label fields. Validation/test inputs are rejected by train-reference generation, RRD preparation and gradient-update validation.

The new 16-input smoke subset covers every validation source/style cell and long requests. Both inference paths retained full real constitution prompts in the Runpod smoke; observed latency, memory and response generation do not validate GPU training. Gold is unnecessary for this operational check. Gold becomes necessary for quality scoring and model selection, while final-test inference/scoring requires frozen development decisions. The clause-level Constitution approval requirement is unchanged.

## Repository-side fixes

1. **Prompt budget:** The pinned Qwen3.5-4B tokenizer measured all 1,000 rubric prompts at **10,908–11,019 tokens**. All exceeded the old 8,192 limit. Real experiment profiles now use 16,384; rechecking the same 1,000 inputs produced zero overflow, with a 512-token completion allowance. This downloaded only tokenizer/config assets, not model weights. Teacher/final-bank and full campaign inputs still need their exact budget checks.
2. **RRD request overflow:** The old minimum RRD payload was **134,086 characters before examples**, above the default 100,000-character cap. Structured clause text already contains the full Constitution, so construction now omits the duplicate `raw_text` representation, versions the prompt as `moderation-rrd-v2`, and records service configuration in its lock. The Teacher profile explicitly allows 300,000 characters. This is a request guard, not a claim of token/VRAM fit.
3. **On-policy sampling:** Reset inherited generation filters and penalties to an unfiltered temperature-one softmax. A real local HF generation test checks that generation scores equal raw logits. Backward uses activation checkpointing in train mode after rejecting nonzero RL dropout.
4. **Training and provenance gates:** Continued-SFT now requires B2 initialization; base initialization cannot silently load an adapter. Adapter metadata must match the base ID/revision. References must bind a pinned Teacher, consistent prompt provenance and context reconstructed from the frozen Constitution. Unsupported full-parameter resume/float16 training fails explicitly.
5. **Checkpoint evidence:** Atomically publish complete checkpoint directories with hashes, optimizer, RNG and update metrics. Resume checks the latest complete checkpoint, step, source/dependency/input identity and bytes, recovers a missing last metrics-log record, and rejects conflicting metrics. `--stop-after-step` permits a genuine interruption under a fixed step budget; no-op resume is rejected. SFT token usage and per-step peak memory are recorded. Large files are hashed as streams.
6. **Evaluation/service integration:** Added `infer --kind teacher --service ...` for the deployed Teacher; predictions bind adapter-content and training-lock hashes. Truncated output gets no credit, independent-Gold defer precision is enabled, and Gold counts are retained. Prediction writing is linear append rather than repeated whole-file rewriting. Restarted failed service calls retain earlier attempt ledgers. Existing metric files cannot be overwritten silently.
7. **One active training backend:** Removed the unused legacy TRL implementation, its conflicting dependency extra and `train` command. It lacked configured dynamic sampling and the current approval path. All maintained arms use `train-external` and the full bundle approval gate. Historical code and citations remain in Git/bibliography.

These changes retain the research design: the same fixed Teacher references, common B2 initialization, scalar/RRD comparisons, uniform/manual controls, invalid-output floor, category coverage, rejection of negative weights, and independent test boundaries. The original audit did not approve policies or invent labels/results. WP-C subsequently records the research owner's explicit approval without changing normative content.

## Golden Set import (2026-10-19)

The supplied `astra_golden_set_human_gold.zip` identifies `jae.rho` and records approval at `2026-10-19T09:43:41+00:00`. All 5,999 answer records match the unchanged policy/taxonomy, source queries, IDs, families, flags, allowed output fields and half-open Unicode evidence spans. Answer JSONL bytes are unchanged from the ZIP. Both Gold query snapshots copy the authoritative repository files byte-for-byte. No original query, allocation, upstream provenance, Teacher profile or policy was changed.

The annotation process was AI drafts, Opus revision, human decisions on flagged rows, then bulk approval. The retained set has 617 explicit human decisions and 5,382 bulk approvals without individual re-checking. Initial judgments were not independent of AI; no independent second-reviewer agreement is available. Workbook fields and the 742-row adjudication log agree with final answers. Generated timestamps are preserved as supplied approval metadata, not independently authenticated observations. Both original ZIPs and workbooks/drafts remain locally in ignored annotation storage; [the import report](data/golden/import_report.json) publishes their hashes and inventory. Team-managed private archival retention is still required.

| Release | Source queries | Imported answers | Completion |
|---|---:|---:|---|
| Validation | 1,000 | 1,000 | Complete; 132 explicit decisions / 868 bulk approvals |
| Final test | 5,000 | 4,999 | Blocked; 485 explicit decisions / 4,514 bulk approvals |

The packet intentionally omits `EN2-1bd9583ce272aaf141da` (original violation stratum, note `delete this query`). Its 4,999-query snapshot differs from the unchanged 5,000-query source. This import preserves the original allocation as requested. The test release records `blocked_query_alignment` and the exact unresolved ID; it cannot return scorable records or pass `--require-complete`. A separately authorized versioned allocation revision or a reviewed answer for that original item must resolve the mismatch. No fallback draft was promoted to fill it.

Fresh checks on 2026-10-19: all 99 local tests passed without skips; corpus validation with `--verify-parent --verify-families` passed for the unchanged 56,000 inputs; validation Gold passed `--require-complete`; test structural inspection passed and its completeness check correctly exited 2 with the unresolved ID. Policy/table validators, 160 local links, 17 configuration schemas, compileall and pip check passed. XeLaTeX/BibTeX rebuilt the 17-page manuscript; changed pages were rendered and visually checked. No unresolved citations, missing glyphs or overfull boxes were found; existing underfull-spacing/font-substitution warnings remain. This is a dataset integration, not a model evaluation. No Teacher/Student inference, final-test scoring, GPU training, policy tuning or scientific performance measurement was run. The historical checks below remain dated evidence, not newly rerun claims.

## Historical local verification evidence (2026-10-16)

The local environment is Python 3.12.14, torch 2.9.1+cpu, Transformers 5.19.0, PEFT 0.21.2, Accelerate 1.15.0, numpy 2.2.6 and pydantic 2.13.5, with the pinned search dependencies installed. CUDA and bitsandbytes were not available here.

| Check | Observed result |
|---|---|
| `python -m unittest discover -s tests -v` | 95 tests passed, no skips; CPU loss/optimizer, tiny random-weight HF model, production-loop test substitutes, service/contract/data/evaluation tests |
| Production-loop resume | Two SFT and two RL updates on tiny CPU substitutes; interrupted/resumed final tensors equal uninterrupted tensors; missing last metrics recovered; conflicting metrics, changed inputs/bytes, no-op resume, all-truncated groups and exhausted caps rejected |
| `policy-rlaif demo` | Completed with `is_mock=true`, `research_results_measured=false`; no real training |
| Schema export / compileall / pip check | Passed; no broken installed requirements |
| Policy and generated-table validators | Passed; policy hash remains `22b38b22ac50f5a6fbb322ee890c4a17e4602a2fb7c59c3448dfa74b8e7da707`; `training_approved=false` |
| Corpus validator with `--verify-parent --verify-families` | All 56,000 passed lineage/count/style/known-family/exact-isolation checks; validation has no token-set Jaccard >=0.8 neighbor; test JSONL/TXT bytes equal baseline. No exhaustive semantic-independence claim |
| Allocation reproduction | Full pinned-baseline rebuild reproduced 21 query/provenance/manifest artifacts byte-for-byte |
| Gold checks | Both pending manifests pass status/identity inspection; `--require-complete` correctly exits 2 with zero labels |
| Query freezing | New ignored `shared-validation-v1` snapshot contains train 49,000 / rubric 1,000 / validation 1,000 / test 5,000 and all non-RRD exclusions |
| Pinned Student tokenizer check | Earlier 1,000 rubric prompts fit; new 16-query validation smoke subset measures 10,911–10,942 tokens, zero overflow under 16,384. Offline cached tokenizer only; no weights or CUDA |
| Preflight / approved-policy gate | Expected nonzero failures for unresolved settings, policy approval, CUDA/dependencies and campaign protocol |
| Repository checks | 146 local Markdown targets/anchors, 17 configuration schemas and remaining-Korean exceptions checked; external URLs are not exhaustively re-fetched |
| English manuscript | XeLaTeX/BibTeX build succeeded, 17 pages rendered and visually reviewed; no missing glyphs, unresolved citations or overfull boxes; minor underfull-spacing/font-substitution warnings remain |
| Git whitespace check | `git diff --check` passed |

Publication verification (2026-10-16, `codex/shared-validation-data-layout`): reran all 95 tests without skips, corpus validation with `--verify-parent --verify-families`, both Gold checks (including expected failures when completeness is required), policy/table validators, 146 local links and 17 configuration schemas, compileall and pip check. Created a fresh ignored query snapshot and 16-query smoke subset. The full allocation rebuild, tokenizer measurements and manuscript compilation/visual review above were performed during implementation and were not repeated for publication. No real model inference, GPU training or scientific evaluation was run.

Initial Windows sandbox runs encountered temporary-file access/atomic-replacement errors. The complete suite was rerun with normal local temporary-file access; those environmental failures are not reported as successful tests. Detailed local logs are in ignored `tmp/audit-*` and `tmp/validation-*`; those are software-verification artifacts, not research results.

## Documentation inventory and retained Korean

The maintained entry points are [README](README.md), this report, [setup](configs/README.md), [server handoff](configs/gpu_smoke.md), [architecture](src/policy_rlaif/README.md), [data/annotation](data/annotation.md), and the unique [Constitution](constitution/community_guidelines/README.md) and [corpus](data/corpus/english_search_v2/README.md) methodologies. Fifteen repetitive folder READMEs were folded into these guides; location-specific release/privacy indexes remain. The duplicate Korean manuscript was removed because the maintained English manuscript already contains its translated research content. The original proposal, citations, source ledger, dataset text/provenance, licenses and experiment records were preserved.

All maintained repository-authored Korean explanations were translated. Remaining tracked Korean is intentional:

- Original author names in the English manuscript source/PDF; verified romanizations were not supplied.
- Two Unicode-offset test-data lines, needed to test mixed Hangul/emoji code points.
- Two `.gitignore` entries naming an existing local source directory; changing the names would break ignore compatibility.
- The original Korean `references/research_proposal.pdf`, preserved as supplied source evidence.

The two ignored historical slide decks in `output/pptx/`, the ignored local proposal copy, original source captures, and preexisting local generated artifacts were inventoried and left intact. They are historical/private assets outside the maintained tracked documentation, and may still contain Korean. No notebooks are tracked. `scripts/check_repository.py` reports the explicit text exceptions and detects new untranslated explanations.

## Remaining decisions and exact next action

1. **Constitution release:** the research owner approval is recorded for all 41 clauses. Verify the unchanged content and approval with `python scripts/validate_policy_bundle.py --require-approved`.
2. **Data/annotation owners:** audit semantic families, privacy, naturalness and coverage; retain the imported validation release and raw review evidence, reconcile the single test omission, and re-review affected labels if the Constitution changes. Upstream labels cannot fill this gap.
3. **Research lead:** use shared validation for Teacher quality evidence and Student learning-rate/duration/checkpoint selection, without a Teacher approval record. Decide pilot RRD coverage/weighting adjustments if actual construction fails; do not substitute manual/uniform banks for B4.
4. **Server operator:** supply the GPU host, credentials and licensed/pinned models, provision compatible services, fill environment/profile paths, then execute [runbook sections 2–5](configs/gpu_smoke.md#2-install-and-record-the-environment) to produce a real bank and shared references.
5. **Experiment owner:** execute the exact two-step SFT/RL pause/resume and validation-evaluation commands in [runbook sections 6–8](configs/gpu_smoke.md#6-sft-with-a-genuine-interruption-and-resume). Success requires actual updates, finite/nonzero gradients, verified checkpoints, bounded sampling and aligned validation-Gold development scoring with the AI-assisted annotation disclosure.
6. **Before the first scientific run:** freeze seeds, sample/compute budgets, matched continued-SFT, checkpoint selection/ties/stopping, family-based interval method and multiplicity rule in `configs/protocol.json`. Use a new run and preserve final-test isolation. The current one-update DAPO adaptation means clipping is normally inactive; changing to repeated updates is a scientific method change, not an audit fix.

No remaining repository placeholder silently stands in for real training. The unresolved scientific methods and external approvals/assets above are explicitly pending; successful server execution and scientific validation have not occurred.

## RunPod review baseline (2026-10-20 KST)

Baseline: 36b61d5b070bd3463da0ebd8f65fdf5933c75f92, branch fix/review-v1.
Execution uses Runpod MCP for infrastructure and explicitly authorized SSH for Pod commands.
The repository, caches and logs are on the persistent AP-JP-1 network volume; no repository tests or model downloads run on the desktop.
The H100 reports 81,559 MiB VRAM; Python 3.11, torch 2.9.1+cu128, CUDA 12.8 and the CUDA device are detected. This is not pretrained-model execution.

Fresh baseline checks: Ran 99 tests in 88.218s; ; OK. Corpus lineage/known-family isolation, the existing 1,000-answer validation Gold release, draft constitution validation and repository checks all passed.
Logs are retained privately under outputs/runpod-v1/logs/; they contain no credentials.
The pinned Teacher configuration is accessible and reports 64 layers: 16 full attention and 48 linear attention. No weights were downloaded for that check.

| Finding | Confirmed baseline location | Baseline status |
|---|---|---|
| F1 | training/runtime.py | DS cap raises instead of filling the batch |
| F2 | models/teacher/__init__.py | Full context is unchanged on pass two; temperature remains zero |
| F3 | evaluation/runner.py, evaluation/gold.py | Legacy labels cannot encode per-record draft identity |
| F5 | evaluation/__init__.py | Decision macro-F1 uses three classes only |
| F4/D6 | training/runtime.py | No token-budget stopping or compute-matched C1 |
| D3 | rrd/construction.py, rrd/weighting.py | Rare criteria/parent retention and negative-weight abort remain |
| D4 | training/groups.py | Fixed variance threshold; no range rule |
| D5 | rewards/__init__.py | Scalar reward has no penalty option |
| D7 | rrd/catalog.py | Empty prediction precision incorrectly receives one |
| F6-ops | experiment.py | RRD preparation alternates Teacher and Student |
| Concurrency | models/service.py | Requests are serial |
| P1 | constitution/community_guidelines/review.json | Approval had not been recorded |
| P2 | configs/models/teacher_service.json | Fixed serving precision identity is absent |

All locations above are relative to src/policy_rlaif/ unless they start with configs/ or constitution/.
The 5,000 final-test inputs and existing test Gold are sealed without inference, scoring or answer inspection. The previously documented missing answer remains unresolved.
