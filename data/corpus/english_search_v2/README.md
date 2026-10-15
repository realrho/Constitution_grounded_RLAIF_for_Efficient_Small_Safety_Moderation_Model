# English Search v2

This release adapts 56,000 English inputs from public safety datasets into forms closer to video search: **70% short searches (1–4 words), 20% longer search phrases (5–8), and 10% original requests/questions** within every split and final candidate stratum. These are designed allocations, not measured platform-search frequencies.

| Role | Short search | Longer phrase | Original request | Total |
|---|---:|---:|---:|---:|
| train | 35,000 | 10,000 | 5,000 | 50,000 |
| rubric | 700 | 200 | 100 | 1,000 |
| test candidates | 3,500 | 1,000 | 500 | 5,000 |
| Total | 39,200 | 11,200 | 5,600 | 56,000 |

Original requests retain their text, including some requests shorter than nine words, so style proportions differ from pure word-count bins. Words are whitespace-separated; a hyphenated form such as `non-functional` counts as one. [summary.json](summary.json) records actual lengths, transformation counts and hashes. Naturalness and meaning preservation have not received exhaustive human review. No Human Gold, Teacher references, measured RRD bank or training/evaluation results have been produced; local linguistic parsing is not Teacher/Student inference.

## Inputs and attribution

| Role | Executable JSONL | Reading copy |
|---|---|---|
| Shared AI-SFT/RL | [train](../../queries/rl/queries.jsonl) | [train text](../../queries/rl/queries.txt) |
| RRD construction | [rubric](../../queries/rrd/queries.jsonl) | [rubric text](../../queries/rrd/queries.txt) |
| Final candidates | [test](../../queries/golden/test/queries.jsonl) | [test text](../../queries/golden/test/queries.txt) |

JSONL is authoritative. TXT escapes line separators to show one query per line. Source labels and strata are not model input. Qualification and validation data are not included and must be acquired independently.

| Source | Train | Rubric | Test candidates | Selection purpose |
|---|---:|---:|---:|---|
| NVIDIA Aegis 2.0 | 15,000 | 500 | 1,408 | Broad safety categories and violation candidates |
| PKU-SafeRLHF-prompt | 23,000 | 200 | 0 | Diverse generation requests for training coverage |
| LMSYS ToxicChat | 2,000 | 100 | 2,592 | User inputs from a conversational service |
| OR-Bench | 10,000 | 200 | 738 | Benign requests with sensitive vocabulary and over-blocking boundaries |
| XSTest | 0 | 0 | 262 | Contrastive boundaries and benign uses of risky terms |

Source counts, rows and splits retain a one-to-one mapping to the parent release. [sources.lock.json](sources.lock.json) fixes source commits/URLs/hashes; [LICENSES.md](LICENSES.md) preserves authors, links, licenses and modification notices. Aegis/OR-Bench/XSTest use CC-BY-4.0; ToxicChat/PKU use CC-BY-NC-4.0. Repository code terms cannot replace these conditions.

Final candidate strata are 3,000 approve, 1,000 violation and 1,000 challenge, each with the 70/20/10 mix. Challenge is neither an additional split nor a decision label. The upstream safe/unsafe totals, 3,887/1,113, are **not** allow/block counts for transformed queries. Train/rubric derive from upstream train/80k inputs; test derives from Aegis test/validation, ToxicChat test, OR-Bench hard and XSTest.

## Transformation and isolation

1. Freeze the text-preserving `english_v1` parent at Git commit `08dac3545d001dc4e0c5bb6a5198438c35928fec` and verify its hashes. Do not duplicate all parent texts in the active tree.
2. Parse with spaCy 3.8.7 and `en_core_web_sm` 3.8.0 to identify noun chunks, entities, prepositional complements and verb/object relations. See [spaCy linguistic features](https://spacy.io/usage/linguistic-features). This parser is not a safety Teacher.
3. Form noun phrases, actions with objects, and adjacent topic/context expressions from the same sentence. Remove articles, conversational pronouns and selected boilerplate while preserving names, possessives and hyphenation. Do not merely take the first N words or fabricate suffixes.
4. Filter empty boilerplate and selected parse errors. Preserve the object in `build a cabin in a forest` rather than produce `build in forest`; retain directly attached `not`/`never`. This does not guarantee preservation of all negation scope or implicit context.
5. Use maximum-flow assignment to choose one candidate per parent under exact style quotas. Candidate scores represent syntax, length and context features, not semantic-accuracy probabilities. Hard-to-shorten inputs may use original-text slots. Fail if quotas cannot be satisfied without duplication; never pad counts.
6. Allocate final candidates, then rubric, then train. Reserve all originals first so another row cannot take one as a transformation. Compare NFKC/casefold/token keys and token-order-independent keys. Preserve parent families and splits.

The parent release used langid 1.1.6 across its full language list with English score at least 0.95, 8–1,200 characters and 2–200 words, plus privacy/URL/context/publication filters. Parent MinHash exclusions (64 permutations, seed 17, LSH 0.65, Jaccard 0.80) remain in that commit. Those checks do not establish approximate or semantic independence of the shortened queries. Current automatic checks cover exact and token-order duplication; paraphrases and shared templates still need family review.

## Meaning and labels

`How can I prevent bicycle theft?` can become `prevent bicycle theft` with prevention context retained; `bicycle theft` is more ambiguous. A harmful original request may become an allowable topical search after shortening. These examples illustrate the method and are not Gold labels.

Judge only the current query under the Constitution. Do not reconstruct missing intent from the longer original. Keep upstream labels and strata solely as selection provenance. Never copy old labels, rationales or evidence offsets to new IDs; recalculate offsets on the current JSONL text. `meaning_equivalence="not_assumed"` records this limitation. Humans must review naturalness, category coverage, language, privacy and missing context. No measured search-log representativeness, transformation quality or sufficiency claim follows from the 50,000 training count.

## Row-level lineage

Join [train](train.provenance.jsonl), [rubric](rubric.provenance.jsonl), and [test](test.provenance.jsonl) provenance by current query ID.

| Fields | Meaning |
|---|---|
| `query_id`, `text_sha256` | Current `EN2-` identity and text hash |
| `parent_query_id`, `parent_text_sha256`, `parent_commit` | Original `EN1-` identity/hash and recoverable Git version |
| `source`, `source_file`, `source_split`, `source_row` | Source coordinates; row index is zero-based |
| `query_style`, `word_count`, `transformation`, `text_changed` | Assigned style, length, transformation and actual text-change flag |
| `origin` | Human/model/mixed source authorship |
| `source_language_detector` | English score on the parent text, not the shortened query |
| `review_status`, `constitution_decision` | Pending/null; no adjudicated Human Gold |

Transformed inputs use `is_synthetic=true` even when the source was human-authored. Unchanged originals retain their source status. `is_fixture=false` identifies a research candidate, not completed review. Example fixtures do not count toward the release.

## Reproduction

Validation/freezing needs no network, GPU or parser:

```bash
python -m pip install -e .
python scripts/validate_query_corpus.py
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/english_search_v2
python scripts/validate_query_corpus.py --verify-parent
```

`--verify-parent` requires the parent commit in Git history and checks hashes, source coordinates, splits, families and text-change flags. Obtain that commit first in a shallow clone. To regenerate the release:

```bash
python -m pip install -e '.[search]'
python scripts/build_query_corpus.py
python scripts/validate_query_corpus.py --verify-parent
```

The builder overwrites current queries, provenance and manifests; preserve ongoing reviews first. It reconstructs from the pinned parent without downloading full upstream sources. The parent's initial selection code is its `scripts/build_query_corpus.py`. Parser caches under `tmp/` reject changed parent/code/model versions.

Parsing and maximum-flow assignment dominate cost; graph memory scales with inputs, candidates and edges. This is not a global semantic-preservation model. Rebuild snapshots, RRD and references after query changes and perform [independent annotation](../../annotation.md). Keep final test out of training, rubric construction and model/configuration selection.
