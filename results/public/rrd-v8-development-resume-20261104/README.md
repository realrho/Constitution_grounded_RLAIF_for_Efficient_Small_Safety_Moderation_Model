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
cache and all four methods passed. Execution source `ae028c0` contains 274 methods; the initial
270-test count excludes the four methods in that skipped class. These were two
separate invocations, not one uninterrupted full-suite run. The actual 1,000 prompts still measured 27,263--27,299 tokens and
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

### Recovered fixed-checkpoint validation

The original Pod was terminated by Runpod at 09:45:34 UTC; the provider audit
states no reason. The last progress observation saw 821 rows, but the recovered
file actually contains **853 complete rows**, no partial tail. Initial balance and
capacity failures remain in the [incident record](infrastructure-interruption.json).
A replacement H100 mounted the same volume and verified the clean execution source,
checkpoint files, training audits and original Teacher prediction hash.

Only the missing **147 inputs** were generated under the original profile in a
fresh continuation directory. [Recovery inputs](checkpoint-recovery-inputs.json)
and the [merge record](checkpoint-recovery-merge.json) bind the preserved bytes,
query order, adapter, training lock, policy and bank. No prior output was resampled.
The old missing exit record remains missing; continuation exit 0 is separate.

[Independent output auditing](checkpoint-validation-integrity.json) reconstructs
all 1,000 unlabeled prompts and replays the strict/recovered parsers. Accepted
outputs number 991, comprising 627 strict-valid and 364 repaired-valid;
Nine invalid outputs remain in the scoring denominator, including one truncated output.
[Shared-development scores](checkpoint-validation-score.json) give decision
accuracy 81.0%, binary macro-F1 0.828619 and three-class macro-F1 0.570135.
This fixed two-update smoke checkpoint was not selected using these scores.
An independent [Windows score replay](checkpoint-score-replay.json) preserves
all identities and denominators exactly; four aggregate floats differ by at most
2.23e-16 from the Python 3.11 server. Both outputs are preserved and the server
score remains canonical; this is numerical agreement, not byte-for-byte identity.
There is no matched untrained-control comparison, learning-effectiveness claim,
independent final evaluation or scientific-performance validation.

Latency records span two Pods and a provider interruption; memory is sampled at
five-second intervals. They are diagnostic measurements, not a controlled
throughput benchmark. The [complete raw transfer](raw-transfer-verification.json)
includes 32 references, caches, adapters, optimizer/RNG states, original partial
predictions, completed predictions and operator/audit scripts. All payload sizes,
hashes and exact archive membership were checked locally. Actual credential bytes
were screened privately before export without logging their values or hashes.
Raw outputs and annotations stay outside Git. The [recovery Pod was stopped](recovery-operations.json)
after verified export, within the cumulative $60 cap, retaining the 300GB volume.
The conservative cumulative estimate at stop verification was $57.03; no billing
records for the replacement Pod had posted yet, which does not mean zero cost.
Retained storage continues accruing.

The first local TGZ verification was interrupted because manifest order caused
repeated backward gzip reads. The verifier now traverses physical archive order,
preserving every membership/hash/path check; eight regressions pass. A subsequent
extraction failed on Windows path length after payload verification. Verification
without extraction then passed all 2,474 payloads (1,001,638,341 bytes), and a new
short destination successfully extracted the same archive. The incomplete
attempts are retained separately; no existing destination was overwritten.

The 49,000-reference release, campaign and final test remain excluded.

Both full-training input scans ran locally with pinned tokenizers only:

| Budget check | Queries | Prompt min / max / p99 | Reserved completion | Effective context | Overflow |
|---|---:|---|---:|---:|---:|
| [Teacher service](train-49000-teacher-budget.json) | 49,000 | 27,263 / 27,433 / 27,286 | 8,192 | 131,072 | 0 |
| [Student](train-49000-student-budget.json) | 49,000 | 11,024 / 11,168 / 11,046 | 512 | 262,144 model capacity; 16,384 prompt cap | 0 |

No model weights or answers were generated by these checks; passing a token
budget is not a full-corpus GPU execution or completion-length guarantee for
unseen Teacher answers. [Input identities](input-identities.json) preserve 22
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

The [complete offline transfer inventory](model-transfer-manifest-v2.json) binds
both pinned snapshots: 20 weight files and 26 metadata files, including processor
configuration. The [complete upstream check](model-complete-upstream-verification.json)
verifies every file against its pinned revision's LFS SHA-256 or Git blob identity,
without credentials or another weight download. The initial
[core inventory](model-transfer-manifest.json) and [weight-only upstream check](model-upstream-verification.json)
remain preserved; the complete inventory adds seven exact cached processor and
provenance files omitted by the first transfer whitelist. Initial inventory checks incorrectly
assumed Xet cache filenames were SHA-256 and assumed one shard naming pattern;
those failed inspection logs are retained. The inventory now follows exact safe
filenames from each model index. Model bytes and serving settings did not change.

[Fresh offline installations](offline-install-result.json) reproduced all runtime
versions with package indexes disabled: 84 client packages including the locally
built project, and 179 serving packages. Dependency checks and CPU imports passed
with CUDA hidden. These are isolated recreations on the connected source host,
not acceptance of the destination H100. The active execution venvs were unchanged.
The first dependency export could not find the pinned spaCy asset on PyPI; a
separate export used the exact GitHub URL already declared in `pyproject.toml`.
The offline installer uses version-only `requirements.txt` and local wheels.

The [local archive verification](offline-transfer-verification.json) covers the
complete model TAR (46 payload files, 64,929,105,920 archive bytes) and dependency
TAR (292 payload files, 9,173,637,120 archive bytes). Every payload hash, size and
archive member was checked after transfer. The initial core model archive and
seven-file supplement remain preserved separately. These downloaded assets are separate from the subsequently recovered and locally
verified raw training-checkpoint archive.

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
