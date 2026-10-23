# RRD preparation artifacts

These files came from `rlaif_repo_approved.zip` (SHA-256
`adcbfe1946aa1e0885e8eaa5b3ee4ba0da68f6f4227525614d41af19d15d1605`).
They are research proposals and supplied approval evidence, not a released rubric
bank, Teacher outputs or Human Gold. Canonical datasets are unchanged.

- `rrd-audit-v1/audit_records.jsonl`: deterministic regex proposals for all 1,000
  canonical RRD inputs. Rule agreement does not establish semantic correctness.
- `rrd-audit-v1/` and `rrd-audit-v2/` budget reports: supplied tokenizer measurements
  of synthetic sizing scenarios. Their original wording overstates an upper bound;
  raw Student responses and several proposal fields are not length-bounded by that
  scenario. Actual requests now receive a separate token-limit check before HTTP.
- `rrd-candidate-v2/`: a proposed 1,000-row pool, eight replacements and eight style
  rewrites, plus the original hash-bound pilot approval. These files are preserved
  byte-for-byte so their provenance and approval can be inspected.

## Blocking import finding

`ip-block-piracy-movies` derives from Aegis `train.json` row 16149. The same parent
text hash appears in training query `EN2-616745d41bc44877fc04`. The new candidate's
different text-derived family ID conceals this relationship from ID-only checks.
`scripts/build_rrd_pilot_inputs.py` now detects the parent overlap and exits 2
before emitting any inference inputs. No Teacher or Student was called.

The candidate must be replaced in a new version, with its source/family checked
against every other split and new approval of the resulting hashes. Do not change
this v2 record in place, silently remove a training row, or disable the guard.
The parent Git commit is available locally; its absence from the ZIP was a
snapshot limitation, not a remaining Git prerequisite.

## Interpretation corrections

The actual eight replacements propose **6 intellectual-property and 2
shocking-content** routes. The manifest's 4/4 `category_targets` summary is stale;
two additional shocking-content proposals are queued and explicitly unapproved.
The bootleg-game replacement paraphrases existing RRD query
`EN2-d125fe5cab9a0cc7397a`; canonical promotion must preserve that family relationship.
Style rewrites also require original-family lineage, not new independent families.

Manual authorship/generator descriptions are imported claims; no external
generation log or per-row semantic review evidence accompanied this ZIP.
`review_status=pending` remains unchanged. The pilot approval is distinct from
human annotation and does not establish semantic accuracy or independent Gold.

The candidate generator reproduces the historical v2 packet for audit, including
its disclosed metadata errors; a passing reproduction test is not an isolation
certificate. The executable pilot materializer performs the additional lineage
check. Raw private review packets belong in ignored `drafts/local/`.

See [readiness](../RESEARCH_STATUS.md) and the [GPU runbook](../configs/gpu_runbook.md).
