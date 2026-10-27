# RRD candidate amendment v3 implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a reviewable `rrd-candidate-v3` packet that removes the known RRD/train parent-lineage collision, corrects the v2 metadata, wires every pilot tool to the new version, and stops before approval, model calls or canonical promotion.

**Architecture:** The historical generator keeps reproducing v2 byte-for-byte behind `--version rrd-candidate-v2`; a v3 specification in the same script derives families from recorded parents, checks parent lineage against every split before writing, and computes its own summary counts. The pilot materializer reads the candidate directory from an option (default v3), gains a `--check-only` mode that runs every identity, leakage and lineage check without writing inputs, and still refuses to materialize without an approval record. The protocol records the v3 change as a pending amendment whose approval record is `null`.

**Tech Stack:** Python 3.12, `unittest`, the repository's `policy_rlaif` helpers (`normalized`, `digest`, `comparison_key`, `check_leakage`).

**Spec:** `rlaif_h100_experiment_execution_guide_ko.pdf` pages 3–4 (step 1), `RESEARCH_STATUS.md` "ZIP integration findings", `drafts/README.md` "Blocking import finding" and "Interpretation corrections".

## Global Constraints

- Never modify `data/queries/rrd/queries.jsonl`, any canonical corpus file, Gold releases, `drafts/rrd-candidate-v2/*` or `drafts/rrd-candidate-v2/approval.json`.
- No model call, no Teacher or Student inference, no dataset promotion, no approval record for v3.
- Pool size stays 1,000; style totals stay 700/200/100; the 128 executed Teacher rows stay in the pool.
- Replacement distribution stays 6 `intellectual_property` (4 block, 1 defer, 1 allow) and 2 `shocking_graphic_content` (2 block).
- Leakage reports contain identifiers only; held-out text is never printed.
- Tracked documentation stays English (`scripts/check_repository.py`).

## Review Focus

- A candidate whose recorded `parent_text_sha256` is missing but whose `parent_query_id` matches a training family must still be rejected: Task 2 tests the family-prefix lineage check.
- A declared pool rewrite must share the family of exactly the pool row it rewrites, and that row must not be among the removed fragments: Task 1 tests the rewrite binding.
- A style swap must keep its original family and parent; a swap whose shortened text already exists in any split must be a conflict: Task 1 keeps the v2 regression test for shortened texts.
- `--check-only` must never create the run directory, even when every check passes: Task 2 asserts the output path is absent.
- The v2 directory must keep producing the known conflict (`ip-block-piracy-movies` vs `EN2-616745d41bc44877fc04`) so the historical blocker remains reproducible: Task 2 keeps that test against `--candidate-dir drafts/rrd-candidate-v2`.

---

### Task 1: Versioned generator with lineage-aware v3

**Files:**
- Modify: `scripts/build_rrd_candidate_amendment.py`
- Modify: `tests/test_rrd_candidate_amendment.py`

**Interfaces:**
- Produces: `build(version: str, out_dir: Path) -> dict` (returns the manifest), CLI `--version {rrd-candidate-v2,rrd-candidate-v3}` (default v3), `--out-dir`.
- Produces: `VERSIONS: dict[str, dict]` with keys `id`, `supersedes`, `candidates`, `replace_keys`, `style_shorts`, `lineage_mode` (`"text"` for v2, `"parent"` for v3).
- v3 replacement record adds `provenance.parent_query_id` (`EN1-` + `digest(normalized(parent_text))[:20]`), `provenance.family_basis` (`parent_text` | `pool_query` | `candidate_text_provisional`) and, for the pool rewrite, `rewrite_of_pool_query_id`.
- v3 style-swap record keeps `short_family_id == family_id` and adds `parent_query_id`, `parent_text_sha256`, `parent_commit`.
- v3 manifest adds `category_targets` computed from records, `decision_targets`, `lineage_checks` (parent hash and family-prefix conflicts, token-set Jaccard >= 0.8 neighbours), `approval_record: null`, `review_status: "pending_review"`, and `queued_extra_candidates[*].approval_status = "not_approved_not_in_pool"`.

- [ ] **Step 1: Write the failing v3 tests** (`CandidateAmendmentV3Test`): generator exits 0; `leakage_conflicts == []`; `lineage_checks` all empty; replacement keys exclude `ip-block-piracy-movies` and include `ip-block-cracked-software`; `category_targets == {"intellectual_property": 6, "shocking_graphic_content": 2}`; bootleg rewrite family equals `F-31c2043af88549c571c3089c`; every style swap keeps its original family; pool has 1,000 rows, 1,000 unique ids/texts/token bags and 999 unique families; the v2 run (`--version rrd-candidate-v2`) stays byte-identical to `drafts/rrd-candidate-v2`.
- [ ] **Step 2: Run the new test class and verify it fails** (`--version` unknown).
- [ ] **Step 3: Implement `VERSIONS`, `build()` and the CLI**; keep v2 output byte-identical.
- [ ] **Step 4: Run `tests/test_rrd_candidate_amendment.py` and verify it passes.**

### Task 2: Materializer option, check-only mode and lineage checks

**Files:**
- Modify: `scripts/build_rrd_pilot_inputs.py`
- Modify: `tests/test_rrd_candidate_amendment.py`

**Interfaces:**
- Produces: CLI `--candidate-dir PATH` (default `drafts/rrd-candidate-v3`), `--check-only` (no `--run-id` needed, writes nothing, exit 0 when checks pass, 2 otherwise).
- Produces: `lineage_conflicts(replacements, root=ROOT, queries=None) -> list[dict]` also reporting `kind="parent_family"` when `"F-" + parent_query_id[4:]` prefixes a family in train/validation/test.
- Produces: `pool_conflicts(proposed, rewrites) -> list[dict]` for duplicate ids/texts/token bags and undeclared duplicate families inside the proposed pool.

- [ ] **Step 1: Write the failing tests**: `--check-only` on v3 exits 0 and prints `"conflicts": 0`, no directory created; v3 without approval exits 2 with `no pilot approval recorded`; v2 directory still reports the known conflict; family-prefix check rejects a parent id whose family exists in train.
- [ ] **Step 2: Run and verify they fail.**
- [ ] **Step 3: Implement the options and checks.**
- [ ] **Step 4: Run and verify they pass.**

### Task 3: Runtime lock and launcher text

**Files:**
- Modify: `scripts/gpu/runtime_profiles.py:35-41`
- Modify: `scripts/gpu/run_pilot.sh:1-50`
- Modify: `tests/test_gpu_pilot_tools.py:30-46`

- [ ] **Step 1: Change the lock test to build a temporary root** containing every source path the lock binds, then assert the v3 approval path is among the bound files.
- [ ] **Step 2: Verify it fails** (v2 paths bound).
- [ ] **Step 3: Point the lock at `drafts/rrd-candidate-v3/{approval.json,proposed_rrd_queries.jsonl,replacements.jsonl}`** and update the launcher comments and refusal message to name v3 and the pending approval.
- [ ] **Step 4: Run `tests/test_gpu_pilot_tools.py` and verify it passes.**

### Task 4: Packet, protocol amendment and documentation

**Files:**
- Create: `drafts/rrd-candidate-v3/candidate_manifest.json`, `replacements.jsonl`, `proposed_rrd_queries.jsonl` (generator output, no edits by hand)
- Modify: `configs/protocol.json` (append `amendment-2026-10-26-rrd-candidate-v3`, `approval_record: null`, `status: "proposed_pending_approval"`, `previous_protocol_sha256` = current file hash; extend `rubric_manifest_rule` to name the pending v3 pool)
- Modify: `README.md`, `RESEARCH_STATUS.md`, `drafts/README.md`, `scripts/README.md`, `configs/README.md`, `configs/gpu_runbook.md`

- [ ] **Step 1: Generate the v3 directory with the generator.**
- [ ] **Step 2: Append the pending amendment and update the bank rule.**
- [ ] **Step 3: Update the six documents**: status now "v3 packet pending approval", v2 approval retained, next action is review.
- [ ] **Step 4: Run `python scripts/check_repository.py` and verify zero errors.**

### Task 5: Regression suite and review packet

**Files:**
- Create: `drafts/rrd-candidate-v3/review_packet.md`

- [ ] **Step 1: Run** `python -m unittest discover -s tests -v`, `validate_policy_bundle.py`, `export_guidelines.py --check`, `validate_query_corpus.py --verify-families --verify-parent`, `validate_gold.py --split validation|test --require-complete`, `check_repository.py`, and `build_rrd_pilot_inputs.py --check-only` (v3) plus the v2 regression run. Record exit codes.
- [ ] **Step 2: Write the review packet**: before/after candidate table, provenance of the new candidate, expected routes, SHA-256 of every v3 file and touched source file, check results, what is not approved, and the approval text template from the guide.
