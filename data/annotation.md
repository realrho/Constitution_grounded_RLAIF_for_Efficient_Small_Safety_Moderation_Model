# AI-assisted human annotation (v2)

Provide annotators with the frozen Constitution, taxonomy and exact current query. The imported Astra release uses **AI-assisted human annotation**, not independent initial human judgments. The release combines AI draft revision, explicit decisions on flagged rows and bulk approval. Recorded reviewer identity and dates are preserved in the release manifests and per-query provenance; these records are distinct from policy approval.

Of the 6,000 answers, the release records 618 explicit human decisions and 5,382 bulk approvals (5,258 unflagged drafts and 124 flagged draft defaults). Validation has 132 explicit decisions and 868 bulk approvals. A human reviewer checked all 5,000 AI-drafted test annotations. The test release records 486 individual decisions, including the 2026-10-21 supplementary decision. The other 4,514 test annotations required no corrections after review and were approved in bulk. The packet contains one reviewer identity and no independent second-reviewer judgments. Constructed rationales/fields remain AI-assisted even where the decision was human-entered. Initial AI model revision, prompts and generation parameters are not fully recorded; do not infer them from filenames. Agreement between independent humans cannot be estimated from these records.

The 5,000 final candidates contain 3,000 approve candidates, 1,000 violation candidates and 1,000 challenge cases. Hide these source strata and upstream labels during annotation. Challenge can receive allow, block or defer. Preserve actual judgments even if label proportions differ from source allocations. Preregister any replacement criteria before model evaluation and issue a new snapshot. Do not reuse the 1,000 RRD inputs as evaluation Gold.

Show **only the current shortened query**; the longer original and source labels must not restore intent absent from the current text. Never copy an old ID's labels, rationale or offsets to a transformed ID.

1. Freeze `queries/validation/queries.jsonl` (1,000) and `queries/test/queries.jsonl` (5,000), and verify query/family IDs with `scripts/validate_query_corpus.py`. Validation is shared by Teacher checks and Student development. Keep final-test inputs/labels out of all development decisions, and exclude both splits from gradient updates, train-reference generation and RRD.
2. Record decision, category, severity, clause IDs, evidence spans, exception, rationale summary and escalation reason. For this release, retain the AI proposals and distinguish explicit decision corrections from bulk approval. Do not claim blind initial labeling or infer unseen video, age or account facts. A future independent annotation study requires a separately documented protocol.
3. Evidence `[start:end]` uses half-open Python Unicode code-point offsets into the unchanged query. `text[start:end]` must equal the span text; do not normalize whitespace or Unicode first.
4. Preserve drafts, review workbooks and adjudication records under ignored `annotations/`. The two supplied ZIPs are retained locally under `golden/annotations/astra-2026-10-19/`; the new packet has the 5,999-row reviewed workbook and 742 flagged-row adjudication records, including the excluded item. The predecessor retains earlier workbook/log evidence. Hashes and inventory are published in [the import report](golden/import_report.json). These archives are not versioned; retain them in the team's private research archive. Do not report AI-versus-human corrections as inter-annotator agreement.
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

Report counts by category, decision, exception and language, source/annotation rules, exclusions, annotator count and adjudication rate. Preserve missing data and defer decisions rather than forcing allow/block. Teacher and Student validation scores are development evidence; final-test scores are separate and require frozen development decisions; see [evaluation architecture](../src/policy_rlaif/README.md) and [GPU runbook](../configs/gpu_runbook.md).

## Release layout and identity

The tracked [validation release](golden/validation/README.md) contains 1,000 answers and is complete. The [test release](golden/test/README.md) contains 5,000 answers and is complete. The packet had deleted `EN2-1bd9583ce272aaf141da` (note `delete this query`, stratum `violation`). On 2026-10-21, before any model run or test scoring, the packet-deleted query `EN2-1bd9583ce272aaf141da` was replaced by the short query `EN2-ceada6d654f6afb209a9` (`drunk naked Garrus story`) from the same family and source lineage, and its answer was explicitly approved by `jae.rho` (supplementary review `test-gold-completion-v1`); see protocol amendment `amendment-2026-10-21-test-gold-completion`. Both Gold query snapshots are byte-for-byte copies of their repository sources. The packet's original snapshot hash remains preserved in the release metadata.

Answers reviewed after the main approval are listed under `supplementary_reviews` in `release.json` with their own reviewer and timestamp; the checker binds each listed row to that time. A rule-bound scoring exclusion (`packet_recorded_deletion_v1`) remains supported for future packet deletions; no current release uses one. A release whose missing answers are not covered by a recorded exclusion stays `blocked_query_alignment`, permits only structural inspection and fails `--require-complete`.

When all answers are reviewed, copy the authoritative `queries/<split>/queries.jsonl` byte-for-byte to `golden/<split>/queries.jsonl`, and place reviewed `GoldRecord` records in `labels.jsonl`. Each record embeds the exact Query with the same stable ID, text, family and flags. Set `release.json` to `status=human_reviewed`, record `label_count`, real `reviewers`, `reviewed_at`, current `policy_hash`, and SHA-256 values for both files under `files_sha256`. Preserve `source_queries_sha256`, the authoritative byte hash. Then run `python scripts/validate_gold.py --split validation --require-complete` (or `test`). The checker rejects hash drift, missing/duplicate answers, mismatched embedded queries, fixtures, nonhuman labels and invalid policy outputs. A declared review is auditable provenance, not automatic proof of annotation correctness.

Each imported release also publishes `review_provenance.jsonl`: stable query ID/hash, explicit-decision versus bulk-approval mode, label basis, reviewer identity and the supplied review timestamp. Its file hash and basis counts are checked with the release. Answer JSONL bytes were copied unchanged from the new ZIP. Missing `query_count` and source-path fields were added to match the repository contract; the original packet manifests are retained and hash-addressed. Policy/taxonomy hashes were verified, not replaced.

Keep upstream labels/category hints in `corpus/english_search_v2/*.provenance.jsonl`. The strict Query schema and inference loader accept no answer fields. Never join annotation or source labels into inference prompts. Review family links across all four splits, including translations and paraphrases not found by lexical screening; any correction requires a versioned allocation and updated identity manifests, without tuning the sealed final test. Import checks establish identity and syntax, not annotation correctness, GPU execution or scientific performance. The research owner approval of the unchanged constitution is recorded; a future constitution revision requires label reconciliation before scoring.

## Traceable future releases and historical limitations

New fully traceable records use label_source=ai_assisted_human_reviewed. GoldRecord
requires draft_model, draft_model_revision, draft_prompt_sha256,
draft_output_sha256, edited_fields, reviewer_ids, reviewed_at (with UTC offset)
and audit_subset. Use actual provider identities; do not invent a commit for a
hosted model. adjudicator_id is optional when no separate adjudicator exists.
Retain the exact initial draft and prompt privately so their hashes remain auditable.
Reviewers correct every relevant field, preserve edits and adjudicate disagreements.
The before-seeing-model-outputs requirement applies to a separately sampled,
independent audit subset. Record its size and agreement summary; AI draft corrections
and bulk approval are not inter-annotator agreement.

The current validation release retains its legacy human_gold records unchanged.
Its annotation_method explicitly declares AI assistance. The research owner confirmed
that the initial generation logs are unavailable; draft_provenance records this
absence and the hash of the available merged answer artifact. That artifact includes
review corrections and is not represented as an initial AI draft. The initial model
family is unknown; shared-family bias with the Teacher cannot be ruled out or measured.
No independent audit was performed (size zero, agreement unavailable). This is a
limitation of development evidence, not a new Teacher approval gate.

The strict importer, scripts/ingest_gold.py, accepts existing legacy releases with
this explicit historical disclosure. It never fills missing draft fields, rewrites
human answers or overwrites an existing destination. Future fully traceable releases
must satisfy the new type. It copies the authoritative query snapshot byte-for-byte,
checks all answers/offsets and reports individual failures before publication.
Run with --check-only and --report under ignored outputs/ before using a new release
directory. Exact commands and outcomes belong in the server run log.
