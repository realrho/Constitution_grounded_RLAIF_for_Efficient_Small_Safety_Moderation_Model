# Research readiness

**Verdict (2026-11-04 Asia/Seoul): blocked at RRD construction; G1 is incomplete.**
The [India continuation](results/public/rrd-v8-india-20261104/README.md) completed
real Student inference but exited **2** on RRD call 15. A semantic-redundancy
`FilterVerdict` omitted `evidence_family_ids`. The normal-stop JSON also returned
`keep=false` while its reason said the evidence criterion should be kept. The
validator correctly refused it; no fields were invented, checks relaxed or retry run.

## Verified in the completed Student continuation

| Area | Actual evidence and limit |
|---|---|
| Source and setup | Clean `05d744b`; H100 80GB HBM3, 81559 MiB; driver 595.91.07; Python 3.11; vLLM 0.18.1; 254 tests in 76.223 s, no skips; two successful `pip check` runs |
| Teacher reuse | 138 original records byte-identical; zero new reference calls; 137 valid and the original overlength rationale excluded |
| Input gate | 10/10 routes and 14/14 categories, distinct from final bank coverage |
| Student | 137 inputs, 548 saved responses; raw strict 307/548; recovered valid 498/548, including 191 repaired-valid; 50 invalid retained |
| Attempts | 549 Student attempts: one length-limited attempt and its existing bounded client retry; no operator resampling; latency p50/p95 4.949/9.000 s over attempts, startup excluded |
| RRD | 15 calls, four provisional criteria selected; schema failure before a complete bank, covariance or weights |
| Memory | Sampled maximum 77899 MiB across 401 five-second samples; not a full-context capacity guarantee |
| Preservation | 1451 archive members, source identity and all 138 Teacher hashes verified locally; Student validity recomputed locally |
| Data boundary | Canonical query/Gold Git-blob hashes unchanged; 49000/1000/1000/5000 query allocation retained; final-test answers not parsed for this continuation |
| Operations | New India Pod and temporary 300GB disk deleted after verification; original Japanese Pod EXITED and 300GB network volume retained; guard paused |
| Budget | Conservative cumulative $25.19 including $21.10 carry-forward; billing had no posted entries at cleanup, not evidence of zero cost |

The output-contract counts are development diagnostics, not human-Gold accuracy,
training success or scientific validation. The retained 50 invalid Student outputs
remain in the construction score population. Earlier raw-strict Teacher validity
was 103/138 and recovered validity 137/138; those references were reused, not remeasured.
The inherited validation Gold remains AI-assisted human annotation with disclosed
bulk approval, not independently audited initial human judgments.

**Credential limitation:** post-run inspection found both configured credential
values were public variable identifiers. Values were not printed or published.
Public snapshot downloads and loopback inference succeeded, but authenticated
model access and correct Runpod Secret injection were not established.
Two subsequent [authorized H100 deployments](results/public/rrd-v8-secret-precheck-20261104/README.md)
tested injection and stopped at the credential syntax precheck (exit 2): the first
still received public identifiers; after the user reported correcting them, the
second received distinct values with internal whitespace. Neither reached HF
authentication, installation, model download or inference. No values were printed,
trimmed or substituted. The user subsequently reported another value correction;
the next authorized allocation was refused for capacity (HTTP 400), creating no
Pod. That correction remains unverified; no automatic retry followed.
Both new Pods and temporary disks were deleted after local archive/hash verification;
original resources remain. Conservative cumulative usage at cleanup is **$26.11
of $40**, plus subsequent retained storage; this is not settled billing.

**Latest host check and cleanup:** the owner then authorized deleting unnecessary
old project Pods and deploying another H100. Four obsolete Japanese project Pods
were deleted; their results and 300GB network volume remain. The
[new India host](results/public/rrd-v8-host-cleanup-20261104/README.md) passed hardware
checks but stopped at credential syntax (exit 2): `HF_TOKEN` passes, while
`MODEL_API_KEY` contains outer whitespace only. HF authentication was not attempted.
A wrapper-only trim was subsequently approved and prepared locally. The next
allocation was refused for capacity, so the fix has not executed on a Pod and
authentication remains unverified. No repeat approval is needed for the same fix.
After all 11 evidence members were verified, the new
Pod/disk were deleted and the guard paused. Conservative cumulative usage at this
cleanup is **$26.51 of $40**, plus subsequent retained network storage.

## Authorized response-contract correction

The owner approved [RRD continuation](drafts/rrd-candidate-v8/structured_continuation_authorization_20261104.json)
preserving all 138 Teacher records and 548 Student responses. The implementation
uses JSON Schema decoding only for RRD proposals/filters, versions the RRD prompt
and request-cache identity, and retains local schema/evidence validation without
fallback or response repair. The moderation prompt, scientific settings and
criteria/weighting checks are unchanged. A write-once importer rechecks the exact
1451-member parent archive and preserves completed preparation byte-for-byte.
The prior failed bank remains evidence, not an input of the new RRD construction.
JSON Schema constrains structure; explanation/decision consistency and scientific
validity still require review. No new GPU result is established by these changes.
The [initial allocation attempt](results/public/rrd-v8-contract-20261104/README.md)
was rejected for capacity after a LOW stock reading. Later deployments succeeded
but stopped at the credential checks above; the new contract still has no model
execution or new G1 result. The prior full local suite passed 255 tests with 3 skips
(uncached tokenizer class and two Linux-only launcher checks on Windows).

## Remaining work, in dependency order

1. On an explicitly resumed attempt, recheck AP-IN-1 capacity and carry forward
   cumulative usage. Use the [approved wrapper](results/public/rrd-v8-host-cleanup-20261104/approved_run_with_pod_env.py)
   to remove outer whitespace only from `MODEL_API_KEY`; stored Secrets and
   `HF_TOKEN` stay unchanged. Verify syntax and HF authentication before
   large transfers or installation, then fixed model
   identities, ports and disk headroom before model work.
2. Execute the authorized fresh RRD continuation using **both** the 138 Teacher
   records and 548 Student responses. Do not fill missing fields, flip `keep`,
   relax filters or resample until a desired answer appears. Stop on a new error.
3. Complete the unchanged RRD filtering, discrimination, numerical, negative-weight
   and final target-coverage checks. Keep shrinkage 0.1 and `max_weight=null`.
   Report actual criteria, covariance, weight adjustments and maximum/top-three
   weights at the existing **G1 owner-review boundary**; no unseen weight is approved.
4. After that decision, reassess shared validation for development, generate only
   32 train-only smoke references, and verify two-update SFT/RL interruption/resume.
5. Export pinned model snapshots and Linux Python 3.11 wheelhouses separately;
   verify offline serving, learning and resume on the destination H100. The source
   and evidence ZIP is not an offline installation or acceptance result.

**Server connection alone is not sufficient.** No current-prompt validation
reassessment, GPU learning/resume, 49,000 references, campaign or final-test evaluation
ran. Final test remains sealed during development. See the
[runbook](configs/gpu_runbook.md) and [handoff](configs/closed_network_handoff.md).

Earlier [A/B](results/public/rrd-v8-b-20261103/README.md),
[transport/capacity failures](results/public/rrd-v8-continuation-20261103/README.md)
and versioned approvals remain preserved. Earlier R5b/R5c covered 12/14; v4 A
matched 5/8 routes, v5 A 7/8, v6 B 13/14 categories and v7 A 9/10 routes. V8's
approved exact-exception contract retained the inputs and resolved that gate
mismatch. None of these adaptive checks is a controlled accuracy comparison.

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
| 1 | Review the v7 policy/gate exception inconsistency and separate format reliability; decide any versioned remediation | [policy/gate audit](results/public/rrd-v7-a-20261101/policy_gate_audit.json) | **yes**; v7 is stopped and its result remains BLOCKED |
| 2 | Run any newly approved attempt through A-to-B; obtain a complete bank and the existing G1 owner decision | [section 3](configs/gpu_runbook.md#3-rrd-pilot-g1) | new scope/resource confirmation; prior v6/v7 outcomes are preserved |
| 3 | Reassess shared validation with the frozen bank; generate only 32 smoke references; two-step SFT/RL and resume; package for offline transfer | [section 6](configs/gpu_runbook.md#6-training-smoke-sft-and-rl-with-interruption-and-resume) | G1 decision and resource budget |
| 4 | On the target host, train references for 49,000 queries | [section 5](configs/gpu_runbook.md#5-train-references-from-the-frozen-bank) | **yes** |
| 5 | Campaign | [section 7](configs/gpu_runbook.md#7-campaign-frozen-protocol) | **yes** |
| 6 | Baselines and final test, registry, comparisons | [section 8](configs/gpu_runbook.md#8-baselines-and-final-test) | **yes** |
| 7 | Tables and figures | [section 9](configs/gpu_runbook.md#9-tables-and-figures) | no |

## Data provenance

Validation (1,000) and test (5,000) Gold are complete and pass `scripts/validate_gold.py --require-complete`. Annotation was AI drafts, AI revision, human decisions on flagged rows, then bulk approval: 618 explicit decisions (including the supplementary replacement review) and 5,382 bulk approvals, with no independent second reviewer ([import report](data/golden/import_report.json)). On 2026-10-21, before any campaign run or test scoring, one packet-deleted test query was replaced from the same family (protocol amendment `amendment-2026-10-21-test-gold-completion`). Final-test answers are accessed only by structural validators and byte hashing until every compared arm has a selection record.

## Retained Korean

Tracked Korean outside code is intentional and enforced by `scripts/check_repository.py`: the Korean manuscript under `paper/ko/`, original author names in the English manuscript, Unicode-offset test data, two `.gitignore` entries naming a local source directory, and the original Korean `references/research_proposal.pdf`.
