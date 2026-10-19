# Repository utilities

Real-model stages use `policy-rlaif`; see [server handoff](../configs/gpu_smoke.md). Utilities validate or prepare artifacts and do not substitute for model execution or scientific validation.

| Script | Purpose |
|---|---|
| `build_query_constitution.py` | Regenerate English reading/runtime artifacts and tables from authored rules; emits a draft |
| `validate_policy_bundle.py` | Validate integrity/provenance; `--require-approved` checks clause-level human approval |
| `collect_tiktok_guidelines.py` | Collect official core/linked sources into ignored `data/raw/`; preserve capture limitations |
| `export_guidelines.py` | Generate tables; `--check` detects drift |
| `download_query_sources.py` | Download pinned upstream sources and verify hashes; originals stay ignored |
| `build_query_corpus.py` | Recreate 70/20/10 search forms from pinned parents, preserving provenance, then applying the shared validation allocation |
| `validate_query_corpus.py` | Verify counts, styles, provenance, duplicates and candidate status; `--verify-parent` checks Git originals; `--verify-families` rechecks validation lexical neighbors |
| `build_validation_split.py` | Reallocate 1,000 isolated families from the pinned training release; preserve final-test bytes |
| `select_smoke_queries.py` | Select 16 unchanged validation inputs spanning sources/styles and long requests |
| `validate_gold.py` | Verify pending, alignment-blocked or completed Gold; bind answer identity and explicit/bulk review provenance |
| `prepare_queries.py` | Freeze registered query splits after provenance/leakage checks |
| `preflight.py` | Inspect server/model/approval settings and dependencies; `--purpose campaign` requires frozen protocol |
| `check_prompt_budget.py` | Tokenizer-only full-prompt measurement, with no model weights or training |
| `check_repository.py` | Check local Markdown links, configuration schemas, and residual Korean text exceptions |
| `aggregate_results.py` | Aggregate compatible measured seeds under one frozen protocol |
| `build_paper.py` | Compile the maintained English manuscript and check citations/glyphs |
| `create_fixtures.py` | Regenerate explicitly synthetic software fixtures |
