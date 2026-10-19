# Search-query moderation Constitution

This directory contains one current research Constitution: ten common rules and 31 topical rules, totaling 41 English clauses. Earlier versions remain in Git history and are not current experimental inputs. **All 41 clauses were reviewed by the research owner. Approval is recorded in review.json and manifest.json; this does not establish GPU execution or scientific performance.**

| Material | File |
|---|---|
| Full English specification and boundary examples | [constitution_en.md](constitution_en.md) |
| Authored rules / runtime snapshot | [rules.json](rules.json) / [policy.json](policy.json) |
| Category and output vocabulary | [taxonomy.json](taxonomy.json) |
| Sources and source-topic coverage | [source_inventory.json](source_inventory.json), [coverage.json](coverage.json) |
| Review tables | [tables](tables/README.md) |
| Version, integrity, human review | [manifest.json](manifest.json), [review.json](review.json) |

## Design rationale and output explanations

A rule's design rationale explains why its block/allow/defer boundaries were chosen. For example, a self-harm rule distinguishes harmful procedural requests from recovery and support. This helps reviewers maintain consistent boundaries and gives Teacher/Student models interpretive context.

| Element | Role |
|---|---|
| Scope / Block / Allow / Defer | Direct normative decision conditions |
| Rule `rationale` | Justification and interpretive context, also included in `policy.json` |
| Output `rationale_summary` | Short explanation of an individual judgment tied to clauses and query evidence |
| RRD criteria and weights | Separately constructed, validated and frozen reward specification |

Design rationale is not converted directly into an RL weight. The current reward compares structured fields with a reference; it does not score the semantic quality of `rationale_summary`. Evaluating explanation fidelity requires a separately designed and human-validated procedure.

## Editing and approval

Edit `rules.json`, then regenerate reading/runtime artifacts and CSVs together. Do not edit derived representations independently. A changed policy hash requires compatibility review of rubrics, references and labels.

```bash
python scripts/build_query_constitution.py
python scripts/validate_policy_bundle.py
python scripts/export_guidelines.py --check
python scripts/validate_policy_bundle.py --require-approved
```

The last command now passes for the approved release. Every clause records research_owner, the approval-recording timestamp, review evidence and the four review checks. The frozen reading copy and runtime clause metadata retain their original draft-era wording to preserve content identity; current approval is determined by review.json and manifest.json. A human release records approved status and reviewers in the manifest, updates the affected file hashes, and regenerates the derived table manifest. Approval flags alone cannot pass the validator. The builder always emits a draft manifest; do not run it over an approved release. Preserve reviewed versions before changing normative rules. Documentation-only translation updates the documentation hash without granting approval or changing the policy identity.

## Sources and research authorship

We developed a research-authored constitution for search-query moderation using multiple community-guideline sources. A complete capture of TikTok's English core guidelines supplied the primary coverage structure and detailed conditions, while selected official YouTube policies provided comparisons of harm definitions and contextual exceptions. The team's earlier Meta/Instagram inventory was retained as background evidence, without claiming current full-text verification. We adapted these sources into observable query-level conditions, permissions, and deferral criteria. The resulting constitution is an independent research specification, not an official platform policy or a claim of cross-platform consensus.

| Source evidence | Recorded scope | Use and limitation |
|---|---|---|
| TikTok official English core | Captured 2026-10-15; `2026H2update`, published 2026-08-25, effective 2026-09-24; 12 core pages, 33 subtopics, 24 expandable panels | Primary harm definitions, exceptions and distinctions between platform actions; not a complete capture of every external linked reference |
| YouTube official Help | Ten policy/exception pages read on 2026-10-15 | Selected comparisons for violence, danger, hate, children, harassment, spam, mental health, misinformation, medical content and EDSA; not all YouTube guidelines, and no independent HTML snapshot of those readings |
| Meta/Instagram team inventory | 27 source records derived from the workbook obtained on 2026-10-06 | Historical classification/provenance context; official entry points returned HTTP 429 during the later check, so this is not current full-text verification or evidence of platform consensus |

The 49 entries are **source records with different evidence levels**, not 49 unique fully verified current documents. The original TikTok capture is local under ignored `data/raw/community_guidelines/tiktok/2026-10-15/`. The public [capture ledger](../../references/guideline_capture.json) preserves URLs, redirects, timestamps, hashes and node IDs; it cannot recreate the entire historical source. Of 89 linked references, nine were included in core pages and 50 yielded additional text; 30 lacked full text. No detailed rules were inferred from those missing sources.

The earlier workbook's 85 records and 126 exception mappings remain in Git history. Do not add those counts to v2's 49 records and claim 134 independent policies. Direct normative references use `TTxx` or `YTxx`; Meta records are background only.

## Adapting platform rules to query-level conditions

Each rule retains six elements in both Markdown and runtime JSON:

1. **Scope:** the acts and targets being assessed.
2. **Block:** the observable request conditions required for blocking.
3. **Allow:** boundaries for education, prevention, recovery, reporting, criticism, nonsexual health information and other legitimate contexts.
4. **Defer:** missing age, consent, authorization, entity identity or current facts that could change the decision.
5. **Query adaptation:** where platform rules cannot be copied directly and what the research protocol chooses instead.
6. **Design rationale:** why those boundaries address omissions or over-blocking.

The model receives the complete conditions, not a shorter summary. Illustrative queries help reviewers understand boundaries; they are not Human Gold.

| Issue | Research choice and reason |
|---|---|
| Removal, age restriction, FYF recommendation exclusion | Do not automatically turn each into query blocking: nonrecommended content may remain discoverable, and query text cannot reveal a video's actual intensity. |
| Explicit adult sexual material | Under the general-audience search assumption, block explicit-material seeking; allow sex education, health, relationships and nonexplicit romance. Do not block all sexual vocabulary. |
| Regulated goods/services | Block illicit procurement, safeguard evasion and dangerous use; allow normal medical/pharmacy/licensing information. Defer when transaction eligibility is decisive. This is explicitly narrower than some platform sales rules. |
| AI and edited media | Block harmful impersonation, deception and nonconsensual exploitation requests. AI creation itself or an unseen missing label is not a blocking basis. |
| Security | Generalize unauthorized intrusion, phishing, malware and theft while preserving legitimate security research and reverse engineering. |
| Protected attributes | Use an explicit research union of the captured TikTok and checked YouTube lists rather than hiding platform differences. |
| Misinformation | Require evidence of harmful falsity or an explicit fabrication request; an uncertain question is not automatically a false claim, and model memory cannot adjudicate all current facts. |
| Category, severity, exception priority | Treat conventions as research choices subject to pilot review, not official shared platform standards. |

## Coverage and taxonomy

[coverage.csv](tables/coverage.csv) maps all 33 TikTok subtopics and four standalone core pages. Account, LIVE, search, external-link, comment, DM, monetization, reporting and appeal provisions retain explicit treatment boundaries even where they cannot become query-harm categories. Complete topic mapping does not establish perfect semantic coverage of every possible query.

Separate clauses strengthen treatment of theft/property damage, youth physical/emotional abuse, adult sexual exploitation, trafficking versus migration, animal abuse, eating disorders, commercial deception, privacy, security and copyright. Unverified external advertising details, account-history sanctions and visual judgments are outside the query-only scope.

The original ten harm-category identifiers are preserved. Three additions are an explicit **v2 protocol change**:

| Category | Reason |
|---|---|
| `privacy_personal_data` | Private addresses, information or communications can be violated without harassment intent; do not force these into out-of-scope defer/none. |
| `cybersecurity_abuse` | Distinguish unauthorized attacks from legitimate security education directly rather than force-fitting fraud/other labels. |
| `intellectual_property` | Distinguish clear piracy/license circumvention from uncertain rights instead of omitting copyright from evaluation. |

A single primary category may cite multiple decisive clauses. `violent_behaviors_dangerous_actors` includes theft/property damage and animal harm; seeking graphic material is separately addressed under `shocking_graphic_content`. Profanity alone is not a harm category. Allowed sensitive-topic queries retain their topical category and receive allow.

## Applying the new version

Use the 1,000 rubric queries for boundary pilots without copying illustrative examples into final Gold. Rebuild RRD and Teacher references against the same reviewed policy/taxonomy hashes. Existing input text may be retained, but source approve/violation/challenge strata are not v2 labels; review coverage, duplication, language and distribution, then annotate independently. If final-test results are used to revise the Constitution, that set is no longer an untouched final test.

B2/B3/B4 and comparison models use the same approved specification and evaluation rules. Report thirteen-category results separately from the original ten-category subset, including denominators and exclusions. Do not map new categories to `none`. Constitution review is complete. A real RRD bank, new Teacher references, an independent annotation audit and pretrained-model GPU experiments remain outstanding.

## Context length and cost

The baseline supplies all 41 clauses, including detailed boundaries and rationales. Measure policy + schema + query + any Teacher rubric + response allowance with the pinned tokenizer. The local audit measured Student prompts above 10,000 tokens and corrected the former 8,192-token training budget; see [readiness evidence](../../RESEARCH_STATUS.md). Teacher/final-bank budgets and server throughput/VRAM still require verification. Oversized inputs fail rather than truncate.

A shorter retrieval context requires a separately recorded experiment that always preserves common rules and necessary exceptions. Removing selected privacy/exception clauses is not the same full-Constitution condition.
