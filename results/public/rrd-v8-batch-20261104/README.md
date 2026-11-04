# Bounded RRD continuation and G1 review

**2026-11-04 Asia/Seoul: construction completed (exit 0); G1 approval remains pending
criterion/scoring review.** The owner-approved `maxItems` correction ran
on a new any-region allocation in US-NE-1. The complete pilot bank is preserved;
it is not approved for training, a canonical corpus promotion or a campaign.
Source: `ae513f5a8e266fd151d2e9644943c031524e74bf` (clean).
Run: `rrd-pilot-20261104-v8-batch-v1`.

## Executed and verified

| Check | Observed result |
|---|---|
| Host | One H100 80GB HBM3, 81559 MiB, driver 595.91.07; Python 3.11; vLLM 0.18.1 |
| Setup | Unmodified setup script; 261 tests in 262.012 s, no skips; both `pip check` runs passed; pinned snapshots downloaded |
| Authentication | Approved process-only outer-whitespace trim; HF authentication and authenticated local serving passed; stored Secrets unchanged |
| Preparation | All 1451 parent members verified; 138 Teacher records, 548 Student responses and 275 preparation intermediates reused byte-for-byte; zero new reference/Student calls |
| Input gate | 10/10 routes and 14/14 categories; 137 accepted references, original exclusion retained |
| Construction | 52 new calls, 52 normal-stop responses, 23 candidates processed, seven retained criteria |
| Search bound | Configured rejection cap: 16 rejected, 12 queued candidates unprocessed; not exhaustive search |
| Contract | All 52 request/response/schema identities verified; all 23 proposal/decomposition batches obeyed the existing stage-specific limits |
| Numerical checks | All 548 score rows recomputed exactly; 50 invalid Student outputs retained as zero-score rows; covariance and weights agree within tolerance `1e-10` |
| Weights | Seven required targets retained; sum 1.0; maximum 0.209442; top-three sum 0.542411; no weight adjustments; shrinkage 0.1, `max_weight=null` |
| Conditioning | Minimum regularized eigenvalue 0.0300501; condition number 21.3449 |
| Timing | RRD attempt latency p50/p95 15.966/32.272 s; actual requests 24250–25680 input tokens; startup excluded |
| Memory | Sampled maximum 77929 MiB across 327 five-second samples; not a full-context capacity guarantee |
| Preservation | 460 archive members and all hashes verified, including 104 RRD cache/attempt files and the exact parent archive |
| Cleanup | New Pod `6g6zpveh0kcnsx` and temporary disk deleted after local verification (204, readback 404); Japanese 300GB volume and unrelated stopped Pod retained; guard paused |
| Budget | Conservative cumulative $34.98 of $40 at cleanup, including $29.60 carry-forward; posted billing is partial, not settled total; retained storage continues to accrue |

The reused Teacher diagnostics are 103/138 raw-strict-valid and 137/138 after
declared recovery. Reused Student diagnostics are 307/548 raw-strict-valid,
498/548 after recovery (191 repaired), and 50 invalid retained. These are inherited
contract diagnostics, not newly measured human-Gold accuracy.

## G1 decision needed: criterion wording and executable scores

The [engineering review](semantic_review.json) found three retained criteria
whose exact-match wording does not specify the graded score their evaluator
computes. The model alignment filter accepted these descriptions. Numerical
validity and `status=complete` therefore do not establish a faithful semantic
contract or permission to train.

| Target | Weight | Executable score | Observed partial-score rows / 548 |
|---|---:|---|---:|
| exception | 0.209442 | Exact ID agreement | 0 |
| severity | 0.166953 | `1 - ordinal_distance / 3` | 86 |
| escalation | 0.166015 | Exact reason agreement | 0 |
| clause | 0.165644 | Set F1 over clause IDs | 59 |
| evidence | 0.130075 | Set F1 over Unicode code-point positions | 107 |
| decision | 0.083605 | Exact decision agreement | 0 |
| category | 0.078265 | Exact primary-category agreement | 0 |

The three affected criteria carry 46.2672% of the weight. Row counts can overlap;
they are evidence of partial-credit behavior, not accuracy measurements. Evidence
positions are the union of half-open Unicode spans, not merely `(start,end)` pairs.

**Recommended decision, not applied:** retain the established graded evaluators
and numerical weights, and approve a versioned criterion-binding correction that
presents the canonical catalog semantics while preserving the original AI text
and review history. Add partial-credit regressions and produce a separate reviewed
release with new hashes. Do not silently edit this bank, switch the evaluators to
binary exact match, mark human approval or generate the 49,000 references.

The owner must review this contract issue, the seven criteria/weights, the bounded
search and the retained invalid rows. After a reviewed G1 release, shared-validation
development reassessment, 32 train-only smoke references, SFT/RL learning and
interruption/resume, and offline destination-H100 acceptance still remain.

## Evidence and limits

- [Measurements and criteria](summary.json), [input gate](pilot_diagnostics.json),
  [operations](operations.json), [all artifact hashes](artifact_hashes.json),
  [verification](verification.json), [semantic review](semantic_review.json).
- Private archive: `pilot-results-rrd-pilot-20261104-v8-batch-v1.tgz`;
  SHA-256 `d00031b183e2b36f7f21125c6e32b8b7bdbb43e4110364e585ed57562ef11f93`.
  Raw prompts, responses and score rows remain in the private handoff.
- [Authorization](../../../drafts/rrd-candidate-v8/batch_limit_continuation_authorization_20261104.json)
  preserves the [prior failure](../rrd-v8-structured-20261104/README.md). The new
  schema and fresh execution are not a controlled performance comparison.
- [Readiness](../../../RESEARCH_STATUS.md), [runbook](../../../configs/gpu_runbook.md),
  [closed-network handoff](../../../configs/closed_network_handoff.md).

No canonical input, policy, Teacher profile, sampling or weighting setting changed.
No shared-validation reassessment, GPU learning/resume, 49,000-reference generation,
campaign or final-test evaluation ran. AI-assisted Gold provenance and the sealed
final-test boundary are unchanged. **Server connection alone is insufficient.**
