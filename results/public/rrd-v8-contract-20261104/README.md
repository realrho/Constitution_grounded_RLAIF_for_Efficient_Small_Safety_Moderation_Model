# Authorized RRD response-contract continuation

**Outcome: allocation blocked; no new GPU execution or G1 result.** On 2026-11-04
Asia/Seoul (2026-11-03 UTC), the owner approved the response-contract correction,
Secret checks and reuse of the completed Teacher/Student preparation. Runpod
reported AP-IN-1 H100 SXM capacity as NONE, then LOW at $3.99/hour. One approved
allocation attempt was rejected with HTTP 400 for unavailable capacity. No Pod
was created and no automatic retry followed; existing resources remain unchanged.

The implementation at `d14cc27` sends the executable Pydantic JSON Schema to vLLM
for RRD calls, versions the RRD prompt/cache identity and retains fatal local
validation. Ordinary moderation calls retain their original request format.
The new importer verifies the exact parent archive, current scientific inputs,
all Teacher/Student records and dataset alignment, then copies completed
preparation byte-for-byte. It starts a fresh RRD bank and preserves the earlier
failed bank, raw attempts and caches inside the parent evidence archive.
Schema constraints do not establish correct reasoning or scientific validity.

Executed in this task:

- 255 local unit tests: OK, 3 skips (uncached construction tokenizer test class
  and two Linux launcher tests on Windows). The initial sandboxed run was
  interrupted after platform restrictions; the full rerun completed in 78.521 s.
- All 1,451 parent archive members and 275 copied preparation intermediates
  verified; the copied dataset is byte-identical. All 138 Teacher records,
  including one excluded record, and all 548 raw Student responses are preserved.
- Offline gate repeated using those existing outputs: 10/10 routes and 14/14
  categories. This is neither new inference nor final-bank coverage.
- Schema-bound caching, unsupported-schema refusal, missing-field validation,
  changed/missing/extra import records, relabelled responses and credential
  placeholder rejection covered by regression checks.

The user confirmed checking both Secret settings. Actual new-Pod injection and
authenticated access remain unverified because allocation failed. Values were
never printed or published. The cumulative $40 cap is unchanged; the previous
cleanup estimate was $25.19, and previous India billing now reports $4.0352,
below its conservative allowance. Carry at least $25.30 forward and add retained
storage elapsed before any later allocation. No new GPU charge was incurred.

Next: obtain the same approved capacity, verify credentials and remaining budget,
then run the fresh continuation in [RUNPOD_PILOT](../../../docs/archive/runpod-pilot-v8.md#0-required-checks).
Stop on the first new error/BLOCKED result, preserve results including the RRD
request cache outside the run directory, and report the first G1 bank/weights
for review. No 49,000-reference generation, learning, campaign or final-test
evaluation is authorized by this continuation.

[Summary](summary.json) · [Evidence hashes](artifact_hashes.json) ·
[Authorization](../../../drafts/rrd-candidate-v8/structured_continuation_authorization_20261104.json) ·
[Preserved prior outcome](../rrd-v8-india-20261104/README.md) ·
[Readiness](../../../RESEARCH_STATUS.md) · [Server runbook](../../../configs/gpu_runbook.md)
