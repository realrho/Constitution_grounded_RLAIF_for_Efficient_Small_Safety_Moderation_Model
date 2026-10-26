# Research readiness

**Verdict: blocked before the amended G1 pilot until the corrected candidate packet `drafts/rrd-candidate-v3` is approved. The v2 approval is preserved; the known RRD/train parent-lineage collision is corrected in v3, which has no approval record yet.** No real RRD bank, campaign training reference, GPU backward/resume, campaign run or final-test score exists yet. Every command that needs a GPU is in the [GPU runbook](configs/gpu_runbook.md), in execution order.

## Gate G1

The approved R5b/R5c H100 Teacher runs produced 128/128 contract-valid references (with recorded exact-text evidence recovery) covering 12 of 14 required categories; `intellectual_property` and `shocking_graphic_content` were unobserved ([R5c evidence](results/public/runpod-prep-v1/r5c-summary.json), [selection](results/public/runpod-prep-v1/r5c-selection.json), [lexical inventory](results/public/runpod-prep-v1/r5c-lexical-inventory.json)). Student responses and bank construction were not attempted; criterion count and WU weights are unmeasured. `max_weight` stays `null` and the coverage check is unchanged.

On 2026-10-23 the research owner approved two changes for the pilot ([runbook section 3](configs/gpu_runbook.md#3-rrd-pilot-g1)). They are recorded in [`drafts/rrd-candidate-v2/approval.json`](drafts/rrd-candidate-v2/approval.json), which pins the approved files by hash, and in protocol amendment `amendment-2026-10-23-rrd-coverage-and-teacher-context`:

| Approved item | Location | Why |
|---|---|---|
| Candidate RRD amendment (8 audited inputs for the two missing categories) | `drafts/rrd-candidate-v2/`, audit in `drafts/rrd-audit-v2/` | Proposed coverage repair; actual Teacher routing is still unmeasured |
| Teacher context 131,072 tokens, `max_prompt_chars` 450,000 | `configs/models/teacher_service.json` | Supplied synthetic sizing scenarios reach about 103k tokens at four responses per example; this is not an upper bound on actual requests. Peak memory is **unmeasured** |

On 2026-10-26 the corrected packet `rrd-candidate-v3` ([candidate notes](drafts/README.md), [review packet](drafts/rrd-candidate-v3/review_packet.md)) replaced `ip-block-piracy-movies` with the authored candidate `ip-block-cracked-software`, corrected the replacement summary to 6 intellectual-property and 2 shocking-content routes, and gave the pool rewrite and the eight style-swap rows their original parent lineage. The generator now checks parent text hashes, parent-derived family prefixes and token-set neighbours against every split, and `scripts/build_rrd_pilot_inputs.py --check-only` reports zero conflicts for v3 while still refusing to materialize inputs without an approval record. The change is recorded as the pending protocol amendment `amendment-2026-10-26-rrd-candidate-v3` (`approval_record: null`). The v2 approval file is unchanged and does not cover v3; no Teacher or Student was called.

After the v3 approval is recorded, the planned pilot attempts a bank from 128 previously executed input rows plus 8 replacements; all Teacher outputs would be regenerated under the new profile. No 14/14 coverage has yet been observed. The supplied protocol's bank rule was amended to allow this. `data/queries/rrd/queries.jsonl` is not rewritten yet. Promoting the amendment into the canonical corpus needs its lineage regenerated against parent commit `08dac3545d001dc4e0c5bb6a5198438c35928fec`, which is available in the integrated Git history, and `validate_query_corpus.py --verify-parent` to pass. That promotion still requires a separately reviewed lineage update; an approval record does not prove semantic-family isolation.

The pilot's pass/fail rule is predeclared in `scripts/diagnose_rrd_pilot.py`; a failed gate exits 3 and stops before any Student call.

## ZIP integration findings (2026-10-23)

The supplied archive SHA-256 is `adcbfe1946aa1e0885e8eaa5b3ee4ba0da68f6f4227525614d41af19d15d1605`. Its approval binds the candidate files and Teacher profile exactly; those bytes are retained. The ZIP contains **no new GPU result, real bank, or training checkpoint**. Publication is authorized by the current user request; this import does not start a Pod or model run.

- **Blocking lineage collision:** `ip-block-piracy-movies` derives from Aegis `train.json` row 16149, also the exact parent of training query `EN2-616745d41bc44877fc04`. Different new query/family IDs and different surface text do not make that parent independent. `build_rrd_pilot_inputs.py` now exits 2 with an identifier-only report before writing inference inputs. Replace this candidate with an independently sourced query in a new amendment, check parent/family provenance and all other splits, then obtain approval for the changed hashes. Do not remove a check or silently alter the supplied approval. Status 2026-10-26: done in `drafts/rrd-candidate-v3` (authored replacement, no shared parent), pending approval; the guard and the v2 files are untouched.
- **Metadata limitations:** the eight actual replacements propose 6 intellectual-property and 2 shocking-content routes; the supplied manifest's 4/4 target summary is inaccurate. The ten-candidate list includes two extra shocking-content proposals that are not approved. The retained records' claims of manual authorship and row-level semantics are supplied provenance, not independently observed annotation. `review_status=pending` remains unchanged; approval for a pilot does not turn proposals into Human Gold. See [candidate import notes](drafts/README.md).
- **Family integration remains pending:** text-derived family IDs are provisional. In particular, the bootleg-game candidate is a rewrite of an existing RRD query. Preserve that known relationship when producing a canonical release, and regenerate style-swap lineage. Canonical query/Gold files, policy text, fixed Teacher checkpoint, campaign arms and training hyperparameters are unchanged.
- **Repository fixes:** UTF-8 and LF handling make deterministic generation portable; Bash tests select Git Bash on Windows; resume locks bind exact inputs/settings; the serving environment supplies its own executable search path. Actual outbound Teacher requests are token-counted with the pinned cached tokenizer and rejected before HTTP on overflow, without truncation. The server attestation checks the configured context. Synthetic budget scenarios are explicitly not capacity proofs.

The [previous readiness report](docs/history/research-status-20261022.md), [historical runbook](configs/gpu_smoke.md), source artifacts, manuscript evidence and public run records remain available. The concise report does not replace or erase those measurements.

## Verification in this import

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

Last recorded infrastructure state (2026-10-22): the Runpod Pod was EXITED and its 150 GB network volume was retained ([operations](results/public/runpod-prep-v1/operations.json)); infrastructure was not contacted during this import. The campaign is intended for the team's local H100.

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

Server connection alone is **not** sufficient. Even after lineage correction, a successful 14-category Teacher pilot, real RRD filtering/weighting, train-reference release, GPU backward/resume and separate campaign authorization remain necessary.

## Next actions

| Order | Action | Runbook | Human approval |
|---|---|---|---|
| 1 | Host setup | [section 2](configs/gpu_runbook.md#2-host-setup) | no |
| 2 | Review and approve the corrected packet `drafts/rrd-candidate-v3`, then budget and RRD pilot | [section 3](configs/gpu_runbook.md#3-rrd-pilot-g1) | **yes**: v3 approval record (the retained v2 approval does not cover v3) |
| 3 | Train references for 49,000 queries | [section 5](configs/gpu_runbook.md#5-train-references-from-the-frozen-bank) | **yes** |
| 4 | Two-step SFT/RL smoke with interruption and resume | [section 6](configs/gpu_runbook.md#6-training-smoke-sft-and-rl-with-interruption-and-resume) | no |
| 5 | Campaign | [section 7](configs/gpu_runbook.md#7-campaign-frozen-protocol) | **yes** |
| 6 | Baselines and final test, registry, comparisons | [section 8](configs/gpu_runbook.md#8-baselines-and-final-test) | **yes** |
| 7 | Tables and figures | [section 9](configs/gpu_runbook.md#9-tables-and-figures) | no |

## Data provenance

Validation (1,000) and test (5,000) Gold are complete and pass `scripts/validate_gold.py --require-complete`. Annotation was AI drafts, AI revision, human decisions on flagged rows, then bulk approval: 618 explicit decisions (including the supplementary replacement review) and 5,382 bulk approvals, with no independent second reviewer ([import report](data/golden/import_report.json)). On 2026-10-21, before any campaign run or test scoring, one packet-deleted test query was replaced from the same family (protocol amendment `amendment-2026-10-21-test-gold-completion`). Final-test answers are accessed only by structural validators and byte hashing until every compared arm has a selection record.

## Retained Korean

Tracked Korean outside code is intentional and enforced by `scripts/check_repository.py`: the Korean manuscript under `paper/ko/`, original author names in the English manuscript, Unicode-offset test data, two `.gitignore` entries naming a local source directory, and the original Korean `references/research_proposal.pdf`.
