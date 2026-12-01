# V8 transport continuation: locally verified, host GPU unavailable

**G1 was not reached.** The owner approved port/readiness correction and reuse of
the existing 138 Teacher records, followed by Student and RRD construction on the
same Pod. Runpod rejected that Pod's start request at **2026-11-03 14:21:41 UTC
(23:21:41 Asia/Seoul)** with HTTP 400:

> There are not enough free GPUs on the host machine to start this pod.

Readback confirmed Pod `ytlutdksv8peuc` is still **EXITED**. No new Pod was created,
no automatic retry followed, and no model was called in this continuation.
The retained network volume remains 300GB; the budget guard remains paused.
This is a host-capacity blocker, separate from the previous port-conflict failure.

**Later infrastructure decision:** the owner approved one AP-IN-1 H100 with a
300GB temporary volume disk, preserving the original Japanese resources and
deleting only the new resources after local result/hash verification. See the
[India approval](../../../drafts/rrd-candidate-v8/india_continuation_authorization_20261103.json).
India stock changed from LOW to NONE; a global H100 probe also returned Out.
At 14:52:21 UTC, AP-IN-1 returned LOW again at $3.99/hour. One creation request
for the exact approved configuration then returned HTTP 400: "There are no longer
any instances available with the requested specifications." Complete Pod-list
readback found no new Pod and only the five existing stopped Pods. No automatic
retry followed. Approval remains recorded, but no new resource or model execution exists.
The [capacity observations](india_capacity.json) record this separate follow-up.

## Implemented and checked locally

- `run_pilot.sh` defaults the Student port to **18001**, checks distinct available
  loopback ports before expensive preparation, and checks again before each launch.
  It does not stop or reconfigure existing services such as nginx.
- Readiness rejects HTML, malformed model lists, wrong model identity, dead
  processes and authentication failures. Local bearer tokens cannot follow
  redirects; response bodies and header-validation exceptions are not printed.
- The explicit Teacher importer verifies the approved parent TGZ and every member,
  current queries/policy/prompt/source/settings, recovered answers and exclusions.
  A new ledger permits only the approved Student URL and relocation of the
  historical Teacher identity file. Original locks, records and archive are kept.
  Existing destinations and ordinary resume with changed settings are refused.
- Against the real preserved B archive, **477 members and all 138 Teacher record
  hashes passed**. The offline gate reproduced **137 valid / 1 excluded**, **10/10
  routes**, **14/14 categories**, with **zero model calls**. The one overlength
  rationale remains excluded unchanged. Windows CRLF materialization was compared
  with the authoritative LF snapshots and differed only in line endings; the
  parent bytes were used unchanged for the local import test.
- Full local suite: **249 tests in 114.087 s, three skip events** (uncached pinned
  tokenizer class and two Linux-only checks). After the final exception-message
  hardening, **11 transport/import tests passed in 7.314 s**. The initial sandboxed
  HTTP test attempt timed out; the retained successful runs allowed localhost
  access. This is not GPU Student inference or learning evidence.
- Repository validation checked **16 configurations and 378 local links**, with
  no errors. External URLs were not checked; retained Korean manuscript/source
  exceptions remain documented. `git diff --check` passed.

The [authorization](../../../drafts/rrd-candidate-v8/continuation_authorization_20261103.json)
records the actual owner decision and implementation hashes. It does not claim
that the owner separately reviewed each hash or approved unseen G1 weights.

## Remaining execution

1. Obtain live stock for the approved India H100 configuration. The earlier
   same-Pod restriction is superseded only by the recorded infrastructure addendum;
   scientific controls and stop-on-error behavior remain unchanged. The creation
   failure ends this attempt; do not automatically retry or silently change region,
   GPU, storage or price. The existing configuration approval remains recorded.
2. Verify the new GPU, environment, free ports and remaining cumulative budget.
   Use the source bundle and new continuation command in [RUNPOD_PILOT](../../../docs/archive/runpod-pilot-v8.md).
3. Reuse all 138 Teacher records; generate four Student responses for each of the
   137 accepted references (**548 responses if completed**). Preserve all failures.
4. Run the unchanged RRD proposal/filtering/weighting pipeline. At G1 report the
   actual criteria, retained targets, covariance diagnostics, weight adjustments,
   maximum and top-three weights. No bank or G1 weight decision exists yet.

No shared-validation reassessment, 32-reference learning smoke, 49,000-reference
generation, campaign, final-test evaluation or scientific validation occurred.
Canonical splits/Gold, policy, fixed Teacher, Student sampling, prompt, gate,
coverage and `max_weight=null` remain unchanged. Historical [A](../rrd-v8-a-20261103/README.md)
and [B](../rrd-v8-b-20261103/README.md) retain their original outcomes.

[Operations](operations.json) | [Local verification](verification.json) |
[Readiness](../../../RESEARCH_STATUS.md) | [Runbook](../../../configs/gpu_runbook.md)
