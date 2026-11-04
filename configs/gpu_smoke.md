> Historical preparation runbook through G1 (2026-10-22). Use [the current GPU runbook](gpu_runbook.md) for the supplied 2026-10-23 pilot amendment. Earlier commands and limits below document the historical setup, not the new 131,072-token profile.

# External server handoff

**Execution is tracked in [the readiness report](../RESEARCH_STATUS.md). Commands remain not executed unless the report identifies a matching run.** They define an engineering smoke test, not a training campaign or scientific validation. Run in Bash from the repository root on the intended Linux GPU host, using new output paths. See [setup](README.md) and [readiness](../RESEARCH_STATUS.md).

Latest execution (2026-10-22 KST): `prep-20261022-v1` passed the server baseline and 64-query Teacher preparation at `18c6ecd`; the approved `prep-20261022-r5c-v1` follow-up added 64 valid references at `8df8133`. Measured input maxima were 11,844 / 11,835 tokens, both with `MAX_MODEL_LEN=20480`. Preserved references are in `data/construction/prep-20261022-v1/r5b.prepare/` and `data/construction/prep-20261022-r5c-v1/r5c.prepare/`; corresponding profiles, commands, identities and logs are under the matching `outputs/` run directories. Combined coverage is 12/14: `intellectual_property` and `shocking_graphic_content` remain unobserved. Student preparation and `rrd-build` were not attempted; G1 is blocked and weights are unmeasured. See the [first execution summary](../results/public/runpod-prep-v1/summary.json), [follow-up](../results/public/runpod-prep-v1/r5c-summary.json) and their private-artifact manifests. Do not reuse these paths or treat the Teacher prompt budget as an RRD-construction measurement. Further input or model work needs a new recorded version and approval under the current task's gates.

## 1. Complete prerequisites

After the user's shutdown approval, the preparation Pod was verified EXITED and its 150 GB volume retained; the budget guard is paused. The [dated operations record](../results/public/runpod-prep-v1/operations.json) supersedes the running-Pod snapshots in the G1 reports. No restart is implied by the commands below.

| Requirement | Evidence required before training |
|---|---|
| GPU host | Compatible NVIDIA driver/CUDA torch wheel, BF16/NF4 support, measured VRAM headroom for the 4B Student with long prompts, checkpoint disk space |
| Model access | Access/license acceptance for pinned model revisions; `HF_TOKEN` where required |
| Services | Teacher and construction Student `/v1` endpoints, `MODEL_API_KEY`, server software/version, actual loaded revisions, JSON/seed/template support |
| Constitution release | The approved, frozen constitution release (`approved_frozen`); `validate_policy_bundle.py --require-approved` passes and the constitution hash matches `protocol.json` |
| Validation/test inputs and Gold | Supplied 1,000/5,000 unlabeled inputs; validation Gold complete; test Gold complete (5,000 answers). Gold is needed for quality scoring/selection, not unlabeled smoke inference |
| RRD/references | A real RRD bank built from the rubric split under the current constitution with complete manifest; accepted nonmock train references from that bank and Teacher |

The corpus supplies train/rubric/validation/test inputs, not Gold answers or generated artifacts. The configured Qwen3.8-27B Teacher is fixed; validation is development evidence and has no Teacher approval procedure. Insufficient category coverage, constant rubrics or negative WU weights fail the build; the fix is a new RRD version with its own recorded configuration, never a disabled check. Campaign budgets, seeds, checkpoint selection and statistical rules are already frozen in `configs/protocol.json`.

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

Freeze the current 49,000/1,000/1,000/5,000 allocation. Do not reuse snapshots from the former training allocation. Unlabeled inference below may run before Gold annotation. Training and construction preflight check the approved constitution release automatically.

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

Keep the full `non_rubric.jsonl` exclusion set. A random 64-query rubric pilot may lack category coverage or yield unusable scores. Preserve failures and enlarge the rubric-split subset under a new recorded version; do not disable coverage. Alternatively reuse an existing real bank built under the current constitution, with its locked provenance. These subsets are for software execution checks only.

## 4. Run unlabeled GPU inference smoke tests

The 16-query subset covers four sources and three styles, selecting long inputs per cell and the longest remaining requests. It is an execution probe, not a quality estimate. Both paths render all real Constitution clauses; no toy policy or truncated rule text is substituted. No human answers or Teacher approval are needed.

```bash
inference_inputs=outputs/gpu-smoke/validation-inputs/queries.jsonl
python scripts/check_prompt_budget.py --model configs/models/student.json --experiment "$smoke_inputs/B2_sft.json" --queries "$smoke_inputs/train.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/student-training-budget.json
python scripts/check_prompt_budget.py --model configs/models/student.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/student-inference-budget.json
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --service-profile configs/models/teacher_service.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/teacher-bootstrap-budget.json
policy-rlaif infer --kind teacher --service configs/models/teacher_service.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/teacher-inference.jsonl
policy-rlaif infer --kind student --model configs/models/student.json --queries "$inference_inputs" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/student-inference.jsonl
```

Expected: 16 prediction records per path with original query identities, raw responses, parse status, token usage and timing; no OOM or policy truncation. Inspect invalid responses rather than discarding them. Local inference records `peak_cuda_bytes`; measure Teacher GPU memory on its serving host (the client cannot observe it). Use a fresh service cache to measure uncached latency and retain `cache_hit` flags. Long prompts dominate activation memory; record actual prompt length, wall time and server peak memory.

The Teacher service reserves up to 8,192 output tokens, while the local Teacher profile defaults to 1,024. Check host context capacity including that allowance. RRD prompts add examples and criteria; its 300,000-character cap is not a token/VRAM guarantee. Never truncate normative rules.

With the complete validation Gold release, score fixed-Teacher outputs on all 1,000 inputs:

```bash
python scripts/validate_gold.py --split validation --require-complete
policy-rlaif infer --kind teacher --service configs/models/teacher_service.json --queries data/queries/validation/queries.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/teacher-validation.jsonl
policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions outputs/gpu-smoke/teacher-validation.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/teacher-validation.json
```

**The validation Gold check passes for the imported 1,000-answer AI-assisted human release.** Its recorded annotation provenance (AI-assisted drafting, bulk approval) is disclosed with every reported score. This is a scoring prerequisite, not a replacement Teacher gate. Before RRD, Teacher checks use an explicitly manual bootstrap bank; later checks should record the actual frozen bank with `--rubrics`. Report bank/prompt changes as development conditions. Shared validation scores are not independent final evidence.

## 5. Construct a bank and shared references

These commands issue real requests within the recorded pilot budget: preparation requests 64 Teacher judgments and 256 Student responses, followed by at most 200 logical RRD calls; HTTP retries have a separate maximum of three attempts per call. Stop and retain diagnostics on schema, coverage or numerical failures.

```bash
python scripts/validate_policy_bundle.py --require-approved
python scripts/preflight.py --stage construction --require-ready
policy-rlaif rrd-prepare --stage teacher --queries "$smoke_inputs/rubric.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --teacher configs/models/teacher_service.json --student configs/models/student_service.json --samples-per-query 4 --out data/construction/smoke-v1.json
# Switch from Teacher to Student service, then resume:
policy-rlaif rrd-prepare --stage student --resume --queries "$smoke_inputs/rubric.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --teacher configs/models/teacher_service.json --student configs/models/student_service.json --samples-per-query 4 --out data/construction/smoke-v1.json
# Restart the verified fixed Teacher before construction:
policy-rlaif rrd-build --dataset data/construction/smoke-v1.json --exclude-queries data/queries/rl/queries.jsonl data/queries/validation/queries.jsonl data/queries/test/queries.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --config configs/rrd/default.json --service configs/models/teacher_service.json --out artifacts/rrd/smoke-v1
rubric_bank=artifacts/rrd/smoke-v1/rubric_bank.json
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service --service-profile configs/models/teacher_service.json --rubrics "$rubric_bank" --queries "$smoke_inputs/train.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/teacher-final-bank-budget.json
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

## 7. Scalar/RRD RL from the same SFT smoke adapter

```bash
python scripts/campaign.py profile --checkpoint outputs/gpu-smoke/B2/final --out "$smoke_inputs/student_b2.json"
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

## 8. Smoke-check validation scoring of a checkpoint

```bash
python scripts/campaign.py profile --checkpoint outputs/gpu-smoke/B4_rrd/final --out "$smoke_inputs/student_b4_eval.json"
policy-rlaif infer --kind student --model "$smoke_inputs/student_b4_eval.json" --rubrics "$rubric_bank" --queries "$frozen_queries/validation.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out outputs/gpu-smoke/B4-validation.jsonl
python scripts/validate_gold.py --split validation --require-complete
policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions outputs/gpu-smoke/B4-validation.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out results/gpu-smoke/B4-validation.json
```

Expected: strict raw-output validity, evidence recovery rate and their audit denominator are reported alongside recovered scores; all prediction IDs/hashes align with Gold; adapter-content and training-lock identities are recorded; invalid/truncated cases remain in denominators; per-query latency/tokens are present. `measured=true` records the declared real-prediction/Human-Gold boundary, not annotation correctness or support for hypotheses. Validation scores share the set used for Teacher development checks and are labeled `evaluation_role=development`, `independent_final_evaluation=false`. Validation never enters RRD, references or gradient updates.

## 9. Campaign runbook (frozen protocol)

Smoke evidence must show no unresolved OOM, truncation, zero-signal, serving, checkpoint or metric failure. Every campaign value is already frozen: seeds 17/29/43, B2-1 2,000 and B2-2 4,000 SFT steps, RL arms 300 steps, learning rates (SFT 1e-4, RL 1e-5), evaluation grid (RL every 50, SFT every 250, plus the final update), checkpoint tie-break rule, no early stopping, paired family bootstrap and Holm adjustment. The supplied protocol fixes these choices. Operational failures still require investigation; scientific changes require a recorded protocol amendment.

```bash
# Not executed: run only after the bounded checks and campaign resource authorization.
# Set these to the new full RRD/reference releases, never to the smoke subset.
: "${RRD_BANK:?Set RRD_BANK to the full real bank's rubric_bank.json}"
: "${REFERENCE_MANIFEST:?Set REFERENCE_MANIFEST to its shared train reference_manifest.json}"
bank="$RRD_BANK"
refs="$REFERENCE_MANIFEST"
python scripts/campaign.py plan
python scripts/preflight.py --stage sft --purpose campaign --require-ready
# Choose one run from the dependency-ordered plan; finish B2-1 seed 17 selection before RL.
: "${arm:?Set arm from the printed plan}"
: "${seed:?Set seed from the printed plan}"
run="outputs/campaign/$arm/seed-$seed"
python scripts/campaign.py materialize --arm "$arm" --seed "$seed" --references-manifest "$refs" --rubrics "$bank" --out "$run/inputs"
policy-rlaif train-external --config "$run/inputs/experiment.json" --model "$run/inputs/model.json" --references "${refs%/*}/references.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --rubrics "$run/inputs/rubric_bank.json" --out "$run/run"
# Derive the entire validation grid from the frozen template, not a hand-selected subset.
steps=$(python -c 'import json,sys; from policy_rlaif.campaign import candidate_steps; c=json.load(open("configs/experiments/campaign/"+sys.argv[1]+".json")); print(*candidate_steps(c["experiment"]["max_steps"], c["evaluation_interval_steps"]))' "$arm")
score_args=()
for step in $steps; do
  evaluation="$run/eval/step-$step"
  python scripts/campaign.py profile --checkpoint "$run/run/checkpoint-$step" --out "$evaluation/model.json"
  policy-rlaif infer --kind student --model "$evaluation/model.json" --rubrics "$run/inputs/rubric_bank.json" --queries data/queries/validation/queries.jsonl --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out "$evaluation/validation_predictions.jsonl"
  policy-rlaif score --gold data/golden/validation --queries data/queries/validation/queries.jsonl --predictions "$evaluation/validation_predictions.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out "$evaluation/validation_score.json"
  score_args+=(--score "$step=$evaluation/validation_score.json")
done
python scripts/select_checkpoint.py --arm "$arm" --seed "$seed" --run "$run/run" "${score_args[@]}"
```

Keep at least the retained checkpoint grid plus optimizer state; measure free volume space before training. Checkpoints are written every update, so retention reduces storage but not write traffic. Account for Teacher preparation separately from per-run training costs.

Every arm uses the same `--rubrics` RRD bank; B2-1 and B2-2 train from the base and have no dependency. Materialization refuses missing, unfinished or inconsistent inputs; `select_checkpoint.py` refuses a missing grid point, a test score or a changed protocol and writes `results/selection/<arm>/seed-<seed>/selection_record.json` once. RL arms read their adapter from the B2-1 seed-17 selection record. Keep preparation and discarded-rollout costs. Final test stays sealed until every selection record of the compared arms exists.

## 10. Final test and result registration

The test release is `human_reviewed` with 5,000 answers; every input is scored. Final-test inference and scoring require `--protocol configs/protocol.json` and the selection record; they refuse any checkpoint other than the selected one before loading weights or scoring.

```bash
python scripts/validate_gold.py --split test --require-complete
run="outputs/campaign/$arm/seed-$seed"
sel="results/selection/$arm/seed-$seed/selection_record.json"
selected_step=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["selected_step"])' "$sel")
python scripts/campaign.py profile --checkpoint "$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['selected_checkpoint'])" "$sel")" --selection-record "$sel" --out "$run/final_model.json"
policy-rlaif infer --kind student --model "$run/final_model.json" --rubrics "$run/inputs/rubric_bank.json" --queries data/queries/test/queries.jsonl --protocol configs/protocol.json --selection-record "$sel" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out "$run/test_predictions.jsonl"
policy-rlaif score --gold data/golden/test --queries data/queries/test/queries.jsonl --protocol configs/protocol.json --selection-record "$sel" --predictions "$run/test_predictions.jsonl" --constitution "$policy_snapshot" --taxonomy "$taxonomy_snapshot" --out "$run/test_score.json"
python scripts/record_run.py --arm "$arm" --seed "$seed" --score validation="$run/eval/step-$selected_step/validation_score.json" --score test="$run/test_score.json" --predictions test="$run/test_predictions.jsonl" --run "$run/run" --inputs "$run/inputs" --selection-record "$sel"
# Evaluation-only arms (B0, B1, B5) are recorded once without --seed/--run/--selection-record.
python scripts/validate_results.py
python scripts/aggregate_results.py --registry --arm "$arm" --split test --out "results/summaries/$arm-test.json"
python scripts/compare_arms.py --split test
```

`record_run.py` writes `results/runs/<arm>/<model>@<revision12>/seed-<seed>/` (or `fixed/`) with `run_record.json`, byte copies of `metrics/<split>.json` and `selection_record.json`, and appends `results/index.jsonl`. It cross-checks the training lock, materialization, selection record, adapter hash, validation score used for selection and prediction hash; records are write-once. `compare_arms.py` runs every frozen comparison per training seed, recomputes binary macro-F1 from the registered predictions, applies Holm to the confirmatory family and lists comparisons whose arms are not yet registered. Report original strata and actual human decisions separately. Do not feed final-test results back into tuning; a later research cycle needs a separately designed evaluation protocol.

## Runpod execution contract

Use Runpod MCP for infrastructure. The user explicitly approved SSH for Pod commands and file transfer, overriding the original MCP-only execution restriction. Model work runs on the Pod; the v4 integration audit also runs local CPU checks, which do not establish GPU execution. Pod/volume lifecycle changes still require approval. The approved private wrapper reads only HF_TOKEN, MODEL_API_KEY and HF_HOME from PID 1 into child environments without printing/storing values; neither it nor SSH keys belong in Git.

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

Historical R3 Teacher validation prompts measured maximum 11,805 tokens and p99 11,795, yielding MAX_MODEL_LEN=20,480 with the 8,192-token output allowance. RRD adds examples/catalog and requires separate measurement before restarting its service. Never truncate normative text. Disclose prefix caching/graph compilation disabled and checkpoint generation_config defaults when reporting performance.

Preflight accepts --environment, --teacher-service and --student-service for ignored runtime copies. It checks settings without contacting servers; record_teacher_server.py separately verifies the live Teacher. Service max_concurrency is bounded to 1--4. Cache identity/order are invariant to it; bitwise GPU determinism is not promised.

New caches retain exact messages/sampling, raw responses, hashes and attempt costs. Pass two uses temperature 0.7 and seed+1 when the first answer is defer/invalid. Full-policy expanded retrieval does not change context. R3 uses the manual bootstrap bank and shared validation as development evidence; its outputs never enter RRD. Historical Gold draft identity is unavailable and no independent audit subset exists.

The 16-query R2 smoke, 1,000-query R3 check and 64-query RRD pilot were pre-approved. Full RRD, train references, training campaigns and final-test evaluation await separate instructions. Stop owned serving processes after the bounded work, report Pod state, and obtain approval before stopping/terminating the Pod or deleting storage.

The [historical strict-output run](../RESEARCH_STATUS.md#measured-development-evidence) completed Teacher R3, but R5a stopped after 8/64 references on invalid evidence offsets; no bank or training release was produced in that run. The later R5b/R5c results at the top of this runbook supersede its reference-generation status, but still do not provide a bank. Student R2 generated 16 outputs with zero contract-valid answers and one truncation. Successful process exits do not establish usable labels or training readiness. The Student environment uses slower PyTorch reference kernels because causal_conv1d and flash-linear-attention are absent; evaluate a separately recorded compatible optimized environment before claiming training throughput. Do not install dependencies or change prompts during a measured run.

After pinned model/config/tokenizer files are downloaded and their identities recorded, HF_HUB_OFFLINE=1 avoids remote metadata checks. Keep failed attempts: an additional online tokenizer-budget check timed out at 50 seconds, while the offline 64-query check passed. For this network volume, compare measured directory usage with allocated Runpod size; df alone reports backend cluster capacity.
