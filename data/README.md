# Research inputs and Gold answers

The release contains 56,000 English query inputs: **49,000 train, 1,000 RRD, 1,000 shared validation, 5,000 final test**. [Corpus methodology](corpus/english_search_v2/README.md), [licenses](corpus/english_search_v2/LICENSES.md) and the [manifest](manifest.json) preserve selection, source labels, lineage and hashes.

```text
data/
  queries/
    rl/queries.jsonl             # 49,000: AI-SFT and RL only
    rrd/queries.jsonl            # 1,000: RRD construction only
    validation/queries.jsonl     # 1,000: Teacher and Student development
    test/queries.jsonl           # 5,000: sealed final-test candidates
  golden/
    validation/                 # queries, 1,000 labels, manifest and annotation provenance
    test/                       # 5,000 queries, 5,000 labels; complete
```

`queries/` contains only strict Query records, with no answers or upstream labels. The validation allocation moves 1,000 complete eligible families from the former training pool; no eligible unused frozen release existed. Final-test intended strata are unchanged; one packet-deleted text was replaced within its family (amendment `test-query-replacement-2026-10-21`). Source labels live only in `corpus/english_search_v2/*.provenance.jsonl` and do not enter inference prompts.

A completed Gold release contains `queries.jsonl`, `labels.jsonl` and `release.json`. Both its query snapshot and embedded label queries must match the authoritative inputs by stable ID, content and file hashes. **Validation has 1,000 answers and test has 5,000 answers; both are complete.** On 2026-10-21, before any campaign run or final-test scoring, the packet-deleted query `EN2-1bd9583ce272aaf141da` was replaced by the short query `EN2-ceada6d654f6afb209a9` (`drunk naked Garrus story`) from the same family and source lineage, and its answer was explicitly approved by `jae.rho` (supplementary review `test-gold-completion-v1`); see protocol amendment `amendment-2026-10-21-test-gold-completion`. [Import evidence](golden/import_report.json) records source hashes, inventory and checks. The method is AI-assisted human annotation, including 618 explicit decisions and 5,382 bulk approvals, not independent initial human judgments. Follow [annotation and release instructions](annotation.md); never substitute Teacher outputs for Gold.

| Use | Inputs and evidence |
|---|---|
| GPU inference smoke | Sixteen representative/long validation inputs, full real policy, no Gold needed; check execution, tokens, timing and memory |
| Fixed Qwen 27B Teacher quality | All validation inputs against validation Gold; development evidence, no approval gate |
| Student development | Train on `rl/`; select checkpoints on shared validation Gold with the frozen rule |
| Final evaluation | Test Gold with the frozen protocol and the arm/seed selection record; results registered per arm/model/seed |

Validation/test must never enter gradient updates, training-reference generation or RRD construction. Known families, source lineage and exact content are isolated; latent semantic equivalence beyond recorded checks is not claimed. Test includes 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases; these upstream strata are not human-approved decisions.

```bash
python scripts/validate_query_corpus.py --verify-parent --verify-families
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/shared-validation-v1
python scripts/validate_gold.py --split validation
python scripts/validate_gold.py --split test
```

The validation check passes with `--require-complete`. The test check also passes with `--require-complete`: it inspects all 5,000 answers, including the supplementary review time of the replacement answer. No annotation, allocation or policy changes are inferred from the ZIP. Freezing records query hashes and all non-RRD exclusions, not annotation or constitution approval. Use a fresh snapshot name; old ignored snapshots retain historical allocations and must not be used for new development. Finalized query/answer files and per-answer annotation provenance are deliberately tracked. Raw annotation ZIPs/workbooks, generated references, caches and experimental outputs stay ignored. See the [server runbook](../configs/gpu_smoke.md).
