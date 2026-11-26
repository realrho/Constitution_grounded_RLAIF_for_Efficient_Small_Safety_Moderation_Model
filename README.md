# Policy-grounded RLAIF for Small-Model Safety Moderation

Compare fixed Teacher supervision, AI-SFT, scalar RLAIF and structured RRD rewards
for English search-query moderation. The Constitution is the normative policy;
the Student learns a separate model policy.

**The main campaign has run (run `fast1`, 2026-11-16 to 2026-11-25) under a reduced,
amended protocol: 8 of the 18 planned training runs.** Its 12 result records are in
the [results registry](results/README.md), and the
[campaign record](results/public/campaign-fast1-20261125/README.md) gives the executed
scope, the approval and the final-test results. No improvement of RLAIF over AI-SFT
was confirmed within the executed scope, and the confirmatory tests of the RRD reward
could not be performed because their control arms were not run.

| Start here | Purpose |
|---|---|
| [H100 setup and experiment guide — Korean HTML](docs/h100_experiment_guide_ko.html) | Sequential commands, driver setup, completion messages and error recovery; download/open in a browser |
| [Research status](RESEARCH_STATUS.md) | Current measurements and remaining limitations |
| [GPU runbook](configs/gpu_runbook.md) | Canonical commands, frozen campaign and evaluation order |
| [Dependency locks](configs/dependencies/README.md) | Pinned connected-server client and serving environments |
| [Architecture](src/policy_rlaif/README.md) · [Configuration](configs/README.md) | Execution path, reward/sampling semantics and model identities |
| [Data](data/README.md) · [Annotation](data/annotation.md) | Split isolation, labels, provenance and licenses |
| [Results](results/public/README.md) · [Manuscript](paper/README.md) | Campaign record, measured preparation evidence and research text |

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
Qwen3.5-4B (bf16 LoRA; NF4 QLoRA before amendment-2026-11-10-schedule-reduction). Use the [versioned seven-criterion RRD bank](artifacts/rrd/releases/rrd-v8-description-v1/README.md).
The Teacher generates training references once; Student RL uses those references
and executable rewards without calling the Teacher during updates.

The frozen campaign uses seeds 17/29/43: B2-1 SFT 2,000 steps, B2-2 SFT 4,000 steps,
and B3/B3p/B4/B4_no_dynamic RL 300 steps. Every RL arm starts from the selected
B2-1 seed-17 checkpoint. B0, B1 and B5 are evaluation baselines. See
[protocol](configs/protocol.json) for selection and statistical comparisons.
Under amendment-2026-11-10-schedule-reduction the campaign executed eight of these
18 runs: B2-1 and B3 at all three seeds, and B2-2 and B4 at seed 17. B3p and
B4_no_dynamic were not run.
No arm is compute-matched. The single-update DAPO adaptation has inactive
Clip-Higher at its initial ratio of one; source-paper replication is not claimed.

B1 comprises Qwen3Guard-Gen 4B and 8B only, under the owner-approved 2026-11-05
protocol amendment before campaign/final-test execution. Both sizes are reported;
this comparison does not establish cross-family Guard performance.

## Connected H100 setup and execution

The campaign itself ran on a closed-network host that the operator installed
offline, so the connected procedure below was not used for it. It remains the
documented path for a connected server.

After the PR is merged, the owner downloads **main → Code → Download ZIP** and
sends the original archive to the operator. On the Linux x86_64 H100 80GB host,
save it as `~/rlaif-main.zip`. The operator needs no private GitHub repository
credentials. Outbound HTTPS to **public GitHub release assets**, **PyPI and wheel
hosts**, and **Hugging Face and its model download hosts** is required.

```bash
archive="$HOME/rlaif-main.zip"
mkdir "$HOME/rlaif-run" &&
unzip -q "$archive" -d "$HOME/rlaif-run" &&
cd "$HOME/rlaif-run/Policy_grounded_RLAIF_for_Efficient_Small_Safety_Moderation_Model-main" &&
bash scripts/gpu/setup_experiment.sh --source-zip "$archive"
```

The installer checks the existing driver/tools, creates separate `.venv` and
`.venv-serving`, installs the recorded CUDA 12.8 dependency locks, downloads all
four pinned models into `.model-cache/huggingface`, and verifies upstream file
identities. It runs no pretrained inference or training. Driver/root changes are
manual; Python 3.11 or uv must be available. See the [HTML setup instructions](docs/h100_experiment_guide_ko.html#transfer)
for installed/missing-driver branches and Python setup. Use `--cache /data/huggingface`
to select storage, and repeat the same setup arguments with `--resume` after interruption.

```bash
.venv/bin/python scripts/gpu/run_experiment.py plan
.venv/bin/python scripts/gpu/run_experiment.py acceptance --run-id first --execute
```

Later explicit units are `references`, `sft`, `rl`, `final` and `export`; none
starts the following unit. The local Teacher API key is generated in memory.
Acceptance uses 16 unlabeled validation queries and the original 32 train-only
smoke input IDs. Supply existing answers through setup's `--smoke-references`
option to reuse them; otherwise acceptance creates a fresh 32-input release.
That new release does not replace historical evidence, and partial/invalid
results are never silently resampled. Main references still use only train data.

The [HTML guide](docs/h100_experiment_guide_ko.html#resume) explains checkpoint
resume, output locations and verified result export. New setup/units have local
regression coverage but have not run end-to-end on the target GPU. Disconnected
archive-transfer tools remain optional in [the separate handoff reference](configs/closed_network_handoff.md).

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
