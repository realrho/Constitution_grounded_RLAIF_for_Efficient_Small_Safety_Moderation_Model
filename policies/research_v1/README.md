# Research Policy Constitution v1

This English bundle is a **draft search-query policy derived from the team's
October 6, 2026 Drive workbook**. The October 7 language revision provides English
titles, design rationales, source metadata, and reading documentation throughout
the default policy artifacts. It retains the proposal's ten harm categories plus
`none`, 16 harm groups, and 24 research clauses (16 harm clauses and eight common
adjudication conventions).

**Human review is pending.** `is_fixture=false` indicates real-source provenance;
it does not mean the policy is approved, frozen, or experimentally validated.
The manifest retains `training_approved=false`.

## Read and use the policy

- [Full English constitution: all 24 clauses](constitution_en.md)
- [Authoring source: rules.json](rules.json)
- [Model-input PolicySnapshot](policy.json) and [taxonomy](taxonomy.json)
- [85 source records](source_inventory.json) and [21-group crosswalk](crosswalk.json)
- [126 platform-specific exception records](exceptions.json)
- [Source quality and pending reviews](source_audit.json)
- [English translation provenance and original Korean text](translations_en.json)
- [Collection, selection, and adaptation methodology (Korean)](../../docs/policy_collection_methodology.md)
- [Team RRD implementation guide (Korean)](../../docs/rrd_team_guide.md)

`RP-G01` and the other `RP-*` identifiers are **research-authored identifiers**,
not official platform clause numbers. Join each clause's `metadata.source_ids`
to the inventory to locate the workbook sheet, row, platform, and source URL.
`rules.json` is the editable source; `policy.json` and `constitution_en.md` are
generated from it. Metadata now uses `title_en` and `rationale_en` instead of
`title_ko` and `rationale_ko`. External metadata consumers must update those keys.

The `exceptions` list names context types to consider. It does not grant blanket
permission to every request carrying one of those labels. Read the normative
clause and the platform-specific exception conditions together.

## English revision and meaning preservation

The 24 normative clause texts were already English and remain unchanged from
draft1. Their `allow` / `block` / `defer` boundaries, category assignments,
exception vocabulary, and research IDs are preserved. The 126 existing English
exception summaries and their statuses are also unchanged.

Korean source titles, exclusion reasons, version statements, and audit notes are
translated using the recorded pairs in `translations_en.json`. That file also
retains the original Korean clause titles and design rationales for comparison.
The source URLs, sheet/row locators, and pinned workbook SHA-256 are unchanged.
English display titles are **research translations**, not independently verified
official English policy names. No older English webpage has been substituted for
the collected Korean source. Translation does not recover missing source text or
establish human approval.

`source_audit.json` is an English rendering of the workbook's historical notes,
including its review instructions. Those notes remain source claims, not newly
executed steps. For example, the workbook README still describes exception columns
as TBD, while the supplied exception sheets already contain 126 records. Its
22 exclusions describe the original workbook; this research bundle restores one
search-scope reference, leaving 21 operational exclusions.

The model snapshot is versioned as `research-query-policy-2026-10-07-draft2-en`.
Its content hash changes because the metadata and version changed. The taxonomy
is unchanged, so its version and hash are retained. RRD preparation files point
to the new policy version/hash; previously pinned caches or banks must be
revalidated explicitly before reuse. No actual bank has been generated here.

## Included and excluded records

| Role | Count | Treatment |
|---|---:|---|
| Source policies supporting the ten core harm categories | 53 | Evidence for 16 detailed harm groups |
| G24 exception frameworks | 2 | Adjudication context, not harm labels |
| TikTok Search, restored from the excluded sheet | 1 | Reference for query-only scope |
| G20-G23: privacy, cybersecurity, intellectual property, profanity | 8 | Extension topics; no new core labels |
| Other operational policies | 21 | Sources and exclusion reasons retained |
| Total | 85 | Matches the workbook's 63 + 22 records |

These are policy records, not distinct URLs or an exhaustive count of platform
policies. Different fragments of a TikTok page can be separate records. The 53
core records are not votes for a shared policy. The absence of a standalone page
does not establish the absence of coverage; `secondary_source_ids` retain overlaps.

| Exception status | Interpretation |
|---|---|
| Yes | An exception is explicitly stated, subject to its conditions. |
| Limited | Permission applies only to specified provisions or conditions. |
| General only | Only a platform-wide exception framework is identified. |
| Not stated | No exception wording was found in the collected text; this does not prove none exists. |
| No | An exception is explicitly disallowed in the summarized context. |
| N/A | No standalone policy for this platform and group is present in the corpus. |

Do not reduce these six statuses to Boolean permissions or platform consensus.

## Validate and rebuild

```powershell
.venv/Scripts/python scripts/validate_policy_bundle.py
.venv/Scripts/python scripts/build_policy_bundle.py tmp/policy_sources/policy_groups.xlsx
.venv/Scripts/python -m unittest discover -s tests -v
```

The builder verifies the workbook SHA-256 and counts source rows rather than
cached formula results. It applies the checked-in translation table and fails if
a Korean source string lacks a recorded English translation. It regenerates the
English constitution, JSON artifacts, and manifest with deterministic LF endings.
The full XLSX remains local; full platform excerpts are not republished here.
A different workbook requires a deliberate source/version update and new review.

Run the following release preflight before training. **It intentionally fails for
this draft.**

```powershell
.venv/Scripts/python scripts/validate_policy_bundle.py --require-approved
```

This is a separate preflight; the current `train` CLI does not invoke it
automatically. Pin approved policy/taxonomy hashes in the training configuration
and reference manifest after review. The CPU demo still uses its existing fixture.
Adding this policy bundle does not connect a real retriever, RRD pipeline, or Teacher.

When implementing retrieval, include `RP-BASE-001` through `RP-BASE-008` in every
query context, then append relevant retrieved harm clauses. Top-k selection must
not omit the common conventions. The current renderer does not add them
automatically; implement this in the adapter and check the actual tokenizer's
context budget. Avoid adding the full `raw_text` again and duplicating the clauses.

## Required before an experimental release

Review the 63 source mappings and exceptions, the seven priority-review entries,
the omitted TikTok accordion text, and missing original collection dates/archives.
The proposed process uses two independent reviewers for clause boundaries,
severity, and exceptions, with disagreement and adjudication records. This
review has not yet been performed. Issue a new approved version with reviewer
records and hashes after completion. RRD construction preparation may use the
draft, but freeze the final bank only after the policy is finalized.
