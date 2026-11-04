# GPU runbook

Every command that needs a GPU, in execution order. Run from the repository root on one Linux NVIDIA host, in Bash, with a new run ID and new output paths for every attempt. Outputs under `outputs/`, `data/construction/`, `data/references/` and `artifacts/rrd/` are Git-ignored. Never overwrite or delete earlier runs.

## 1. Status and order of work

| Step | Section | Needs GPU | Needs human approval | Status |
|---|---|---|---|---|
| Optional one-command wrapper (not used for A-then-B) | 3a | yes | covered by the pilot approval; operator sets `I_APPROVE_RRD_PILOT=1` | scripted |
| Host setup | 2 | yes | no | scripted |
| RRD pilot (G1) | 3 | yes | recorded v8 and transport-continuation approval; original cumulative $40 cap | G1 technical checks pass; approved descriptions corrected, numerical values unchanged |
| SFT/RL smoke with interruption and resume | 6 | yes | bounded preparation resource authorization | five two-update source-H100 arms verified with 32 smoke references; destination acceptance remains |
| Train references (49,000 queries) | 5 | yes | **yes**: separate approval | after the real bank, bounded smoke and offline host acceptance |
| Campaign B2-1, B2-2, B3, B3p, B4, B4_no_dynamic | 7 | yes | **yes**: campaign resource authorization | frozen in `configs/protocol.json` |
| Baselines B0, B1, B5 and final test | 8 | yes | **yes**: final-test evaluation | test sealed until all selection records exist |
| Tables and figures | 9 | no | no | scripted |

**Latest downstream execution:** the [revised-bank development run](../results/public/rrd-v8-development-resume-20261104/README.md)
has completed all 1,000 Teacher validation predictions and 32 train-only smoke
references. Five real two-update SFT/RL interruption/resume smokes and their independent
checkpoint/optimizer/reward audits passed. Fixed-checkpoint validation also completed
all 1,000 inputs after preserving 853 interrupted predictions and generating only
147 missing ones. Its raw archive and all checkpoint payloads were verified locally.
This completes bounded source-host preparation, not destination acceptance or
scientific validation. The owner
authorized implementation fixes and raised the cumulative preparation cap to $60;
49,000-reference generation, the campaign and final-test evaluation remain excluded.

**Inherited G1 execution (2026-11-04 Asia/Seoul):** the
[bounded continuation](../results/public/rrd-v8-batch-20261104/README.md) completed
with exit 0 after 261 server tests and reuse of 138 Teacher/548 Student records.
The input gate passed 10/10 routes and 14/14 categories. All 52 new responses and
their schema identities obeyed the configured limits; seven criteria were retained.
Search stopped at the configured 16-rejection cap with 12 queued candidates.

All 460 exported members and 548 score rows were checked. Covariance and weights
were reproduced; maximum weight is 0.209442 and the top-three sum 0.542411, without
adjustments. The [approved description revision](../results/public/rrd-v8-description-20261104/README.md)
resolved all three wording findings locally. Scores, weighted totals and weights
remain unchanged. The original bank and model filter decisions are preserved.
G1 technical checks pass; this is not scientific validity or campaign permission.

Verify and use the new bank for subsequent authorized preparation:

```bash
python scripts/revise_rrd_descriptions.py --verify artifacts/rrd/releases/rrd-v8-description-v1
export RRD_BANK=artifacts/rrd/releases/rrd-v8-description-v1/rubric_bank.json
```

The revised hash must be used in future reference/cache identities. Do not retag
old reference records or lock files as though generated with this new bank.

The US-NE-1 Pod and temporary disk were deleted after that G1 export; Japanese
300GB storage was retained. Conservative cumulative usage was $34.98 of $40 at
that cleanup, when the guard was paused. That attempt did not run validation or
learning; it is distinct from the later downstream run linked above. Retained
storage continues to accrue cost. Every new attempt needs an unused output path
and must respect the cumulative budget, not reset it.
See [pilot operations](../RUNPOD_PILOT.md#0-required-checks) and
[offline handoff](closed_network_handoff.md).

Historical progression follows; these earlier failures remain unchanged.

The [v4 A run](../results/public/rrd-v4-a-20261030/README.md) verified startup,
returned 5/8 expected routes and stopped with exit 3; B was not run. Its sampled
maximum was 77,897 MiB with a configured 131,072-token context and approximately
11.8k-token requests, not a capacity test at the full context. The approved
[v5 A run](../results/public/rrd-v5-a-20261031/README.md) also stopped with exit 3:
7/8 routes matched, with the public-domain allow input assigned `none` instead of
the required IP category. B did not run. The approved [v6 A](../results/public/rrd-v6-a-20261101/README.md) passed, but [v6 B](../results/public/rrd-v6-b-20261101/README.md) stopped at 13/14 categories (civic absent), before Student or bank build. No retry is authorized by that failure. Prepare only 32 training smoke references after
a real bank exists; defer section 5's 49,000 references to the closed-network H100.
See [offline transfer](closed_network_handoff.md) for additional prerequisites.

### Preserved earlier downstream attempt: stopped before inference

The [development attempt](../results/public/rrd-v8-development-20261104/README.md)
passed 263 server tests (one skip) and stopped with exit 2 at section 4a's first
budget check. All 1,000 prompts measured 27,263--27,299 tokens; the checker
incorrectly used local-model defaults 16,384/1,024 instead of service context
131,072 and completion 8,192. No Teacher startup, prediction, reference or training
update followed. The new Pod is stopped; cumulative conservative usage was $35.85
at stop verification. The retained volume still accrues cost.

The owner subsequently authorized implementation fixes and resumption, increasing
the cumulative preparation cap to $60. The checker now requires an explicit
service profile, verifies tokenizer identity, and reserves the configured completion
within the served context. Seven synthetic-token regressions cover this correction;
they do not establish real inference or GPU capacity. Only budget-check commands
receive `--service-profile`; `policy-rlaif infer --service <path>` is unchanged.
The original [unapplied proposal](../results/public/rrd-v8-development-20261104/proposed_prompt_budget_alignment.patch)
remains historical and must not be applied wholesale. Do not truncate policy text
or enlarge local Student training budgets. Preserve failed attempts and use fresh
paths when resuming; the current workflow still excludes 49,000 references and the
campaign. The $60 cap requires result preservation and resource stopping before
exhaustion even if preparation is incomplete.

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

The first v5 setup attempt stopped because an operator wrapper exported client
`PYTHONPATH` into the serving environment's dependency check. Both environments
pass `pip check` in isolation; do not downgrade packages or bypass the check.
[Preserved evidence](../results/public/rrd-v5-setup-20261031/README.md) records that
failure. The authorized continuation removed the shared variable from operator
wrappers; setup then passed all 226 server tests without changing dependency pins.
Keep serving and client environments isolated; do not export client `PYTHONPATH`
globally across both. The later A result is BLOCKED for a semantic category mismatch.

## 3. RRD pilot (G1)

The [v8 packet](../drafts/rrd-candidate-v8/review_packet.md) and
[approval](../drafts/rrd-candidate-v8/approval.json) preserve v7 input bytes and
declare exact exceptions: ordinary civic allow requires none; public-domain
classroom allow requires educational; non-allow routes require none. Approval
binds gate/materializer source as well as inputs, Teacher and shared prompt.
Every decision/category/clause, bank coverage/filtering/weighting check and
`max_weight=null` remains. Expected exceptions never enter inference prompts.
The following commands apply only to fresh v8 A10, then B138 on A success.
Preserve v7 as BLOCKED. Stop on failure and at the existing G1 weight-review
boundary. The requested downstream scope includes validation and 32-reference
learning/resume after G1; it excludes 49,000 references, campaign and final test.

```bash
python scripts/build_rrd_pilot_inputs.py --check-only
# Continue only for approved_for_pilot and zero conflicts. Use new IDs and tmux.
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v8-r10 MODE=replacements I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
# Run the following only if the preceding A returned exit 0; otherwise preserve and stop.
RUN_ID=rrd-pilot-$(date -u +%Y%m%d)-v8-build I_APPROVE_RRD_PILOT=1 bash scripts/gpu/run_pilot.sh
```

`I_APPROVE_RRD_PILOT=1` is the operator's confirmation that real model calls may start on this host; without it the script exits before doing anything. It keeps at most one server alive and stops it on exit, including Ctrl-C.

| Stage | What happens | Model calls |
|---|---|---|
| `inputs` | `build_rrd_pilot_inputs.py` (identifier-only checks of IDs, normalized text, token bags, families, known source-parent hashes and parent-derived family prefixes against train/validation/test, plus pool self-consistency), runtime service copies, `preflight.py --require-ready` | none |
| `budget` | tokenizer-only construction prompt budget at `SAMPLES_PER_QUERY` responses | none |
| `teacher` | serve the fixed Teacher (FP8 weights, bf16 KV, `--max-model-len 131072`), `record_teacher_server.py`, `rrd-prepare --stage teacher` | 10 judgments for A; 138 for B; plus declared second passes |
| `gate` | `diagnose_rrd_pilot.py`: all 10 declared rows must match decision/category/clause and exact exception expectations **and** B references must cover all 14 categories (A omits coverage); no tolerance, override or resampling | none |
| `student` | serve `Qwen/Qwen3.5-4B` (bf16), `rrd-prepare --stage student --resume` | 4 responses per accepted reference |
| `build` | restart the Teacher, record a **new** identity, `rrd-build` with `configs/rrd/default.json` | at most 200 logical calls |

Options (full list at the top of `run_pilot.sh`):

- `STOP_AFTER=inputs|budget|teacher|gate|student|build` stops after the named stage.
- `MODE=replacements` runs the Teacher on the 10 declared rows only, then stops after the gate (fewest calls; cannot reach `rrd-build`). It does not bypass amendment identity or lineage validation.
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
- **Interrupted:** preserve and report the error under the approved A-then-B stop rule. The launcher supports `RESUME=1`, but that capability does not authorize resuming a failed attempt or repeating a blocked gate.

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
| 2 check-only | `build_rrd_pilot_inputs.py --check-only` must report `approved_for_pilot`, 0 conflicts, 8 replacements and 138 build-pool rows | `refused` (2) |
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

### 4a. Shared-validation reassessment before large reference generation

After the existing G1 decision permits downstream preparation, reassess the approved
shared prompt on all 1,000 validation inputs using the frozen bank intended for
training-reference generation. A matching source-host execution is recorded in the
[revised-bank development report](../results/public/rrd-v8-development-resume-20261104/README.md);
commands below still require fresh paths and host verification when repeated. They introduce no pass threshold or Teacher
qualification approval. Keep final test sealed and do not feed validation outputs
into RRD construction, training references or gradient updates.

Use the live Teacher profile and newly recorded identity from section 4. Set
`bank` to the complete real bank and use a fresh output directory. Inference receives
only unlabeled queries; the separate scoring command reads validation Gold.

```bash
: "${run:?Set run to the live Teacher service directory from section 4}"
: "${bank:?Set bank to the complete frozen rubric_bank.json}"
policy=constitution/community_guidelines/policy.json
taxonomy=constitution/community_guidelines/taxonomy.json
validation_run=outputs/teacher-validation-v8-v1
test ! -e "$validation_run" || exit 2
mkdir -p "$validation_run"
python scripts/validate_gold.py --split validation --require-complete
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --service-profile configs/models/teacher_service.json --rubrics "$bank" \
  --queries data/queries/validation/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out "$validation_run/budget.json"
policy-rlaif infer --kind teacher --service "$run/teacher-service.json" --rubrics "$bank" \
  --queries data/queries/validation/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out "$validation_run/predictions.jsonl"
policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl \
  --predictions "$validation_run/predictions.jsonl" --constitution "$policy" --taxonomy "$taxonomy" --out "$validation_run/score.json"
```

Preserve the 1,000 prediction records, raw attempts, repair audits, service identity,
prompt/source version, policy/Gold/bank hashes, scores, timings and token counts.
Report strict and recovered validity, decision/category scores, Gold-block recall,
second-pass behavior and every unresolved output without dropping invalid cases.
These are shared-development results (`independent_final_evaluation=false`). A
different bank and prompt from historical R3 define a changed condition; do not
attribute a score difference solely to the prompt. Record any subsequent scientific
decision explicitly rather than tuning against final test.

## 5. Train references from the frozen bank

**Requires separate approval** (49,000 Teacher judgments plus second passes). Use the
approved description revision bound to the preserved complete construction, not
the original bank with the three unresolved descriptions. Validation and test never
enter this step. This section has not been executed for 49,000 queries.

```bash
policy=constitution/community_guidelines/policy.json; taxonomy=constitution/community_guidelines/taxonomy.json
: "${RRD_BANK:?Set RRD_BANK to the verified effective revised bank}"
bank="$RRD_BANK"
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --service-profile configs/models/teacher_service.json --rubrics "$bank" \
  --queries data/queries/rl/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" --out outputs/teacher-refs-v1/budget.json
policy-rlaif reference-generate --queries data/queries/rl/queries.jsonl --constitution "$policy" --taxonomy "$taxonomy" \
  --rubrics "$bank" --teacher outputs/teacher-refs-v1/teacher-service.json --out data/references/train-v1
```

Expected outputs are `references.jsonl`, `hard_cases.jsonl`, `model_calls.jsonl` and `reference_manifest.json`, with consistent Teacher, constitution and bank hashes. The command refuses overlap with construction IDs, families or text. Hard cases are kept, not dropped. An interrupted run reuses its request cache (`data/references/.model-cache/`) when restarted into a new empty directory. Stop the Teacher before training to free GPU memory.

The current reference-generation loop is sequential. The validation service's
concurrency-four throughput is not an estimate for this command. Reconcile every
input into an accepted reference or preserved hard case; never substitute held-out
queries to reach a count. Before campaign materialization, check every accepted
reference's serialized answer against the unchanged Student completion cap. This
CPU/tokenizer check does not load model weights or alter answers:

```bash
export REFERENCE_JSONL=data/references/train-v1/references.jsonl
python - <<'PY'
import os
from pathlib import Path
from transformers import AutoTokenizer
from policy_rlaif.io import read_json
from policy_rlaif.schemas import AIReference, ExperimentConfig
config = ExperimentConfig.model_validate(read_json(Path('configs/experiments/B2_sft.json')))
tokenizer = AutoTokenizer.from_pretrained(config.model, revision=config.model_revision, trust_remote_code=False)
assert tokenizer.eos_token_id is not None
count = maximum = overflows = 0
with Path(os.environ['REFERENCE_JSONL']).open(encoding='utf-8') as source:
    for line in source:
        reference = AIReference.model_validate_json(line)
        assert reference.query.split == 'train'
        # This is the exact target serialization used by the SFT runtime, including EOS.
        length = len(tokenizer.encode(reference.output.model_dump_json(), add_special_tokens=False)) + 1
        count += 1
        maximum = max(maximum, length)
        overflows += length > config.max_completion_length
print({'references': count, 'maximum_completion_tokens': maximum, 'overflows': overflows})
assert count and not overflows, 'Preserve the release; investigate overflow without truncating answers'
PY
```

Run the Student prompt-budget check over the full training input snapshot as well.
The 32-reference smoke cannot establish completion lengths for future answers.

## 6. Training smoke: SFT and RL with interruption and resume

Two-update copies of the real arms, on 32 references, test backward, checkpointing and resume before the campaign. They may run before section 5 using the bounded reference subset in the [closed-network handoff](closed_network_handoff.md). Do not shorten `max_steps` to simulate resume.

Reuse the verified 32-reference release when transferring this preparation to a
new host. Set `SMOKE_REFERENCE_JSONL` to its extracted `references.jsonl`; preserve
the accompanying manifest and integrity report. The loader still checks the
reference, policy, bank and model identities. These commands start fresh bounded
acceptance runs; archived checkpoints retain their original source locks.

```bash
set -euo pipefail
python scripts/preflight.py --stage sft --require-ready
: "${SMOKE_REFERENCE_JSONL:?Set the path to the verified 32-reference smoke release}"
export SMOKE_REFERENCE_JSONL
smoke=outputs/train-smoke-v1
test ! -e "$smoke"
mkdir -p "$smoke"
python - <<'PY'
import os, random
from pathlib import Path
from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
smoke = Path('outputs/train-smoke-v1')
rows = read_jsonl(Path(os.environ['SMOKE_REFERENCE_JSONL']))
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
