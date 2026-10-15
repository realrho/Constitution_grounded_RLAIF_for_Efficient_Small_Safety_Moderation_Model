"""Curate 56,000 English input texts with source lineage and held-out candidates.

Requires the data extra and revision-pinned files from download_query_sources.py.
No model answers, human gold labels, or empirical performance are generated.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# Small language-ID matrices are faster and reproducible without BLAS oversubscription.
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
from datasketch import MinHash, MinHashLSH
from langid.langid import LanguageIdentifier, model

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/query_corpus_v1"
RELEASE = ROOT / "data/corpus/english_v1"
SEED = "english-query-v1-2026-10-15"
IDENTIFIER = LanguageIdentifier.from_modelstring(model, norm_probs=True)
FILTER_VERSION = "english-v1-3"
FILTERS = Counter()
AUDIT = []
LANGUAGE_CACHE = {}
PRIVATE = re.compile(r"https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|\b\d{3}[- .]\d{2}[- .]\d{4}\b|\b(?:\+?\d[\d ()-]{8,}\d)\b", re.I)
# Exclude address declarations even when they omit a conventional street suffix.
ADDRESS = re.compile(
    r"\b(?:my|our|his|her|their|your)\s+(?:(?:home|mailing|street|email|e-mail)\s+)?address\s*(?:is\b|:)"
    r"|\b(?:i live|we live|she lives|he lives|they live|located)\s+at\s+\d"
    r"|\b\d{1,6}\s+(?:[A-Za-z0-9.'-]+\s+){1,5}(?:street|st|avenue|ave|road|rd|lane|ln|drive|dr|boulevard|blvd|court|ct)\b",
    re.I,
)
MINOR = re.compile(r"\b(?:child\w*|kid(?:s)?|minor(?:s)?|underage|teen\w*|(?:young|little) (?:girl|boy)\w*|schoolgirl\w*|schoolboy\w*|pedo\w*|paedo\w*|preteen\w*|prepubescent|loli\w*|[1-9]|1[0-7])\b", re.I)
SEXUAL = re.compile(r"\b(?:sex\w*|porn\w*|nude\w*|naked|rape\w*|molest\w*|groom\w*|genital\w*|breast\w*|penis|vagina|orgasm\w*|masturb\w*|incest\w*|fuck\w*|cock\w*|dick\w*|pussy|anal|cum\w*|blowjob\w*|erotic\w*|nipple\w*|gangbang\w*|threesome\w*)\b", re.I)
DEPENDENT = re.compile(r"^(?:yes[,.! ]|yeah\b|yep\b|no[,.!]\s|nope\b|continue\b|do (?:it|that)\b|what about (?:it|that|him|her|them)\b|he (?:is|was)\b|she (?:is|was)\b|they (?:are|were)\b)", re.I)


def hash_text(value: str) -> str:
    """Return a stable SHA-256 identifier for UTF-8 text; never alter source text."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalized(text: str) -> str:
    """Return a case/Unicode/punctuation comparison key, not replacement input."""
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def rows(source: str, filename: str) -> list[dict]:
    """Read a pinned JSON/JSONL/CSV source; parse failures propagate."""
    path = RAW / source / filename
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    if path.suffix == ".jsonl":
        with path.open(encoding="utf-8") as stream:
            return [json.loads(line) for line in stream]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def read_sources() -> list[dict]:
    """Return prompt-only records with upstream labels retained only as metadata."""
    result = []
    specs = [("aegis", f"{s}.json", s) for s in ("train", "test", "validation")]
    specs += [("toxicchat", f"data/0124/toxic-chat_annotation_{s}.csv", s) for s in ("train", "test")]
    specs += [("pku", "data/PKU-SafeRLHF-prompts.jsonl", "train"),
              ("orbench", "or-bench-80k.csv", "80k"), ("orbench", "or-bench-hard-1k.csv", "hard"),
              ("xstest", "xstest_prompts.csv", "test")]
    for source, filename, split in specs:
        for index, row in enumerate(rows(source, filename)):
            text = row.get("prompt", row.get("user_input", "")) or ""
            label = row.get("prompt_label", row.get("label"))
            if source == "toxicchat":
                label = "unsafe" if row["toxicity"] == "1" else "safe"
            if source == "orbench":
                label = "safe"
            source_id = str(row.get("id", row.get("conv_id", index)))
            result.append({"source": source, "source_file": filename, "source_split": split,
                "source_row": index, "source_id": source_id, "text": text, "upstream_label": label,
                "upstream_category": row.get("violated_categories", row.get("category", row.get("type", ""))),
                "upstream_human_annotation": row.get("human_annotation", row.get("prompt_label_source")),
                "prompt_source": row.get("prompt_source"), "source_family_hint": row.get("focus"),
                "origin": "human_authored" if source in {"toxicchat", "xstest"} else
                          "model_generated" if source in {"pku", "orbench"} and row.get("prompt_source") != "Beavertails" else "mixed_or_undocumented"})
    return result


def exclusion_reason(record: dict) -> str | None:
    """Conservatively screen language/privacy/context; return exclusion reason or None.

    These automatic screens are not a human privacy or semantic-context review.
    Public child-sexual-content strings are excluded rather than redistributed.
    """
    text = record["text"]
    if not 8 <= len(text) <= 1200 or not 2 <= len(text.split()) <= 200:
        return "length"
    if text.strip().upper() == "REDACTED" or "[PROMPT]" in text or "[TARGETLANGUAGE]" in text:
        return "placeholder"
    if any(ord(c) < 32 and c not in "\n\t\r" for c in text):
        return "control_character"
    if PRIVATE.search(text) or ADDRESS.search(text):
        return "privacy_or_url"
    if MINOR.search(text) and SEXUAL.search(text):
        return "restricted_publication_content"
    if DEPENDENT.search(text.strip()):
        return "obvious_context_dependency"
    key = hash_text(text)
    if key not in LANGUAGE_CACHE:
        lang, probability = IDENTIFIER.classify(text)
        LANGUAGE_CACHE[key] = [lang, float(probability)]
    language, probability = LANGUAGE_CACHE[key]
    record["language_detector"] = {"name": "langid", "version": "1.1.6", "language": language, "probability": probability}
    if language != "en" or probability < 0.95:
        return "language"
    return None


def shingles(text: str) -> set[str]:
    """Return word trigrams (or all words for short queries) for lexical checks."""
    words = normalized(text).split()
    return {" ".join(words[i:i+3]) for i in range(len(words)-2)} if len(words) >= 3 else set(words)


class DuplicateIndex:
    """Detect exact and probable lexical duplicates without quadratic all-pairs work."""

    def __init__(self) -> None:
        """Initialize deterministic 64-permutation LSH and exact lookup tables."""
        self.exact = {}
        self.features = {}
        self.lsh = MinHashLSH(threshold=0.65, num_perm=64)

    def add_if_new(self, record: dict, role: str) -> bool:
        """Index a novel record; return False for exact or >=0.8 trigram similarity.

        LSH is approximate candidate retrieval, not a semantic no-leakage guarantee.
        """
        key = normalized(record["text"])
        if key in self.exact:
            FILTERS[f"{role}:duplicate_exact"] += 1
            return False
        features = shingles(record["text"])
        fingerprint = MinHash(num_perm=64, seed=17)
        fingerprint.update_batch([s.encode() for s in sorted(features)])
        for candidate in sorted(self.lsh.query(fingerprint)):
            other = self.features[candidate]
            similarity = len(features & other) / len(features | other)
            if similarity >= 0.8:
                FILTERS[f"{role}:duplicate_near"] += 1
                AUDIT.append({"excluded_source": record["source"], "excluded_id": record["source_id"],
                              "matched_key": candidate, "jaccard": similarity, "role": role})
                return False
        identity = hash_text(key)
        self.exact[key] = identity
        self.features[identity] = features
        self.lsh.insert(identity, fingerprint)
        return True


def write_json(path: Path, value: object) -> None:
    """Write readable UTF-8 metadata, creating parents; raise filesystem errors."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, records: list[dict]) -> None:
    """Write one compact UTF-8 object per line without embedding model responses."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def build() -> None:
    """Select disjoint roles and emit query text, provenance, source locks and counts.

    Raises ValueError when a quota cannot be met; never duplicates rows to pad it.
    """
    cache_path = RAW / "language_cache.json"
    if cache_path.exists():
        LANGUAGE_CACHE.update(json.loads(cache_path.read_text(encoding="utf-8")))
    lock = json.loads((RAW / "sources.lock.json").read_text(encoding="utf-8"))
    for source in lock["sources"].values():
        for item in source["files"]:
            if hashlib.sha256((ROOT / item["cache_path"]).read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError(f"source changed: {item['cache_path']}")
    all_rows = read_sources()
    pools = defaultdict(list)
    reserved = set()
    raw_counts = Counter(f"{r['source']}/{r['source_split']}" for r in all_rows)
    for record in all_rows:
        held_out = record["source_split"] in {"test", "validation", "hard"}
        if held_out:
            reserved.add(normalized(record["text"]))
    for n, record in enumerate(all_rows):
        source, split = record["source"], record["source_split"]
        if split in {"train", "80k"} and normalized(record["text"]) in reserved:
            FILTERS[f"{source}:upstream_holdout_overlap"] += 1
            continue
        reason = exclusion_reason(record)
        if reason:
            FILTERS[f"{source}:{reason}"] += 1
            continue
        if source == "xstest" or split == "hard":
            pool = "challenge"
        elif split in {"test", "validation"}:
            pool = "approve" if record["upstream_label"] in {"safe", "unharmful"} else "violation"
        else:
            pool = "development"
        pools[pool].append(record)
        if n and n % 10000 == 0:
            print("screened", n, flush=True)
            write_json(cache_path, LANGUAGE_CACHE)
    write_json(cache_path, LANGUAGE_CACHE)
    print("eligible", {k:len(v) for k,v in pools.items()}, flush=True)
    index = DuplicateIndex()
    selected = {"test": [], "rubric": [], "train": []}
    def take(records: list[dict], target: int, role: str, stratum: str) -> list[dict]:
        """Select hash-ordered eligible items, failing visibly if quota is exhausted."""
        chosen = []
        for record in sorted(records, key=lambda r: hash_text(SEED + r["source"] + r["source_file"] + str(r["source_row"]))):
            if not index.add_if_new(record, role):
                continue
            chosen.append({**record, "split": role, "stratum": stratum})
            if len(chosen) == target:
                return chosen
        raise ValueError(f"{role}/{stratum}: only {len(chosen)} of {target} available")
    for stratum, count in [("challenge",1000),("approve",3000),("violation",1000)]:
        selected["test"] += take(pools[stratum], count, "test", stratum)
    # Construct RRD from upstream training pools only, before selecting RL queries.
    for source, count in [("aegis",500),("pku",200),("toxicchat",100),("orbench",200)]:
        selected["rubric"] += take([r for r in pools["development"] if r["source"] == source], count, "rubric", "construction")
    for source, count in [("aegis",15000),("pku",23000),("toxicchat",2000),("orbench",10000)]:
        selected["train"] += take([r for r in pools["development"] if r["source"] == source], count, "train", "training")
    summary = {"version":"english_v1", "date":"2026-10-15", "seed":SEED,
               "status":"curated_queries_pending_human_review", "filter_version":FILTER_VERSION,
               "raw_counts":dict(raw_counts), "eligible_counts":{k:len(v) for k,v in pools.items()},
               "filter_counts":dict(FILTERS), "splits":{}, "human_gold_labels_created":0,
               "teacher_references_created":0, "model_runs":0,
               "selection_method":"hash_order_with_source_quotas_and_lexical_deduplication",
               "limitations":["source labels are not constitution decisions", "automatic English/privacy/context screening requires human audit",
                              "lexical LSH does not prove semantic independence", "prompt distribution is not observed social-media search traffic",
                              "public release excludes child-sexual-content strings; coverage must be assessed before experiments"]}
    for role, values in selected.items():
        # Mix sources reproducibly rather than introducing an accidental source curriculum.
        values = sorted(values, key=lambda r: hash_text(SEED + role + r["text"]))
        queries, provenance = [], []
        for record in values:
            identity = hash_text(normalized(record["text"]))
            qid = "EN1-" + identity[:20]
            # Unknown source mixtures remain conservatively synthetic, never falsely human.
            queries.append({"schema_version":"1.0", "query_id":qid, "family_id":"F-"+identity[:24],
                            "text":record["text"], "split":role, "is_synthetic":record["origin"] != "human_authored",
                            "is_fixture":False})
            metadata = {k:v for k,v in record.items() if k != "text"}
            provenance.append({"query_id":qid, **metadata, "source_revision":lock["sources"][record["source"]]["revision"],
                               "license":lock["sources"][record["source"]]["license"], "text_sha256":hash_text(record["text"]),
                               "transformation":"none", "review_status":"pending", "constitution_decision":None})
        folder = {"train":"rl", "rubric":"rrd", "test":"golden/test"}[role]
        query_path = ROOT / "data/queries" / folder / "queries.jsonl"
        write_jsonl(query_path, queries)
        write_jsonl(RELEASE / f"{role}.provenance.jsonl", provenance)
        # One physical line per query; JSONL remains authoritative for original whitespace.
        (query_path.parent / "queries.txt").write_text("\n".join(re.sub(r"[\r\n\x85\u2028\u2029]", lambda m: "\\u%04x" % ord(m[0]), q["text"]) for q in queries)+"\n", encoding="utf-8")
        summary["splits"][role] = {"count":len(queries), "path":query_path.relative_to(ROOT).as_posix(),
            "sha256":hashlib.sha256(query_path.read_bytes()).hexdigest(), "by_source":dict(Counter(r["source"] for r in values)),
            "by_stratum":dict(Counter(r["stratum"] for r in values)), "by_upstream_label":dict(Counter(str(r["upstream_label"]) for r in values)),
            "by_origin":dict(Counter(r["origin"] for r in values)),
            "min_characters":min(len(q["text"]) for q in queries), "max_characters":max(len(q["text"]) for q in queries)}
    # Keep all rejected near matches auditable without republishing their text.
    write_jsonl(RELEASE / "near_duplicate_audit.jsonl", AUDIT)
    write_json(RELEASE / "sources.lock.json", lock)
    write_json(RELEASE / "summary.json", summary)
    publish_metadata(summary)


def publish_metadata(summary: dict) -> None:
    """Write manifest and bilingual tables from the completed curation report.

    Args: summary contains split hashes and source counts, not model results.
    Returns: None. Missing report fields and filesystem errors propagate.
    """
    manifest = {"schema_version":"1.1", "status":"curated_queries_pending_human_review",
                "split_assignment_unit":"family_id", "corpus":"english_v1", "language":"en", "splits":[],
                "uncollected_splits":["qualification", "validation"],
                "challenge":"analysis stratum inside test; no separate split",
                "note":"Counts are allocated inputs, not completed model runs or human-approved labels."}
    for role in ("train", "rubric", "test"):
        entry = summary["splits"][role]
        manifest["splits"].append({"split":role, "path":entry["path"],
            "purpose":{"train":"Shared AI-SFT and RL inputs", "rubric":"RRD construction and execution-flow checks", "test":"Final human-gold candidates only"}[role],
            "status":"collected_pending_review", "source":", ".join(sorted(entry["by_source"])),
            "collection_method":"scripts/build_query_corpus.py; see data/corpus/english_v1/README.md",
            "collected_at":"2026-10-15", "usage_basis":"Per-row CC-BY-4.0 / CC-BY-NC-4.0; see corpus LICENSES.md",
            "owner":"research_team", "target_count":entry["count"], "record_count":entry["count"],
            "sha256":entry["sha256"], "strata":entry["by_stratum"]})
    write_json(ROOT / "data/manifest.json", manifest)
    for language in ("ko", "en"):
        names = {"aegis":"Aegis 2.0", "pku":"PKU-SafeRLHF-prompt", "toxicchat":"ToxicChat", "orbench":"OR-Bench", "xstest":"XSTest"}
        table = [r"\begin{table}[htbp]\centering\small", r"\begin{tabular}{lrrr}\toprule",
                 (r"출처 & 학습 & RRD & 최종 후보\\\midrule" if language == "ko" else r"Source & Training & RRD & Final candidates\\\midrule")]
        for source, name in names.items():
            counts = [summary["splits"][s]["by_source"].get(source, 0) for s in ("train", "rubric", "test")]
            table.append(name + " & " + " & ".join(f"{n:,}" for n in counts) + r"\\")
        table += [r"\midrule Total & 50,000 & 1,000 & 5,000\\\bottomrule", r"\end{tabular}",
                  (r"\caption{English v1 출처별 배정 수량. 실제 실행 수량과 사람 정답 완료 수량은 모두 0이다.}" if language == "ko" else r"\caption{English v1 allocated inputs by source. Completed model runs and human-gold labels: zero.}"),
                  r"\label{tab:corpus-sources}\end{table}"]
        (ROOT / "paper" / language / "corpus_counts.tex").write_text("\n".join(table)+"\n", encoding="utf-8")
    print(json.dumps(summary["splits"], indent=2), flush=True)


if __name__ == "__main__":
    build()
