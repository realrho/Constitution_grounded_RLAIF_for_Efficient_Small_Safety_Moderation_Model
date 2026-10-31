# Runpod pilot execution guide (v7, pilot only)

This repository runs the G1 pilot only: inputs -> budget -> teacher -> gate -> student -> build.
Do not generate Teacher references for the 49,000 training queries (runbook section 5), run the training campaign (section 7), or run baseline/final-test evaluation (section 8).

**Historical v6 outcome (2026-11-01): A passed; B BLOCKED at 13/14 categories.**
Both stages matched all eight replacement routes, but B had no valid civic reference.
The [preserved result](results/public/rrd-v6-b-20261101/README.md) records 135/136
valid references and the separate rationale-length failure. Student and bank build
did not run. The Pod is stopped and the 300GB volume retained. This approved
attempt has ended; the commands below document the procedure, not authorization
for an immediate retry. Preserve the [v6 packet](drafts/rrd-candidate-v6/review_packet.md)
and prior failed runs. The owner has now approved the [v7 civic additions](drafts/rrd-candidate-v7/review_packet.md) for a fresh 10-query A and, only on success, 138-query B. V7 has not yet run.

## 0. Required checks

1. **Approval record.** The owner approved the two displayed v7 civic additions on 2026-11-01 for A10 then B138 only on A success, keeping the v6 prompt unchanged. Verify `drafts/rrd-candidate-v7/approval.json`, its bound file hashes, and the corresponding approved amendment in `configs/protocol.json`. The template alone is not approval. Missing or invalid approval must stop the pilot.
2. **Data transfer permission.** The research owner confirmed permission to upload the query and policy data to Runpod for this G1 pilot. This does not authorize other experiments or public release of working outputs.
3. **New RUN_ID.** Never reuse `rrd-pilot-20261029-v1`, `rrd-pilot-20261030-r8-v3`, `rrd-pilot-20261031-v5-r8-v1`, `rrd-pilot-20261101-v6-r8-v1` or `rrd-pilot-20261101-v6-build-v1`. Preserve successful A and BLOCKED B alike.

The completed attempt's resource approval covered one AP-JP-1 H100 SXM 80GB at no more than
$3.99/hour, the existing 300GB network volume and a 30GB container disk, with a
$40 task cap. The rule allowed restarting the task Pod or at most one new Pod
of that configuration if restart failed, with fresh capacity checks. It required
stopping before the cap or after completion/error and local output copy/hash
verification, while retaining the volume. The one-new-Pod fallback was used before the later
successful restart of the existing task Pod. This record does not authorize another
new Pod or 49,000-reference generation.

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
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v7-r10 MODE=replacements I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

Run (B) only if (A) exits 0. If (A) exits 3 or encounters another error, preserve its outputs and stop. Do not retry to obtain the expected route.

(B) Run the 138-query pilot: Teacher -> gate -> Student -> rrd-build.

```bash
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v7-build-v1 I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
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

Read this guide, `configs/gpu_runbook.md` section 3, and `drafts/rrd-candidate-v7/review_packet.md` first. Verify the committed approval and hashes; never invent approval. Execute the prescribed A-then-B sequence only. Expected routes are post-hoc diagnostics and must not enter model prompts. Validation/test inputs must not enter RRD construction. Preserve BLOCKED and error outputs without changing the research design. Report the ten declared routes, gate verdict, coverage for B only, recorded Teacher latency, sampled GPU memory, Student/build status, and result archive SHA-256. Report unavailable measurements as unavailable.
