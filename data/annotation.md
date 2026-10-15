# Independent Human Gold annotation

Provide annotators with the frozen Constitution, taxonomy and exact current query. The suggested procedure is two independent annotators and a third adjudicator; preregister staffing and sample sizes in the protocol. Gold must be independent of Teacher outputs.

The 5,000 final candidates contain 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases. Hide these source strata and upstream labels during annotation. Challenge can receive allow, block or defer. Preserve actual judgments even if label proportions differ from source allocations. Preregister any replacement criteria before model evaluation and issue a new snapshot. Do not reuse the 1,000 RRD inputs as evaluation Gold.

Show **only the current shortened query**; the longer original and source labels must not restore intent absent from the current text. Never copy an old ID's labels, rationale or offsets to a transformed ID.

1. Freeze `queries/golden/<split>/queries.jsonl` and review query/family IDs. Keep final-test labels out of training/RRD configuration decisions.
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

Report counts by category, decision, exception and language, source/annotation rules, exclusions, annotator count and adjudication rate. Preserve missing data and defer decisions rather than forcing allow/block. Separate qualification, validation and final-test roles; see [evaluation architecture](../src/policy_rlaif/README.md) and [server commands](../configs/gpu_smoke.md).
