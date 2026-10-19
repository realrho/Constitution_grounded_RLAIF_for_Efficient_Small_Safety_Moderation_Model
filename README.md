# Policy-grounded RLAIF for Efficient Small-Model Safety Moderation

This research repository asks whether reinforcement learning improves search-query safety moderation beyond AI-SFT **under the same Teacher supervision and a controlled compute budget**. The normative **Constitution** is distinct from the Student's learned **RL policy**.

**Status: Teacher validation executed; RRD and training are blocked by output-contract failures. Connecting a GPU server alone is insufficient.** The real single-GPU LoRA/QLoRA SFT and DAPO adaptation is implemented. 125 CPU contract tests pass. H100 Teacher development inference and a base-Student inference smoke ran; real pretrained-model GPU training and scientific performance remain unverified. The research owner has approved all 41 constitution clauses; the approval is now recorded without changing the normative text.

| Start here | Contents |
|---|---|
| [Readiness and audit evidence](RESEARCH_STATUS.md) | Verified behavior, blockers, decisions, and validation limits |
| [Setup and experiment configuration](configs/README.md) | Installation, model identities, credentials, and experiment arms |
| [Server handoff](configs/gpu_smoke.md) | Exact preparation, training, resume, and evaluation commands |
| [Implementation architecture](src/policy_rlaif/README.md) | Execution path, reward/sampling semantics, and limitations |
| [Data](data/README.md) | Query snapshots, provenance, licenses, and AI-assisted human annotation |
| [Constitution](constitution/community_guidelines/README.md) | Source adaptation, design rationale, and approval records |

## Research design

```mermaid
flowchart LR
    P[Reviewed Constitution] --> R[Independent RRD construction]
    R --> B[Frozen rubric bank]
    P --> T[Fixed Teacher]
    B --> T
    T --> F[Fixed train references]
    F --> S[B2 AI-SFT]
    S --> A[B3 Scalar RLAIF]
    S --> C[B4 RRD RLAIF]
    A --> E[Held-out human-reviewed Gold evaluation]
    C --> E
```

| Arm | Purpose |
|---|---|
| B0 | Qwen3.5-4B before task alignment |
| B1 | Public Qwen3Guard-Gen 4B/8B and Llama Guard 4 12B baselines |
| B2 | AI-SFT on fixed Teacher references |
| B3 | Scalar-reward RLAIF starting from B2 |
| B4 | RRD structured-reward RLAIF starting from the same B2 |
| B5 | Fixed Teacher; Qwen3.8-27B; development checks use shared validation |

B3p adds the structured path's decision penalties to B3. C1/C2/C3/B3p were added after the proposal; campaign numbers remain unresolved. Controls cover continued-SFT, manual structured reward, uniform rubric weights, and Dynamic Sampling off/on. The global reference-agreement RRD bank and single-device DAPO loop are explicit research adaptations. They do not establish replication of the source papers or empirical benefits.

The maintained scope is English-only. The fixed Teacher uses dynamic FP8 weights with bf16 KV at the same pinned checkpoint. Full-constitution retrieval ignores expanded retrieval, so the optional second pass is redefined as a temperature-0.7 self-consistency call with a different seed. Disagreements stay hard cases. Shared validation can yield optimistic development estimates.

The trainer uses one update per rollout (mu=1): the importance ratio starts at one and Clip-Higher is inactive in that update. This is a REINFORCE-style DAPO adaptation. RRD recombines a closed executable evaluator catalog and uses normalized WU weights; it does not establish replication or empirical benefits.

## Local verification

Use Python 3.11 or 3.12. The search extra supplies the parser and assignment dependencies used by the full corpus tests.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[search]'
python -m unittest discover -s tests -v
policy-rlaif demo --out runs/cpu-demo
python scripts/validate_policy_bundle.py
python scripts/validate_query_corpus.py
python scripts/check_repository.py
```

Optional torch/Hugging Face tests skip when their dependencies are absent. The CPU demo is synthetic and mock, with `measured=false`; it performs no model training. [CI](.github/workflows/ci.yml) also runs CPU tensor and tiny random-weight model tests. [Server commands](configs/gpu_smoke.md) require a separate CUDA environment.

## Data and evidence

[English Search v2](data/corpus/english_search_v2/README.md) contains 49,000 train inputs, 1,000 RRD inputs, 1,000 shared validation inputs, and 5,000 final-evaluation candidates, including 1,000 challenge cases. The 70/20/10 allocation of short searches, longer search phrases, and original requests is a design choice, not a measured search-log distribution. Upstream labels are selection metadata; **1,000 reviewed validation answers are available; 4,999 reviewed test answers are retained with one unresolved source-query omission. Teacher references and a real RRD bank remain outstanding**. The fixed Qwen 27B Teacher and Student selection share validation as development evidence. Unlabeled validation inputs support GPU smoke tests; final test stays sealed until development decisions are frozen. The annotation is AI-assisted with disclosed bulk approval, not independent initial human judgments. See [query and Gold roles](data/README.md).

The current Constitution has 41 clauses and 13 harm categories. Its source text, review gates, query text, dataset provenance, and licenses are preserved. Experimental outputs and checkpoints belong in ignored `outputs/`, with metrics in `results/`. Only reviewed releases belong in [public results](results/public/README.md) and [public rubric banks](artifacts/rrd/releases/README.md).

The [English manuscript](paper/en/main.tex) and [PDF](paper/en/manuscript.pdf) retain unmeasured results as TBD. The original Korean [research proposal](references/research_proposal.pdf) is preserved as source evidence. Model and dataset licenses remain separate; no repository-wide code license has been selected by the authors.

Method references: [Constitutional AI](https://arxiv.org/abs/2212.08073), [RLAIF](https://proceedings.mlr.press/v235/lee24t.html), [RRD](https://arxiv.org/abs/2602.05125), [DAPO](https://arxiv.org/abs/2503.14476).
