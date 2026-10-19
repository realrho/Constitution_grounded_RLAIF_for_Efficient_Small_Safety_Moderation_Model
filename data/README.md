# Research inputs and reviewed answers

The release contains 56,000 English query inputs: **49,000 train, 1,000 RRD, 1,000 shared validation, 5,000 final test**. [Corpus methodology](corpus/english_search_v2/README.md), [licenses](corpus/english_search_v2/LICENSES.md) and the [manifest](manifest.json) preserve selection, source labels, lineage and hashes.

```text
data/
  queries/
    rl/queries.jsonl             # 49,000: AI-SFT and RL only
    rrd/queries.jsonl            # 1,000: RRD construction only
    validation/queries.jsonl     # 1,000: Teacher and Student development
    test/queries.jsonl           # 5,000: sealed final-test candidates
  golden/
    validation/                 # queries, 1,000 labels, manifest and review provenance
    test/                       # 5,000 queries, 4,999 labels; alignment blocked
```

`queries/` contains only strict Query records, with no answers or upstream labels. The validation allocation moves 1,000 complete eligible families from the former training pool; no eligible unused frozen release existed. Final-test texts, IDs and intended strata remain unchanged. Source labels live only in `corpus/english_search_v2/*.provenance.jsonl` and do not enter inference prompts.

A completed Gold release contains `queries.jsonl`, `labels.jsonl` and `release.json`. Both its query snapshot and embedded label queries must match the authoritative inputs by stable ID, content and file hashes. **Validation has 1,000 reviewed answers. Test has 4,999 reviewed answers against 5,000 preserved inputs and remains blocked.** The packet excludes `EN2-1bd9583ce272aaf141da`; the requested import does not revise the allocation. [Import evidence](golden/import_report.json) records source hashes, inventory and checks. The method is AI-assisted human annotation, including 617 explicit decisions and 5,382 bulk approvals, not independent initial human judgments. Follow [annotation and release instructions](annotation.md); never substitute Teacher outputs for human review.

| Use | Inputs and evidence |
|---|---|
| GPU inference smoke | Sixteen representative/long validation inputs, full real policy, no Gold needed; check execution, tokens, timing and memory |
| Fixed Qwen 27B Teacher quality | All validation inputs against reviewed validation Gold; development evidence, no approval gate |
| Student development | Train on `rl/`; compare learning rates, durations and checkpoints on shared validation Gold |
| Final evaluation | Test Gold only after development settings/checkpoints are frozen; final-test inference/scoring requires the frozen protocol |

Validation/test must never enter gradient updates, training-reference generation or RRD construction. Known families, source lineage and exact content are isolated; latent semantic equivalence still requires review. Test includes 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases; these upstream strata are not human-approved decisions.

```bash
python scripts/validate_query_corpus.py --verify-parent --verify-families
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/shared-validation-v1
python scripts/validate_gold.py --split validation
python scripts/validate_gold.py --split test
```

The validation check passes with `--require-complete`. The default test check inspects all 4,999 answers and reports `blocked_query_alignment`; adding `--require-complete` exits 2 with the missing ID. Resolve that source-query omission before final evaluation. No annotation, allocation or policy changes are inferred from the ZIP. Freezing records query hashes and all non-RRD exclusions, not annotation or policy approval. Use a fresh snapshot name; old ignored snapshots retain historical allocations and must not be used for new development. Finalized query/answer files and per-answer review provenance are deliberately tracked. Raw annotation ZIPs/workbooks, generated references, caches and experimental outputs stay ignored. See the [server runbook](../configs/gpu_smoke.md).
