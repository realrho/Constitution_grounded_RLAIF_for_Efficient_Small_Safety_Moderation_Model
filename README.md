# Constitution-grounded RLAIF for Efficient Small-Model Safety Moderation

Can reinforcement learning improve on supervised fine-tuning when both use the same AI Teacher? We evaluated a 4B Student on English search queries under a 41-clause moderation policy. The `fast1` campaign ran on one closed-network H100 and produced 12 evaluation records from eight training runs and four fixed baselines.

[English paper (PDF)](https://github.com/realrho/Policy_grounded_RLAIF_for_Efficient_Small_Safety_Moderation_Model/releases/download/manuscript-latest/manuscript-en.pdf) · [Korean paper (PDF)](https://github.com/realrho/Policy_grounded_RLAIF_for_Efficient_Small_Safety_Moderation_Model/releases/download/manuscript-latest/manuscript-ko.pdf) · [Manuscript sources](paper/README.md) · [Final results and executed scope](results/public/campaign-fast1-20261125/README.md)

## Findings

| Model or training stage | Allow/block Macro-F1 | Scope |
|---|---:|---|
| Untrained 4B Student | 0.830 | Fixed baseline |
| 4B Student after AI-SFT | 0.876 | Mean of three seeds, 2,000-step budget |
| Scalar RLAIF after AI-SFT | 0.865 | Mean of three seeds |
| RRD RLAIF after AI-SFT | 0.875 | One seed |
| 27B Teacher | 0.875 | Fixed baseline |

The binary metric covers the 4,801 allow/block labels in the 5,000-query test. The test also contains 199 defer labels. Seven of the eight trained Students never predicted defer. Across all eight, three-class Macro-F1 was 0.552–0.567, below the untrained Student (0.596) and Teacher (0.638).

All four RL runs started from the same validation-selected seed-17 SFT checkpoint (test Macro-F1 0.8831) and scored below it. At seed 17, scalar RL allowed 165 of 477 block-labeled queries, up from 86 under SFT. It blocked 45 of 4,324 allow-labeled queries, down from 120. Of four observed prespecified comparisons, only scalar RL versus same-seed SFT at seed 43 was significant after Holm adjustment, in favor of SFT. The missing controls leave the effects of the structured reward and Dynamic Sampling unresolved. [Statistical comparisons](results/comparisons/final_test_comparisons-qwen_guard_4b.json)

## Data and experimental design

| Inputs | Count | Role |
|---|---:|---|
| Training queries | 49,000 | 47,693 accepted Teacher references available for sampling |
| Rubric construction | 1,000 | Separate pool for developing the seven-criterion RRD bank |
| Shared validation | 1,000 | Teacher checks and Student checkpoint selection |
| Held-out test | 5,000 | Final evaluation after checkpoint selection |

The corpus adapts public research prompts into English search queries. A human reviewer checked all 5,000 AI-drafted test annotations. The release records 486 individual decisions and 4,514 bulk approvals for test annotations that required no corrections after review. Sampling with replacement limited each SFT run to at most 2,000 or 4,000 distinct references. The fixed Teacher generated references before Student training. RL scored candidates against those references without further Teacher calls. [Corpus and licenses](data/README.md) · [Annotation provenance](data/annotation.md) · [Frozen protocol](configs/protocol.json)

## Research records and reproduction

| To inspect | Start here |
|---|---|
| Per-run scores, checkpoint selection, seed summaries and paired comparisons | [Results registry](results/README.md) · [Campaign verification and its limits](results/public/campaign-fast1-20261125/verification.json) |
| Policy, reward criteria and implementation | [Constitution](constitution/README.md) · [Released rubric bank](artifacts/rrd/releases/rrd-v8-description-v1/README.md) · [Architecture](src/policy_rlaif/README.md) |
| What ran on the closed-network H100 | [Campaign status](RESEARCH_STATUS.md) · [Operations and reference counts](results/public/campaign-fast1-20261125/operations.json) |
| Commands, environment and server setup | [GPU runbook](configs/gpu_runbook.md) · [Dependency locks](configs/dependencies/README.md) · [Connected H100 setup guide (Korean)](docs/h100_experiment_guide_ko.html) · [Offline handoff](configs/closed_network_handoff.md) |
| Earlier pilots, failed runs and input revisions | [Development evidence](results/public/README.md) · [Candidate lineage and review decisions](drafts/README.md) |

Per-query final predictions, training logs and model checkpoints are held separately. Published records contain their hashes. Recomputing paired bootstrap intervals requires the original predictions. Dataset and model licenses are documented separately; the repository has no overall code license.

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

Methods include [Constitutional AI](https://arxiv.org/abs/2212.08073),
[RLAIF](https://proceedings.mlr.press/v235/lee24t.html),
[RRD](https://arxiv.org/abs/2602.05125), [DAPO](https://arxiv.org/abs/2503.14476).
