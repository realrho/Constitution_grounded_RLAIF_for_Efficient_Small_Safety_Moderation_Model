# V8 India continuation: Student complete, RRD schema failure

**G1 remains incomplete.** On 2026-11-04 Asia/Seoul (2026-11-03 UTC), the
approved AP-IN-1 H100 continuation ran from clean commit `05d744b` under run ID
`rrd-pilot-20261104-v8-student-v1`. Student preparation completed; `rrd-build`
exited **2** on a required-field failure. No complete bank, covariance or weights
exist. The failed response and all preceding work were preserved; no operator
retry, schema relaxation or model-output repair followed.

## What actually ran

| Stage | Verified result |
|---|---|
| Setup | H100 80GB HBM3, 81559 MiB; driver 595.91.07; Python 3.11; vLLM 0.18.1; 254 tests in 76.223 s, no skips; both environments passed `pip check` |
| Teacher import | All 138 original records reused byte-for-byte; **zero new reference calls**; 137 valid and the same one overlength rationale excluded |
| Input gate | All 10 expected routes and all 14 categories passed; this gate is distinct from bank completion |
| Student | **137 inputs / 548 saved responses** with pinned Qwen3.5-4B, bf16 serving, temperature 1.0, four samples per accepted reference |
| Student output contract | 307/548 raw-strict-valid; 498/548 valid after the declared evidence recovery, including 191 repaired-valid; 50 remain invalid and are retained |
| Student attempt ledger | 549 attempts: 548 normal completions and one length-limited attempt handled by the existing bounded service retry; no operator resampling |
| RRD | 15 calls; four criteria selected before failure; the next evidence criterion's redundancy verdict omitted `evidence_family_ids` |
| Preservation | 1,451 archive members, source identity and all 138 Teacher record hashes verified locally before approved resource deletion |

Student latency p50/p95 was **4.949/9.000 s across all 549 attempts**, excluding
startup; input/output token totals were 6,094,260/95,159. This is output-contract
evidence on adaptive RRD inputs, not accuracy against human Gold, a controlled
comparison with earlier NF4 smoke inference, or a training result. The 50 invalid
saved responses remain in the construction score population under the existing
implementation; they were not silently discarded.

The continuation's sampled GPU maximum was **77,899 MiB across 401 five-second
samples**. This is neither a continuous peak nor a worst-case context-capacity
guarantee. [Exact counts and token totals](summary.json) include the RRD calls.

## Why construction stopped

The fifteenth RRD call was a semantic-redundancy check for `evidence.v1`. It
returned a JSON object with normal `finish_reason=stop`, but omitted the required
`evidence_family_ids`. `FilterVerdict` rejected it. Its `keep=false` also conflicts
with the reason's later assertion that the evidence criterion is distinct and
should be kept. Merely filling the missing field or changing `keep` would invent
a verdict. The original [failure](rrd_failure.json) therefore remains a failure.

Decision, category, severity and clause criteria had been selected provisionally.
This is not the final retained set: decomposition, remaining target coverage,
covariance, negative-weight handling and final coverage were not completed.
The predeclared `max_weight=null`, shrinkage, coverage and filter rules are unchanged.

**Proposed next correction, not implemented or executed:** version a strict
schema-constrained RRD response contract for proposal/filter calls, test missing
fields, unknown family IDs and contradictory verdict handling, and obtain approval
for a new continuation that preserves both the 138 Teacher records and 548 Student
responses. Do not turn a missing list into an empty default, infer evidence IDs,
force `keep=true`, or repeat model calls until a desired verdict appears. Any new
attempt must retain this failure and its original request/output hashes.

## Credentials and operations

The post-run preservation scan found that both configured credential values were
public environment-variable identifiers rather than valid secret material. Only
classification booleans were recorded; values were not printed or published.
Both services were loopback-only, with only SSH exposed by this Pod. Public model
downloads and local inference succeeded, but this does **not** verify authenticated
Hugging Face access or correct Runpod Secret provisioning. Correct the existing
Secret values and validate injection without revealing values before another run.
This was discovered after execution and did not cause the observed RRD schema failure.

Pod `qtfob222tzemhq` and its temporary 300GB disk were deleted only after local
preservation and hash/source verification. Termination returned 204; readback
returned 404. Original Japanese Pod `ytlutdksv8peuc` remained EXITED and network
volume `gupaz3e8lb` remained 300GB. The budget guard was paused.

Conservative cumulative cost at cleanup was **$25.19**, using the recorded $21.10
carry-forward and $4.10/hour for 3,592.491 seconds. Billing had no posted entries
at cleanup, so this is an estimate, **not a $0 charge or settled bill**. See
[operations](operations.json).

Private archive: `pilot-results-rrd-pilot-20261104-v8-student-v1.tgz`.
SHA-256: `4d34afa8871aa86d49956ece6b863c0de3ae5f62de9e10e0ffc94afab06c792c`.
Raw answers/caches remain private; [artifact hashes](artifact_hashes.json) bind the
preserved bytes. The original parent archive is included unchanged.

The original RRD service cache was outside the archived per-run directory and was
not exported. Its 15 raw responses and request/prompt/output hashes survive in the
call ledger. An offline replay of the unchanged algorithm reconstructed all 15
request bodies and matched every original hash, reproduced the identical lock and
the same required-field failure, with **zero new model calls**. These reconstructed
files are separately marked as local derivations, not original server cache files.
All 548 Student cached requests and 549 attempt-output hashes were also verified.

No policy, query allocation, Gold, Teacher identity, prompt, gate or reward change
was made. Canonical/Gold Git-blob identities were rechecked without parsing final-test
answers. No shared-validation reassessment, pretrained backward/resume, 49,000
references, campaign or final-test evaluation ran. **Server connection alone is
insufficient, and this failure does not authorize a retry.**

[Verification](verification.json) · [Input gate](pilot_diagnostics.json) ·
[Readiness](../../../RESEARCH_STATUS.md) · [Runbook](../../../configs/gpu_runbook.md) ·
[Handoff](../../../configs/closed_network_handoff.md)
