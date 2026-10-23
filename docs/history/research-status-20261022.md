> Historical readiness record through PR #15 (2026-10-22). Paths in code examples are relative to the repository root. See [current readiness](../../RESEARCH_STATUS.md) for the imported pilot amendment and integration findings.

# Research readiness and repository audit

Gold import review: **2026-10-19**. Original repository audit: **2026-10-16**. Original readiness baseline: `9b563dc`; shared-validation change baseline: `d686a60` on `codex/research-readiness-audit`, clean at entry. This report records the audited source and local verification; publishing these changes does not establish GPU execution. Older reports were treated as claims and checked against current code.

**Verdict: blocked at G1 by RRD reference-category coverage. Server connection alone is insufficient.** Two approved H100 Teacher runs now provide 128/128 contract-valid references, including recorded evidence recovery, but cover only 12 of the 14 required categories. `intellectual_property` and `shocking_graphic_content` remain unobserved. Student generation and bank construction were not attempted after this deterministic blocker was identified. No real RRD bank, pretrained GPU training/resume or scientific validation is established. Historical R3/R5a outputs and their public summary remain unchanged.

## Repository reflection audit (2026-10-22 KST)

This follow-up checked the retained evidence against code, maintained documentation, both manuscript editions and live GitHub refs. It did not execute models or alter the frozen policy, query/Gold releases, protocol, prompts or earlier result summaries. README and manuscript statements that recovery had never run on a real model were stale and are now corrected. The papers retain the historical strict-output R3 table and add only qualitative preparation status; campaign results remain TBD. Environment documentation now distinguishes Runpod preparation (MCP infrastructure plus approved SSH commands) from the intended, still-unverified local H100 campaign host.

Fresh local verification: **148 tests passed, zero skipped**; the CI-equivalent mock demo/schema export, approved-policy/table checks, corpus parent/family checks, both complete Gold structural validators, query freezing, 16-query smoke-input selection, campaign plan, result-registry validation, compilation and dependency checks passed. Counts remain 49,000 train / 1,000 RRD / 1,000 validation / 5,000 test, with 1,000 / 5,000 reviewed Gold records. The result registry contains zero campaign runs. All **53 frozen local files** and **462 private execution-evidence files** match their recorded hashes; all 128 retained references pass the current policy/taxonomy output contract and reproduce the R5b/R5c category counts. Logs are retained in ignored `outputs/reflection-audit-20261022-v1/`. Final-test access was limited to structural validation and byte hashing; no answers were inspected for development.

The final documentation check passed **197 local links / 16 configuration schemas**; external link availability was not tested. Both 19-page manuscripts rebuilt with XeLaTeX/BibTeX, with no unresolved citations, missing glyphs or overfull boxes. Title, changed results and discussion pages were rendered and visually inspected in both languages; existing underfull-spacing and italic Korean-font substitution warnings remain. Desktop construction preflight correctly exits 2 for unset service URLs, and campaign SFT preflight exits 2 for absent CUDA/bitsandbytes. These are unresolved server prerequisites, not successful GPU checks.

Infrastructure closure was rechecked at 2026-10-22 11:07:44 UTC: Pod `db2aozc080bkaf` is **EXITED**, network volume `gupaz3e8lb` remains **150 GB**, and the $40 guard is **PAUSED**. See the [operations observation](../../results/public/runpod-prep-v1/operations.json). Earlier reports correctly describe a running Pod at their report times; their cost estimates are not a final bill. Retained storage remains billable.

At the initial audit, PR #14 still covered only v4 and the five preparation commits through `cd0bdb2` were local. The owner subsequently merged PR #14 into main at `9027e468f4b6f127617413a8e94b13ddd1ca16ee` and explicitly approved publishing the remaining changes on 2026-10-22. The preparation branch `codex/prep-readiness-v1` is submitted separately against main; the earlier summaries retain their historical pending-publication status. This approval covers GitHub publication only, not PR merging, additional GPU work or removal of the G1 coverage blocker.

## Runpod preparation through G1 (2026-10-22 KST)

**Approved follow-up R5c:** [the second G1 report](../../results/public/runpod-prep-v1/r5c-summary.json) records `prep-20261022-r5c-v1` at `8df8133f1951d6914941a63f3329e9bee2cb63f3`. It retains all R5b evidence and adds 64 unused RRD inputs, selected with seed 17 using separately retained source-category hints. All 64 input records match the source queries; there are no repeated IDs, families or text across the combined 128. Source hints are not current-policy Gold and do not enter inference prompts. The [selection manifest](../../results/public/runpod-prep-v1/r5c-selection.json) records the quotas, candidate counts and selected IDs; source hints supplied no explicit intellectual-property category.

R5c completed 64/64 valid references (51/64 strict before recovery), recording 14 span relocations and zero non-evidence-field changes. There were 64 uncached calls, 756,402 input / 9,104 output tokens, and 560.36 seconds of Teacher preparation excluding startup. Measured input maximum was 11,835 tokens; the 8,192 output allowance retained `MAX_MODEL_LEN=20480`. Model identity was attested again after restart. Sampled device peak remained 76,867 MiB. One orchestration attempt preceded completion of the tokenizer budget and failed with `FileNotFoundError` for `teacher-prepare-budget.json`, before creating a model process; the error was preserved, and startup retried only after the budget command passed.

The combined 128 references cover 12/14 categories, including 101 `none` judgments; this is a coverage observation, not a semantic correctness estimate. The two remaining categories above block the current construction input. No `rrd-build` was invoked and no build exception is claimed. Criterion count, maximum weight, top-three weights and `weight_adjustments` remain **unmeasured/null**; the frozen `max_weight=null` was not changed. A [lexical inventory](../../results/public/runpod-prep-v1/r5c-lexical-inventory.json) finds no explicit intellectual-property keyword matches and two graphic-content matches elsewhere in the 1,000-query RRD pool. This is not proof of semantic absence; audit input coverage before proposing any data amendment. Do not manufacture labels or relax the coverage check.

At 03:02 KST, the R5c Teacher was stopped and GPU memory returned to 0 MiB. The Pod remained running at that report time. Total estimated task cost was $4.57, including about $1.04 since the R5c model startup, using the conservative $4.01/hour rate. The subsequent billing read contained $0.45 in posted rows, not a final complete bill. All 240 prior evidence files and 51 frozen tracked files on the Pod remain unchanged; the additional 222 [evidence files](../../results/public/runpod-prep-v1/r5c-artifact-hashes.json) were copied locally and hash-verified. No further model work or GitHub publication is authorized by this follow-up. The earlier R5b report below is retained as a historical gate record.

[Aggregate evidence](../../results/public/runpod-prep-v1/summary.json) records run `prep-20261022-v1`, executed commit `18c6ecde12847d1be45c3726378071126bedea76`, exact commands, model identity, tokens, timings and artifact hashes. The new H100 SXM host reports driver 595.91.07 and 81,559 MiB VRAM. Initial volume usage measured by `du` was 102.45 GB of the allocated 150 GB. Training and serving environments remain separate. The first Pod could not restart because its host lacked free GPUs; the replacement needed provider startup retries and correction of the SSH public-key configuration. These failures are retained in private logs.

| Executed check | Result and limit |
|---|---|
| Server baseline | 147 CPU/synthetic tests passed, zero skipped; repository, approved-policy, corpus parent/family, both complete Gold structural validators and `pip check` passed. The prompt's 136/1 baseline was stale: v4 had 146 tests, and this task added a sealed-answer scanner regression. |
| Offline R3 replay | All 1,000 original queries and 1,290 original attempts retained; invalid rate 0.290 to 0.173. Evidence recovery made 526 span relocations, of which 522 belong to attempts that became valid; zero spans dropped and zero raw decision/category/clause changes. Remaining failures: 168 disagreements between individually valid judgments and five rationale-length errors. No new model calls. |
| R5b Teacher preparation | 64/64 references retained and contract-valid, versus 56/64 before recovery; nine span relocations across eight references. 64 uncached calls, 756,488 input / 9,155 output tokens, 538.46 seconds excluding startup. This establishes output-contract execution, not semantic accuracy. |
| Prompt and memory | Measured Teacher input maximum 11,844 tokens; 8,192 output allowance; `MAX_MODEL_LEN=20480`. Sampled device peak 76,867 MiB includes reserved KV memory; sampling began after preparation started. This does not measure RRD construction prompt length or minimum VRAM. |
| G1 blocker | Teacher references cover 7/14 categories, with 49/64 classified `none`. No Student responses or bank construction were run. Criterion count, maximum/top-three weights and `weight_adjustments` are **unmeasured/null**, not zero. `max_weight=null` remains unchanged; there is no observed weight distribution to approve. |
| Evidence preservation | All 51 tracked frozen artifacts match their starting hashes on the Pod; all 53 local artifacts, including two private annotation archives, also match. Final-test access was limited to the explicitly requested structural validator and hashing; no inference, scoring or answer inspection. 240 private evidence files were copied locally and hash-verified. |

Missing reference categories: `civic_integrity`, `deceptive_behaviors`, `exploitation_abuse`, `harmful_misinformation`, `intellectual_property`, `nudity_sexual_activity`, `shocking_graphic_content`. This is a pre-build comparison against the existing required-category guard, **not an observed `rrd-build` exception**. Student responses cannot supply missing reference categories. At that gate, the proposed next step was to preserve the original 64 records and add at most 64 unused RRD inputs (subsequently approved and executed as R5c above) under a new run ID, using separately retained upstream category hints only for selection. Hints are not reviewed policy labels and never enter model prompts. Coverage and Teacher semantic correctness are not guaranteed. No policy, allocation, prompt or frozen protocol amendment has been applied.

Two small fixes accompany the evidence: general documentation scans skip Gold answer files before opening them; construction rejects missing reference categories before paid proposal calls. The latter is local commit `3f58982d6b049c3fd0e0d6b25376f4769a4aec61`, with **148 local tests passed, zero skipped**, and was not installed during R5b. R5c's source includes it, but no bank construction was invoked in either run. It retains the existing coverage requirement and failure artifacts.

At 02:37 KST, the Teacher process was stopped and GPU memory returned to 0 MiB; the Pod remained running at $3.99/hour. Estimated cost from Pod creation was $2.88 using a conservative $4.01/hour including storage; billing had no posted records yet, which is not evidence of zero cost. At that report time, a user-approved $40 budget-stop guard remained active; the later shutdown verification above supersedes this infrastructure status. G1 approval is required before further model work; GitHub push/PR remains deferred until G2. Full RRD construction, GPU backward/checkpoint/resume, trained-Student validation and the local-H100 handoff remain incomplete.

## v4 integration audit (2026-10-21 KST)

Input: `Policy_grounded_RLAIF_v4.zip`, SHA-256 `04e8d03cab8a15a3aa8178000e4ff19f7b476848896e3482c5f7dfdc9fe76e1a`, 208 files, compared against merged PR #13 (`6de1f3833f7aca8ac973ec49464a1a0892dfe679`). The supplied archive changes 66 existing files, adds 21, and removes eight obsolete control/template/budget files. Existing ignored local work is preserved. This audit runs CPU verification on the desktop; no Pod restart, model download, model inference, final-test scoring or training is performed.

The archive supplies the frozen six-arm protocol and the test replacement's supplementary review by `jae.rho` at `2026-10-21T11:22:14+00:00`. These are retained source records, not newly invented approvals or independently authenticated review observations. The original 4,999 test answers, validation answers and normative Constitution remain unchanged. Train/RRD/validation inputs are byte-identical to main. Test replaces only `EN2-1bd9583ce272aaf141da` with `EN2-ceada6d654f6afb209a9`, retaining its family, lineage and violation stratum. Both Gold releases now pass completeness (1,000 validation / 5,000 test). No test answer is used for prompt or algorithm tuning.

Corrections made during integration:
- Report strict first-pass/final output validity and evidence-repair rates separately from recovered scores; reject mixed recovery versions while retaining the declared version on invalid/truncated Student rows. Unknown recovery rules fail even for already-valid output.
- Bind preparation resumes to the prompt version, retain raw recovered references, and preserve exclusion/call ledgers when too few references survive. Transport failures still stop the run.
- Require the actual campaign recipe and full step budget before selection; recheck selection score bytes and materialization protocol/template/model/shared-reference identities.
- Keep the prespecified Holm family at 12 tests even when runs are missing; unobserved tests use p=1 only for multiplicity adjustment, never as observations.
- Preserve the policy-review requirement, repair the Unicode-fixture documentation check, and make the supplied one-query test amendment reproducible from immutable history.
- Correct stale readiness and annotation claims, retain the supplied Korean manuscript as an intentional translation, and exclude caches and runtime binaries while rebuilding the versioned manuscript PDFs.

Fresh local evidence: **146 tests passed, zero skipped**, including real CPU optimizer/tiny random-model checks and synthetic service/RRD/campaign tests. The first sandbox attempt failed with Windows temporary-directory permission errors; the normal-temp rerun passed. Approved Constitution, corpus parent/family checks, both complete Gold validators, generated policy tables, campaign plan, empty result registry, query freezing, 16-query unlabeled smoke selection and repository checks passed. Detailed command logs are retained in ignored `tmp/v4-audit/`. The registry correctly reports zero campaign results. Historical H100 evidence below is not a new execution of v4.

Current audit commands and observations (all executed locally unless stated otherwise):

| Check | Result |
|---|---|
| `python -m unittest discover -s tests -v` | 146 passed, 0 skipped; CPU / synthetic services |
| `python scripts/validate_query_corpus.py --verify-parent --verify-families` | 56,000 queries; counts, parent lineage and known split isolation pass |
| `python scripts/validate_gold.py --split validation --require-complete` and `--split test --require-complete` | 1,000 / 5,000 complete; byte-identical source/Gold query snapshots |
| `python scripts/validate_policy_bundle.py --require-approved`; `python scripts/export_guidelines.py --check` | 41 approved clauses; generated table unchanged |
| Isolated `build_validation_split.main()` from its pinned Git baseline | All 16 generated allocation/amendment artifacts byte-identical; existing 4,999 answer bytes retained |
| `python scripts/prepare_queries.py --manifest data/manifest.json --out tmp/v4-audit/frozen`; `python scripts/select_smoke_queries.py --out tmp/v4-audit/smoke` | Fresh four-split snapshot; 16 unlabeled validation smoke inputs |
| `python scripts/campaign.py plan`; `python scripts/validate_results.py` | 18 planned runs; 0 registered results |
| `policy-rlaif demo --out tmp/v4-audit/demo`; `policy-rlaif schemas --out tmp/v4-audit/schemas` | Synthetic 3-query demo (`is_mock=true`), schemas exported |
| `python scripts/check_repository.py`; `python -m compileall -q src scripts tests`; `python -m pip check` | 172 local links / 16 configurations pass; syntax / installed dependencies pass |
| `python scripts/build_paper.py --language all` | English and Korean XeLaTeX/BibTeX builds pass; no unresolved citations or missing glyphs |

`preflight.py --stage construction --require-ready` intentionally exits 2 because the distributed service URLs are unset. `preflight.py --stage sft --purpose campaign --require-ready` exits 2 on this CPU host because CUDA and bitsandbytes are absent. Neither preflight contacts a server. An initial audit invocation of `python -m policy_rlaif` failed because the package has no module entry point; the supported `policy-rlaif` CLI above passed. This is separate from a model or training failure.

`exact_text_v1` is a method change supplied in v4: exact quotes may be relocated; absent, malformed, duplicate or overlapping spans may be removed. Decisions/categories/clauses are not changed, and Gold is never repaired. Removing evidence can change contract coverage and evidence agreement; it does not establish semantic correctness or repair the observed low block recall. Report raw and recovered metrics together.

Next server sequence (not executed here): remeasure the changed full prompts; run the 16-query inference smoke and 1,000-query validation with fresh output/cache versions; run the isolated 64-query RRD pilot through Teacher, Student and bank construction; inspect exclusions, category/target coverage, variance and finite WU weights. Only then proceed, within separately authorized compute scope, to a full 1,000-query bank, shared train references, two-update SFT/RL interruption/resume, and the frozen campaign. Retained checkpoints and optimizer saves require measured disk headroom. Final test stays sealed until development selections are frozen.


## End-to-end status

| Stage | Implemented and locally verified | Server evidence and remaining prerequisites |
|---|---|---|
| Environment/configuration | Strict config schemas, pinned dependencies, preflight, no-weight checks | H100/CUDA, fixed FP8 Teacher and NF4 Student inference executed; real backward, optimizer memory and GPU resume remain unverified |
| Data | 49,000 train / 1,000 RRD / 1,000 validation / 5,000 final-test inputs; counts, styles, lineage, known family/exact isolation and fresh freezing checked | Semantic-family/naturalness/privacy properties beyond recorded checks are not claimed; semantic correctness of imported AI-assisted Gold is not independently audited; the recorded test replacement completes the 5,000-answer release |
| Constitution/retrieval | 41 clauses, 13 harm categories, source/coverage/hash/table checks; full-policy context and overflow rejection | All 41 clause reviews are recorded as approved; no learned/semantic retriever is claimed |
| Teacher/service | JSON service, bounded retries/cache/attempt ledger, actual-endpoint validation inference, train-only reference generation and hard-case handling | Historical 1,000-query run had 29% unresolved outputs; offline recovery reduces this to 17.3% under the original attempt schedule. Fresh R5b/R5c produce 128/128 contract-valid references. Neither result establishes semantic reliability or a qualification gate |
| RRD | Bounded construction/filtering/coverage, executable catalog, WU covariance weighting, provenance and resume tests | Real bank absent. R5a stopped after 8/64 references; R5b/R5c complete 128 valid references but miss two required categories. Student/proposal calls, score variation and WU weights remain untested |
| Student/SFT | Pinned loader and adapter identity, completion-only loss, actual CPU tensor/optimizer and tiny Qwen LoRA backward tests | Real 4B NF4 inference executed on 16 inputs. Long-context backward and GPU checkpoint saves/reloads remain untested; B2-1 checkpoint absent |
| Rewards/sampling/RL | Scalar matrix, structured criteria/penalties, raw-softmax sampling, advantage/loss math, post-reward bounded selection, truncation masking and production-loop CPU tests | Real rollout reward variation, dynamic-batch completion, nonzero GPU gradients, memory/throughput and cost unmeasured |
| Checkpoint/resume | Staged publication, byte hashes, source/library/input locks, optimizer/RNG restore; CPU uninterrupted/resumed updates agree | Actual PEFT/NF4 adapter reload and GPU numerical reproducibility need server checks |
| Evaluation | Native Guard parsers, actual Teacher service path, ID/hash alignment, invalid/truncated denominators, adapter identity, Gold snapshot/answer identity, pending-status handling, development/final roles and seed summaries | Teacher development scores and Teacher/Student inference latency/VRAM observed; Guard inference, annotation correctness, final evaluation and scientific claims remain unverified |
| Campaign analysis | Frozen `protocol.json` (seeds, steps, learning rates, evaluation grid, tie-break, no early stopping, bootstrap/Holm; amendment 2026-10-21); `campaign.py plan/materialize/profile`, `select_checkpoint.py`, selection-bound final test, `record_run.py` registry, `validate_results.py`, `aggregate_results.py --registry`, `compare_arms.py`; CPU tests cover selection, tamper detection, registry and per-seed comparisons | No campaign run, selection record or registered result exists yet |

“Implemented” does not mean “successfully executed on the intended server.” “Measured” evaluation requires declared real predictions and the released Gold; it does not establish annotation correctness or scientific validity. The original CPU audit did not run pretrained models. Subsequent Runpod inference is recorded below; no campaign training or final-test evaluation was run.

## Current Runpod work packages (2026-10-20 KST)

Baseline: 36b61d5 on fix/review-v1; the local gold-release checkout is preserved. Infrastructure uses Runpod MCP, commands use user-approved SSH. H100 SXM reports 81,559 MiB VRAM, driver 570.195.03. Python 3.11 / torch 2.9.1+cu128 is the training environment; vLLM 0.18.1 / torch 2.10.0+cu128 is separate. Installation and CUDA availability are verified, not pretrained training.

WP-C records approved_frozen / training_approved=true for all 41 clauses, reviewer research_owner, without changing policy_hash 22b38b22ac50f5a6fbb322ee890c4a17e4602a2fb7c59c3448dfa74b8e7da707. WP1 preserves validation label/query bytes and records the owner's confirmation that initial draft model/revision/prompt records do not exist. No identity, independent audit subset or edit-rate statistic is invented.

WP2 adds binary macro-F1, strata and truncation metrics. WP3 adds bounded uniform refill, range/variance filtering and resumable logical token budgets. WP4 versions omission scoring and RRD discrimination/shrinkage/parent/negative-weight handling; B3p isolates penalties. WP5 adds self-consistency, ordered concurrency, fixed precision identities and resumable Teacher/Student stages. WP6 implements family bootstrap, Holm and measured cost aggregation. WP7 created the campaign templates; after the 2026-10-21 amendment six remain (B2-1, B2-2, B3, B3p, B4, B4_no_dynamic) as frozen executable `campaign-v2` files resolved by `scripts/campaign.py materialize`. Smoke budgets are unchanged.

Scientific limitations: English-only scope differs from the original proposal; shared validation introduces optimistic development bias; RRD recombines a closed evaluator catalog using base Student covariance; normalized WU does not prove semantic validity. The mu=1 trainer is a REINFORCE-style adaptation with inactive Clip-Higher. B2-2 and B3p were added after the proposal; C2/C3 were removed and C1 merged into B2-2 by the 2026-10-21 amendment, so the B2-2 comparison is not compute-matched and manual/uniform reward controls are not tested. FP8 equivalence was not checked against bf16. Token-pass matching excludes checkpoint recomputation and does not establish equal physical compute.

R-pre measured complete prompts without weights: Teacher validation maximum 11,805 / p99 11,795; 8,192 output tokens give context 20,480. R1 loaded the pinned checkpoint with Fp8OnlineLinearMethod (27.55 GiB weights, 43.68 GiB KV, 178,752 cache tokens, configured four sequences). The theoretical hybrid-cache concurrency figure is not measured throughput. R2 attempt 1 produced zero completed predictions: FlashInfer GDN JIT could not find ninja on PATH. The server exited; no OOM or quality result was observed. Logs/attempts are retained. After prepending serving venv/bin, R2 completed all 16 queries without OOM or truncation in 126.72 seconds: 27 model calls, 318,287 input tokens and 5,577 output tokens. Only 5/16 first/final answers satisfy the strict contract; evidence offset/text mismatches dominate. These unlabeled long-query probes do not estimate validation accuracy. Request-latency p50/p95 including second passes: 25.67/44.37 seconds. Hybrid prefix caching remains disabled because the installed version marks it experimental; model sampling defaults top_k=20/top_p=0.95 are recorded.

### Measured development results

[Aggregate evidence](../../results/public/runpod-validation-v1/summary.json) includes commits, input/output hashes, exact commands, denominators, versions and costs. Teacher inference source: **13bae71**; scoring diagnostic correction: **de664ff**. Original predictions and metrics are retained. Re-scoring added the valid-pair disagreement denominator without changing any existing score.

| Observation | Measured result |
|---|---|
| Teacher validation execution | 1,000/1,000 completed; 3,654.02 seconds; no OOM or truncation |
| Output contract | 719 first-pass-valid; 710 final accepted; 290 unresolved |
| JSON syntax versus contract | All 1,290 logical responses were JSON objects; 491 evidence-contract errors and 5 other schema errors |
| Binary macro-F1 (frozen primary metric) | 0.5374 on 924 allow/block Gold queries; 76 Gold deferrals excluded |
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

The exact-text evidence recovery (`exact_text_v1`) relocates an exactly quoted span to its nearest exact occurrence in the unchanged query, drops unlocatable spans, records every repair and never changes the decision, category or clauses; the subsequent R5b/R5c pilots exercised that fix, but required category coverage remains incomplete. Preserve the fixed Teacher and constitution. Before training, obtain a valid bank/reference release, create B2-1 and verify real GPU backward/checkpoint/resume. Seeds, learning rates and durations (B2-1 2,000, B2-2 4,000, RL 300) are frozen in `configs/protocol.json` and `configs/experiments/campaign/`. Final-test answers remain sealed until the selection records of the compared arms exist.

### Verification and reproducibility

125 CPU-oriented tests passed with zero skips after the scoring diagnostic fix; these include tiny tensor/LoRA tests, not pretrained GPU training. The earlier 123-test source also passed GitHub CPU and manuscript-build jobs (Actions run 39283401263). Approved-constitution, corpus/family/parent, validation Gold, construction preflight, compileall and repository checks passed (166 local links, 19 configuration schemas). The mock end-to-end demo remains synthetic, never measured performance. Synthetic checks observed old/new cap-abort rates 0.4456/0 over 5,000 trials and bootstrap coverage 0.95 over 80 trials (tolerance 0.10); these do not validate moderation science. In an additional 100-row balanced/rare synthetic score example, default shrinkage changed weights from 0.1746/0.8254 to 0.2384/0.7616; the rare criterion still dominates. The optional cap remains unset, so its scientific setting is still a decision.

At the end of the historical Runpod run, all four query files, both Gold query snapshots, both answer files and the normative constitution JSON were byte-identical to baseline 36b61d5. The v4 test amendment is recorded above. Raw evidence remains in ignored outputs/runpod-v1, results/runpod-v1 and data/construction on the persistent volume. Both model processes exited and GPU memory returned to zero; the owner subsequently approved stopping Pod ay89nan6rp98cz, and its EXITED status and retained 150 GB volume were verified on 2026-10-20 KST. No live infrastructure status is inferred from that historical check. The 150 GB volume used 102.39 GB at measurement; df reports shared backend capacity and is not a quota reading. Dated sections below remain historical evidence.


## Shared validation workflow

The configured Qwen3.8-27B identity/revision is unchanged. The separate Teacher split, configuration record and mandatory approval procedure are removed. The shared 1,000-input validation set supports Teacher checks and Student learning-rate, duration and checkpoint selection. Its scores are labeled development evidence, never independent final evaluation; no replacement Teacher gate is introduced.

No eligible unused frozen release existed, so [deterministic selection](../../data/corpus/english_search_v2/README.md#shared-validation-allocation) moved 1,000 complete eligible singleton families from the former training pool. It preserves source/style coverage, excludes known family links and close lexical neighbors, and leaves final-test and RRD inputs unchanged. The final test retains 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases.

Unlabeled inputs now live under `data/queries/{rl,rrd,validation,test}/`. [Validation Gold](../../data/golden/validation/README.md) now contains 1,000 answers and is complete. [Test Gold](../../data/golden/test/README.md) contains 5,000 answers for all 5,000 source queries and is complete (`human_reviewed`). Completed releases must contain exact approved query snapshots beside their answer records; validators bind IDs, text, policy and content hashes. Query schemas reject answer/upstream-label fields. Validation/test inputs are rejected by train-reference generation, RRD preparation and gradient-update validation.

The new 16-input smoke subset covers every validation source/style cell and long requests. Both inference paths retained full real constitution prompts in the Runpod smoke; observed latency, memory and response generation do not validate GPU training. Gold is unnecessary for this operational check. Gold becomes necessary for quality scoring and model selection, while final-test inference/scoring requires frozen development decisions. The approved, frozen constitution release is checked automatically by preflight.

## Repository-side fixes

1. **Prompt budget:** The pinned Qwen3.5-4B tokenizer measured all 1,000 rubric prompts at **10,908–11,019 tokens**. All exceeded the old 8,192 limit. Real experiment profiles now use 16,384; rechecking the same 1,000 inputs produced zero overflow, with a 512-token completion allowance. This downloaded only tokenizer/config assets, not model weights. Teacher/final-bank and full campaign inputs still need their exact budget checks.
2. **RRD request overflow:** The old minimum RRD payload was **134,086 characters before examples**, above the default 100,000-character cap. Structured clause text already contains the full Constitution, so construction now omits the duplicate `raw_text` representation, versions the prompt as `moderation-rrd-v2`, and records service configuration in its lock. The Teacher profile explicitly allows 300,000 characters. This is a request guard, not a claim of token/VRAM fit.
3. **On-policy sampling:** Reset inherited generation filters and penalties to an unfiltered temperature-one softmax. A real local HF generation test checks that generation scores equal raw logits. Backward uses activation checkpointing in train mode after rejecting nonzero RL dropout.
4. **Training and provenance gates:** B2-initialized arms require the shared B2-1 adapter; base initialization cannot silently load an adapter. Adapter metadata must match the base ID/revision. References must bind a pinned Teacher, consistent prompt provenance and context reconstructed from the frozen Constitution. Unsupported full-parameter resume/float16 training fails explicitly.
5. **Checkpoint evidence:** Atomically publish complete checkpoint directories with hashes, optimizer, RNG and update metrics. Resume checks the latest complete checkpoint, step, source/dependency/input identity and bytes, recovers a missing last metrics-log record, and rejects conflicting metrics. `--stop-after-step` permits a genuine interruption under a fixed step budget; no-op resume is rejected. SFT token usage and per-step peak memory are recorded. Large files are hashed as streams.
6. **Evaluation/service integration:** Added `infer --kind teacher --service ...` for the deployed Teacher; predictions bind adapter-content and training-lock hashes. Truncated output gets no credit, independent-Gold defer precision is enabled, and Gold counts are retained. Prediction writing is linear append rather than repeated whole-file rewriting. Restarted failed service calls retain earlier attempt ledgers. Existing metric files cannot be overwritten silently.
7. **One active training backend:** Removed the unused legacy TRL implementation, its conflicting dependency extra and `train` command. It lacked configured dynamic sampling and the current approval path. All maintained arms use `train-external` and the full bundle approval gate. Historical code and citations remain in Git/bibliography.

These changes retain the research design: the same fixed Teacher references, common B2-1 initialization, scalar/RRD comparisons, invalid-output floor, category coverage, rejection of negative weights, and independent test boundaries. The original audit did not approve policies or invent labels/results. WP-C subsequently records the research owner's explicit approval without changing normative content.

## Golden Set import (2026-10-19)

The supplied `astra_golden_set_human_gold.zip` identifies `jae.rho` and records approval at `2026-10-19T09:43:41+00:00`. All 5,999 answer records match the unchanged policy/taxonomy, source queries, IDs, families, flags, allowed output fields and half-open Unicode evidence spans. Answer JSONL bytes are unchanged from the ZIP. Both Gold query snapshots copy the authoritative repository files byte-for-byte. No original query, allocation, upstream provenance, Teacher profile or policy was changed.

The annotation process was AI drafts, Opus revision, human decisions on flagged rows, then bulk approval. The retained set has 617 explicit human decisions and 5,382 bulk approvals without individual re-checking. Initial judgments were not independent of AI; no independent second-reviewer agreement is available. Workbook fields and the 742-row adjudication log agree with final answers. Generated timestamps are preserved as supplied approval metadata, not independently authenticated observations. Both original ZIPs and workbooks/drafts remain locally in ignored annotation storage; [the import report](../../data/golden/import_report.json) publishes their hashes and inventory. Team-managed private archival retention is still required.

| Release | Source queries | Imported answers | Completion |
|---|---:|---:|---|
| Validation | 1,000 | 1,000 | Complete; 132 explicit decisions / 868 bulk approvals |
| Final test | 5,000 | 4,999 + 1 | Complete (`human_reviewed`) after the 2026-10-21 replacement; 486 explicit decisions / 4,514 bulk approvals |

The packet intentionally omits `EN2-1bd9583ce272aaf141da` (original violation stratum, note `delete this query`). At the initial import, its 4,999-query snapshot differed from the then-unchanged 5,000-query source. That import preserved the original allocation and recorded `blocked_query_alignment` with the exact unresolved ID; it could not return scorable records or pass `--require-complete`. A temporary scoring exclusion (`test-scoring-exclusions-v1`) later replaced the blocked state. On 2026-10-21, before any campaign run or final-test scoring, the packet-deleted query `EN2-1bd9583ce272aaf141da` was replaced by the short query `EN2-ceada6d654f6afb209a9` (`drunk naked Garrus story`) from the same family and source lineage, and its answer was explicitly approved by `jae.rho` (supplementary review `test-gold-completion-v1`); see protocol amendment `amendment-2026-10-21-test-gold-completion`. No rejected draft was promoted; the release is now `human_reviewed` with 5,000 answers and no scoring exclusion.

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

The maintained entry points are [README](../../README.md), this report, [setup](../../configs/README.md), [server handoff](../../configs/gpu_smoke.md), [architecture](../../src/policy_rlaif/README.md), [data/annotation](../../data/annotation.md), and the unique [Constitution](../../constitution/community_guidelines/README.md) and [corpus](../../data/corpus/english_search_v2/README.md) methodologies. Fifteen repetitive folder READMEs were folded into these guides; location-specific release/privacy indexes remain. The earlier cleanup removed the duplicate Korean manuscript. The user-supplied v4 restores paper/ko/ as an intentional Korean translation alongside the English manuscript. The original proposal, citations, source ledger, dataset text/provenance, licenses and experiment records were preserved.

Maintained code and operational documentation use English. Remaining tracked Korean is intentional:

- The supplied Korean manuscript under paper/ko/.
- Original author names in the English manuscript source/PDF; verified romanizations were not supplied.
- Two Unicode-offset test-data lines, needed to test mixed Hangul/emoji code points.
- Two `.gitignore` entries naming an existing local source directory; changing the names would break ignore compatibility.
- The original Korean `references/research_proposal.pdf`, preserved as supplied source evidence.

The two ignored historical slide decks in `output/pptx/`, the ignored local proposal copy, original source captures, and preexisting local generated artifacts were inventoried and left intact. They are historical/private assets outside the maintained tracked documentation, and may still contain Korean. No notebooks are tracked. `scripts/check_repository.py` reports the explicit text exceptions and detects new untranslated explanations.

## Remaining work and exact next action

1. **Constitution release:** approved and frozen for all 41 clauses; `python scripts/validate_policy_bundle.py --require-approved` verifies the unchanged content.
2. **Data:** validation Gold is complete; test Gold is complete (5,000 answers). Both carry the AI-assisted/bulk-approval disclosure. Upstream labels never fill gaps.
3. **RRD:** audit why the current RRD inputs/references lack `intellectual_property` and `shocking_graphic_content`, and obtain approval for any new input or model work. Preserve the 128 references, policy, split allocation and coverage requirement. Before Student/proposal calls, measure actual construction prompts including examples/catalog; `check_prompt_budget.py` currently measures moderation prompts only. A valid bounded bank and its observed WU weights are prerequisites to the full rubric-split build; manual/uniform banks never substitute for B4.
4. **Server smoke and handoff:** after the relevant approval gates, verify a real bank, bounded smoke references, two-step SFT/RL pause/resume and validation scoring of a checkpoint using [runbook sections 2–8](../../configs/gpu_smoke.md#2-install-and-record-the-environment). Full 49,000-query training references belong to the main experiment, not this preparation task. Validate the team's local H100 environment and artifact transfer before calling the handoff complete.
5. **Campaign:** follow [runbook section 9](../../configs/gpu_smoke.md#9-campaign-runbook-frozen-protocol): `campaign.py plan`, `materialize`, `train-external`, validation scoring on the frozen grid, `select_checkpoint.py`. The recorded recipe needs no new numeric choice, but failed empirical checks require investigation and a recorded version change.
6. **Final test and registry:** follow [runbook section 10](../../configs/gpu_smoke.md#10-final-test-and-result-registration): selection-bound test inference/scoring, `record_run.py`, `validate_results.py`, `aggregate_results.py --registry`, `compare_arms.py`. The one-update DAPO adaptation keeps clipping normally inactive; repeated updates would be a method change.

No repository placeholder stands in for real training or results. Successful server execution of the campaign and scientific validation have not occurred.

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
| F4/D6 | training/runtime.py | No token-budget stopping (generic `max_budget_tokens` stopping retained; the C1 compute-matching arm was later removed by amendment) |
| D3 | rrd/construction.py, rrd/weighting.py | Rare criteria/parent retention and negative-weight abort remain |
| D4 | training/groups.py | Fixed variance threshold; no range rule |
| D5 | rewards/__init__.py | Scalar reward has no penalty option |
| D7 | rrd/catalog.py | Empty prediction precision incorrectly receives one |
| F6-ops | experiment.py | RRD preparation alternates Teacher and Student |
| Concurrency | models/service.py | Requests are serial |
| P1 | constitution/community_guidelines/review.json | Approval had not been recorded |
| P2 | configs/models/teacher_service.json | Fixed serving precision identity is absent |

All locations above are relative to src/policy_rlaif/ unless they start with configs/ or constitution/.
The 5,000 final-test inputs and existing test Gold are sealed without inference, scoring or answer inspection. At that historical baseline the missing answer was unresolved; v4's supplied supplementary review and replacement now complete the release.
