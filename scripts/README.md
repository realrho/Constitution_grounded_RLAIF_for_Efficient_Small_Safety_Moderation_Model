# Repository utilities

Real-model stages use `policy-rlaif`; see the [current GPU runbook](../configs/gpu_runbook.md). Utilities validate or prepare artifacts and do not substitute for model execution or scientific validation.

The imported RRD tools (`audit_rrd_pool.py`, `build_rrd_candidate_amendment.py`, `build_rrd_pilot_inputs.py`, `diagnose_rrd_pilot.py`, `check_construction_prompt_budget.py`, and `gpu/`) support an isolated pilot. `build_rrd_candidate_amendment.py --version rrd-candidate-v2` reproduces the historical packet that the parent-lineage guard rejects; `--version rrd-candidate-v3` writes the corrected packet whose families follow recorded parents and whose lineage checks run before anything is written. `build_rrd_pilot_inputs.py --candidate-dir <dir> --check-only` runs the identifier-only isolation checks without an approval record and writes nothing; materializing inputs always requires `<dir>/approval.json`. See [candidate notes](../drafts/README.md). The current approved pilot packet is `rrd-candidate-v8`; `--version rrd-candidate-v8` reproduces its authored artifacts, and pilot entry points select v8 and verify its own approval. Earlier versions remain historical. A completed bank and its separately approved description revision are linked from the current readiness report; do not rerun the pilot merely to prepare training. Check-only validates approval hashes and the protocol link when approval exists. `package_handoff.py` exports clean committed source and explicitly selected evidence; it accepts a bank only with complete real construction ledgers. Generator output is not a certified dataset. `build_strata.py` uses query provenance only; `plot_results.py` plots registered results and reports missing data without inventing values.

| Script | Purpose |
|---|---|
| `build_query_constitution.py` | Regenerate English reading/runtime artifacts and tables from authored rules; emits a draft |
| `validate_policy_bundle.py` | Validate integrity/provenance; `--require-approved` checks the approved, frozen constitution release |
| `collect_tiktok_guidelines.py` | Collect official core/linked sources into ignored `data/raw/`; preserve capture limitations |
| `export_guidelines.py` | Generate tables; `--check` detects drift |
| `download_query_sources.py` | Download pinned upstream sources and verify hashes; originals stay ignored |
| `build_query_corpus.py` | Recreate 70/20/10 search forms from pinned parents, preserving provenance, then applying the shared validation allocation |
| `validate_query_corpus.py` | Verify counts, styles, provenance, duplicates and candidate status; `--verify-parent` checks Git originals; `--verify-families` rechecks validation lexical neighbors |
| `build_validation_split.py` | Reallocate 1,000 isolated families from the pinned training release; preserve final-test bytes |
| `select_smoke_queries.py` | Select 16 unchanged validation inputs spanning sources/styles and long requests |
| `validate_gold.py` | Verify pending, alignment-blocked, completed or complete-with-recorded-exclusions Gold; bind answer identity and explicit/bulk approval provenance |
| `prepare_queries.py` | Freeze registered query splits after provenance/leakage checks |
| `preflight.py` | Inspect server/model/approval settings and dependencies; `--purpose campaign` requires frozen protocol |
| `check_prompt_budget.py` | Tokenizer-only Teacher/Student moderation-prompt measurement, with no model weights or training; RRD proposal/filter payloads still need separate measurement |
| `check_repository.py` | Check local Markdown links, configuration schemas, and residual Korean text exceptions; skip Gold answer files before opening them |
| `verify_transfer.py` | Check an externally supplied SHA-256, exact TAR/TGZ membership and every payload hash before optional extraction into a new directory; standard library only |
| `campaign.py` | `plan` lists the dependency-ordered arm/seed runs; `materialize` writes one run's experiment/model/rubric inputs from the frozen templates; `profile` writes a Student profile for a verified checkpoint (with `--selection-record` for final test) |
| `select_checkpoint.py` | Apply the frozen validation selection rule to the evaluation grid and write `results/selection/<arm>/seed-<seed>/selection_record.json` once |
| `record_run.py` | Register one arm/model/seed result: byte copies of score files and selection record, cross-checked identities, costs, `results/index.jsonl` |
| `validate_results.py` | Re-hash every registered record and metric copy; detect duplicates and protocol drift |
| `aggregate_results.py` | Seed summary from `--registry` (preferred) or a `--runs` manifest under one frozen protocol |
| `compare_arms.py` | Run every frozen paired comparison per training seed with family bootstrap and Holm; write `results/comparisons/` |
| `build_paper.py` | Compile the English and Korean manuscripts (`--language en|ko|all`) and check citations/glyphs |
| `create_fixtures.py` | Regenerate explicitly synthetic software fixtures |
| `offline/fetch_baselines.py` | Download protocol-listed Guard snapshots at pinned revisions, check upstream Git/LFS identities and export a private TAR |
| `offline/build_bundle.py` | Assemble a new private folder from explicit archives; verify copy/readback hashes and disclose missing system prerequisites |
| `offline/setup.sh`, `offline/bootstrap.py` | Check transfer/host identity, restore source/cache/evidence and install two offline environments without modifying drivers |
| `gpu/setup_experiment.sh`, `gpu/setup_experiment.py` | Primary connected-H100 setup: inspect driver/tools, install locked client/serving environments and download four pinned models directly; no model inference |
| `gpu/run_experiment.py` | Execute one acceptance/reference/SFT/RL/final/export unit with durable logs, receipts and verified checkpoint resumes; fresh Git-only acceptance can create its own 32-input smoke release |
