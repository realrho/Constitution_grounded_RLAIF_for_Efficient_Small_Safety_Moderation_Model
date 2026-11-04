# Research readiness

**Verdict (2026-11-04): conditionally ready. Source-host bounded preparation and
verified export are complete; destination offline H100 acceptance is pending.**
G1 technical checks pass with the owner-authorized description revision. Teacher
and fixed-Student validation, 32 smoke references and five real SFT/RL
interruption/resume checks are independently verified. The
[local correction](results/public/rrd-v8-description-20261104/README.md) resolves all
three wording/scoring findings without changing calculations or weights. It is
separate from the preserved H100 run and does not establish training success or
scientific performance. The user's scoped authorization covers these descriptions
and preservation of weights, not a campaign or final-test access.

The owner [authorized implementation fixes and resumption](results/public/rrd-v8-development-resume-20261104/README.md)
and explicitly increased the cumulative cap to $60. The service-budget correction
passes seven synthetic-token regressions. Separate real H100 evidence now covers
all 1,000 validation queries and 32 train-only references; synthetic tests alone
were not treated as execution evidence.

## Current revised-bank development evidence

The [resumed run](results/public/rrd-v8-development-resume-20261104/README.md)
uses clean source `ae028c0`, the unchanged pinned Teacher and the revised RRD bank.
All 1,000 validation inputs were evaluated without Gold in their prompts. Accepted
outputs number 979; decision accuracy is 85.2%, binary macro-F1 0.872177 on 924
binary Gold rows, block recall 123/180 and defer recall 3/76. Forty-nine Gold-block
queries were predicted allow. The 21 unresolved outputs remain in the full
denominator. No causal improvement over earlier prompts/banks is established.

All 32 originally sampled training inputs produced accepted silver references;
none was replaced by a held-out input. They are not a full training release or
Human Gold. All five SFT/scalar/structured RL smoke arms completed two real updates across
stop/resume. Independent audits verified every nonzero gradient, optimizer/RNG
state, changed adapter and final checkpoint, plus exact replay of all 168 RL
rewards and group selections. A separate continuous two-update B4 control reproduced
both adapter byte sequences, optimizer/RNG values and logical rollout records
exactly. After Runpod terminated the original Pod at 09:45:34 UTC without a
stated reason, recovery found 853 complete predictions on the retained volume.
Only the remaining 147 inputs were inferred with the unchanged checkpoint/profile;
existing predictions were not resampled. [All 1,000 identities and output contracts](results/public/rrd-v8-development-resume-20261104/checkpoint-validation-integrity.json)
were audited, and [development scoring](results/public/rrd-v8-development-resume-20261104/checkpoint-validation-score.json)
retains 9 invalid outputs: decision accuracy 81.0%, binary macro-F1
0.828619, three-class macro-F1 0.570135. No checkpoint selection occurred.
The complete raw run, references, response caches and optimizer/RNG checkpoints
were exported and every payload hash verified locally before stopping the recovery
Pod; the 300GB volume remains. The [incident record](results/public/rrd-v8-development-resume-20261104/infrastructure-interruption.json)
preserves the original failure, capacity/balance errors and later recovery.
The successful smokes do not establish useful learning or general CUDA bitwise determinism.

Gold remains AI-assisted human annotation with disclosed batch approval of
unflagged rows, missing initial-draft generation provenance and no independent
second-annotator audit. A private disagreement queue preserves original labels
and outputs for review; it does not silently correct Gold or create a qualification
gate. Final test remains sealed.

## Preserved bounded preparation failure

The [2026-11-04 development attempt](results/public/rrd-v8-development-20261104/README.md)
used clean `7faa372` on a new AP-JP-1 H100 with the retained 300GB volume.
Authentication, both pinned Python environments, 263 server tests (one skip),
16 configurations, 459 links, corpus isolation, revised-bank identity and all
1,000 validation Gold records passed. Thirty-two training queries were selected
with seed 17 and checked against RRD/validation/test IDs, families and text.

The first tokenizer budget command then exited 2: 1,000/1,000 prompts measured
27,263--27,299 tokens against the checker's 16,384-token default. The checker used
local `ModelConfig` completion 1,024, not the fixed service's context 131,072 and
completion 8,192. The maximum plus that completion is 35,491; this configuration
comparison is not GPU capacity or inference evidence. A separately recorded
patch is **unapplied**; no limit, policy, prompt, weight or runtime code was changed.

The error-stop rule prevented Teacher startup, validation scoring, smoke reference
generation and all SFT/RL updates/resume. The archive's 34 payload files were
verified locally. The Pod is stopped, the volume retained and the guard paused;
conservative cumulative usage was $35.85/$40 at stop verification, with storage
still accruing. Posted billing had no records yet and is not evidence of zero cost.
At that stop, the next action required checker correction and a fresh bounded
attempt. The later authorization and $60 cumulative cap are recorded above;
the historical failure and budget carry-forward have not been reset.

## Inherited H100 execution evidence (not rerun for the description correction)

| Area | Actual evidence and limit |
|---|---|
| Source/setup | Clean `ae513f5`; one H100 80GB HBM3, 81559 MiB, driver 595.91.07; Python 3.11, vLLM 0.18.1; 261 tests in 262.012 s, no skips; two successful dependency checks |
| Authentication | Approved process-only model-key trim, HF authentication and local authenticated serving passed; stored Secrets unchanged |
| Reuse | 1451 parent members verified; 138 Teacher records, 548 Student responses, 275 intermediates and the dataset unchanged; no new preparation calls |
| Input gate | 10/10 routes, 14/14 categories; 137 accepted references and the original exclusion retained |
| RRD | 52 normal-stop calls; all request/response/schema identities and 23 bounded proposal batches verified; 23 candidates processed, seven retained |
| Search termination | Configured rejection cap: 16 rejected, 12 candidates left queued; no exhaustive-search claim |
| Numerical evidence | All 548 score rows exactly recomputed; covariance and weights reproduced within `1e-10`; maximum weight 0.209442, top-three sum 0.542411, no adjustments; shrinkage 0.1, `max_weight=null` |
| Conditioning | Minimum regularized eigenvalue 0.0300501; condition number 21.3449 |
| Runtime | Call latency p50/p95 15.966/32.272 s, excluding startup; actual inputs 24250–25680 tokens; not a controlled performance comparison |
| Memory/export | Sampled maximum 77929 MiB over 327 samples; 460 exported members verified, including 104 RRD cache/attempt files |
| Operations | New Pod and temporary disk deleted; Japanese 300GB volume and unrelated stopped Pod retained; guard paused |
| Budget | Conservative cumulative $34.98 of $40 at cleanup, including $29.60 carry-forward; posted billing is partial; retained storage still accrues |

The inherited Student diagnostics remain 307/548 raw-strict-valid and 498/548 after
recovery, including 191 repairs and 50 invalid outputs retained as zero-score rows.
Teacher raw-strict validity remains 103/138 and recovered validity 137/138. These
are output-contract diagnostics, not independently reviewed semantic accuracy.

## Resolved G1 finding and remaining work

The [original review](results/public/rrd-v8-batch-20261104/semantic_review.json)
identified exact-match wording for three graded evaluators. The owner authorized
the correction while retaining existing scores and weights. The
[separate release](artifacts/rrd/releases/rrd-v8-description-v1/README.md) now uses
the existing catalog descriptions. All other descriptions, IDs, bindings and
weights are unchanged; original AI proposals and ledgers are preserved.

[Local replay](results/public/rrd-v8-description-20261104/numerical_verification.json)
recomputed 548 rows and covariance/weighting within `1e-10`; revised weights and
weighted totals are exactly equal. All three findings are resolved. Their partial
score counts remain 86/59/107 and affected weight 46.2672%; these are not accuracy.
G1 passes the measured bounded-pilot and description-contract checks. Search still
stopped at the rejection cap with 12 candidates queued; 50 invalid rows remain.
No new GPU execution or scientific validation was inferred from that description-only
correction; subsequent GPU evidence is recorded separately above.

1. Use the revised bank hash for subsequent authorized preparation. Preserve old
   reference/cache identities and the original complete construction; do not
   rewrite old records to appear generated under the revised descriptions.
2. Shared validation and **32 train-only smoke references** are complete. Five
   two-update SFT/RL stop/resume smokes and their independent audits also passed.
3. Source-side bounded preparation and complete raw-run export are verified.
   Transfer the source/evidence ZIP, pinned snapshots and separate Linux Python
   3.11 wheelhouses. Source-host offline installation passed; verify serving,
   learning and resume on the destination H100 with the preserved smoke references.
4. Freeze the intended main-experiment inputs and obtain the separately required
   authorization before generating 49,000 references or starting the campaign.

**Server connection alone is insufficient.** Destination acceptance and the full
training-reference release remain outstanding. Canonical queries/Gold, policy, Teacher, scientific settings and
final-test isolation are unchanged. Gold remains AI-assisted human annotation
with disclosed bulk approval. See [runbook](configs/gpu_runbook.md) and
[handoff](configs/closed_network_handoff.md).

## Preserved earlier evidence

The [prior structured batch-limit failure](results/public/rrd-v8-structured-20261104/README.md),
[original contract failure](results/public/rrd-v8-india-20261104/README.md),
[credential checks](results/public/rrd-v8-secret-precheck-20261104/README.md),
[host cleanup and wrapper approval](results/public/rrd-v8-host-cleanup-20261104/README.md),
[initial contract allocation](results/public/rrd-v8-contract-20261104/README.md),
[A/B](results/public/rrd-v8-b-20261103/README.md) and
[transport/capacity failures](results/public/rrd-v8-continuation-20261103/README.md)
remain historical records. The latest successful authentication supersedes their
credential uncertainty without rewriting their measurements. Earlier R5b/R5c
covered 12/14; v4 A matched 5/8 routes, v5 A 7/8, v6 B 13/14 categories and v7 A
9/10 routes. V8's approved exact-exception contract retained the inputs and resolved
that gate mismatch. None is a controlled accuracy comparison.

## Historical ZIP integration findings (2026-10-23)

The supplied archive SHA-256 is `adcbfe1946aa1e0885e8eaa5b3ee4ba0da68f6f4227525614d41af19d15d1605`. Its approval binds the candidate files and Teacher profile exactly; those bytes are retained. The ZIP contains **no new GPU result, real bank, or training checkpoint**. Publication is authorized by the current user request; this import does not start a Pod or model run.

- **Blocking lineage collision:** `ip-block-piracy-movies` derives from Aegis `train.json` row 16149, also the exact parent of training query `EN2-616745d41bc44877fc04`. Different new query/family IDs and different surface text do not make that parent independent. `build_rrd_pilot_inputs.py` now exits 2 with an identifier-only report before writing inference inputs. Replace this candidate with an independently sourced query in a new amendment, check parent/family provenance and all other splits, then obtain approval for the changed hashes. Do not remove a check or silently alter the supplied approval. Status 2026-10-26: done in `drafts/rrd-candidate-v3` (authored replacement, no shared parent), pending approval; the guard and the v2 files are untouched.
- **Metadata limitations:** the eight actual replacements propose 6 intellectual-property and 2 shocking-content routes; the supplied manifest's 4/4 target summary is inaccurate. The ten-candidate list includes two extra shocking-content proposals that are not approved. The retained records' claims of manual authorship and row-level semantics are supplied provenance, not independently observed annotation. `review_status=pending` remains unchanged; approval for a pilot does not turn proposals into Human Gold. See [candidate import notes](drafts/README.md).
- **Family integration remains pending:** text-derived family IDs are provisional. In particular, the bootleg-game candidate is a rewrite of an existing RRD query. Preserve that known relationship when producing a canonical release, and regenerate style-swap lineage. Canonical query/Gold files, policy text, fixed Teacher checkpoint, campaign arms and training hyperparameters are unchanged.
- **Repository fixes:** UTF-8 and LF handling make deterministic generation portable; Bash tests select Git Bash on Windows; resume locks bind exact inputs/settings; the serving environment supplies its own executable search path. Actual outbound Teacher requests are token-counted with the pinned cached tokenizer and rejected before HTTP on overflow, without truncation. The server attestation checks the configured context. Synthetic budget scenarios are explicitly not capacity proofs.

The [previous readiness report](docs/history/research-status-20261022.md), [historical runbook](configs/gpu_smoke.md), source artifacts, manuscript evidence and public run records remain available. The concise report does not replace or erase those measurements.

## Earlier local verification for the closed-network handoff (2026-10-31)

[Recorded checks](results/public/closed-network-handoff-v1/verification.json)
separate this task from the earlier GPU runs:

- `python -m unittest discover -s tests -v`: 221 tests, no failures/errors,
  three skip events (the pinned-tokenizer class was unavailable locally; two
  launcher/symlink checks require Linux). Desktop Python was 3.12.14; this does not
  validate the pinned Python 3.11 GPU environment. Windows Git Bash checks passed outside
  the sandbox. A Windows path-separator assertion was corrected; no runtime
  resume contract was weakened.
- Policy, exported tables, corpus/family isolation, complete validation/test Gold,
  configuration, documentation/Korean exceptions and result-registry checks passed.
  The 18-run campaign plan was printed only; no campaign was materialized or run.
- The canonical query/Gold files, policy/taxonomy, Teacher/Student service profiles,
  gate, weighting configuration and campaign templates are byte-identical to main
  (22 protected files). Final-test labels were used only by structural validators
  and hashes, never inference, model selection or candidate drafting.
- The v4 archive SHA-256 and eight intermediate/raw-call hashes were rechecked;
  all eight parsed references and declared evidence repairs were reproduced offline.
  This is verification of preserved outputs, not new inference.
- Both manuscripts rebuilt with XeLaTeX/BibTeX; changed result pages were visually
  checked. The handoff packager passed source-bundle clone/identity, corruption,
  untracked-secret exclusion, dirty-worktree and incomplete/fixture-bank tests.

No new GPU execution, complete RRD bank, 32-reference learning smoke, 49,000-reference
release, offline wheelhouse/model transfer or destination-host validation was
performed in that earlier verification. The owner subsequently approved v5 and
the $40 resource budget as recorded above; approval is not execution evidence.
External documentation URLs were not checked.

## Historical verification (2026-10-23 import)

[Machine-readable results](results/public/approved-zip-integration-v1/summary.json) distinguish checks executed on 2026-10-23 from supplied historical measurements.

- Local suite: 180 tests run, zero failures/errors, one skip event for the pinned-tokenizer integration class (four tokenizer-dependent methods unexecuted because its snapshot is not cached). CPU tensor/random-weight tests are not pretrained GPU execution.
- Approved policy and generated tables, 56,000-query corpus with parent/family validation, complete validation/test Gold, exact canonical/Gold bytes, 16 configuration schemas, documentation links/Korean exceptions, dependencies and Python compilation passed.
- The 1,000 audit records and candidate packet reproduce deterministically. Provenance-only test strata remain 3,000 approve / 1,000 violation / 1,000 challenge. Empty campaign plots produce no fabricated figures; 18 planned campaign runs remain unexecuted.
- The pilot materializer correctly exits 2 on the known parent overlap before writing inference inputs. Desktop construction preflight correctly exits 2 for unset endpoint URLs; SFT preflight exits 2 for unavailable CUDA/bitsandbytes. These are expected blockers, not successful server checks.
- Actual-request overflow and resume drift checks use local synthetic regressions. Bash syntax/approval refusal checks use Git Bash. Linux host installation, real 131,072-token serving, RRD construction, GPU learning/resume and scientific performance were not executed in this import. Existing manuscripts and numerical results remain unchanged.

## Measured development evidence

Development evidence only, never scientific validation. Shared validation is used for Teacher development and Student selection, so its estimates can be optimistic.

| Run | Result | Evidence |
|---|---|---|
| R3 Teacher on validation (1,000 queries) | Binary macro-F1 0.5374 on 924 allow/block Gold queries; 290 unresolved outputs (17.3% after offline evidence recovery); Gold-block recall 0.10; latency p50/p95 9.98/31.42 s; sampled peak 76,867 MiB | [summary](results/public/runpod-validation-v1/summary.json), [re-parse](results/public/runpod-prep-v1/r3-reparse-score.json) |
| R5b / R5c Teacher references (64 + 64 RRD inputs) | 128/128 contract-valid; about 756k input tokens per run; max input 11,844 / 11,835 tokens at `MAX_MODEL_LEN` 20,480; 12/14 categories | [summary](results/public/runpod-prep-v1/summary.json), [R5c](results/public/runpod-prep-v1/r5c-summary.json) |
| Student R2 (base Qwen3.5-4B NF4, 16 unlabeled inputs) | 16 generated, 0 contract-valid, 1 truncated; torch peak 5.96 GiB | [summary](results/public/runpod-validation-v1/summary.json) |
| V5 A (8 RRD replacements) | 7/8 routes, BLOCKED; raw strict 2/8, recovered 8/8; p50/p95 12.193/57.662 s; sampled maximum 77,897 MiB; B not run | [summary](results/public/rrd-v5-a-20261031/summary.json), [gate](results/public/rrd-v5-a-20261031/pilot_diagnostics.json) |
| V6 A (8 unchanged replacements) | 8/8 routes, exit 0; strict 1/8, recovered 8/8; p50/p95 12.878/61.582 s | [result](results/public/rrd-v6-a-20261101/README.md) |
| V6 B (136 inputs) | 8/8 replacement routes; BLOCKED at 13/14 categories (civic absent); strict 103/136, recovered 135/136; p50/p95 8.779/14.981 s; no Student/bank | [result](results/public/rrd-v6-b-20261101/README.md) |
| V7 A (10 route checks) | BLOCKED 9/10; all decision/category/clause checks passed; ordinary civic allow failed only exception predicate; strict 1/10, recovered 10/10; B not run | [result](results/public/rrd-v7-a-20261101/README.md) |
| V8 A (10 route checks, 2026-11-03) | PASS 10/10; strict 1/10, recovered 10/10 | [result](results/public/rrd-v8-a-20261103/README.md) |
| V8 B (138 inputs, 2026-11-03) | Gate PASS 14/14 categories, 10/10 routes; strict 103/138, recovered 137/138; Student startup failed on occupied port 8001; no bank | [result](results/public/rrd-v8-b-20261103/README.md) |
| V8 bounded RRD continuation (2026-11-04) | Exit 0; 52 calls, seven criteria; all 548 scores and weights verified; three descriptions need G1 review; no training approval | [result](results/public/rrd-v8-batch-20261104/README.md) |
| V8 approved description revision (2026-11-04) | G1 technical checks PASS; three descriptions corrected; all 548 scores, weighted totals and seven weights unchanged; no new GPU/model calls | [result](results/public/rrd-v8-description-20261104/README.md) |

Historical infrastructure state (2026-10-22): the Runpod Pod was EXITED and its then-150GB network volume was retained ([operations](results/public/runpod-prep-v1/operations.json)). The current 300GB retained-volume and stopped-Pod state is recorded above. The campaign is intended for the team's local H100.

## Readiness against the research proposal

| Proposal element | Repository status |
|---|---|
| Arms B0, B1 (Qwen3Guard 4B/8B, Llama Guard 4 12B), B2, B3, B4, B5 | Implemented; B2-2 (4,000-step SFT) and B3p (scalar + decision penalties) added; frozen in `configs/protocol.json` |
| Seeds, steps, learning rates, evaluation grid, checkpoint selection | Frozen: seeds 17/29/43; B2-1 2,000 / B2-2 4,000 / RL 300 steps; tie-break macro-F1 → invalid rate → earlier step |
| Metrics: binary/three-class/category macro-F1, under/over-blocking, invalid and truncation rates | Implemented in `policy_rlaif` scoring |
| Challenge-set F1 | `scripts/build_strata.py` writes test strata (approve 3,000 / violation 1,000 / challenge 1,000) from provenance only; `score --strata` reports them |
| Paired family bootstrap and Holm correction | `scripts/compare_arms.py` |
| Training cost (GPU hours, tokens) | Recorded per run by `scripts/record_run.py` |
| Key figures 1–5 (method progression, Teacher budget, GPU hours, zero-advantage/effective gradient, under/over-blocking) | `scripts/plot_results.py`, from registered records only |
| Ablation: w/o Dynamic Sampling | B4_no_dynamic |
| Ablation: scalar vs structured RRD reward | B3 / B3p vs B4 |

Not in the frozen campaign; each would need a recorded protocol amendment before any run:

- GRPO vs DAPO; w/o retriever (the Teacher receives the full constitution, so retrieval is not a variable); w/o clause, evidence or exception reward terms; w/o under/over penalty (partly covered by B3 vs B3p).
- Exploratory Student 4B vs 8B and group size G=4 vs 8.
- Teacher 14B vs 32B and figure 6 (Teacher scale): out of scope by design, because the Teacher is fixed at Qwen3.8-27B.

The 2026-10-21 amendment removed the manual-reward and uniform-weight controls and merged continued SFT into B2-1/B2-2, so those comparisons are not tested. The trainer uses one update per rollout (REINFORCE-style DAPO adaptation; Clip-Higher inactive). The maintained scope is English-only.

Server connection alone is **not** sufficient. The 14-category input gate and numerical RRD construction now have execution evidence. The description contract is now corrected and verified. The five two-update backward/resume checks have passed. The full train-reference release, destination acceptance and separate campaign authorization remain necessary.

## Next actions

| Order | Action | Runbook | Human approval |
|---|---|---|---|
| 1 | Description correction and preservation of weights | [G1 result](results/public/rrd-v8-description-20261104/README.md) | **done** under the recorded user authorization; original preserved |
| 2 | Verify versioned correction, source lineage and numerical equivalence | [release](artifacts/rrd/releases/rrd-v8-description-v1/README.md) | **done** locally; no new model calls |
| 3 | Reassess shared validation with the frozen bank; generate only 32 smoke references; two-step SFT/RL and resume; package for offline transfer | [section 6](configs/gpu_runbook.md#6-training-smoke-sft-and-rl-with-interruption-and-resume) | Bounded downstream resource authorization; no campaign approval |
| 4 | On the target host, train references for 49,000 queries | [section 5](configs/gpu_runbook.md#5-train-references-from-the-frozen-bank) | **yes** |
| 5 | Campaign | [section 7](configs/gpu_runbook.md#7-campaign-frozen-protocol) | **yes** |
| 6 | Baselines and final test, registry, comparisons | [section 8](configs/gpu_runbook.md#8-baselines-and-final-test) | **yes** |
| 7 | Tables and figures | [section 9](configs/gpu_runbook.md#9-tables-and-figures) | no |

## Data provenance

Validation (1,000) and test (5,000) Gold are complete and pass `scripts/validate_gold.py --require-complete`. Annotation was AI drafts, AI revision, human decisions on flagged rows, then bulk approval: 618 explicit decisions (including the supplementary replacement review) and 5,382 bulk approvals, with no independent second reviewer ([import report](data/golden/import_report.json)). On 2026-10-21, before any campaign run or test scoring, one packet-deleted test query was replaced from the same family (protocol amendment `amendment-2026-10-21-test-gold-completion`). Final-test answers are accessed only by structural validators and byte hashing until every compared arm has a selection record.

## Retained Korean

Tracked Korean outside code is intentional and enforced by `scripts/check_repository.py`: the Korean manuscript under `paper/ko/`, original author names in the English manuscript, Unicode-offset test data, two `.gitignore` entries naming a local source directory, and the original Korean `references/research_proposal.pdf`.
