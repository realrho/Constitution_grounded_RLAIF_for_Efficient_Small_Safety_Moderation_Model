# External server handoff

**Execution is tracked in [the readiness report](../RESEARCH_STATUS.md). Commands remain not executed unless the report identifies a matching run.** They define an engineering smoke test, not a training campaign or scientific validation. Run in Bash from the repository root on the intended Linux GPU host, using new output paths. See [setup](README.md) and [readiness](../RESEARCH_STATUS.md).

## 1. Complete prerequisites

| Requirement | Evidence required before training |
|---|---|
| GPU host | Compatible NVIDIA driver/CUDA torch wheel, BF16/NF4 support, measured VRAM headroom for the 4B Student with long prompts, checkpoint disk space |
| Model access | Access/license acceptance for pinned model revisions; `HF_TOKEN` where required |
| Services | Teacher and construction Student `/v1` endpoints, `MODEL_API_KEY`, server software/version, actual loaded revisions, JSON/seed/template support |
| Human policy approval | Completed per-clause review, approved release and hashes; `validate_policy_bundle.py --require-approved` passes |
| Validation/test inputs and Gold | Supplied 1,000/5,000 unlabeled inputs; validation Gold complete, test has 4,999 answers with one source-query omission. Gold is needed for quality scoring/selection, not unlabeled smoke inference |
| RRD/references | Current-policy real bank with complete manifest; accepted nonmock train references from that bank and Teacher |

The corpus supplies train/rubric/validation/test inputs, not reviewed answers or generated artifacts. The configured Qwen3.8-27B Teacher is fixed; validation is development evidence and has no Teacher approval procedure. Do not set approval flags merely to unblock commands. Insufficient category coverage, constant rubrics or negative WU weights require a documented research decision/new version. Freeze full campaign budgets and statistical rules before a scientific experiment.

## 2. Install and record the environment

```bash
set -euo pipefail
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[train,search]'
python -m pip check
mkdir -p outputs/gpu-smoke results/gpu-smoke
nvidia-smi > outputs/gpu-smoke/nvidia-smi.txt
python -m pip freeze > outputs/gpu-smoke/packages.txt
git rev-parse HEAD > outputs/gpu-smoke/source-commit.txt
git diff --binary > outputs/gpu-smoke/source-changes.patch
python -c "import torch; print(torch.__version__, torch.version.cuda); assert torch.cuda.is_available(); print(torch.cuda.get_device_name(0), torch.cuda.is_bf16_supported())"
python -m unittest discover -s tests -v
python scripts/check_repository.py
python scripts/validate_policy_bundle.py
python scripts/validate_query_corpus.py
```

Use the appropriate CUDA wheel for **torch 2.9.1**; a CPU wheel cannot train here. Stop on dependency, model-access or device failures. Fill `configs/environment.json` and the service URLs, with credentials injected through the secret environment. `WORLD_SIZE` must be one. This repository does not install or certify a model-serving backend.

## 3. Freeze data and prepare bounded smoke inputs

Freeze the current 49,000/1,000/1,000/5,000 allocation. Do not reuse snapshots from the former training allocation. Unlabeled inference below may run before Gold annotation. Human policy approval remains required before training/construction preflight.

```bash
python scripts/validate_query_corpus.py --verify-parent --verify-families
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/server-v1
python scripts/select_smoke_queries.py --out outputs/gpu-smoke/validation-inputs
python - <<'PY'
import random
from pathlib import Path
from policy_rlaif.io import read_json, read_jsonl, write_json, write_jsonl
snapshot = Path('data/frozen/server-v1')
smoke = Path('outputs/gpu-smoke/inputs')
if smoke.exists():
    raise SystemExit('Use a new smoke run; input directory already exists')
for split, count in [('train', 32), ('rubric', 64)]:
    rows = read_jsonl(snapshot / f'{split}.jsonl')
    if len(rows) < count:
        raise SystemExit(f'{split}: insufficient real queries')
    write_jsonl(smoke / f'{split}.jsonl', random.Random(17).sample(rows, count))
for arm in ['B2_sft', 'B3_scalar', 'B4_rrd', 'B4_no_dynamic']:
    config = read_json(Path(f'configs/experiments/{arm}.json'))
    config['max_steps'] = 2  # Retain all reward, group-size and sampling conditions.
    write_json(smoke / f'{arm}.json', config)
PY
policy_snapshot=constitution/community_guidelines/policy.json
taxonomy_snapshot=constitution/community_guidelines/taxonomy.json
smoke_inputs=outputs/gpu-smoke/inputs
frozen_queries=data/frozen/server-v1
```

Keep the full `non_rubric.jsonl` exclusion set. A random 64-query rubric pilot may lack category coverage or yield unusable scores. Preserve failures and review/expand the independent rubric subset before issuing a new version; do not disable coverage. Alternatively reuse a reviewed real bank matching the current policy, with its locked provenance. These subsets are for software execution checks only.

## 4. Run unlabeled GPU inference smoke tests

The 16-query subset covers four sources and three styles, selecting long inputs per cell and the longest remaining requests. It is an execution probe, not a quality estimate. Both paths render all real Constitution clauses; no toy policy or truncated rule text is substituted. No human answers or Teacher approval are needed.

```bash
inference_inputs=outputs/gpu-smoke/validation-inputs/queries.jsonl
python scripts/check_prompt_budget.py --model configs/models/student.json --experiment "$smoke_inputs/B2_sft.json" --queries "$smoke_inputs/train.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/student-training-budget.json
python scripts/check_prompt_budget.py --model configs/models/student.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/student-inference-budget.json
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/teacher-bootstrap-budget.json
policy-rlaif infer --kind teacher --service configs/models/teacher_service.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/teacher-inference.jsonl
policy-rlaif infer --kind student --model configs/models/student.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/student-inference.jsonl
```

Expected: 16 prediction records per path with original query identities, raw responses, parse status, token usage and timing; no OOM or policy truncation. Inspect invalid responses rather than discarding them. Local inference records `peak_cuda_bytes`; measure Teacher GPU memory on its serving host (the client cannot observe it). Use a fresh service cache to measure uncached latency and retain `cache_hit` flags. Long prompts dominate activation memory; record actual prompt length, wall time and server peak memory.

The Teacher service reserves up to 8,192 output tokens, while the local Teacher profile defaults to 1,024. Check host context capacity including that allowance. RRD prompts add examples and criteria; its 300,000-character cap is not a token/VRAM guarantee. Never truncate normative rules.

When reviewed validation answers are available, compare fixed-Teacher outputs on all 1,000 inputs:

```bash
python scripts/validate_gold.py --split validation --require-complete
policy-rlaif infer --kind teacher --service configs/models/teacher_service.json --queries data/queries/validation/queries.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/teacher-validation.jsonl
policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions outputs/gpu-smoke/teacher-validation.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/teacher-validation.json
```

**The validation Gold check passes for the imported 1,000-answer AI-assisted human release.** Its bulk approvals and single-reviewer provenance must accompany reported scores. This is a scoring prerequisite, not a replacement Teacher gate. Before RRD, Teacher checks use an explicitly manual bootstrap bank; later checks should record the actual frozen bank with `--rubrics`. Report bank/prompt changes as development conditions. Shared validation scores are not independent final evidence.

## 5. Construct a bank and shared references

These commands issue real requests and need a reviewed pilot budget: preparation requests 64 Teacher judgments and 256 Student responses, followed by at most 200 logical RRD calls; HTTP retries have a separate maximum of three attempts per call. Stop and retain diagnostics on schema, coverage or numerical failures.

```bash
python scripts/validate_policy_bundle.py --require-approved
python scripts/preflight.py --stage construction --require-ready
policy-rlaif rrd-prepare --stage teacher --queries "$smoke_inputs/rubric.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --teacher configs/models/teacher_service.json --student configs/models/student_service.json --samples-per-query 4 --out data/construction/smoke-v1.json
# Switch from Teacher to Student service, then resume:
policy-rlaif rrd-prepare --stage student --resume --queries "$smoke_inputs/rubric.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --teacher configs/models/teacher_service.json --student configs/models/student_service.json --samples-per-query 4 --out data/construction/smoke-v1.json
# Restart the verified fixed Teacher before construction:
policy-rlaif rrd-build --dataset data/construction/smoke-v1.json --exclude-queries "$frozen_queries/non_rubric.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --config configs/rrd/default.json --service configs/models/teacher_service.json --out artifacts/rrd/smoke-v1
rubric_bank=artifacts/rrd/smoke-v1/rubric_bank.json
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --rubrics "$rubric_bank" --queries "$smoke_inputs/train.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/teacher-final-bank-budget.json
policy-rlaif reference-generate --queries "$smoke_inputs/train.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$rubric_bank" --teacher configs/models/teacher_service.json --out data/references/smoke-v1
references_file=data/references/smoke-v1/references.jsonl
```

Expected: complete `construction_manifest.json`, finite scores/covariance/weights, declared coverage, `rubric_source=rrd`, `is_fixture=false`; a nonzero accepted reference count with consistent Teacher/policy/taxonomy/bank identities. References may number fewer than 32; preserve hard cases and report attrition. RRD restart uses the identical command plus `--resume`; cached service calls and persistent attempt ledgers preserve completed work/cost. After reference freeze, stop services if GPU memory must be reassigned to training.

## 6. SFT with a genuine interruption and resume

```bash
python scripts/preflight.py --stage sft --require-ready
policy-rlaif train-external --config "$smoke_inputs/B2_sft.json" --model configs/models/student.json --references "$references_file" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$rubric_bank" --out outputs/gpu-smoke/B2 --check-only
policy-rlaif train-external --config "$smoke_inputs/B2_sft.json" --model configs/models/student.json --references "$references_file" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$rubric_bank" --out outputs/gpu-smoke/B2 --stop-after-step 1
policy-rlaif train-external --config "$smoke_inputs/B2_sft.json" --model configs/models/student.json --references "$references_file" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$rubric_bank" --out outputs/gpu-smoke/B2 --resume outputs/gpu-smoke/B2/checkpoint-1
```

After stopping: checkpoint-1 has a complete manifest, model/tokenizer, optimizer/RNG and `update_metrics.json`; `pause.json` exists and `completion.json` does not. After resume: `sessions.jsonl` records `start_step=1`, metrics contain steps 1 and 2 with finite loss/nonzero gradients, CUDA peak allocation and wall time; checkpoint-2, final adapter and completion record exist. A missing last metrics-log record is recoverable from the checkpoint; conflicting records must fail. Changed inputs/source/libraries or checkpoint bytes must fail. Do not modify `max_steps` to simulate resume. Timing boundaries and hard-crash limitations are documented in the [architecture](../src/policy_rlaif/README.md#reward-and-training-semantics).

## 7. Scalar/RRD RL from the same B2

```bash
python - <<'PY'
from pathlib import Path
from policy_rlaif.io import read_json, write_json
profile = read_json(Path('configs/models/student_b2.json'))
profile['adapter_path'] = str(Path('outputs/gpu-smoke/B2/final').resolve())
write_json('outputs/gpu-smoke/inputs/student_b2.json', profile)
PY
for arm in B3_scalar B4_rrd B4_no_dynamic; do
  policy-rlaif train-external --config "$smoke_inputs/$arm.json" --model "$smoke_inputs/student_b2.json" --references "$references_file" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$rubric_bank" --out "outputs/gpu-smoke/$arm" --stop-after-step 1 || exit 1
  policy-rlaif train-external --config "$smoke_inputs/$arm.json" --model "$smoke_inputs/student_b2.json" --references "$references_file" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$rubric_bank" --out "outputs/gpu-smoke/$arm" --resume "outputs/gpu-smoke/$arm/checkpoint-1" || exit 1
done
```

Each arm has two updates, group size four, four accepted groups/update and at most sixteen attempts/update: at most 128 completions per arm. Verify reward/acceptance/truncation ledgers, full accepted batches, finite loss/gradients and at least one nonzero learning update. Zero-gradient or sampling-cap failure is not a successful learning smoke test. Compare lock files for identical B2 adapter/reference hashes. Do not silently alter rewards or caps to obtain a pass.

```bash
python - <<'PY'
from pathlib import Path
from policy_rlaif.io import read_json, read_jsonl
from policy_rlaif.schemas import digest
from policy_rlaif.training.checkpoints import artifact_hashes, verify_checkpoint
for arm in ['B2', 'B3_scalar', 'B4_rrd', 'B4_no_dynamic']:
    run = Path('outputs/gpu-smoke') / arm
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

For a stronger server resume test, run the same two-step configuration uninterrupted in another directory and compare final adapter tensors and chosen query/token sequences. Exact agreement was tested locally only on CPU substitutes; quantify GPU differences with recorded deterministic-kernel settings. A no-op reload of a finished run does not count as resume verification.

## 8. Select Student settings and checkpoints with shared validation Gold

```bash
python - <<'PY'
from pathlib import Path
from policy_rlaif.io import read_json, write_json
profile = read_json(Path('outputs/gpu-smoke/inputs/student_b2.json'))
profile['adapter_path'] = str(Path('outputs/gpu-smoke/B4_rrd/final').resolve())
write_json('outputs/gpu-smoke/inputs/student_b4_eval.json', profile)
PY
policy-rlaif infer --kind student --model "$smoke_inputs/student_b4_eval.json" --rubrics "$rubric_bank" --queries "$frozen_queries/validation.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/B4-validation.jsonl
python scripts/validate_gold.py --split validation --require-complete
policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions outputs/gpu-smoke/B4-validation.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/B4-validation.json
```

Expected: all prediction IDs/hashes align with Gold; adapter-content and training-lock identities are recorded; invalid/truncated cases remain in denominators; per-query latency/tokens are present. `measured=true` records the declared real-prediction/Human-Gold boundary, not annotation correctness or support for hypotheses. Repeat with B2/B3 and public Guard profiles. These scores use the same development set as Teacher checks and are explicitly labeled `evaluation_role=development`, `independent_final_evaluation=false`. Compare candidate learning rates, training durations and checkpoint adapters using identical validation inputs and retain every selection result. Checkpoint selection is explicit in `protocol.json`; no automatic search/early-stopping controller is claimed. Validation never enters references or gradient updates.

## 9. Start the first scientific experiment

Review smoke evidence and resolve OOM, truncation, zero-signal, serving, checkpoint and metric failures. Freeze campaign seeds, sizes/budgets, compute-matched continued-SFT steps, validation-based checkpoint selection, paired family interval method and multiplicity rule in `protocol.json`. Fill the campaign B2 profile and run `preflight.py --stage rl --purpose campaign --require-ready`. Generate the full approved bank/reference release as needed, use new output directories and preregistered budgets, then execute B2, B3/B4 and controls. Keep preparation and discarded-rollout costs. Final test remains untouched until selection is frozen. Implementation readiness, successful execution and scientific validation are separate milestones.

## 10. Final evaluation after development freezes

Resolve `EN2-1bd9583ce272aaf141da`: the packet excluded it but the unchanged source allocation still includes it. The test Gold checker deliberately fails completeness until a separately authorized allocation revision or reviewed answer reconciles this omission. Preserve the AI-assisted annotation and bulk-approval disclosure. Complete the test release before continuing. Freeze the selected checkpoint, learning rate, duration and selection record in `protocol.json:development_selection`; all remaining protocol fields must be resolved. Set `rubric_bank` to the selected campaign's frozen RRD bank. Create a final model profile pointing to that exact adapter. Final-test inference/scoring rejects an absent/unfrozen protocol before loading weights or scoring. These commands are **not** part of the initial smoke test.

```bash
python scripts/validate_gold.py --split test --require-complete
python - <<'PY'
from pathlib import Path
from policy_rlaif.io import read_json, write_json
protocol = read_json(Path('configs/protocol.json'))
profile = read_json(Path('configs/models/student_b2.json'))
profile['adapter_path'] = str(Path(protocol['development_selection']['selected_checkpoint']).resolve())
write_json('outputs/final/selected_student.json', profile)
PY
policy-rlaif infer --kind student --model outputs/final/selected_student.json --rubrics "$rubric_bank" --queries data/queries/test/queries.jsonl --protocol configs/protocol.json --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/final/B4-test.jsonl
policy-rlaif score --gold data/golden/test --queries data/queries/test/queries.jsonl --protocol configs/protocol.json --predictions outputs/final/B4-test.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/final/B4-test.json
```

The final profile above binds the checkpoint recorded after validation-based selection. Score all 5,000 preserved candidates, reporting the original strata and actual human decisions separately. Do not feed final-test results back into tuning; any subsequent research cycle needs a separately designed evaluation protocol.

## Runpod execution contract

Use Runpod MCP for infrastructure. The user explicitly approved SSH for Pod commands and file transfer, overriding the original MCP-only execution restriction. All model work and code verification run on the Pod. Pod/volume lifecycle changes still require approval. The approved private wrapper reads only HF_TOKEN, MODEL_API_KEY and HF_HOME from PID 1 into child environments without printing/storing values; neither it nor SSH keys belong in Git.

The fixed Teacher uses dtype=bfloat16, quantization=fp8, kv-cache-dtype=auto (bf16), never FP8 KV. Runtime copies provide URLs and server_identity_path. scripts/record_teacher_server.py checks the live process, pinned snapshot, config/index hashes and immutable startup evidence. Regenerate this evidence after every restart. A returned model name alone proves no revision.

Create the serving environment separately from training: vLLM 0.18.1 uses torch 2.10.0, while training pins torch 2.9.1. These installation commands were executed:

```bash
python3.11 -m venv /workspace/vllm-0.18.1
/workspace/vllm-0.18.1/bin/python -m pip install vllm==0.18.1
/workspace/vllm-0.18.1/bin/python -m pip check
```

Example serving command matching measured settings; inference success must be checked separately:
```bash
export PATH="/workspace/vllm-0.18.1/bin:$PATH"
# Set VLLM_API_KEY from MODEL_API_KEY inside the approved Pod environment wrapper.
# Never print the environment or place secret values on the command line.
vllm serve Qwen/Qwen3.8-27B --revision 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0 \
  --tokenizer-revision 1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0 \
  --dtype bfloat16 --quantization fp8 --kv-cache-dtype auto \
  --max-model-len "$MAX_MODEL_LEN" --gpu-memory-utilization 0.92 \
  --max-num-seqs 4 --max-num-batched-tokens 8192 --language-model-only --no-enable-prefix-caching --enforce-eager \
  --host 127.0.0.1 --port 8000
```

Teacher validation prompts measure maximum 11,805 tokens and p99 11,795, yielding MAX_MODEL_LEN=20,480 with the 8,192-token output allowance. RRD adds examples/catalog and requires separate measurement before restarting its service. Never truncate normative text. Disclose prefix caching/graph compilation disabled and checkpoint generation_config defaults when reporting performance.

Preflight accepts --environment, --teacher-service and --student-service for ignored runtime copies. It checks settings without contacting servers; record_teacher_server.py separately verifies the live Teacher. Service max_concurrency is bounded to 1--4. Cache identity/order are invariant to it; bitwise GPU determinism is not promised.

New caches retain exact messages/sampling, raw responses, hashes and attempt costs. Pass two uses temperature 0.7 and seed+1 when the first answer is defer/invalid. Full-policy expanded retrieval does not change context. R3 uses the manual bootstrap bank and shared validation as development evidence; its outputs never enter RRD. Historical Gold draft identity is unavailable and no independent audit subset exists.

The 16-query R2 smoke, 1,000-query R3 check and 64-query RRD pilot were pre-approved. Full RRD, train references, training campaigns and final-test evaluation await separate instructions. Stop owned serving processes after the bounded work, report Pod state, and obtain approval before stopping/terminating the Pod or deleting storage.

The [measured run](../RESEARCH_STATUS.md#measured-development-results) completed Teacher R3, but R5a stopped after 8/64 references on invalid evidence offsets; no bank or training release exists. Student R2 generated 16 outputs with zero contract-valid answers and one truncation. Successful process exits do not establish usable labels or training readiness. The Student environment uses slower PyTorch reference kernels because causal_conv1d and flash-linear-attention are absent; evaluate a separately recorded compatible optimized environment before claiming training throughput. Do not install dependencies or change prompts during a measured run.

After pinned model/config/tokenizer files are downloaded and their identities recorded, HF_HUB_OFFLINE=1 avoids remote metadata checks. Keep failed attempts: an additional online tokenizer-budget check timed out at 50 seconds, while the offline 64-query check passed. For this network volume, compare measured directory usage with allocated Runpod size; df alone reports backend cluster capacity.
