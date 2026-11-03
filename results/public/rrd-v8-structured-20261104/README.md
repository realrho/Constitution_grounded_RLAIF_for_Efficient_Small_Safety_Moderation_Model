# Structured RRD continuation: preserved batch-limit failure

**2026-11-04 Asia/Seoul; G1 incomplete, exit 2.** The owner authorized any region
while retaining one H100 SXM 80GB, the cumulative $40 cap and stop-on-error rule.
Runpod selected AP-IN-1. This is an executed development pilot, not training or
scientific validation. Source: `1f617e6a0ef61ef2a405580b6fc6ea5dcbd7c0c6` (clean).
Run: `rrd-pilot-20261104-v8-contract-v1`.

## Executed and verified

| Check | Observed result |
|---|---|
| Host | H100 80GB HBM3, 81559 MiB, driver 595.91.07; Python 3.11; vLLM 0.18.1 |
| Setup | Unmodified `setup_host.sh`: 259 tests in 108.943 s, no skips; both environment `pip check` runs passed; pinned Teacher and Student snapshots downloaded |
| Authentication | Approved wrapper removed only outer whitespace from `MODEL_API_KEY` in process memory; HF authentication and authenticated local serving passed; stored Secrets unchanged |
| Preparation reuse | All 1451 parent archive members verified; 138 Teacher records and 548 Student responses preserved; 275 preparation intermediates and dataset byte-identical; zero new reference or Student calls |
| Input gate | 10/10 routes, 14/14 reference categories; 137 accepted references and the original exclusion retained |
| New RRD work | 45 calls and 45 normal-stop responses; 21 candidates processed, seven provisional selections; no operator retry or response repair |
| Contract | All 45 request/response/schema identities and JSON schemas rechecked locally; dynamic proposal batch count still failed |
| Timing | RRD call latency p50/p95 18.800/40.780 s, excluding server startup; actual input lengths 24252–25655 tokens |
| Memory | Sampled maximum 78425 MiB over 247 five-second samples; not a worst-case full-context capacity test |
| Export | 439 members and every manifest hash verified; 90 response-cache/attempt files included, plus the exact parent archive |
| Cleanup | New Pod `0umxadpynt0911` and temporary disk deleted after verification (204, readback 404); Japanese 300GB network volume and unrelated stopped Pod retained; guard paused |
| Cost | Conservative cumulative $29.31 of $40 at cleanup, including $26.60 carry-forward; no posted billing rows yet, not settled billing; retained storage still accrues |

The inherited Student output diagnostics remain 307/548 raw-strict-valid,
498/548 valid after declared evidence recovery, and 50 invalid retained in the
score population. Those responses were **reused**, not generated or remeasured
by this continuation. Input category coverage is not a completed-bank result.
No covariance, weights, complete bank, G1 approval, GPU learning/resume,
49,000 references or final-test evaluation resulted.

## Exact failure and proposed next correction

Call 45 was a depth-1 `evidence.v1` decomposition. The request specified
`max_candidates=4`; the response returned **seven** candidates. `Proposals`
currently declares an unbounded candidates list, so JSON Schema decoding accepts
that structure. The separate configured count check correctly raised
`ValueError: model exceeded proposal batch limit`. The response ended normally;
this was not a transport error, OOM or missing-field failure.

The seven proposals span decision/category/severity/clause/evidence/exception/
escalation, rather than only a finer evidence criterion. This is additional
semantic behavior for review, not proof that a count-only correction will yield
a valid bank. No returned proposal was truncated, relabeled or promoted.

**Proposed, not applied:** bind `candidates.maxItems` to the existing stage limit
(16 for initial proposals, four for children) in the payload schema and server
response schema; retain the fatal local count check, allow `[]`, and bind the
new schema to request-cache identity. Add focused initial/decomposition-limit
regressions. Keep all policy, model, data, prompt and weighting settings unchanged.
A new correction and GPU continuation require the owner's authorization under
the stop-on-error instruction. Preserve this failed run and use a fresh run ID;
reuse the verified Teacher/Student preparation. Do not increase limits or retry
until a desired decision appears. G1 still requires the first complete bank and
review of its measured criteria and weights, with `max_weight=null`.

## Evidence and boundaries

- [Measurements](summary.json), [input gate](pilot_diagnostics.json),
  [failure identity](rrd_failure.json), [operations](operations.json),
  [artifact hashes](artifact_hashes.json).
- Private archive: `pilot-results-rrd-pilot-20261104-v8-contract-v1.tgz`;
  SHA-256 `0609662311c3a244ba0802daa9bb8142636cdd89a783eb04abf843af4f5b93ad`.
  Raw prompts, answers, attempt records and caches remain in the private handoff.
- Earlier [Student run](../rrd-v8-india-20261104/README.md),
  [credential failures](../rrd-v8-secret-precheck-20261104/README.md) and
  [wrapper approval](../rrd-v8-host-cleanup-20261104/wrapper_authorization.json)
  remain unchanged historical records. This run resolves the earlier
  authentication uncertainty for these services, not unrelated gated-model access.
- [Readiness](../../../RESEARCH_STATUS.md), [server runbook](../../../configs/gpu_runbook.md)
  and [closed-network handoff](../../../configs/closed_network_handoff.md).

The shared validation role, AI-assisted human annotation provenance and sealed
final-test boundary remain unchanged. Server connection alone is insufficient.
