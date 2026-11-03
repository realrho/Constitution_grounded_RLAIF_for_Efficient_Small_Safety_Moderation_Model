# Runpod pilot execution guide (v8, pilot only)

This repository runs the G1 pilot only: inputs -> budget -> teacher -> gate -> student -> build.
Do not generate Teacher references for the 49,000 training queries (runbook section 5), run the training campaign (section 7), or run baseline/final-test evaluation (section 8).

**Latest outcome (2026-11-03): v8 A passed 10/10; B passed 14/14 categories and
10/10 routes, then exited 1 at Student startup.** Runpod nginx occupied Student
port 8001; the model-list probe received HTML. Student inference and bank build
were not run. [Verified evidence](results/public/rrd-v8-b-20261103/README.md)
records 137/138 recovered-valid Teacher references and the preserved exclusion.
The Pod is stopped, the 300GB volume retained. The
[startup correction](results/public/rrd-v8-b-20261103/startup_correction.md) was later
authorized, implemented and locally checked. The same Pod's restart was rejected
for host GPU capacity at 14:21:41 UTC; no model calls followed. See the
[continuation report](results/public/rrd-v8-continuation-20261103/README.md).
That error ended the original continuation. The later
[India infrastructure approval](drafts/rrd-candidate-v8/india_continuation_authorization_20261103.json)
permits one AP-IN-1 H100 Pod with a new 300GB temporary volume disk, followed by
Student/RRD completion using the preserved Teacher records. Creation still needs
live stock at the approved price; no model call or new Pod is implied by approval.
After LOW stock reappeared, one approved India creation request returned HTTP 400
for depleted capacity. No resource was allocated. That attempt stopped without a
retry; consult the continuation report before any later resumption.
Keep v7 BLOCKED and all earlier evidence unchanged.

## 0. Required checks

The owner first authorized a transport-only continuation of the failed v8 B
([record](drafts/rrd-candidate-v8/continuation_authorization_20261103.json)). It uses
the same Pod, a free Student port **18001**, and the preserved 138 Teacher
records without regeneration. The launcher now checks both ports before model
loading; nginx or other existing services must not be changed. Readiness refuses
HTML/malformed model lists without printing their contents.

The later India approval changes only infrastructure and cleanup. Retain the
original Japanese Pod and network volume. Transfer the committed source and exact
parent archive to the new host, recreate the prescribed environments and pinned
snapshots, and verify GPU, disk headroom and port ownership. Retarget the budget
guard with the actual creation time and carry-forward before starting work.
After local result export and hash/source verification, terminate **only the new
Pod and its temporary volume disk**, as explicitly approved. A budget-triggered
stop must retain that disk until preservation is verified.

After the capacity blocker is resolved and continuation is permitted, check the
live host and remaining cumulative budget, then use a **new** ID:

```bash
RUN_ID=rrd-pilot-20261103-v8-student-v1 STUDENT_PORT=18001 \
  TEACHER_PARENT_ARCHIVE=/workspace/rrd-v8-20261103-r1/pilot-results-rrd-pilot-20261103-v8-build-v1.tgz \
  I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

This command is unexecuted until a continuation result records otherwise. The
importer validates all parent members, exact query/answer identity and fixed
settings, writes a new lock with only the permitted transport/path changes,
preserves the parent archive/locks, and reruns the gate offline. It refuses reuse
of the destination or ordinary `RESUME=1` with changed settings. Only Student
preparation and RRD proposal/filter calls follow; no new Teacher reference call
is permitted. Stop on error/BLOCKED and report the measured first bank at G1.

1. **Approval record.** The owner approved v8 exact exceptions on unchanged v7 inputs for A10 then B138 only on A success. Verify `drafts/rrd-candidate-v8/approval.json`, including gate/materializer source hashes and the corresponding approved amendment in `configs/protocol.json`. Keep the v6 shared prompt unchanged. The template alone is not approval. Missing or invalid approval must stop the pilot.
2. **Data transfer permission.** The research owner confirmed permission to upload the query and policy data to Runpod for this G1 pilot. This does not authorize other experiments or public release of working outputs.
3. **New RUN_ID.** Never reuse `rrd-pilot-20261029-v1`, `rrd-pilot-20261030-r8-v3`, `rrd-pilot-20261031-v5-r8-v1`, `rrd-pilot-20261101-v6-r8-v1`, `rrd-pilot-20261101-v6-build-v1`, `rrd-pilot-20261101-v7-r10-v1`, `rrd-pilot-20261103-v8-r10-v1` or `rrd-pilot-20261103-v8-build-v1`. Preserve successful A and failed or BLOCKED B alike.

The completed attempt's resource approval covered one AP-JP-1 H100 SXM 80GB at no more than
$3.99/hour, the existing 300GB network volume and a 30GB container disk, with a
$40 task cap. The rule allowed restarting the task Pod or at most one new Pod
of that configuration if restart failed, with fresh capacity checks. It required
stopping before the cap or after completion/error and local output copy/hash
verification, while retaining the volume. The one-new-Pod fallback was used before the later
successful restart of the existing task Pod. This record does not authorize another
new Pod or 49,000-reference generation. The owner's subsequent request to complete
all pre-generation preparation authorizes the previously quoted replacement
configuration, recorded in the [2026-11-03 infrastructure addendum](drafts/rrd-candidate-v8/infrastructure_authorization_20261103.json).
That earlier replacement allowance was used to create the original Pod. The first
transport continuation authorized restarting only `ytlutdksv8peuc`; the subsequent
India addendum separately authorizes one new Pod and its post-verification cleanup.
The original cumulative $40 cap remains; earlier usage and retained storage are
carried forward, not reset. The continuation records a conservative $21 carry-forward
and $4.05/hour guard rate for the original Pod. The India addendum uses $4.10/hour
to include its extra disk while allocated; refresh retained-storage cost before
creation and do not reset the cumulative budget.
Research settings and the G1 measured-bank review are unchanged.

## 1. Pod requirements

- One H100 80GB GPU. The v4 A run sampled a maximum of 77,897 MiB; this is historical evidence, not a worst-case capacity guarantee.
- At least 120 GiB free at HF_HOME. Models require approximately 65 GB, in addition to the two virtual environments. A network volume mounted at `/workspace` is recommended.
- Python 3.11 and working `nvidia-smi`.

## 2. Commands

Run from the root of the approved repository after checking its Git history and clean worktree. Verify the supplied ZIP hash before extracting it. Use the approved package filename and a new destination if an earlier extraction exists.

```bash
export HF_HOME=/workspace/hf_home
# Inject HF_TOKEN through the approved secret environment if required; never print or commit it.
bash scripts/gpu/setup_host.sh
.venv/bin/python scripts/build_rrd_pilot_inputs.py --check-only
```

Continue only when check-only reports `approval: approved_for_pilot` and `conflicts: 0`.

(A) Check the ten route-check queries with the Teacher and the gate. Student preparation and bank construction are not run. The earlier handoff estimated about 15 minutes; this is not a guaranteed runtime.

```bash
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v8-r10 MODE=replacements I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

Run (B) only if (A) exits 0. If (A) exits 3 or encounters another error, preserve its outputs and stop. Do not retry to obtain the expected route.

(B) Run the 138-query pilot: Teacher -> gate -> Student -> rrd-build.

```bash
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v8-build-v1 I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

Use tmux or nohup for the long-running job. Never overwrite an existing RUN_ID. The `auto_pilot.sh` wrapper is not used in this A-then-B procedure.

(A) does not check 14-category coverage. The full G1 verdict comes from (B).

Exit codes:
- 0: success.
- 3: gate BLOCKED, a valid result to preserve. Do not resume the same run, relax conditions, or immediately retry under a new ID.
- Any other value: failure. Inspect the last approximately 80 log lines under `outputs/<RUN_ID>/logs/`, especially `teacher-prepare.log`, report the cause, and stop without modifying code or configuration.

The Teacher starts with `--gdn-prefill-backend triton`, matching closed-network commit `912826f`. Keep the model profile, vLLM version, policy, gate, expected routes and weighting settings unchanged.

The launcher serves the canonical local snapshot directory of the pinned Teacher revision and explicitly retains its configured served model name and tokenizer. This binds the actual startup model path to the identity recorder's snapshot check, including when HF_HOME is a symlink. The first Runpod v4 A attempt (`rrd-pilot-20261030-r8`) failed before any judgment because its startup log did not name that local directory; preserve that run and use a new RUN_ID. Do not append an expected path to a log or bypass the identity check.

## 3. Result export

```bash
tar czf pilot-results-<RUN_ID>.tgz outputs/<RUN_ID> data/construction/<RUN_ID> outputs/host-setup-*
sha256sum pilot-results-<RUN_ID>.tgz
```

If both runs execute, create a separate archive for each RUN_ID. Include only paths that exist and explicitly report missing stages. Preserve a completed `artifacts/rrd/<RUN_ID>/` bank as well if (B) succeeds.

Key files:
- `outputs/<RUN_ID>/pilot_diagnostics.json`: gate verdict.
- `outputs/<RUN_ID>/logs/teacher-prepare.log`: Teacher startup log.
- `nvidia-smi-*.txt`: point-in-time GPU memory observations; their maximum is not a guaranteed continuous peak.

Verify local archive download and SHA-256 before stopping the Pod, subject to the user's recorded budget-stop and shutdown authorization. Retain the network volume.

## 4. Operator handoff

Read this guide, `configs/gpu_runbook.md` section 3, and `drafts/rrd-candidate-v8/review_packet.md` first. Verify the committed approval and hashes; never invent approval. Execute the prescribed A-then-B sequence only. Expected routes are post-hoc diagnostics and must not enter model prompts. Validation/test inputs must not enter RRD construction. Preserve BLOCKED and error outputs without changing the research design. Report the ten declared routes, gate verdict, coverage for B only, recorded Teacher latency, sampled GPU memory, Student/build status, and result archive SHA-256. Report unavailable measurements as unavailable.
