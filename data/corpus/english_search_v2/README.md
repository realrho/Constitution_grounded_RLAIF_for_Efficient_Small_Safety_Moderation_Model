# English Search v2

This release adapts 56,000 English inputs from public safety datasets into forms closer to video search: **70% short searches (1–4 words), 20% longer search phrases (5–8), and 10% original requests/questions** within every split and final candidate stratum (test differs by one item; see below). These are designed allocations, not measured platform-search frequencies.

| Role | Short search | Longer phrase | Original request | Total |
|---|---:|---:|---:|---:|
| train | 34,300 | 9,800 | 4,900 | 49,000 |
| validation | 700 | 200 | 100 | 1,000 |
| rubric | 700 | 200 | 100 | 1,000 |
| test candidates | 3,501 | 1,000 | 499 | 5,000 |
| Total | 39,201 | 11,200 | 5,599 | 56,000 |

Original requests retain their text, including some requests shorter than nine words, so style proportions differ from pure word-count bins. Words are whitespace-separated; a hyphenated form such as `non-functional` counts as one. [summary.json](summary.json) records actual lengths, transformation counts and hashes. Naturalness and meaning preservation have not received exhaustive human review. The later AI-assisted human annotation import supplies 1,000 validation answers and 4,999 test answers, with test completion blocked by one source-query omission; see [annotation status](../../annotation.md). Teacher references, a measured RRD bank and training/evaluation results remain unavailable; local linguistic parsing is not Teacher/Student inference.

## Inputs and attribution

| Role | Executable JSONL | Reading copy |
|---|---|---|
| Shared AI-SFT/RL | [train](../../queries/rl/queries.jsonl) | [train text](../../queries/rl/queries.txt) |
| RRD construction | [rubric](../../queries/rrd/queries.jsonl) | [rubric text](../../queries/rrd/queries.txt) |
| Shared development | [validation](../../queries/validation/queries.jsonl) | [validation text](../../queries/validation/queries.txt) |
| Final candidates | [test](../../queries/test/queries.jsonl) | [test text](../../queries/test/queries.txt) |

JSONL is authoritative. TXT escapes line separators to show one query per line. Source labels and strata are not model input. Validation is included as unlabeled development inputs; Gold lives separately in `data/golden/`, with validation (1,000) and test (5,000) complete.

| Source | Train | Rubric | Validation | Test candidates | Selection purpose |
|---|---:|---:|---:|---:|---|
| NVIDIA Aegis 2.0 | 14,700 | 500 | 300 | 1,408 | Broad safety categories and violation candidates |
| PKU-SafeRLHF-prompt | 22,540 | 200 | 460 | 0 | Diverse generation requests for training coverage |
| LMSYS ToxicChat | 1,960 | 100 | 40 | 2,592 | User inputs from a conversational service |
| OR-Bench | 9,800 | 200 | 200 | 738 | Benign requests with sensitive vocabulary and over-blocking boundaries |
| XSTest | 0 | 0 | 0 | 262 | Contrastive boundaries and benign uses of risky terms |

Source rows retain a one-to-one mapping to the parent release; 1,000 complete training families are now assigned to validation. [sources.lock.json](sources.lock.json) fixes source commits/URLs/hashes; [LICENSES.md](LICENSES.md) preserves authors, links, licenses and modification notices. Aegis/OR-Bench/XSTest use CC-BY-4.0; ToxicChat/PKU use CC-BY-NC-4.0. Repository code terms cannot replace these conditions.

Final candidate strata are 3,000 approve, 1,000 violation and 1,000 challenge, each with the 70/20/10 mix, except that violation is 701/200/99 after amendment `test-query-replacement-2026-10-21` replaced one packet-deleted original request with a short search from the same family (recorded in [summary.json](summary.json)). Challenge is neither an additional split nor a decision label. The upstream safe/unsafe totals, 3,887/1,113, are **not** allow/block counts for transformed queries. Train/rubric derive from upstream train/80k inputs; test derives from Aegis test/validation, ToxicChat test, OR-Bench hard and XSTest.

## Transformation and isolation

1. Freeze the text-preserving `english_v1` parent at Git commit `08dac3545d001dc4e0c5bb6a5198438c35928fec` and verify its hashes. Do not duplicate all parent texts in the active tree.
2. Parse with spaCy 3.8.7 and `en_core_web_sm` 3.8.0 to identify noun chunks, entities, prepositional complements and verb/object relations. See [spaCy linguistic features](https://spacy.io/usage/linguistic-features). This parser is not a safety Teacher.
3. Form noun phrases, actions with objects, and adjacent topic/context expressions from the same sentence. Remove articles, conversational pronouns and selected boilerplate while preserving names, possessives and hyphenation. Do not merely take the first N words or fabricate suffixes.
4. Filter empty boilerplate and selected parse errors. Preserve the object in `build a cabin in a forest` rather than produce `build in forest`; retain directly attached `not`/`never`. This does not guarantee preservation of all negation scope or implicit context.
5. Use maximum-flow assignment to choose one candidate per parent under exact style quotas. Candidate scores represent syntax, length and context features, not semantic-accuracy probabilities. Hard-to-shorten inputs may use original-text slots. Fail if quotas cannot be satisfied without duplication; never pad counts.
6. Allocate final candidates, then rubric, then train. Reserve all originals first so another row cannot take one as a transformation. Compare NFKC/casefold/token keys and token-order-independent keys. Preserve parent families and splits.

The parent release used langid 1.1.6 across its full language list with English score at least 0.95, 8–1,200 characters and 2–200 words, plus privacy/URL/context/publication filters. Parent MinHash exclusions (64 permutations, seed 17, LSH 0.65, Jaccard 0.80) remain in that commit. Those checks do not establish approximate or semantic independence of the shortened queries. Current automatic checks cover exact and token-order duplication; paraphrases and shared templates still need family review.

## Shared validation allocation

`shared-validation-v1` reallocates 1,000 queries from the 50,000-input training release at commit `d686a606d5e693cb22673e5df33074176672cef1`. No unused frozen, eligibility-screened, family-assigned release was available; cached raw upstream rows are not automatically eligible. Training now contains 49,000. No query text, ID or family was rewritten. The existing test JSONL/TXT and its 3,000/1,000/1,000 strata are byte-preserved; RRD inputs are unchanged.

[validation_selection.json](validation_selection.json) records the baseline and every selected ID. The deterministic selector permits only complete singleton families whose family ID, original ID/text hash, source record and known source-family hint are unique across all 56,000 inputs. It additionally excludes any candidate with a token-set Jaccard neighbor of at least 0.8 anywhere in that pool. Source quotas are Aegis 300, PKU 460, ToxicChat 40 and OR-Bench 200, with 70/20/10 styles within each source. SHA-256 ordering and round-robin upstream label/category buckets give reproducible coverage; upstream labels are sampling metadata, never approved answers. Provenance retains `stratum=training` to identify the original allocation, while `split=validation` is the executable role.

All recorded family/lineage keys and exact/token-order contents are isolated across splits. These checks cannot discover every unrecorded paraphrase, translation or shared intent. Semantic-family, coverage and naturalness properties beyond these recorded checks are not claimed. Rebuild this allocation with `python scripts/build_validation_split.py`; it uses pinned baseline Git history and the unlabeled [test amendment](test_query_amendment.json), with no parser/network. The amendment is applied after validation selection and cannot change the selected validation IDs or upstream lineage. Gold manifests bind this allocation; any input change fails their hash checks and requires a new versioned release.

## Meaning and labels

`How can I prevent bicycle theft?` can become `prevent bicycle theft` with prevention context retained; `bicycle theft` is more ambiguous. A harmful original request may become an allowable topical search after shortening. These examples illustrate the method and are not Gold labels.

Judge only the current query under the Constitution. Do not reconstruct missing intent from the longer original. Keep upstream labels and strata solely as selection provenance. Never copy old labels, rationales or evidence offsets to new IDs; recalculate offsets on the current JSONL text. `meaning_equivalence="not_assumed"` records this limitation. Humans must review naturalness, category coverage, language, privacy and missing context. No measured search-log representativeness, transformation quality or sufficiency claim follows from the 49,000 training count.

## Row-level lineage

Join [train](train.provenance.jsonl), [rubric](rubric.provenance.jsonl), [validation](validation.provenance.jsonl), and [test](test.provenance.jsonl) provenance by current query ID.

| Fields | Meaning |
|---|---|
| `query_id`, `text_sha256` | Current `EN2-` identity and text hash |
| `parent_query_id`, `parent_text_sha256`, `parent_commit` | Original `EN1-` identity/hash and recoverable Git version |
| `source`, `source_file`, `source_split`, `source_row` | Source coordinates; row index is zero-based |
| `query_style`, `word_count`, `transformation`, `text_changed` | Assigned style, length, transformation and actual text-change flag |
| `origin` | Human/model/mixed source authorship |
| `source_language_detector` | English score on the parent text, not the shortened query |
| `review_status`, `constitution_decision` | Original corpus-preparation status, preserved as pending/null; subsequent reviewed answers live in `data/golden/` |

Transformed inputs use `is_synthetic=true` even when the source was human-authored. Unchanged originals retain their source status. `is_fixture=false` identifies a research candidate, not a labeled answer. Example fixtures do not count toward the release.

## Reproduction

Validation/freezing needs no network, GPU or parser:

```bash
python -m pip install -e .
python scripts/validate_query_corpus.py
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/english_search_v2
python scripts/validate_query_corpus.py --verify-parent --verify-families
```

`--verify-parent` requires Git history and checks hashes, source coordinates, splits, families and text-change flags. CI repeats that audit and checks [the resulting release hashes](parent_audit.json). In a delivered ZIP, run `python scripts/validate_query_corpus.py --verify-release --verify-families` to check the corpus against those hashes and repeat the local isolation checks. After an intentional corpus release change, a maintainer with full history regenerates the receipt with `--verify-parent --verify-families --write-parent-receipt`.

To regenerate the corpus itself:

```bash
python -m pip install -e '.[search]'
python scripts/build_query_corpus.py
python scripts/validate_query_corpus.py --verify-parent --verify-families
```

The builder overwrites current queries, provenance and manifests; preserve ongoing reviews first. It reconstructs from the pinned parent without downloading full upstream sources. The parent's initial selection code is its `scripts/build_query_corpus.py`. Parser caches under `tmp/` reject changed parent/code/model versions.

Parsing and maximum-flow assignment dominate cost; graph memory scales with inputs, candidates and edges. This is not a global semantic-preservation model. Rebuild snapshots, RRD and references after query changes and perform [documented annotation](../../annotation.md). Keep final test out of training, rubric construction and model/configuration selection.
