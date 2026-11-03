# Policy-grounded RLAIF for Efficient Small-Model Safety Moderation

This research repository asks whether reinforcement learning improves search-query
safety moderation beyond AI-SFT **under the same Teacher supervision, with every
arm's training cost reported**. The normative **Constitution** is distinct from the
Student's learned **RL policy**.

**Current readiness (2026-11-04 Asia/Seoul): Student construction completed;
RRD stopped on an invalid filter verdict. No complete bank exists.**
The [India continuation](results/public/rrd-v8-india-20261104/README.md) reused all
138 Teacher records unchanged and reproduced the 10/10-route, 14/14-category gate.
It generated **548 Student responses on 137 accepted references**: 307 raw-strict-valid,
498 valid after declared evidence recovery, and 50 still invalid. All are preserved.
RRD exited 2 on call 15 because a redundancy verdict omitted `evidence_family_ids`;
its `keep=false` also contradicted its reason. No repair or operator retry followed.

Clean source `05d744b` passed **254 server tests with no skips**. All **1,451 archive
members** and the 138 imported Teacher hashes were verified locally. The new India
Pod and temporary disk were then deleted under the recorded approval; original
Japanese resources remain preserved. A post-run check also found invalid credential
provisioning (public variable identifiers used as values); correct and verify the
Secrets before another run. No credential values are published.

Historical [A](results/public/rrd-v8-a-20261103/README.md),
[B startup failure](results/public/rrd-v8-b-20261103/README.md) and
[capacity failures](results/public/rrd-v8-continuation-20261103/README.md) remain unchanged.
The owner-approved RRD JSON Schema contract and exact Teacher/Student reuse are
implemented and locally checked. The latest
[H100 deployment and cleanup](results/public/rrd-v8-host-cleanup-20261104/README.md)
removed four obsolete project Pods while preserving the 300GB network volume.
The new host passed hardware checks but stopped before installation or model calls:
`HF_TOKEN` passes syntax, while `MODEL_API_KEY` has outer whitespace. The owner
approved a wrapper-only trim; the prepared fix has not executed because the next
allocation was refused for capacity. No additional approval is needed for this fix.
The new Pod was deleted after evidence verification; cumulative estimated usage
at cleanup is $26.51 of $40, plus retained storage. HF authentication is unverified.
The new RRD contract has not executed on a model. Server connection alone is insufficient: complete the
RRD continuation, existing G1 review of
measured bank weights, shared-validation reassessment, 32 train-only references and
real SFT/RL interruption/resume, then offline destination-H100 acceptance.
**49,000-reference generation, campaign and final-test evaluation have not started.**
See the [readiness report](RESEARCH_STATUS.md), [GPU runbook](configs/gpu_runbook.md)
and [closed-network handoff](configs/closed_network_handoff.md).

| Start here | Contents |
|---|---|
| [Readiness](RESEARCH_STATUS.md) | Gate G1, measured development evidence, proposal coverage, next actions |
| [GPU runbook](configs/gpu_runbook.md) | Every GPU command in order: host setup, RRD pilot, references, smoke, campaign, final test, figures |
| [Setup and experiment configuration](configs/README.md) | Installation, model identities, credentials, and experiment arms |
| [Implementation architecture](src/policy_rlaif/README.md) | Execution path, reward/sampling semantics, and limitations |
| [Data](data/README.md) | Query snapshots, provenance, licenses, and AI-assisted human annotation |
| [Constitution](constitution/community_guidelines/README.md) | Source adaptation, design rationale, and approval records |

## Research design

```mermaid
flowchart LR
    P[Approved Constitution] --> R[Independent RRD construction]
    R --> B[Frozen rubric bank]
    P --> T[Fixed Teacher]
    B --> T
    T --> F[Fixed train references]
    F --> S[B2-1 AI-SFT 2,000 steps]
    F --> L[B2-2 AI-SFT 4,000 steps]
    S --> A[B3 Scalar RLAIF]
    S --> C[B4 RRD RLAIF]
    A --> E[Held-out Gold evaluation]
    C --> E
    S --> E
    L --> E
```

| Arm | Purpose |
|---|---|
| B0 | Qwen3.5-4B before task alignment |
| B1 | Public Qwen3Guard-Gen 4B/8B and Llama Guard 4 12B baselines |
| B2-1 | AI-SFT on fixed Teacher references, 2,000 steps; its seed-17 checkpoint initializes every RL arm |
| B2-2 | The same AI-SFT recipe trained longer, a fixed 4,000 steps (longer-SFT control, not compute-matched) |
| B3 | Scalar-reward RLAIF starting from B2-1 |
| B4 | RRD structured-reward RLAIF starting from the same B2-1 |
| B5 | Fixed Teacher; Qwen3.8-27B; development checks use shared validation |

B3p adds the structured path's decision penalties to B3; B4_no_dynamic turns Dynamic Sampling off. B2-2 and B3p were added after the proposal; campaign numbers are frozen in `configs/protocol.json`. The 2026-10-21 amendment (recorded in the protocol before any campaign run) removed the manual-reward (C2) and uniform-weight (C3) controls and merged the continued-SFT control (C1) into B2-1/B2-2 with fixed step counts, so manual-vs-RRD rubrics and WU-vs-uniform weights are not separately tested. The global reference-agreement RRD bank and single-device DAPO loop are explicit research adaptations. They do not establish replication of the source papers or empirical benefits.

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

Optional torch/Hugging Face tests skip when their dependencies are absent. The CPU demo is synthetic and mock, with `measured=false`; it performs no model training. [CI](.github/workflows/ci.yml) also runs CPU tensor and tiny random-weight model tests. [GPU commands](configs/gpu_runbook.md) require a separate CUDA environment.

## Data and evidence

[English Search v2](data/corpus/english_search_v2/README.md) contains 49,000 train inputs, 1,000 RRD inputs, 1,000 shared validation inputs, and 5,000 final-evaluation candidates, including 1,000 challenge cases. The 70/20/10 allocation of short searches, longer search phrases, and original requests is a design choice, not a measured search-log distribution. Upstream labels are selection metadata; **1,000 validation answers and 5,000 test answers are available. Campaign training references and a real RRD bank remain outstanding**. The fixed Qwen 27B Teacher and Student selection share validation as development evidence. Unlabeled validation inputs support GPU smoke tests; final test stays sealed until each compared arm has a selection record. The annotation is AI-assisted with disclosed bulk approval, not independent initial human judgments. See [query and Gold roles](data/README.md).

The current Constitution has 41 clauses and 13 harm categories. Its source text, approved release record, query text, dataset provenance, and licenses are preserved. Experimental outputs and checkpoints belong in ignored `outputs/`; `scripts/record_run.py` registers one record per arm/model/seed under `results/runs/` and `results/index.jsonl`. Retained preparation evidence is in `results/public/`; a validated rubric bank is published under `artifacts/rrd/releases/`.

The [English](paper/en/main.tex) and [Korean](paper/ko/main.tex) manuscripts report measured development results and keep unmeasured campaign results as TBD. The original Korean [research proposal](references/research_proposal.pdf) is preserved as source evidence. Model and dataset licenses remain separate; no repository-wide code license has been selected by the authors.

Method references: [Constitutional AI](https://arxiv.org/abs/2212.08073), [RLAIF](https://proceedings.mlr.press/v235/lee24t.html), [RRD](https://arxiv.org/abs/2602.05125), [DAPO](https://arxiv.org/abs/2503.14476).
