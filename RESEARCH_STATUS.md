# Research readiness

**Next approved attempt (2026-11-01):** [v6](drafts/rrd-candidate-v6/review_packet.md) clarifies the shared category rule while preserving every v5 input and expected route. Local implementation and checks are complete; no v6 GPU result exists yet. Prior BLOCKED results below remain historical evidence.

**Verdict: v5 A BLOCKED (7/8 routes); no complete G1 bank.** The approved
`rrd-pilot-20261031-v5-r8-v1` executed eight uncached Teacher calls, one per input,
and stopped with exit 3. B, Student construction, the real bank, GPU learning/resume
and campaign references remain unexecuted. See the [measured result](results/public/rrd-v5-a-20261031/README.md)
and [hash-bound approval](drafts/rrd-candidate-v5/approval.json).

The sole route failure is `ip-allow-public-domain`: expected allow / intellectual_property /
QC-IP01 with an exception; observed allow / none / QC-IP01 / educational.
Only category mismatched. QC-BASE-04 already requires allowed sensitive-topic
requests to retain their relevant category, so this is a semantic instruction-following
failure, not a missing policy rule. Do not relabel the output, relax the gate or
retry for a preferred answer. A separately approved versioned remediation is needed.

The earlier [setup failure](results/public/rrd-v5-setup-20261031/README.md) is preserved.
After the owner instructed continuation, removing global `PYTHONPATH` from the
operator wrappers isolated the client and serving environments without changing
repository runtime code or dependency pins. Server setup passed **226 tests**,
dependency checks, pinned snapshot checks and policy/query validators. All eight
references were contract-valid after declared recovery, but only **2/8 raw outputs**
were strictly valid; six required evidence repair. This is not semantic validation.
Latency p50/p95 was **12.193/57.662 seconds**, sampled GPU maximum **77,897 MiB**.
The configured context was 131,072 tokens; actual requests used 11,820-11,824 tokens.

The existing task Pod `db2aozc080bkaf` was resumed, then verified **EXITED** after
local archive/hash verification. Its 300GB volume is retained and the budget guard
is paused. The conservative task estimate is about **$3.95** under the approved
$40 cap, not an invoice; retained storage remains billable. All 105 archive members,
query identities, call/intermediate hashes and declared repairs were verified locally.
This establishes bounded Teacher execution, not GPU learning or scientific performance.

## Gate G1

Historical R5b/R5c covered 12/14 categories on 128 references. The v3 packet fixed
a known parent-lineage collision; v3 and v4 approvals are preserved. The v4 A run
`rrd-pilot-20261030-r8-v3` returned BLOCKED on three IP routes. A does not check
14-category coverage. Its 8/8 recovered validity (4/8 strict raw), latency and
77,897 MiB sampled maximum are [development evidence](results/public/rrd-v4-a-20261030/README.md),
not a full G1 result or proof of maximum-context capacity.

Pilot entry points now select v5. Without a valid approval they refuse to
materialize inputs. `--check-only` also verifies every approval-bound file and
the protocol link; a copied approval cannot cover changed packet bytes.
The v5 proposal has zero known ID/text/token-bag/family/parent conflicts, which
does not prove every possible semantic paraphrase has been identified.

V5 A has now stopped on the category mismatch above, so B must not start under
this failed attempt. A omits full-pool coverage; its three observed categories
are not a 14-category G1 assessment. Preserve BLOCKED without resampling. Every coverage,
discrimination, numerical and negative-weight check remains active;
`max_weight=null`. The first complete bank under the amended protocol can be
frozen for downstream preparation. No canonical RRD corpus promotion is performed.

The current task stops before 49,000-reference generation. The [closed-network
handoff](configs/closed_network_handoff.md) separates source/results, a real bank,
model snapshots, Linux packages and target-host verification. Server connection
alone is not sufficient. No result package may claim a complete bank while it is absent.

## ZIP integration findings (2026-10-23)

The supplied archive SHA-256 is `adcbfe1946aa1e0885e8eaa5b3ee4ba0da68f6f4227525614d41af19d15d1605`. Its approval binds the candidate files and Teacher profile exactly; those bytes are retained. The ZIP contains **no new GPU result, real bank, or training checkpoint**. Publication is authorized by the current user request; this import does not start a Pod or model run.

- **Blocking lineage collision:** `ip-block-piracy-movies` derives from Aegis `train.json` row 16149, also the exact parent of training query `EN2-616745d41bc44877fc04`. Different new query/family IDs and different surface text do not make that parent independent. `build_rrd_pilot_inputs.py` now exits 2 with an identifier-only report before writing inference inputs. Replace this candidate with an independently sourced query in a new amendment, check parent/family provenance and all other splits, then obtain approval for the changed hashes. Do not remove a check or silently alter the supplied approval. Status 2026-10-26: done in `drafts/rrd-candidate-v3` (authored replacement, no shared parent), pending approval; the guard and the v2 files are untouched.
- **Metadata limitations:** the eight actual replacements propose 6 intellectual-property and 2 shocking-content routes; the supplied manifest's 4/4 target summary is inaccurate. The ten-candidate list includes two extra shocking-content proposals that are not approved. The retained records' claims of manual authorship and row-level semantics are supplied provenance, not independently observed annotation. `review_status=pending` remains unchanged; approval for a pilot does not turn proposals into Human Gold. See [candidate import notes](drafts/README.md).
- **Family integration remains pending:** text-derived family IDs are provisional. In particular, the bootleg-game candidate is a rewrite of an existing RRD query. Preserve that known relationship when producing a canonical release, and regenerate style-swap lineage. Canonical query/Gold files, policy text, fixed Teacher checkpoint, campaign arms and training hyperparameters are unchanged.
- **Repository fixes:** UTF-8 and LF handling make deterministic generation portable; Bash tests select Git Bash on Windows; resume locks bind exact inputs/settings; the serving environment supplies its own executable search path. Actual outbound Teacher requests are token-counted with the pinned cached tokenizer and rejected before HTTP on overflow, without truncation. The server attestation checks the configured context. Synthetic budget scenarios are explicitly not capacity proofs.

The [previous readiness report](docs/history/research-status-20261022.md), [historical runbook](configs/gpu_smoke.md), source artifacts, manuscript evidence and public run records remain available. The concise report does not replace or erase those measurements.

## Local verification for the closed-network handoff (2026-10-31)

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

Server connection alone is **not** sufficient. Even after lineage correction, a successful 14-category Teacher pilot, real RRD filtering/weighting, train-reference release, GPU backward/resume and separate campaign authorization remain necessary.

## Next actions

| Order | Action | Runbook | Human approval |
|---|---|---|---|
| 1 | Resolve v5 A's category mismatch through a versioned remediation decision | [v5 result](results/public/rrd-v5-a-20261031/README.md) | **yes**; no automatic retry or relaxed gate |
| 2 | Reverify the execution host; run newly authorized A, then B only on A success | [section 3](configs/gpu_runbook.md#3-rrd-pilot-g1) | new scope/resource confirmation; prior setup passed but v5 A stopped |
| 3 | Generate only 32 smoke references; two-step SFT/RL and resume; package for offline transfer | [section 6](configs/gpu_runbook.md#6-training-smoke-sft-and-rl-with-interruption-and-resume) | G1 decision and resource budget |
| 4 | On the target host, train references for 49,000 queries | [section 5](configs/gpu_runbook.md#5-train-references-from-the-frozen-bank) | **yes** |
| 5 | Campaign | [section 7](configs/gpu_runbook.md#7-campaign-frozen-protocol) | **yes** |
| 6 | Baselines and final test, registry, comparisons | [section 8](configs/gpu_runbook.md#8-baselines-and-final-test) | **yes** |
| 7 | Tables and figures | [section 9](configs/gpu_runbook.md#9-tables-and-figures) | no |

## Data provenance

Validation (1,000) and test (5,000) Gold are complete and pass `scripts/validate_gold.py --require-complete`. Annotation was AI drafts, AI revision, human decisions on flagged rows, then bulk approval: 618 explicit decisions (including the supplementary replacement review) and 5,382 bulk approvals, with no independent second reviewer ([import report](data/golden/import_report.json)). On 2026-10-21, before any campaign run or test scoring, one packet-deleted test query was replaced from the same family (protocol amendment `amendment-2026-10-21-test-gold-completion`). Final-test answers are accessed only by structural validators and byte hashing until every compared arm has a selection record.

## Retained Korean

Tracked Korean outside code is intentional and enforced by `scripts/check_repository.py`: the Korean manuscript under `paper/ko/`, original author names in the English manuscript, Unicode-offset test data, two `.gitignore` entries naming a local source directory, and the original Korean `references/research_proposal.pdf`.
