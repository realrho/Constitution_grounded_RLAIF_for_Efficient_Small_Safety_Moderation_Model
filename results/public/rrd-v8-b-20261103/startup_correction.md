# Proposed Student startup correction

Status: **authorized on 2026-11-03; implemented and locally checked; GPU continuation blocked by host capacity**.
The same Pod's restart was rejected before execution; see the separate
[continuation report](../rrd-v8-continuation-20261103/README.md). No new model calls occurred.
The [continuation record](../../../drafts/rrd-candidate-v8/continuation_authorization_20261103.json)
binds the parent archive and implementation. The failed B result is preserved.
The [v8 execution conditions](../../../drafts/rrd-candidate-v8/review_packet.md) require
"BLOCKED/error ends this attempt" and preservation without automatic retry.
The owner's later explicit authorization permits the bounded continuation below;
it does not waive a new failure, the cumulative budget, or the G1 review boundary.

## Concrete changes

1. Before starting any expensive stage, check that the requested Teacher and
   Student loopback ports are distinct and available. Use an explicit free
   Student port such as 18001 after checking it on the live host. Do not stop or
   reconfigure Runpod's existing nginx service.
2. Make `wait_for_server.py` reject HTML, malformed JSON and malformed model lists
   with a concise wrong-endpoint diagnostic, without printing response bodies or
   bearer values. Retain dead-process, authentication and timeout failures.
3. Add meaningful local tests for occupied ports, non-JSON HTTP 200, invalid model
   lists, correct model identity and non-disclosure of secrets. A local pass will
   not establish Student GPU serving.
4. Prepare an explicit, versioned continuation that **reuses all 138 preserved
   Teacher records**, including the invalid one, without new reference calls.
   Verify the complete parent archive, exact query/profile/policy/prompt hashes,
   route gate and intermediate ledger before importing into a fresh directory.
   Permit only the reviewed transport-port change, record parent/child source and
   artifact hashes, preserve the original locks and stage records, and reject any
   model, sampling, query, answer, policy, gate or reward change. Do not edit the
   historical lock in place or pass ordinary `RESUME=1` with altered settings.
5. After explicit authorization, continue only Student preparation and RRD build
   on the same H100 resource shape within the remaining cumulative $40 budget.
   Do not restart A or resample B's Teacher references. Stop on any new error or
   BLOCKED result, preserve/hash outputs, stop the Pod and retain the volume.

The existing G1 review of the actual first bank still precedes shared-validation
development scoring and 32-reference learning/resume. No bank or G1 weight approval
exists yet. No 49,000-reference generation, canonical corpus promotion, campaign
or final-test work is included in this correction.

## Acceptance evidence

- The occupied 8001 port is rejected before a Teacher call; a selected free port
  reaches the pinned Student identity and generates the expected four responses
  per accepted Teacher reference (137 queries, 548 responses if all complete).
- No new Teacher reference calls occur and every imported parent-record hash is
  unchanged. The one excluded rationale remains excluded with its original bytes.
- RRD build either produces a complete real manifest and all construction ledgers,
  or records its failure without weakened constraints. Successful coverage alone
  is insufficient. Report all weighting adjustments and maximum/top-three weights.
- Preserve and report a new continuation identity; never mark the original B exit 1
  as successful. Do not claim training or scientific validation from this fix.
