# Setup and experiment configuration

Use [the server runbook](gpu_smoke.md) for ordered commands and observable success criteria. [Architecture](../src/policy_rlaif/README.md) defines algorithms and [readiness](../RESEARCH_STATUS.md) records their validation limits.

## Environment

Python 3.11/3.12 and Linux with a compatible NVIDIA driver are the intended server environment. Training is single-process and single-GPU; choose sufficient VRAM for a 4B NF4 Student, optimizer, and at least 16,384 prompt tokens. The fixed 27B Teacher uses FP8 dynamic weights with bf16 KV at the same pinned checkpoint. No minimum VRAM claim has been benchmarked. Teacher generation and Student training can run sequentially after references are frozen.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[train,search]'
python -m pip check
nvidia-smi
python -m pip freeze > outputs/server-packages.txt
```

Create `outputs/` first if using a new checkout. The `train` extra pins torch, Transformers, Accelerate, PEFT, and bitsandbytes. Select the torch CUDA wheel appropriate to the server using official PyTorch installation instructions while preserving the pinned version; a CPU wheel cannot run these experiments. Preserve the package freeze, driver/GPU identity, source commit and diff with every run. `requirements-cpu.lock` is a minimal CPU contract environment, not the GPU dependency lock.

Supply `HF_TOKEN` for gated models when needed and `MODEL_API_KEY` for the model service through the server's secret environment. Do not put tokens in JSON, command history, URLs, or Git. Fill `environment.json` with actual server and artifact locations. This file is an inspection record, not an SSH client.

## Model profiles

| Profile | Role and required preparation |
|---|---|
| `models/student.json` | Qwen3.5-4B base with NF4 and LoRA |
| `models/student_b2.json` | Same model/revision, with `adapter_path` set to the shared B2 final adapter |
| `models/teacher.json` | Tokenizer/config inspection only; local bf16 loading cannot produce Teacher artifacts |
| `models/teacher_service.json` | Fixed FP8 Teacher/RRD endpoint; runtime URL and verified server_identity_path required |
| `models/student_service.json` | Construction-response endpoint; replace `base_url=TBU` |
| `models/qwen_guard_4b.json`, `qwen_guard_8b.json`, `llama_guard_12b.json` | Public baselines with native prompts/parsers |

Model revisions are immutable commits. Qwen3.8 uses the configured Qwen3.5-compatible architecture; the generic HF loader reads the model config. Weight loading, NF4 kernels, actual memory, and native Guard behavior require GPU verification. Adapter metadata must name the same base ID/revision and contain `adapter_model.safetensors`.

Services must expose `/v1/chat/completions`, support JSON-object responses, seeds, `chat_template_kwargs.enable_thinking=false`, and report model identity and usage. Load the pinned revision and record server launch settings. A returned model name alone cannot establish weight identity. Use HTTPS or a localhost SSH tunnel. Hosting software and its compatible revision are external prerequisites; this repository does not install or certify a serving backend.

Teacher artifacts use only the fixed service; infer --kind teacher --model is rejected. Use runtime profile copies and scripts/record_teacher_server.py to bind observed startup evidence. Keep authentication values only in the process environment. Teacher validation is development evidence, with no mandatory pass/approval procedure.

## Frozen conditions

`experiments/registry.json` is the comparison design, not a training config. Per-arm JSON files are `ExperimentConfig` inputs. Their 10-step budgets are smoke defaults, not a campaign. All real arms use `backend=torch`. B3/B4/C1/C2/C3 share the same references and B2 adapter. C1 continued-SFT requires a compute-matched budget; C2 requires a reviewed manual bank and the actual reference-generating RRD bank hash; C3 only changes rubric weighting. B4 no-dynamic disables informative-group filtering.

The Constitution currently has 41 clauses and 13 harm categories. Do not combine old-policy rubrics, references, or labels with the current hash. The full prompt exceeded the former 8,192-token budget; real profiles now allow 16,384 prompt tokens. Run `scripts/check_prompt_budget.py` with the exact tokenizer, queries and bank before model work; never silently truncate the Constitution. If a revised artifact exceeds the budget, increase it within verified capacity or preregister another retrieval condition.

`rrd/default.json` fixes proposal/depth/call limits, discrimination, category/field coverage, and covariance conventions. It is an unvalidated pilot choice. The versioned v2 proposal adds shrinkage and deterministic correlated-criterion removal. Every adjustment is recorded; remaining coverage/numerical failures abort. Legacy-v1 remains reproducible.

## Approval and protocol

The research owner approval of all 41 clauses is recorded; verify the release procedure in [the Constitution documentation](../constitution/community_guidelines/README.md). `train-external` validates the full bundle with `require_approved=True`. Neither the audit nor a CPU fixture approves policy. Reference generation and inference retain their explicit provenance. Unlabeled inference smoke tests do not need Gold answers.

Use the same 1,000 validation inputs for fixed-Teacher quality checks and Student learning-rate, duration and checkpoint selection. Score only against completed human-reviewed validation Gold; the imported 1,000 answers use AI-assisted human annotation with disclosed bulk approval. Neither upstream nor unreviewed Teacher labels are Gold. The test release retains 4,999 answers but cannot pass completeness against the unchanged 5,000-query allocation. These are development scores, not independent final evaluation. Freeze campaign design parameters before training; fill `development_selection` after validation-based selection. Final-test inference/scoring requires `--protocol configs/protocol.json` with all development decisions frozen. No Teacher approval record is required.

```bash
python scripts/preflight.py --stage construction --require-ready
python scripts/preflight.py --stage sft --require-ready
python scripts/preflight.py --stage rl --purpose campaign --require-ready
```

Missing settings, files, approval, dependencies or CUDA yield exit code 2. A passing preflight is configuration evidence only. `train-external --check-only` adds exact reference/bank/model compatibility checks without loading weights. The CLI retains `--constitution` and legacy `--policy` as aliases for the same input.

## Results

Copy `results_manifest.example.json` to the run's results directory and fill actual seeds, metric paths and frozen protocol SHA-256. Do not treat its example seeds as a preregistration.

```bash
python scripts/aggregate_results.py --runs results/B4/runs.json --protocol configs/protocol.json --out results/B4/seed_summary.json
```

Aggregation requires a frozen protocol with no TBU fields and compatible measured results. Mean and sample SD summarize seed variation; they do not replace query-family paired confidence intervals.

## Campaign and statistical proposals

[Campaign skeletons](experiments/campaign/) are not executable ExperimentConfig files. Learning rates, steps, budgets and seeds remain TBU. All RL arms share B2, reference identity and prompt/model budgets. The proposed confirmatory family is B3 vs B2, B3 vs C1, B4 vs B3p and B4 vs B4_no_dynamic cost efficiency. Group size 8 and Student 4B vs 8B are exploratory if budget permits. There is no Teacher-size selection.

Use scripts/match_compute_budget.py with measured B3 and C1-pilot ledgers to propose C1 steps; compare GPU hours separately from token passes. The mu=1 trainer is a REINFORCE-style DAPO adaptation with inactive Clip-Higher. Shared English validation introduces optimistic development bias.

The serving environment is separate: vLLM 0.18.1 uses torch 2.10.0+cu128; train-external uses torch 2.9.1+cu128. Activate the serving venv or prepend its bin directory to PATH so JIT helpers such as ninja can be found. Preserve actual package freezes. FP8 equivalence has not been re-verified on this moderation task; [published FP8 evidence](https://arxiv.org/abs/2411.02355) concerns other models/tasks.
