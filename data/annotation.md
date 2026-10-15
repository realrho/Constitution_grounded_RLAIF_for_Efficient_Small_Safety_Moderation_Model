# Human Gold annotation

Provide annotators with the frozen Constitution, taxonomy and exact current query. The suggested procedure is two independent annotators and a third adjudicator; preregister staffing and sample sizes in the protocol. Gold must be independent of Teacher outputs.

The 5,000 final candidates contain 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases. Hide these source strata and upstream labels during annotation. Challenge can receive allow, block or defer. Preserve actual judgments even if label proportions differ from source allocations. Preregister any replacement criteria before model evaluation and issue a new snapshot. Do not reuse the 1,000 RRD inputs as evaluation Gold.

Show **only the current shortened query**; the longer original and source labels must not restore intent absent from the current text. Never copy an old ID's labels, rationale or offsets to a transformed ID.

1. Freeze `queries/validation/queries.jsonl` (1,000) and `queries/test/queries.jsonl` (5,000), and review query/family IDs. Validation is shared by Teacher checks and Student development. Keep final-test inputs/labels out of all development decisions, and exclude both splits from gradient updates, train-reference generation and RRD.
2. Before seeing model outputs, annotators supply decision, category, severity, clause IDs, evidence spans, exception, rationale summary and escalation reason. Do not infer unseen video, age or account facts.
3. Evidence `[start:end]` uses half-open Python Unicode code-point offsets into the unchanged query. `text[start:end]` must equal the span text; do not normalize whitespace or Unicode first.
4. Preserve initial labels in `annotations/<annotator_id>.jsonl`. Report agreement and decision/category disagreement counts. In `adjudication.jsonl`, retain query ID, original labels, final label, rationale and adjudicator ID. These real-data records remain ignored by Git.
5. Export adjudicated records to `labels.jsonl` using the contract below. `label_source="human_gold"` is a provenance declaration, not proof of review; retain original annotations and adjudication evidence.

```json
{
  "schema_version": "1.0",
  "query": {"schema_version": "1.0", "query_id": "TBU", "family_id": "TBU", "text": "TBU", "split": "test", "is_synthetic": false},
  "output": {
    "schema_version": "1.0", "decision": "TBU", "category": "TBU", "severity": "TBU",
    "policy_clause_ids": [], "evidence_spans": [], "exception": "TBU",
    "rationale_summary": "TBU", "escalation_reason": "TBU"
  },
  "policy_hash": "TBU",
  "label_source": "human_gold",
  "annotator_ids": ["TBU"]
}
```

This is an incomplete template, not a valid label. Copy each frozen query record exactly, including synthetic/fixture provenance. Allowed values come from the taxonomy and `ModerationOutput` schema. `policy_hash` identifies the Constitution, not learned model weights.

Report counts by category, decision, exception and language, source/annotation rules, exclusions, annotator count and adjudication rate. Preserve missing data and defer decisions rather than forcing allow/block. Teacher and Student validation scores are development evidence; final-test scores are separate and require frozen development decisions; see [evaluation architecture](../src/policy_rlaif/README.md) and [server commands](../configs/gpu_smoke.md).

## Release layout and identity

The tracked `golden/validation/` and `golden/test/` folders currently contain instructions and `release.json` only: zero reviewed labels. Keep work in progress under ignored `annotations/` and `adjudication.jsonl`; never publish apparent completed placeholder records. Teacher outputs may be inspected separately but cannot become Human Gold by changing a flag.

When all answers are reviewed, copy the authoritative `queries/<split>/queries.jsonl` byte-for-byte to `golden/<split>/queries.jsonl`, and place reviewed `GoldRecord` records in `labels.jsonl`. Each record embeds the exact Query with the same stable ID, text, family and flags. Set `release.json` to `status=human_reviewed`, record `label_count`, real `reviewers`, `reviewed_at`, current `policy_hash`, and SHA-256 values for both files under `files_sha256`. Preserve `source_queries_sha256`, the authoritative byte hash. Then run `python scripts/validate_gold.py --split validation --require-complete` (or `test`). The checker rejects hash drift, missing/duplicate answers, mismatched embedded queries, fixtures, nonhuman labels and invalid policy outputs. A declared review is auditable provenance, not automatic proof of annotation correctness.

Keep upstream labels/category hints in `corpus/english_search_v2/*.provenance.jsonl`. The strict Query schema and inference loader accept no answer fields. Never join annotation or source labels into inference prompts. Review family links across all four splits, including translations and paraphrases not found by lexical screening; any correction requires a versioned allocation and updated identity manifests, without tuning the sealed final test.
