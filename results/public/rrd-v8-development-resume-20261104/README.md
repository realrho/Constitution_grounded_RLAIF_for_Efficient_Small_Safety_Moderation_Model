# Revised-bank preparation: authorized correction and resumption

The owner authorized fixing implementation errors and continuing bounded preparation,
then explicitly increased the cumulative cap from $40 to $60. See
[authorization](authorization.json). The prior failed preflight and raw measurements
remain in the [previous attempt](../rrd-v8-development-20261104/README.md).

The budget checker now reads the explicit service profile and preserves local
Student limits. Seven synthetic-token CLI regressions pass. The historical proposed
patch was not applied wholesale: only budget-check commands receive the new option;
inference CLI syntax is unchanged.

[Verification records](verification.json) distinguish local checks, Linux server
checks, the preserved restricted-host failures and actual pretrained GPU execution.
The final reporting commit and archived GPU source identity are deliberately separate.

The resumed H100 run used clean source `ae028c0`. All 270 server tests completed
with one skip; the skipped tokenizer class was subsequently run with the pinned
cache and all four methods passed (not 274 distinct tests). The actual 1,000 prompts still measured 27,263--27,299 tokens and
fit the unchanged service context of 131,072 with 8,192 completion tokens reserved.

## Completed shared-validation reassessment

[Scores](validation-score.json) include all 1,000 queries and retain 21 invalid
outputs in the denominator. [Identity verification](validation-integrity.json)
reconstructed all 1,000 prompts from unlabeled queries, policy and the revised bank,
then verified every recorded request and response hash. Human answers were absent
from model inputs. There were 1,030 successful service requests, no cache hits or
transport errors, and 30 queries used the fixed second-pass procedure.

| Development measure | Result |
|---|---:|
| Decision accuracy | 85.2% |
| Binary allow/block macro-F1 (924 binary Gold rows) | 0.872177 |
| Three-class decision macro-F1 | 0.576671 |
| Category macro-F1 | 0.584876 |
| Block recall | 123/180 (68.33%) |
| Defer recall | 3/76 (3.95%) |
| Accepted output contract after existing evidence recovery | 979/1,000 |
| Strict first-pass / strict final output validity | 726/1,000 / 722/1,000 |
| Queries with evidence-location recovery | 275/1,000 |
| Truncated responses | 0 |

These are shared-development results, not an independent final evaluation or a
causal comparison with earlier prompts/banks. The Gold release documents AI-assisted
annotation, bulk approval of unflagged rows, unavailable initial draft provenance,
and no independent audit subset. Historical `human_gold` schema values do not imply
independent initial human judgments. In particular, low defer recall and 49 Gold
block rows predicted allow remain quality limitations; contract validity is not
answer correctness. No Teacher qualification gate is introduced.

## Completed SFT/RL interruption and resume

All 32 fixed train-only inputs produced accepted AI references, with no hard cases
or substituted queries. [Input accounting](reference-integrity.json) verifies exact
query and frozen-artifact identities. These are Teacher-generated silver references,
not Human Gold and not the 49,000-query training release. The first Student tokenizer
audit omitted the optional bank argument and reported a manual-bank metadata hash;
a separate audit explicitly binds the actual RRD hash. Student prompts contain
query and policy, not rubric text; actual training always uses the corrected RRD
bank for rewards. Both tokenizer audits measure the same
11,025--11,030-token Student prompts; every reference completion, including EOS,
fits in 70--167 tokens under the unchanged 512-token limit.

All five arms completed two real updates across an interruption and restart.
[Independent verification](strict-verification.json) checks a finite, nonzero
gradient on every update, changed adapter bytes after resume, optimizer step/moment
state, CPU/CUDA/Python RNG state, checkpoint manifests and the final adapter's
identity with checkpoint 2. [Measurements](training-summary.json) retain all ten
update records and exact settings. No sampling cap was hit and no rollout was
truncated. Every RL update accepted the configured four groups of four responses.

| Smoke arm | Attempted groups, steps 1 / 2 | Accepted groups | Nonzero-gradient updates |
|---|---:|---:|---:|
| B2 SFT | 1 / 1 | 1 / 1 | 2 / 2 |
| B3 scalar | 7 / 6 | 4 / 4 | 2 / 2 |
| B3p scalar + penalties | 7 / 6 | 4 / 4 | 2 / 2 |
| B4 structured RRD | 4 / 4 | 4 / 4 | 2 / 2 |
| B4 without Dynamic Sampling | 4 / 4 | 4 / 4 | 2 / 2 |

[Exact reward replay](reward-replay.json) verifies all 168 generated RL responses,
group advantages, seeded query draws and group-selection decisions. All training
queries belong to the 32-reference pool; no held-out input entered gradients.
B3p exercised one unnecessary-defer penalty. Under/over-block penalty branches
were not observed in this smoke; their unit tests are separate evidence. B4 and
its no-dynamic ablation accepted the same eight informative groups, so this run
does not demonstrate a benefit from Dynamic Sampling. Likewise, matching B3/B3p
update gradients do not prove equivalence of their reward functions.

The main pipeline's sampled memory maximum was 78,427 MiB across 1,687 five-second
samples on an 81,559 MiB H100. This is an interval sample, not a guaranteed peak or
a full-context capacity test. Optional accelerated Student kernels were absent.
Two updates verify implementation and state restoration, not convergence, useful
model improvement, long-run stability or campaign cost. A separate uninterrupted
two-update B4 control also completed. [Exact comparison](resume-comparison.json)
found identical adapter bytes at both checkpoints, identical optimizer and RNG
values, and identical logical rollout records after excluding session IDs and
timings. This establishes reproducibility for this fixed-seed, two-update,
single-H100 case only; it does not promise general GPU bitwise determinism.
Inference/scoring of the original fixed B4 smoke checkpoint on all 1,000 validation
inputs is in progress; no checkpoint is selected by looking at these results.
The 49,000-reference release, campaign and final test remain excluded.

The [49,000-query Student budget check](train-49000-student-budget.json) ran locally
with the pinned tokenizer only: 11,024--11,168 prompt tokens, p99 11,046, no overflow
under 16,384 prompt / 512 completion limits. No model weights or answers were
generated by this check. [Input identities](input-identities.json) preserve 22
unchanged artifacts and the 49,000/1,000/1,000/5,000 canonical counts.

## Reproducibility and quality limits

The [disagreement summary](validation-disagreements.json) accounts for all 386
queries with an invalid output, decision mismatch or category mismatch. A private
review queue preserves unchanged query text, original Gold and model output; it
does not revise labels or constitute a completed human audit. It is a review aid,
not a new Teacher qualification or approval gate. Prioritize the 49 Gold-block
queries predicted allow and the very low defer recall when interpreting development
quality. Do not tune against final test.

The current reference-generation loop processes queries sequentially even though
the service profile permits concurrency four. Validation used four concurrent
requests. Their elapsed times are not interchangeable throughput estimates for
49,000-reference generation. Request caches preserve exact identities; later
restarts must keep the same model, policy, prompts and bank or use a new release.

The Student used the pinned PyTorch reference kernels because optional
`causal_conv1d` and `flash-linear-attention` were unavailable. Timings therefore
describe this environment, not a tuned H100 benchmark. A PEFT offline configuration
lookup warning is retained; no vocabulary resize was performed. The closed-network
host still requires its own compatible dependencies, complete model snapshots,
and inference/backward/resume acceptance.

The later publication corrects only a reward-range docstring: invalid outputs
receive exactly -1, while a valid penalized scalar reward can be below -1. No
executable reward calculation changed (verified by AST comparison after removing
docstrings). Nevertheless, the byte-level training source lock distinguishes that
reporting source from the actual GPU commit `ae028c0`; archived checkpoints retain
their original locks. Do not claim that a later commit itself executed on the GPU.
