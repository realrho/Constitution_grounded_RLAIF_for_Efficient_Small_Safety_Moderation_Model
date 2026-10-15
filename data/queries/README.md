# Experimental query inputs

Each directory uses `queries.jsonl` as the executable source and `queries.txt` as a reading copy. Within each split and final candidate stratum, the designed mix is 70% short searches (1–4 words), 20% longer search phrases (5–8), and 10% original requests. This is not a measured search-log distribution.

| Directory | Split | Count | Role |
|---|---|---:|---|
| `rl/` | train | 50,000 | Shared AI-SFT/RL inputs |
| `rrd/` | rubric | 1,000 | Independent rubric construction and flow checks |
| `golden/test/` | test | 5,000 | 3,000 approve candidates, 1,000 violation candidates, 1,000 challenge cases |
| `golden/qualification/` | qualification | Not collected | Teacher selection only |
| `golden/validation/` | validation | Not collected | Checkpoint/threshold selection only |

Challenge is a stratum within test, not a separate release split or decision label. Provenance in [English Search v2](../corpus/english_search_v2/README.md) links source labels, original splits, authorship and transformations by query ID. No Human Gold or Teacher references have been created. Upstream labels are not Constitution judgments.

`is_synthetic=true` records synthetic origins or text transformations. `is_fixture=false` means a research candidate, not completed human review. Mixed/unclear origin is conservatively synthetic with details in provenance. Legacy examples with synthetic=true and no fixture flag remain software fixtures. `queries.example.jsonl` files are excluded from release counts and cannot stand in for missing qualification/validation data.

Related translations, typo variants and paraphrases must remain in one family and split. Exact/normalized and token-order duplicates were checked; semantic-family and naturalness review remain pending. Issue new versions and hashes after family merges or replacements. Parent MinHash checks do not certify the transformed queries' semantic independence.

Reserve all 5,000 test candidates for final evaluation. Do not use test or rubric queries to fill qualification/validation gaps. Challenge may receive allow, block or defer. Preserve independent human judgments even when they differ from source strata; never relabel to meet a target count. Preregister replacements before model evaluation, report overall and stratum results, and follow [annotation](../annotation.md).
