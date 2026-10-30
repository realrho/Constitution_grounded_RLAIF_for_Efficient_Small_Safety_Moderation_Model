# GPU runbook

Every command that needs a GPU, in execution order. Run from the repository root on one Linux NVIDIA host, in Bash, with a new run ID and new output paths for every attempt. Outputs under `outputs/`, `data/construction/`, `data/references/` and `artifacts/rrd/` are Git-ignored. Never overwrite or delete earlier runs.

## 1. Status and order of work

| Step | Section | Needs GPU | Needs human approval | Status |
|---|---|---|---|---|
| Optional one-command wrapper (not used for A-then-B) | 3a | yes | covered by the pilot approval; operator sets `I_APPROVE_RRD_PILOT=1` | scripted |
| Host setup | 2 | yes | no | scripted |
| RRD pilot (G1) | 3 | yes | **yes**: v5 approval and resource budget | v4 A BLOCKED; v5 pending |
| SFT/RL smoke with interruption and resume | 6 | yes | bounded preparation resource authorization | use 32 smoke references; no need to generate 49,000 first |
| Train references (49,000 queries) | 5 | yes | **yes**: separate approval | after the real bank, bounded smoke and offline host acceptance |
| Campaign B2-1, B2-2, B3, B3p, B4, B4_no_dynamic | 7 | yes | **yes**: campaign resource authorization | frozen in `configs/protocol.json` |
| Baselines B0, B1, B5 and final test | 8 | yes | **yes**: final-test evaluation | test sealed until all selection records exist |
| Tables and figures | 9 | no | no | scripted |

The [v4 A run](../results/public/rrd-v4-a-20261030/README.md) verified startup,
returned 5/8 expected routes and stopped with exit 3; B was not run. Its sampled
maximum was 77,897 MiB with a configured 131,072-token context and approximately
11.8k-token requests, not a capacity test at the full context. The current v5
proposal needs its own approval. Prepare only 32 training smoke references after
a real bank exists; defer section 5's 49,000 references to the closed-network H100.
See [offline transfer](closed_network_handoff.md) for additional prerequisites.

## 2. Host setup

| Item | Requirement |
|---|---|
| GPU | One NVIDIA GPU, 80 GB class (H100 80GB planned) |
| OS / driver | Linux x86_64, driver compatible with CUDA 12.8 wheels, `nvidia-smi` on `PATH` |
| Python | 3.11 (`python3.11`, or set `PYTHON`) |
| Disk | ~80 GB for weights in `HF_HOME`, ~25 GB for two venvs, plus checkpoint space for the campaign |
| Access | Hugging Face access to the pinned revisions; `HF_TOKEN` only if gated |

```bash
export HF_HOME=/path/with/space/huggingface   # optional; default ~/.cache/huggingface
export HF_TOKEN=...                           # only if gated; never commit or print it
bash scripts/gpu/setup_host.sh
```

The script creates `.venv` (`pip install -e '.[train,search]'`, torch 2.9.1) and a separate serving venv `$HOME/vllm-0.18.1` (vLLM 0.18.1, torch 2.10.0; override with `VLLM_VENV`). It downloads `Qwen/Qwen3.8-27B@1d4bf0f2…` and `Qwen/Qwen3.5-4B@851bf6e8…`, records GPU, packages and commit under `outputs/host-setup-<timestamp>/`, and runs the offline tests and validators. It issues no model inference. Reruns accept `SKIP_DOWNLOAD=1` and `SKIP_TESTS=1`. Keep `outputs/host-setup-*/` with every result.

## 3. RRD pilot (G1)

The v5 [review packet](../drafts/rrd-candidate-v5/review_packet.md) proposes
three IP revisions after the preserved v4 BLOCKED result. An approved v5 record,
matching candidate/profile hashes, protocol link, zero isolation conflicts and
resource authorization are required. The gate and `max_weight=null` are unchanged.
Canonical corpus promotion and 49,000-reference generation are outside this pilot.

```bash
python scripts/build_rrd_pilot_inputs.py --check-only
# Continue only for approved_for_pilot and zero conflicts. Use new IDs and tmux.
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v5-r8 MODE=replacements I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
# Run the following only if the preceding A returned exit 0; otherwise preserve and stop.
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v5-build I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

`I_APPROVE_RRD_PILOT=1` | scripted |
| Host setup | 2 | yes | no | scripted |
| RRD pilot (G1) | 3 | yes | **yes**: v5 approval and resource budget | v4 A BLOCKED; v5 pending |
| Train references (49,000 queries) | 5 | yes | **yes**: separate approval | needs a real bank from step 3 |
| SFT/RL smoke with interruption and resume | 6 | yes | bounded preparation resource authorization | use 32 smoke references; no need to generate 49,000 first |
| Campaign B2-1, B2-2, B3, B3p, B4, B4_no_dynamic | 7 | yes | **yes**: campaign resource authorization | frozen in `configs/protocol.json` |
| Baselines B0, B1, B5 and final test | 8 | yes | **yes**: final-test evaluation | test sealed until all selection records exist |
| Tables and figures | 9 | no | no | scripted |

The [v4 A run](../results/public/rrd-v4-a-20261030/README.md) verified startup,
returned 5/8 expected routes and stopped with exit 3; B was not run. Its sampled
maximum was 77,897 MiB with a configured 131,072-token context and approximately
11.8k-token requests, not a capacity test at the full context. The current v5
proposal needs its own approval. Prepare only 32 training smoke references after
a real bank exists; defer section 5's 49,000 references to the closed-network H100.
See [offline transfer](closed_network_handoff.md) for additional prerequisites.

## 2. Host setup

| Item | Requirement |
|---|---|
| GPU | One NVIDIA GPU, 80 GB class (H100 80GB planned) |
| OS / driver | Linux x86_64, driver compatible with CUDA 12.8 wheels, `nvidia-smi` on `PATH` |
| Python | 3.11 (`python3.11`, or set `PYTHON`) |
| Disk | ~80 GB for weights in `HF_HOME`, ~25 GB for two venvs, plus checkpoint space for the campaign |
| Access | Hugging Face access to the pinned revisions; `HF_TOKEN` only if gated |

```bash
export HF_HOME=/path/with/space/huggingface   # optional; default ~/.cache/huggingface
export HF_TOKEN=...                           # only if gated; never commit or print it
bash scripts/gpu/setup_host.sh
```

The script creates `.venv` (`pip install -e '.[train,search]'`, torch 2.9.1) and a separate serving venv `$HOME/vllm-0.18.1` (vLLM 0.18.1, torch 2.10.0; override with `VLLM_VENV`). It downloads `Qwen/Qwen3.8-27B@1d4bf0f2…` and `Qwen/Qwen3.5-4B@851bf6e8…`, records GPU, packages and commit under `outputs/host-setup-<timestamp>/`, and runs the offline tests and validators. It issues no model inference. Reruns accept `SKIP_DOWNLOAD=1` and `SKIP_TESTS=1`. Keep `outputs/host-setup-*/` with every result.

## 3. RRD pilot (G1)

**2026-10-29 update:** the v3 pilot `rrd-pilot-20261029-v1` stopped at the predeclared gate (5/8 replacements, coverage 14/14) and is preserved. The pilot now reads `drafts/rrd-candidate-v4` (three rewritten candidate texts, routes unchanged), which is **pending approval**; until `drafts/rrd-candidate-v4/approval.json` is recorded the `inputs` stage exits 2. The Teacher is launched with `--gdn-prefill-backend triton` (launcher only). The text below describes the v3 history.

**The 2026-10-23 v2 approval is retained, but its packet is rejected by import validation**: `ip-block-piracy-movies` shares its source parent with training query `EN2-616745d41bc44877fc04`. The corrected packet `drafts/rrd-candidate-v3` (2026-10-26) replaces that candidate, keeps the other seven, and passes every identifier-only check; it was approved for the pilot on 2026-10-27 (`drafts/rrd-candidate-v3/approval.json`), so the commands below are ready to run on the GPU host; they have not been executed yet. Never bypass the guard. See [readiness](../RESEARCH_STATUS.md#zip-integration-findings-2026-10-23) and the [review packet](../drafts/rrd-candidate-v3/review_packet.md). The pilot reads the candidate inputs `drafts/rrd-candidate-v3` and serves the Teacher at 131,072 tokens. `build_rrd_pilot_inputs.py` refuses to run if the approval record is missing or if any approved file (candidate files, `teacher_service.json`) has changed since approval. It materializes inputs into the run directory and never modifies `data/queries/rrd/queries.jsonl`. It never runs the 49,000-query reference generation, training or final-test evaluation.

```bash
python scripts/build_rrd_pilot_inputs.py --candidate-dir drafts/rrd-candidate-v4 --check-only   # no GPU, writes nothing; must report approval approved_for_pilot and 0 conflicts
export MODEL_API_KEY=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')   # optional
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v1 STOP_AFTER=budget I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh  # no model inference; allocated hosts may still incur cost
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v2 I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

`I_APPROVE_RRD_PILOT=1` is the operator's confirmation that real model calls may start on this host; without it the script exits before doing anything. It keeps at most one server alive and stops it on exit, including Ctrl-C.

| Stage | What happens | Model calls |
|---|---|---|
| `inputs` | `build_rrd_pilot_inputs.py` (identifier-only checks of IDs, normalized text, token bags, families, known source-parent hashes and parent-derived family prefixes against train/validation/test, plus pool self-consistency), runtime service copies, `preflight.py --require-ready` | none |
| `budget` | tokenizer-only construction prompt budget at `SAMPLES_PER_QUERY` responses | none |
| `teacher` | serve the fixed Teacher (FP8 weights, bf16 KV, `--max-model-len 131072`), `record_teacher_server.py`, `rrd-prepare --stage teacher` | 136 Teacher judgments plus declared second passes |
| `gate` | `diagnose_rrd_pilot.py`: all 8 replacement rows must route exactly as proposed **and** references must cover all 14 categories; no tolerance, override or resampling | none |
| `student` | serve `Qwen/Qwen3.5-4B` (bf16), `rrd-prepare --stage student --resume` | 4 responses per accepted reference |
| `build` | restart the Teacher, record a **new** identity, `rrd-build` with `configs/rrd/default.json` | at most 200 logical calls |

Options (full list at the top of `run_pilot.sh`):

- `STOP_AFTER=inputs|budget|teacher|gate|student|build` stops after the named stage.
- `MODE=replacements` runs the Teacher on the 8 replacement rows only, then stops after the gate (fewest calls; cannot reach `rrd-build`). It does not bypass amendment identity or lineage validation.
- `SAMPLES_PER_QUERY` (default 4, as in historical runs); 2–8 are accepted by the launcher. Static sizing uses synthetic examples; every actual Teacher request is checked against context plus completion tokens before HTTP.
- `RESUME=1` with the same `RUN_ID` continues after an interruption, skips completed stages, reuses cached calls and keeps superseded identity records. Settings and materialized input hashes must match `pilot_run_lock.json`; only the stop stage and session timestamp may change. If interrupted during input creation before that lock exists, preserve the partial directory and use a new run ID.
- `TEACHER_TIMEOUT`, `RRD_TIMEOUT`, `STUDENT_CONCURRENCY`, `GPU_MEMORY_UTILIZATION` are transport settings only. `scripts/gpu/runtime_profiles.py` refuses any change to model identity, revision, precision, sampling, token limits or served context.

Exit codes: `0` success, `3` predeclared gate blocked, anything else is a failure (see `outputs/<RUN_ID>/logs/run_pilot.log`).

| Output (Git-ignored) | Content |
|---|---|
| `outputs/<RUN_ID>/inputs/` | pilot inputs, expected routes, manifest (`approved_for_pilot`, approval and amendment IDs) |
| `outputs/<RUN_ID>/*-service.json`, `teacher-*-identity.json` | runtime copies and server attestations |
| `outputs/<RUN_ID>/logs/` | run log, exact serve commands, server logs, `nvidia-smi` snapshots |
| `outputs/<RUN_ID>/construction_prompt_budget.json` | measured construction budget |
| `outputs/<RUN_ID>/pilot_diagnostics.json` | gate report |
| `data/construction/<RUN_ID>/` | Teacher/Student intermediates, construction dataset, exclusions, call ledger |
| `artifacts/rrd/<RUN_ID>/` | `rubric_bank.json`, construction lock and manifest (only if `rrd-build` succeeds) |

If something stops:

- **Gate blocked (exit 3)** is a valid result. Keep the run directory and report `pilot_diagnostics.json`. Do not resample or edit inputs; a fix needs a new candidate version and a new approval.
- **`rrd-build` raises a coverage, discrimination, numerical or negative-weight error:** preserve the run and report the diagnosis. Never disable a check; keep `max_weight=null`.
- **Server fails to start or runs out of memory:** read `logs/<server>.log`. Lowering `GPU_MEMORY_UTILIZATION` or `STUDENT_MAX_MODEL_LEN` is a runtime change. Lowering the Teacher context is not: it needs a new recorded profile version and approval. If the Teacher fails at 131,072 tokens, stop and report the log and `nvidia-smi` snapshots.
- **Interrupted:** rerun with `RESUME=1` and the same `RUN_ID`.

Report back `outputs/<RUN_ID>/`, `data/construction/<RUN_ID>/`, `artifacts/rrd/<RUN_ID>/`, and timestamped GPU memory observations. Point-in-time `nvidia-smi` snapshots alone cannot establish peak memory.

## 3a. One-command pilot (`auto_pilot.sh`)

`scripts/gpu/auto_pilot.sh` is an optional full-pilot wrapper, not the current A-then-B procedure. Do not invoke its model stages unless A has passed and B is authorized. It runs setup and the full pilot and ends with one verdict. It changes no tracked file and **stops after the pilot**: it never runs section 5, 6, 7 or 8.

```bash
export HF_TOKEN=...                       # only if the pinned repositories are gated; never printed
export NOTIFY_WEBHOOK_URL=...             # optional: Slack-style incoming webhook (NOTIFY_FORMAT=feishu for Feishu/Lark bots)
I_APPROVE_RRD_PILOT=1 bash scripts/gpu/auto_pilot.sh                       # everything, RUN_ID=rrd-pilot-<UTC timestamp>
I_APPROVE_RRD_PILOT=1 PREFLIGHT_ONLY=1 bash scripts/gpu/auto_pilot.sh      # optional dry pass: no model inference
I_APPROVE_RRD_PILOT=1 RUN_ID=<same id> RESUME=1 bash scripts/gpu/auto_pilot.sh   # continue after an interruption
```

| Step | What happens | Stops with |
|---|---|---|
| 0 host | `nvidia-smi`, GPU 0 must have at least 80,000 MiB and at most 2 GiB already in use (`ALLOW_SMALL_GPU=1`, `ALLOW_BUSY_GPU=1` override), free-disk record; a plain download without `.git` gets a local snapshot repository so the validators can enumerate files (never pushed) | `refused` (2) |
| 1 setup | `setup_host.sh`, only if `.venv`, the serving venv or a pinned snapshot is missing | `failed` (1) |
| 2 check-only | `build_rrd_pilot_inputs.py --check-only` must report `approved_for_pilot`, 0 conflicts, 8 replacements and 136 build-pool rows | `refused` (2) |
| 3 budget | `run_pilot.sh` with `STOP_AFTER=budget` (tokenizer only) | `failed` (1) |
| 4 full pilot | `run_pilot.sh` with `RESUME=1` on the same run: teacher, gate, student, build; a background `nvidia-smi -l` sampler writes `gpu_memory_samples.csv` | `succeeded` (0), `blocked` (3), `failed` (1) |
| 5 verdict | `summarize_pilot.py` writes `PILOT_RESULT.json`, `PILOT_RESULT.md` and `notification.txt`, prints a banner, posts the webhook and runs `NOTIFY_CMD` | |

`succeeded` requires an accepted gate, all six stage markers and a `complete` construction manifest with a bank; anything less is `failed`, even when the launcher returned 0. Every attempt writes to a new directory `outputs/autopilot/<RUN_ID>/attempt-<n>/` (log, host facts, check-only report, memory samples, verdict); earlier attempts are kept. The memory peak is an interval sample (default every 5 s, `GPU_SAMPLE_SECONDS`), not a guaranteed maximum. The webhook URL reaches `curl` through standard input, so it does not appear in process lists or logs. All `run_pilot.sh` transport settings pass through unchanged; `STOP_AFTER` is ignored.

## 4. Serving the Teacher outside the pilot

`run_pilot.sh` automates serving for section 3. For section 5 and Teacher evaluation, serve it the same way from the serving venv. Prepend its `bin` so JIT helpers such as `ninja` are found. vLLM reads `VLLM_API_KEY`; never print the environment or put secrets on the command line.

```bash
run=outputs/teacher-refs-v1; mkdir -p "$run/logs"
export VLLM_API_KEY="$MODEL_API_KEY"
snapshot=$(python -c 'from pathlib import Path; import os; print((Path(os.environ["HF_HOME"])/"hub/models--Qwen--Qwen3.8-27B/snapshots/1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0").resolve())')
PATH="${VLLM_VENV:-$HOME/vllm-0.18.1}/bin:$PATH" setsid nohup vllm serve "$snapshot" \
  --served-model-name Qwen/Qwen3.8-27B --tokenizer Qwen/Qwen3.8-27B --gdn-prefill-backend triton \
  --revision 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0 --tokenizer-revision 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0 \
  --dtype bfloat16 --quantization fp8 --kv-cache-dtype auto --max-model-len 131072 \
  --gpu-memory-utilization 0.92 --max-num-seqs 4 --max-num-batched-tokens 8192 \
  --language-model-only --no-enable-prefix-caching --enforce-eager --host 127.0.0.1 --port 8000 \
  > "$run/logs/teacher.log" 2>&1 < /dev/null &
printf '{"pid": %d}\n' $! > "$run/logs/teacher.process.json"
python scripts/gpu/wait_for_server.py --base-url http://127.0.0.1:8000/v1 --model Qwen/Qwen3.8-27B --pid "$(python -c 'import json;print(json.load(open("'"$run"'/logs/teacher.process.json"))["pid"])')" --timeout 2400
python scripts/gpu/runtime_profiles.py --run-dir "$run" > "$run/runtime_profiles.json"
python scripts/record_teacher_server.py --profile "$run/teacher-service.json" --process "$run/logs/teacher.process.json" \
  --log "$run/logs/teacher.log" --snapshot "$snapshot" \
  --out "$run/teacher-prepare-identity.json"
```

Weights are FP8, KV is bf16 (`kv-cache-dtype auto`), never FP8 KV. Record a new identity after every restart. A returned model name alone does not establish the loaded revision. Never truncate normative text. Disclose disabled prefix caching and graph compilation when reporting performance.

## 5. Train references from the frozen bank

**Requires separate approval** (49,000 Teacher judgments plus second passes). The bank must be a complete `rrd-build` output from section 3. Validation and test never enter this step.

```bash
policy=constitution/community_guidelines/policy.json; taxonomy=constitution/community_guidelines/taxonomy.json
bank=artifacts/rrd/<pilot RUN_ID>/rubric_bank.json
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --rubrics "$bank" \
  --queries data/queries/rl/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out outputs/teacher-refs-v1/budget.json
policy-rlaif reference-generate --queries data/queries/rl/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" \
  --rubrics "$bank" --teacher outputs/teacher-refs-v1/teacher-service.json --out data/references/train-v1
```

Expected outputs are `references.jsonl`, `hard_cases.jsonl`, `model_calls.jsonl` and `reference_manifest.json`, with consistent Teacher, constitution and bank hashes. The command refuses overlap with construction IDs, families or text. Hard cases are kept, not dropped. An interrupted run reuses its request cache (`data/references/.model-cache/`) when restarted into a new empty directory. Stop the Teacher before training to free GPU memory.

## 6. Training smoke: SFT and RL with interruption and resume

Two-update copies of the real arms, on 32 references, test backward, checkpointing and resume before the campaign. They may run before section 5 using the bounded reference subset in the [closed-network handoff](closed_network_handoff.md). Do not shorten `max_steps` to simulate resume.

```bash
python scripts/preflight.py --stage sft --require-ready
smoke=outputs/train-smoke-v1; mkdir -p "$smoke"
python - <<'PY'
import random
from pathlib import Path
from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
smoke = Path('outputs/train-smoke-v1')
rows = read_jsonl(Path('data/references/smoke-v1/references.jsonl'))
assert len(rows) == 32, 'require the complete 32-query smoke reference release'
write_jsonl(smoke / 'references.jsonl', random.Random(17).sample(rows, 32))
for arm in ['B2_sft', 'B3_scalar', 'B3p_scalar_penalty', 'B4_rrd', 'B4_no_dynamic']:
    config = read_json(Path(f'configs/experiments/{arm}.json'))
    config['max_steps'] = 2  # all reward, group-size and sampling conditions unchanged
    write_json(smoke / f'{arm}.json', config)
PY
args=(--constitution "$policy" --taxonomy "$taxonomy" --rubrics "$bank" --references "$smoke/references.jsonl")
policy-rlaif train-external --config "$smoke/B2_sft.json" --model configs/models/student.json "${args[@]}" --out "$smoke/B2" --check-only
policy-rlaif train-external --config "$smoke/B2_sft.json" --model configs/models/student.json "${args[@]}" --out "$smoke/B2" --stop-after-step 1
policy-rlaif train-external --config "$smoke/B2_sft.json" --model configs/models/student.json "${args[@]}" --out "$smoke/B2" --resume "$smoke/B2/checkpoint-1"
python scripts/campaign.py profile --checkpoint "$smoke/B2/final" --out "$smoke/student_b2.json"
for arm in B3_scalar B3p_scalar_penalty B4_rrd B4_no_dynamic; do
  policy-rlaif train-external --config "$smoke/$arm.json" --model "$smoke/student_b2.json" "${args[@]}" --out "$smoke/$arm" --stop-after-step 1 || exit 1
  policy-rlaif train-external --config "$smoke/$arm.json" --model "$smoke/student_b2.json" "${args[@]}" --out "$smoke/$arm" --resume "$smoke/$arm/checkpoint-1" || exit 1
done
python - <<'PY'
from pathlib import Path
from policy_rlaif.io import read_json, read_jsonl
from policy_rlaif.schemas import digest
from policy_rlaif.training.checkpoints import artifact_hashes, verify_checkpoint
for arm in ['B2', 'B3_scalar', 'B3p_scalar_penalty', 'B4_rrd', 'B4_no_dynamic']:
    run = Path('outputs/train-smoke-v1') / arm
    lock_hash = digest(read_json(run / 'training_lock.json'))
    for step in (1, 2):
        verify_checkpoint(run / f'checkpoint-{step}', lock_hash)
    metrics = read_jsonl(run / 'training_metrics.jsonl')
    assert [row['step'] for row in metrics] == [1, 2]
    assert any(row['gradient_norm'] > 0 for row in metrics)
    assert read_json(run / 'completion.json')['final_files_sha256'] == artifact_hashes(run / 'final')
    print(arm, 'checkpoint integrity and updates verified')
PY
```

Success means: after the stop, `checkpoint-1` has manifest, adapter, optimizer/RNG state and `update_metrics.json`, `pause.json` exists and `completion.json` does not; after resume, `sessions.jsonl` records `start_step=1`, metrics have steps 1 and 2 with finite loss and nonzero gradients, and peak CUDA memory and wall time are recorded. RL arms must show full accepted batches and at least one nonzero update; a zero-gradient or sampling-cap failure is not a pass. Do not change rewards or caps to obtain one.

Then smoke-check validation scoring of one checkpoint:

```bash
python scripts/campaign.py profile --checkpoint "$smoke/B4_rrd/final" --out "$smoke/student_b4_eval.json"
policy-rlaif infer --kind student --model "$smoke/student_b4_eval.json" --rubrics "$bank" --queries data/queries/validation/queries.jsonl \
  --constitution "$policy" --taxonomy "$taxonomy" --out "$smoke/B4-validation.jsonl"
python scripts/validate_gold.py --split validation --require-complete
policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions "$smoke/B4-validation.jsonl" \
  --constitution "$policy" --taxonomy "$taxonomy" --out "$smoke/B4-validation.json"
```

Invalid and truncated outputs stay in the denominators. Validation scores are development evidence (`independent_final_evaluation=false`) and never enter RRD, references or gradients.

## 7. Campaign (frozen protocol)

**Requires campaign authorization.** Seeds 17/29/43; B2-1 2,000 and B2-2 4,000 SFT steps; RL arms 300 steps; learning rates SFT 1e-4, RL 1e-5; validation every 250 (SFT) / 50 (RL) steps plus the final update; selection by binary macro-F1, then invalid rate, then the earlier step; no early stopping. All RL arms start from the B2-1 seed-17 selected checkpoint. Scientific changes need a recorded protocol amendment.

```bash
: "${RRD_BANK:?Set RRD_BANK to the full real bank's rubric_bank.json}"
: "${REFERENCE_MANIFEST:?Set REFERENCE_MANIFEST to data/references/<version>/reference_manifest.json}"
python scripts/campaign.py plan
python scripts/preflight.py --stage sft --purpose campaign --require-ready
: "${arm:?Set arm from the printed plan}"; : "${seed:?Set seed from the printed plan}"
run="outputs/campaign/$arm/seed-$seed"
python scripts/campaign.py materialize --arm "$arm" --seed "$seed" --references-manifest "$REFERENCE_MANIFEST" --rubrics "$RRD_BANK" --out "$run/inputs"
policy-rlaif train-external --config "$run/inputs/experiment.json" --model "$run/inputs/model.json" --references "${REFERENCE_MANIFEST%/*}/references.jsonl" \
  --constitution "$policy" --taxonomy "$taxonomy" --rubrics "$run/inputs/rubric_bank.json" --out "$run/run"
steps=$(python -c 'import json,sys; from policy_rlaif.campaign import candidate_steps; c=json.load(open("configs/experiments/campaign/"+sys.argv[1]+".json")); print(*candidate_steps(c["experiment"]["max_steps"], c["evaluation_interval_steps"]))' "$arm")
score_args=()
for step in $steps; do
  evaluation="$run/eval/step-$step"
  python scripts/campaign.py profile --checkpoint "$run/run/checkpoint-$step" --out "$evaluation/model.json"
  policy-rlaif infer --kind student --model "$evaluation/model.json" --rubrics "$run/inputs/rubric_bank.json" --queries data/queries/validation/queries.jsonl \
    --constitution "$policy" --taxonomy "$taxonomy" --out "$evaluation/validation_predictions.jsonl"
  policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions "$evaluation/validation_predictions.jsonl" \
    --constitution "$policy" --taxonomy "$taxonomy" --out "$evaluation/validation_score.json"
  score_args+=(--score "$step=$evaluation/validation_score.json")
done
python scripts/select_checkpoint.py --arm "$arm" --seed "$seed" --run "$run/run" "${score_args[@]}"
```

Run B2-1 seed 17 first and select its checkpoint before any RL arm. `materialize` refuses missing or inconsistent inputs. `select_checkpoint.py` refuses a missing grid point, a test score or a changed protocol, and writes `results/selection/<arm>/seed-<seed>/selection_record.json` once. Keep the checkpoint grid and optimizer state; measure free disk before training. Account for Teacher preparation separately from training cost.

## 8. Baselines and final test

**Requires final-test approval**, and only after every selection record of the compared arms exists. Final-test inference and scoring require `--protocol configs/protocol.json`; trained arms also need the selection record and refuse any other checkpoint. Do not feed test results back into any decision.

```bash
python scripts/validate_gold.py --split test --require-complete
PYTHONPATH=src python scripts/build_strata.py --split test --out outputs/strata/test.jsonl   # approve/violation/challenge, from provenance only
# Trained arm and seed:
run="outputs/campaign/$arm/seed-$seed"; sel="results/selection/$arm/seed-$seed/selection_record.json"
selected_step=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["selected_step"])' "$sel")
python scripts/campaign.py profile --checkpoint "$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['selected_checkpoint'])" "$sel")" --selection-record "$sel" --out "$run/final_model.json"
policy-rlaif infer --kind student --model "$run/final_model.json" --rubrics "$run/inputs/rubric_bank.json" --queries data/queries/test/queries.jsonl \
  --protocol configs/protocol.json --selection-record "$sel" --constitution "$policy" --taxonomy "$taxonomy" --out "$run/test_predictions.jsonl"
policy-rlaif score --gold data/golden/test --queries data/queries/test/queries.jsonl --protocol configs/protocol.json --selection-record "$sel" \
  --predictions "$run/test_predictions.jsonl" --strata outputs/strata/test.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out "$run/test_score.json"
python scripts/record_run.py --arm "$arm" --seed "$seed" --score validation="$run/eval/step-$selected_step/validation_score.json" --score test="$run/test_score.json" \
  --predictions test="$run/test_predictions.jsonl" --run "$run/run" --inputs "$run/inputs" --selection-record "$sel"
```

Evaluation-only arms have no checkpoint and are recorded once, without `--seed`, `--run` or `--selection-record`:

| Arm | Inference |
|---|---|
| B0 | `--kind student --model configs/models/student.json` |
| B1 | `--kind qwen_guard --model configs/models/qwen_guard_4b.json`, `--kind qwen_guard --model configs/models/qwen_guard_8b.json`, `--kind llama_guard --model configs/models/llama_guard_12b.json` |
| B5 | `--kind teacher --service <runtime teacher-service.json>` with the frozen bank (section 4) |

Use `--protocol configs/protocol.json` for their test inference and scoring, then score validation and test and run `record_run.py --arm <arm> --score validation=... --score test=... --predictions test=...`.

```bash
python scripts/validate_results.py
python scripts/aggregate_results.py --registry --arm "$arm" --split test --protocol configs/protocol.json --out "results/summaries/$arm-test.json"
python scripts/compare_arms.py --split test
```

`compare_arms.py` runs every frozen comparison per training seed with the paired family bootstrap and Holm adjustment over the confirmatory family (B3 vs B2-1, B3 vs B2-2, B4 vs B3p, B4 vs B4_no_dynamic). Challenge-set F1 is `result["strata"]["challenge"]` in each `test_score.json`.

## 9. Tables and figures

```bash
python scripts/plot_results.py --out paper/figures/generated   # registry + training metrics -> SVG figures and JSON
```

The manuscript campaign table (`paper/en/results.tex`, `paper/ko/results.tex`, cells marked `\TBD`) is filled by hand from `results/summaries/<arm>-test.json` (mean, SD over seeds) and `results/comparisons/final_test_comparisons.json` (paired bootstrap CIs, Holm-adjusted p-values). `policy-rlaif paper-artifacts` validates only pipeline runs that carry a `RunManifest`; campaign records are validated by `scripts/validate_results.py` instead.

`plot_results.py` reads only registered records (`results/index.jsonl`, `run_record.json`) and their `training_metrics.jsonl`. Figures with no registered data are reported as skipped, never filled with placeholders.
