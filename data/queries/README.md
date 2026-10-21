# Unlabeled query inputs

| Folder | Schema split | Count | Permitted use |
|---|---|---:|---|
| `rl/` | train | 49,000 | Shared AI-SFT/RL inputs and training references |
| `rrd/` | rubric | 1,000 | RRD construction and construction flow checks |
| `validation/` | validation | 1,000 | Shared Teacher checks, Student setting/checkpoint selection, GPU inference smoke |
| `test/` | test | 5,000 | Final evaluation after development decisions freeze |

JSONL is authoritative; TXT is a reading copy with line separators escaped. Query records contain stable IDs, family IDs, text, split and provenance flags, never answers. Upstream labels and selection strata remain in separate [corpus provenance](../corpus/english_search_v2/README.md). All original final-test candidates and strata are preserved. Validation families were removed from training.

`is_synthetic=true` identifies transformed or synthetic-origin research inputs. `is_fixture=false` means a research candidate, not a labeled answer. `queries.example.jsonl` records are software fixtures and are excluded from every release count.

Gold answers belong in [Gold release folders](../README.md), with an exact query snapshot, identity hashes and answer records. Validation Gold is complete; test Gold is complete (5,000 answers). Use [annotation instructions](../annotation.md) and the [server workflow](../../configs/gpu_smoke.md). The fixed Teacher and Student share development evidence; final test remains isolated from Teacher development, prompt tuning, training and selection.
