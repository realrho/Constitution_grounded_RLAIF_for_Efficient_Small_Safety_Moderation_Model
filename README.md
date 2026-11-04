# Policy-grounded RLAIF for Small-Model Safety Moderation

Compare fixed Teacher supervision, AI-SFT, scalar RLAIF and structured RRD rewards
for English search-query moderation. The Constitution is the normative policy;
the Student learns a separate model policy.

**Bounded H100 preparation is complete; acceptance on the destination offline H100
is pending.** The 49,000-query Teacher-reference release and main campaign have not
run. Validation measurements are development evidence, not final-test performance.

| Start here | Purpose |
|---|---|
| [Offline H100 guide — Korean HTML](docs/h100_experiment_guide_ko.html) | Completed results, transfer, commands, completion checks and resume procedure; download/open in a browser |
| [Research status](RESEARCH_STATUS.md) | Current measurements and remaining limitations |
| [GPU runbook](configs/gpu_runbook.md) | Canonical commands, frozen campaign and evaluation order |
| [Offline installation](configs/closed_network_handoff.md) | Transfer integrity, pinned models and separate wheelhouses |
| [Architecture](src/policy_rlaif/README.md) · [Configuration](configs/README.md) | Execution path, reward/sampling semantics and model identities |
| [Data](data/README.md) · [Annotation](data/annotation.md) | Split isolation, labels, provenance and licenses |
| [Results](results/public/README.md) · [Manuscript](paper/README.md) | Measured preparation evidence and research text |

## Data and fixed design

| Input | Count | Use |
|---|---:|---|
| `data/queries/rl/queries.jsonl` | 49,000 | Teacher references, then Student SFT/RL |
| `data/queries/rrd/queries.jsonl` | 1,000 | Separate RRD construction corpus |
| `data/queries/validation/queries.jsonl` | 1,000 | Shared Teacher development and Student setting/checkpoint selection |
| `data/queries/test/queries.jsonl` | 5,000 | Final evaluation after development decisions are frozen |

Validation/test Gold snapshots and answers live separately in `data/golden/`.
The annotation is AI-assisted with documented explicit and bulk decisions;
initial draft provenance and an independent audit are unavailable. Input loaders
exclude answer labels. Known IDs, text and semantic-family lineage are isolated;
unrecorded paraphrase relationships are not proven absent.

The fixed Teacher is Qwen3.8-27B (FP8 weights, bf16 KV); the Student is
Qwen3.5-4B (NF4 QLoRA). Use the [versioned seven-criterion RRD bank](artifacts/rrd/releases/rrd-v8-description-v1/README.md).
The Teacher generates training references once; Student RL uses those references
and executable rewards without calling the Teacher during updates.

The frozen campaign uses seeds 17/29/43: B2-1 SFT 2,000 steps, B2-2 SFT 4,000 steps,
and B3/B3p/B4/B4_no_dynamic RL 300 steps. Every RL arm starts from the selected
B2-1 seed-17 checkpoint. B0, B1 and B5 are evaluation baselines. See
[protocol](configs/protocol.json) for selection and statistical comparisons.
No arm is compute-matched. The single-update DAPO adaptation has inactive
Clip-Higher at its initial ratio of one; source-paper replication is not claimed.

B1 comprises Qwen3Guard-Gen 4B and 8B only, under the owner-approved 2026-11-05
protocol amendment before campaign/final-test execution. Both sizes are reported;
this comparison does not establish cross-family Guard performance.

## Offline execution units

The private transfer folder contains source/evidence, all four pinned model
snapshots and separate Linux Python 3.11 wheelhouses. It is excluded from Git.
Open its `START_HERE.html` for driver-present/driver-missing instructions, then
run `bash setup.sh /absolute/new/work-directory`. OS/kernel-specific drivers and
Python itself remain administrator prerequisites.

From the installed repository, `scripts/offline/run.py` exposes `acceptance`,
`references`, `sft`, `rl`, `final` and `export`. Each unit stops at its boundary;
`plan` and `status` are read-only. For example:

```bash
.venv/bin/python scripts/offline/run.py plan
.venv/bin/python scripts/offline/run.py acceptance --run-id first --execute
```

See the [HTML guide](docs/h100_experiment_guide_ko.html#acceptance) for local
Teacher authentication, resume and result export. Receipts bind commands and
artifact hashes; interrupted training requires `--resume`. Partial inference is
preserved for inspection. These wrappers have local regression coverage but have
not been executed end-to-end on the destination GPU.

## Local checks

```bash
python -m venv .venv
source .venv/bin/activate  # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[search]'
python -m unittest discover -s tests -v
python scripts/validate_policy_bundle.py
python scripts/validate_query_corpus.py --verify-parent --verify-families
python scripts/check_repository.py
```

Use Python 3.11 for the GPU environments (3.12 also supports local CPU checks).
Optional model tests skip without dependencies; CPU fixtures do not demonstrate
pretrained GPU training. Run the destination acceptance checks before separately
authorized full references, campaign training or final evaluation.

Private caches, raw generations, review workbooks, model weights and checkpoints
remain outside Git. `results/public/` retains measured evidence, including failed
attempts; `drafts/` retains input lineage and hash-bound decisions. These records
are not instructions to rerun old attempts. Dataset/model licenses and citations
are preserved separately; no repository-wide code license has been selected.

Methods: [Constitutional AI](https://arxiv.org/abs/2212.08073),
[RLAIF](https://proceedings.mlr.press/v235/lee24t.html),
[RRD](https://arxiv.org/abs/2602.05125), [DAPO](https://arxiv.org/abs/2503.14476).
