# Setup and experiment configuration

Use [the GPU runbook](gpu_runbook.md) for every GPU command in execution order, including the scripted RRD pilot. [Architecture](../src/policy_rlaif/README.md) defines algorithms and [readiness](../RESEARCH_STATUS.md) records their validation limits.

## Environment

The main campaign is intended for the team's closed-network H100. Runpod preparation
uses MCP for infrastructure and approved SSH; `environment.json` does not provision
a host. The [RRD construction run](../results/public/rrd-v8-batch-20261104/README.md)
passed 261 server tests and built a real seven-criterion pilot bank from unchanged
Teacher/Student preparation. The [approved description correction](../results/public/rrd-v8-description-20261104/README.md)
passed local replay with unchanged scores and weights; G1 technical checks pass. The new Pod
was deleted after that export. The [subsequent source-host preparation](../results/public/rrd-v8-development-resume-20261104/README.md)
completed Teacher and fixed-Student validation, 32 smoke references, five two-update
learning/resume checks and verified raw-result export. See [readiness](../RESEARCH_STATUS.md)
and [handoff](closed_network_handoff.md) for destination-host acceptance and
the separate authorization required before the 49,000-reference release and campaign.

The verified GPU setup uses Python 3.11 and Linux with a compatible NVIDIA driver; local CPU checks also used Python 3.12. Training is single-process and single-GPU; choose sufficient VRAM for a 4B NF4 Student, optimizer, and at least 16,384 prompt tokens. The fixed 27B Teacher uses FP8 dynamic weights with bf16 KV at the same pinned checkpoint. No minimum VRAM claim has been benchmarked. Teacher generation and Student training can run sequentially after references are frozen.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[train,search]'
python -m pip check
nvidia-smi
python -m pip freeze > outputs/server-packages.txt
```

Create `outputs/` first if using a new checkout. The `train` extra pins torch, Transformers, Accelerate, PEFT, and bitsandbytes. Select the torch CUDA wheel appropriate to the server using official PyTorch installation instructions while preserving the pinned version; a CPU wheel cannot run these experiments. Preserve the package freeze, driver/GPU identity, source commit and diff with every run. `requirements-cpu.lock` is a minimal CPU contract environment, not the GPU dependency lock.

Supply `HF_TOKEN` for gated models when needed and `MODEL_API_KEY` for the model service through the server's secret environment. Do not put tokens in JSON, command history, URLs, or Git. Keep the tracked `environment.json` dataset locations stable and pass host-specific artifact paths and service URLs through ignored runtime configuration copies. This file is an inspection record, not an SSH client.

## Model profiles

| Profile | Role and required preparation |
|---|---|
| `models/student.json` | Qwen3.5-4B base with NF4 and LoRA |
| `models/student_b2.json` | Same model/revision, with `adapter_path` set to the shared B2-1 adapter |
| `models/teacher.json` | Tokenizer/config inspection only; local bf16 loading cannot produce Teacher artifacts |
| `models/teacher_service.json` | Fixed FP8 Teacher/RRD endpoint; runtime URL and verified server_identity_path required |
| `models/student_service.json` | Construction-response endpoint; set `base_url` in an ignored runtime copy |
| `models/qwen_guard_4b.json`, `qwen_guard_8b.json`, `llama_guard_12b.json` | Public baselines with native prompts/parsers |

Model revisions are immutable commits. Qwen3.8 uses the configured Qwen3.5-compatible architecture; the generic HF loader reads the model config. Weight loading, NF4 kernels, actual memory, and native Guard behavior require GPU verification. Adapter metadata must name the same base ID/revision and contain `adapter_model.safetensors`.

Services must expose `/v1/chat/completions`, support JSON-object responses, seeds, `chat_template_kwargs.enable_thinking=false`, and report model identity and usage. Load the pinned revision and record server launch settings. A returned model name alone cannot establish weight identity. Use HTTPS or a localhost SSH tunnel. The maintained `scripts/gpu/setup_host.sh` installs the pinned separate vLLM environment; its executed version is recorded in the latest pilot. RRD additionally requires JSON Schema decoding with stage-specific array limits. Generic JSON-object support alone is insufficient. Repeat host acceptance on the offline destination.

Teacher artifacts use only the fixed service; infer --kind teacher --model is rejected. Use runtime profile copies and scripts/record_teacher_server.py to bind observed startup evidence. Keep authentication values only in the process environment. Teacher validation is development evidence, with no mandatory pass/approval procedure.

## Frozen conditions

`experiments/registry.json` is the comparison design, not a training config. Per-arm JSON files in `experiments/` are smoke `ExperimentConfig` inputs with 10-step budgets; the campaign uses `experiments/campaign/`. All real arms use `backend=torch`. B2-1 and B2-2 are the same AI-SFT recipe from the base with 2,000 and 4,000 fixed steps; B3/B3p/B4/B4_no_dynamic share the same references and the B2-1 adapter. B4 no-dynamic disables informative-group filtering. `B2_sft.json` is the 10-step SFT smoke profile for both SFT arms.

The Constitution currently has 41 clauses and 13 harm categories. Do not combine old-policy rubrics, references, or labels with the current hash. The full prompt exceeded the former 8,192-token budget. The fixed Teacher service now declares a 131,072-token context; the latest RRD requests used 24,250-25,680 input tokens, not the full context. Run `scripts/check_prompt_budget.py` with the exact tokenizer, queries and bank before model work; never silently truncate the Constitution. Stop if a revised artifact exceeds its configured budget; any limit or retrieval change requires the applicable recorded decision and capacity verification.

`rrd/default.json` fixes proposal/depth/call limits, discrimination, category/field coverage, and covariance conventions. Its recorded v2 profile uses shrinkage 0.1, ridge 1e-6 and deterministic correlated-criterion removal when raw weights are negative. Every adjustment is recorded and target coverage is rechecked; remaining coverage/numerical failures abort. `max_weight=null` keeps the optional cap inactive. Legacy-v1 remains reproducible.

## Constitution release and protocol

The constitution release is approved and frozen for all 41 clauses; see [the Constitution documentation](../constitution/community_guidelines/README.md). `train-external` validates the full bundle with `require_approved=True`; CPU fixtures never stand in for the release. Reference generation and inference retain their explicit provenance. Unlabeled inference smoke tests do not need Gold answers.

Use the same 1,000 validation inputs for fixed-Teacher quality checks and Student learning-rate, duration and checkpoint selection. Score only against the complete validation Gold release; its 1,000 answers use AI-assisted human annotation with disclosed bulk approval. Neither upstream labels nor Teacher outputs are Gold. The test release is complete with 5,000 answers. Validation scores are development evidence, not independent final evaluation. Campaign design parameters are frozen; `development_selection` points to the per-arm/seed selection records written by `scripts/select_checkpoint.py`. Final-test inference/scoring requires `--protocol configs/protocol.json --selection-record <record>` and refuses any other checkpoint. No Teacher approval record is required.

```bash
python scripts/preflight.py --stage construction --require-ready
python scripts/preflight.py --stage sft --require-ready
python scripts/preflight.py --stage rl --purpose campaign --require-ready
```

Missing settings, files, constitution release, dependencies or CUDA yield exit code 2. A passing preflight is configuration evidence only. `train-external --check-only` adds exact reference/bank/model compatibility checks without loading weights. The CLI retains `--constitution` and legacy `--policy` as aliases for the same input.

## Results

Register every arm/model/seed with `scripts/record_run.py`; it writes `results/runs/<arm>/<model>/seed-<seed>/run_record.json` and appends `results/index.jsonl`.

```bash
python scripts/validate_results.py
python scripts/aggregate_results.py --registry --arm B4 --split test --out results/summaries/B4-test.json
python scripts/compare_arms.py --split test
```

Aggregation requires the frozen protocol and compatible measured results. Mean and sample SD summarize seed variation; they do not replace query-family paired confidence intervals.

## Campaign and statistical plan

[Campaign templates](experiments/campaign/) are frozen `campaign-v2` files; `scripts/campaign.py materialize` resolves their runtime fields into one run's ExperimentConfig, model profile and rubric bank. Seeds 17/29/43, B2-1 2,000 and B2-2 4,000 SFT steps, RL arms 300 steps, SFT 1e-4 / RL 1e-5 and the evaluation grid are frozen in `protocol.json` (amendment 2026-10-21). All RL arms share B2-1 (seed-17 selected checkpoint), reference identity and prompt/model budgets. The confirmatory family is B3 vs B2-1, B3 vs B2-2, B4 vs B3p and B4 vs B4_no_dynamic cost efficiency; exploratory comparisons are B0 vs B2-1, B2-2 vs B2-1, B1 vs B4 and B4 vs B5. Group size 8 and Student 4B vs 8B are exploratory if budget permits. There is no Teacher-size selection.

No arm is compute-matched: B2-2 uses fixed steps. Report token passes and GPU hours of every arm separately. The mu=1 trainer is a REINFORCE-style DAPO adaptation with inactive Clip-Higher. Shared English validation introduces optimistic development bias.

The serving environment is separate: vLLM 0.18.1 uses torch 2.10.0+cu128; train-external uses torch 2.9.1+cu128. Activate the serving venv or prepend its bin directory to PATH so JIT helpers such as ninja can be found. Preserve actual package freezes. FP8 equivalence has not been re-verified on this moderation task; [published FP8 evidence](https://arxiv.org/abs/2411.02355) concerns other models/tasks.

The [v6 revision](../drafts/rrd-candidate-v6/review_packet.md) recorded the generic shared-prompt clarification; its A passed and B was BLOCKED. The subsequent [v7 amendment](../drafts/rrd-candidate-v7/review_packet.md) added two civic inputs; A was BLOCKED on the exception predicate and B was not run. These approvals and outcomes remain historical records. The later approved v8 passed its route/category gate and produced a bounded real bank; use its [approved description revision](../artifacts/rrd/releases/rrd-v8-description-v1/README.md) and the [current execution evidence](../RESEARCH_STATUS.md), preserving all earlier attempts.
