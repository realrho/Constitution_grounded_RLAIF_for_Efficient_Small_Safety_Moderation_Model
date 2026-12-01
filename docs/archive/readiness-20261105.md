# Preparation status on 2026-11-05

This snapshot predates the [final campaign](../../results/public/campaign-fast1-20261125/README.md). All outstanding work and operator instructions below refer to that date.

**2026-11-05 — conditionally ready.** Source-host bounded preparation and verified
export are complete. Destination H100 acceptance, the full Teacher-reference
release and campaign execution remain outstanding. Server connection alone is
insufficient. No main-campaign or final-test performance has been measured.

## Measured preparation

| Stage | Observed result | Evidence |
|---|---|---|
| RRD input checks | 138 Teacher records, 137 accepted; 10/10 routes and 14/14 categories | [Gate](../../results/public/rrd-v8-batch-20261104/pilot_diagnostics.json) |
| RRD construction | 548 Student responses; 498 valid, 50 retained with zero scores; 52 calls, seven criteria | [Construction](../../results/public/rrd-v8-batch-20261104/summary.json) |
| Description alignment | Three descriptions aligned with existing graded calculations; all 548 score rows and seven weights unchanged | [Replay](../../results/public/rrd-v8-description-20261104/numerical_verification.json) |
| Teacher validation | 1,000 inputs, 979 accepted outputs; accuracy 0.852, binary macro-F1 0.872177 | [Score](../../results/public/rrd-v8-development-resume-20261104/validation-score.json) |
| Smoke references | Exactly 32 train-only references, zero hard cases; 33 model calls | [Identity](../../results/public/rrd-v8-development-resume-20261104/reference-integrity.json) |
| Real SFT/RL | Five two-update stop/resume runs; nonzero gradients, changed adapters, optimizer/RNG integrity; 168 RL candidates replayed | [Training](../../results/public/rrd-v8-development-resume-20261104/training-summary.json), [reward replay](../../results/public/rrd-v8-development-resume-20261104/reward-replay.json) |
| Continuous/resumed control | B4 checkpoints match in adapter bytes, optimizer/RNG and logical rollouts for this two-update case | [Comparison](../../results/public/rrd-v8-development-resume-20261104/resume-comparison.json) |
| Fixed Student validation | 1,000 inputs, 991 valid (627 strict, 364 recovered); nine invalid including one truncated; accuracy 0.810, binary macro-F1 0.828619 | [Score](../../results/public/rrd-v8-development-resume-20261104/checkpoint-validation-score.json), [integrity](../../results/public/rrd-v8-development-resume-20261104/checkpoint-validation-integrity.json) |
| Full-input token budgets | All 49,000 Teacher and Student prompts fit configured tokenizer budgets; no answers generated | [Teacher](../../results/public/rrd-v8-development-resume-20261104/train-49000-teacher-budget.json), [Student](../../results/public/rrd-v8-development-resume-20261104/train-49000-student-budget.json) |
| Transfer | All 2,474 raw payloads verified; 20 model weight files and 26 metadata files match pinned upstream identities; offline wheel install/import checks pass on source host | [Raw](../../results/public/rrd-v8-development-resume-20261104/raw-transfer-verification.json), [models](../../results/public/rrd-v8-development-resume-20261104/model-complete-upstream-verification.json), [dependencies](../../results/public/rrd-v8-development-resume-20261104/offline-install-result.json) |

The GPU execution source is `ae028c0`; later commits contain reporting and transfer
updates. The [execution record](../../results/public/rrd-v8-development-resume-20261104/README.md)
separates local verification from actual pretrained H100 execution. Student recovery
preserved 853 completed predictions and generated only 147 missing ones; no existing
prediction was resampled. Invalid outputs remain in scoring denominators.

## Interpretation limits

- Teacher block recall is 123/180 and defer recall 3/76; 49 Gold-block queries
  were predicted allow. Fixed Student block recall is 161/180 and defer recall 6/76.
  The Student is a two-update smoke checkpoint, not a selected campaign model.
- Shared validation is development evidence. No matched untrained control or
  useful-learning effect is established by these measurements. The continuous
  control does not prove general CUDA determinism.
- RRD stopped at the configured 16-rejection cap with 12 candidates queued;
  search is bounded, not exhaustive. Maximum weight is 0.209442, top-three sum
  0.542411, and `max_weight=null`. Reference agreement is not independent truth.
- Gold has 1,000 validation and 5,000 test answers. Annotation is AI-assisted:
  618 explicit decisions and 5,382 bulk approvals; initial generation logs and an
  independent second-annotator audit are unavailable. See [method](../../data/annotation.md).
- The five-second sampled peak of 78,427 MiB is not a worst-case memory guarantee.
  Teacher reference generation is sequential; validation concurrency-four timing
  cannot estimate the duration of the 49,000-query release.
- No final-test inference/scoring or campaign result exists. Final-test structure
  and hashes can be validated without using its answers for development.

## Remaining execution order

The 2026-11-05 owner-approved amendment restricts B1 to the existing pinned Qwen
Guard 4B/8B snapshots, before any campaign/final-test result. Both comparisons are
reported; Guard-family generalization is outside this scope. Initial preparation
results retain their original protocol hashes. No training/data/reward setting
was changed by this amendment.

The current target is a network-connected independent H100. An owner-supplied GitHub main source ZIP and
`scripts/gpu/setup_experiment.sh --source-zip /path/to/original.zip` install the recorded environments and download all
four pinned models directly. No 100 GB transfer folder or private evidence archive
is required. Drivers/Python/system tools remain host prerequisites. The local
Teacher API key is generated in memory; no cloud account or paid API is needed.
Acceptance reuses a supplied 32-row reference file, or creates a fresh bounded
release for the same original train input IDs. Historical answers are preserved.
The setup/units have local regression coverage; their target-H100 execution and
native Qwen Guard inference remain unverified. The earlier transfer record below
is historical evidence, not a current prerequisite.

| Order | Action | Completion evidence |
|---|---|---|
| 1 | Extract the owner's main ZIP and install on the connected Linux H100 80GB | Archive and file hashes, pinned environments, CUDA/device identity, local validators |
| 2 | Fresh destination inference and 32-reference SFT/RL stop/resume acceptance | Fresh service identity, valid outputs, nonzero updates and intact resumed checkpoints |
| 3 | Separately authorized 49,000-query Teacher generation | Every source ID accounted for in accepted references or preserved hard cases; all accepted target lengths fit; frozen manifest |
| 4 | Authorized campaign on seeds 17/29/43 | Complete training budgets and full validation grid; rule-based checkpoint selection |
| 5 | Final evaluation after decisions are frozen | Selection-bound test inference/scoring, registered results and paired comparisons |

Follow the [Korean HTML guide](../../docs/h100_experiment_guide_ko.html),
[dependency locks](../../configs/dependencies/README.md) and
[canonical commands](../../configs/gpu_runbook.md). Existing preparation authorization
excludes full-reference generation, campaign training and final-test evaluation.
No additional Teacher qualification split or qualification approval is required.
The RRD bank is reused; canonical promotion or changing the policy, inputs, reward
or frozen protocol would require a versioned research decision.

## Research records

[Public evidence](../../results/public/README.md) retains original failures, measurements
and archive hashes. [Candidate packets](../../drafts/README.md) preserve input lineage
and hash-bound decisions. Current unlabeled inputs, Gold, policy, model profiles,
reward calculations, numerical weights and protocol are unchanged by documentation
cleanup. Older operational narratives remain recoverable from Git history.

The Korean operator HTML and manuscript are intentional translations. Original
source material, author names and Unicode test data remain in their original form.

Documentation-release checks (2026-11-04): 279 local tests completed with three
skip events (uncached construction tokenizer class and two Linux-only checks);
454 local links, 16 configurations and 17 embedded Bash blocks passed. Both Gold
validators, corpus lineage/isolation, policy and revised-bank checks passed.
The 270 protected non-document research files and 22 recorded execution-input
hashes are unchanged. Desktop/mobile rendering, copy/print controls and both
rebuilt manuscript PDFs were inspected. No new GPU inference or training ran for
this documentation release; destination commands remain unexecuted.

Offline-operator checks (2026-11-05): 293 local tests with three skip events;
458 local links, 15 model/experiment configurations and 13 embedded Bash blocks
passed. Both complete Gold releases, corpus lineage/isolation, policy and revised
bank validation passed. All 46 core-model, 28 Qwen Guard and 292 dependency payloads
passed outer and per-file hash checks. The new Guard snapshots also match upstream
LFS/Git identities at their pinned revisions. HTML desktop/mobile, copy fallback
and print controls, plus both rebuilt manuscript PDFs, were inspected.
The [local verification record](../../results/public/offline-transfer-20261105.json)
separates these checks from unexecuted destination/GPU work. The only scientific
scope change is the approved B1 restriction; existing data, policy, Teacher,
Student, numerical RRD weights and campaign training templates are unchanged.

Connected-operator checks (2026-11-05): 303 local tests passed with three skip
events (uncached construction tokenizer class and two Linux-only checks). The
14 embedded Bash blocks and both setup shell scripts passed syntax checks. Both
complete Gold releases, corpus lineage/isolation, policy and bank validation passed.
Client/serving package versions match the preserved source wheelhouse; connected
Linux installation and dependency resolution have not been executed. The new
installer tests cover failed downloads, same-source resume, unmanaged environments,
model-byte identity and fresh-clone smoke inputs without loading real models.
The repository check passed 466 local links and 15 configurations. Final HTML
desktop/mobile rendering, copy/print behavior and both rebuilt manuscript PDFs
were inspected. No pretrained model was run for this change.
See the [current local verification record](../../results/public/connected-setup-20261105.json).
