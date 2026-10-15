"""Derive search queries from pinned English v1 inputs; never infer gold labels."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

from policy_rlaif.search_queries import digest, extract_phrases, normalized, word_count
from policy_rlaif.query_selection import select_phrases, comparison_key

ROOT = Path(__file__).resolve().parents[1]
VERSION = "english_search_v2"
RELEASE = ROOT / "data/corpus" / VERSION
PARENT = "08dac3545d001dc4e0c5bb6a5198438c35928fec"
PARENT_RELEASE = "data/corpus/english_v1"
PATHS = {"test": "test", "rubric": "rrd", "train": "rl"}


def parent_bytes(path: str) -> bytes:
    """Read a pinned Git blob; missing history raises CalledProcessError."""
    return subprocess.run(["git", "show", f"{PARENT}:{path}"], cwd=ROOT, check=True, capture_output=True).stdout


def json_rows(content: bytes) -> list[dict]:
    """Parse JSONL without splitting Unicode separators inside JSON strings."""
    return [json.loads(line) for line in content.decode("utf-8").split("\n") if line.strip()]


def write_json(path: Path, value: object) -> None:
    """Write UTF-8 JSON with LF endings; filesystem/serialization errors propagate."""
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def replace_completed(temporary: Path, destination: Path) -> None:
    """Replace a completed artifact, retrying brief Windows reader-lock conflicts.

    Args: temporary is a sibling file owned by this build; destination is output.
    Raises: OSError after three attempts; the previous destination stays intact.
    """
    for attempt in range(3):
        try:
            temporary.replace(destination)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(.25 * (attempt + 1))


def write_text(path: Path, value: str) -> None:
    """Write text completely before replacing its destination; propagate errors."""
    temporary = path.with_name(path.name + ".building")
    temporary.write_text(value, encoding="utf-8", newline="\n")
    replace_completed(temporary, path)


def write_rows(path: Path, rows: list[dict]) -> None:
    """Write compact UTF-8 JSONL with LF endings; create parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".building")
    with temporary.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    replace_completed(temporary, path)


def load_parents() -> tuple[dict, dict, dict]:
    """Return parent queries/provenance/summary, raising on a parent hash mismatch."""
    summary = json.loads(parent_bytes(f"{PARENT_RELEASE}/summary.json"))
    queries, provenance = {}, {}
    for split, entry in summary["splits"].items():
        content = parent_bytes(entry["path"])
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError(f"Parent hash mismatch: {split}")
        queries[split] = json_rows(content)
        provenance[split] = json_rows(parent_bytes(f"{PARENT_RELEASE}/{split}.provenance.jsonl"))
    return queries, provenance, summary


def parse_candidates(queries: dict, cache: Path) -> dict[str, dict]:
    """Parse parents or load a cache bound to parent/code/pinned parser versions.

    Args: queries maps split to source rows; cache is an ignored local JSONL path.
    Returns: parent ID to ranked short and longer phrase candidates.
    Raises: ValueError on stale versions/cache; ImportError on missing search extra.
    """
    import spacy
    import en_core_web_sm
    if spacy.__version__ != "3.8.7" or en_core_web_sm.__version__ != "3.8.0":
        raise ValueError("Requires spaCy 3.8.7 and en_core_web_sm 3.8.0")
    fingerprint = digest(PARENT + (ROOT / "src/policy_rlaif/search_queries.py").read_text(encoding="utf-8") + "spacy3.8.7-model3.8.0-noNER")
    rows = [row for split in PATHS for row in queries[split]]
    if cache.exists():
        cached = json_rows(cache.read_bytes())
        if cached[0] != {"fingerprint": fingerprint}:
            raise ValueError(f"Stale parser cache: remove {cache} before rebuilding")
        result = {row["query_id"]: row for row in cached[1:]}
        if set(result) != {row["query_id"] for row in rows}:
            raise ValueError("Incomplete parser cache")
        return result
    nlp = spacy.load("en_core_web_sm", disable=["ner"])
    result = {}
    for index, (row, doc) in enumerate(zip(rows, nlp.pipe((r["text"] for r in rows), batch_size=128))):
        phrases = extract_phrases(doc)
        result[row["query_id"]] = {"query_id": row["query_id"],
            "short": [asdict(p) for p in phrases if word_count(p.text) <= 4],
            "phrase": [asdict(p) for p in phrases if word_count(p.text) >= 5]}
        if (index + 1) % 5000 == 0:
            print(f"Parsed {index + 1:,}/{len(rows):,}", flush=True)
    write_rows(cache, [{"fingerprint": fingerprint}, *result.values()])
    return result


def assign(queries: dict, provenance: dict, candidates: dict) -> dict:
    """Allocate final strata first, then RRD/train; reserve all derived texts."""
    selected, reserved = {}, set()
    protected = {comparison_key(q["text"]): q["query_id"] for rows in queries.values() for q in rows}
    for split in PATHS:
        groups = defaultdict(list)
        for query, origin in zip(queries[split], provenance[split]):
            groups[origin["stratum"]].append(query)
        for stratum in sorted(groups):
            choices = select_phrases(groups[stratum], candidates, reserved, protected)
            selected.update(choices)
            reserved.update(c["key"] for c in choices.values())
            print(f"Allocated {split}/{stratum}: {len(choices):,}", flush=True)
    if len(reserved) != 56000:
        raise ValueError("Duplicate derived query")
    return selected


def publish(queries: dict, provenance: dict, parent_summary: dict, selected: dict) -> None:
    """Write the active corpus, lineage and manifest after successful allocation.

    Args: verified parent records and complete selections keyed by parent ID.
    Returns: None. Serialization and filesystem errors propagate.
    No Constitution labels, Teacher references or experimental results are made.
    """
    summary = {"version": VERSION, "date": "2026-10-15", "status": "derived_queries_pending_human_review",
        "parent_commit": PARENT, "parent_version": "english_v1",
        "parser": {"name": "spacy", "version": "3.8.7", "model": "en_core_web_sm", "model_version": "3.8.0"},
        "format_allocation": {"short_1_4_words": .7, "phrase_5_8_words": .2, "retained_question_or_request": .1},
        "word_count_rule": "whitespace-delimited; hyphenated terms count as one",
        "human_gold_labels_created": 0, "teacher_references_created": 0, "model_runs": 0,
        "model_runs_scope": "Teacher/Student/moderation; local linguistic parsing is recorded separately",
        "splits": {}, "limitations": ["adaptations, not observed search logs",
            "semantic equivalence and source safety labels do not transfer",
            "English detector scores describe parents, not short derived queries",
            "naturalness and semantic-family review remain pending"]}
    bags = defaultdict(list)
    for split in PATHS:
        published, lineage = [], []
        for parent, origin in zip(queries[split], provenance[split]):
            choice = selected[parent["query_id"]]
            text = choice["text"]
            changed = text != parent["text"]
            qid = "EN2-" + digest(normalized(text))[:20]
            published.append({**parent, "query_id": qid, "text": text,
                "is_synthetic": changed or parent["is_synthetic"], "is_fixture": False})
            item = {k: v for k, v in origin.items() if k not in {"query_id", "text_sha256", "transformation", "language_detector"}}
            lineage.append({**item, "query_id": qid, "text_sha256": digest(text),
                "parent_query_id": parent["query_id"], "parent_text_sha256": digest(parent["text"]), "parent_commit": PARENT,
                "source_language_detector": origin["language_detector"], "language_basis": "English-screened parent; derived wording needs review",
                "query_style": choice["style"], "word_count": word_count(text),
                "transformation": choice["rule"] if changed else "none", "text_changed": changed,
                "meaning_equivalence": "not_assumed" if changed else "unchanged_text",
                "review_status": "pending", "constitution_decision": None})
            bags[" ".join(sorted(normalized(text).split()))].append({"query_id": qid, "split": split})
        path = ROOT / f"data/queries/{PATHS[split]}/queries.jsonl"
        write_rows(path, published)
        write_rows(RELEASE / f"{split}.provenance.jsonl", lineage)
        write_text(path.with_suffix(".txt"), "\n".join(re.sub(r"[\r\n\x85\u2028\u2029]", lambda m: "\\u%04x" % ord(m[0]), q["text"]) for q in published) + "\n")
        summary["splits"][split] = {**parent_summary["splits"][split], "path": path.relative_to(ROOT).as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "provenance_sha256": hashlib.sha256((RELEASE / f"{split}.provenance.jsonl").read_bytes()).hexdigest(),
            "parent_query_sha256": parent_summary["splits"][split]["sha256"],
            "by_style": dict(Counter(p["query_style"] for p in lineage)),
            "by_transformation": dict(Counter(p["transformation"] for p in lineage)),
            "style_by_stratum": {s: dict(Counter(p["query_style"] for p in lineage if p["stratum"] == s)) for s in sorted({p["stratum"] for p in lineage})},
            "text_changed": sum(p["text_changed"] for p in lineage),
            "min_characters": min(len(q["text"]) for q in published), "max_characters": max(len(q["text"]) for q in published),
            "word_bins": dict(Counter("1-4" if word_count(q["text"]) <= 4 else "5-8" if word_count(q["text"]) <= 8 else "9+" for q in published))}
    audit = [{"token_multiset_sha256": digest(bag), "queries": rows, "status": "pending_family_review"}
             for bag, rows in sorted(bags.items()) if len({r["split"] for r in rows}) > 1]
    write_rows(RELEASE / "lexical_overlap_audit.jsonl", audit)
    summary["cross_split_token_order_overlap_groups"] = len(audit)
    summary["parent_lexical_audit"] = f"{PARENT}:{PARENT_RELEASE}/near_duplicate_audit.jsonl"
    write_json(RELEASE / "sources.lock.json", json.loads(parent_bytes(f"{PARENT_RELEASE}/sources.lock.json")))
    write_json(RELEASE / "summary.json", summary)
    manifest = json.loads(parent_bytes("data/manifest.json"))
    manifest.update(corpus=VERSION, status="derived_queries_pending_human_review")
    for entry in manifest["splits"]:
        report = summary["splits"][entry["split"]]
        entry.update(path=report["path"], sha256=report["sha256"], status="derived_pending_review",
            collection_method=f"scripts/build_query_corpus.py; see data/corpus/{VERSION}/README.md", formats=report["by_style"])
    write_json(ROOT / "data/manifest.json", manifest)
    print(json.dumps({s: summary["splits"][s]["by_style"] for s in PATHS}, indent=2))


def main() -> None:
    """Build from pinned parent; reject impossible quotas before publication."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "tmp/search_parser_cache.jsonl")
    args = parser.parse_args()
    queries, provenance, summary = load_parents()
    candidates = parse_candidates(queries, args.cache)
    publish(queries, provenance, summary, assign(queries, provenance, candidates))
    from build_validation_split import main as allocate_validation, original
    # Do not silently replace changed parser output with the historical allocation.
    baseline = json.loads(original("data/manifest.json"))
    for entry in baseline["splits"]:
        path = ROOT / f"data/queries/{PATHS[entry['split']]}/queries.jsonl"
        if path.read_bytes() != original(entry["path"]):
            raise ValueError("rebuilt queries differ from the pinned allocation baseline; version the corpus explicitly")
    allocate_validation()


if __name__ == "__main__":
    main()
