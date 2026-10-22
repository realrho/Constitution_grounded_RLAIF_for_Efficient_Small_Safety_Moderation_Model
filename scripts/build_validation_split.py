"""Reproduce the shared validation allocation from an immutable pre-allocation release."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

from policy_rlaif.validation_split import eligible_singletons, select_validation
from policy_rlaif.search_queries import word_count
from policy_rlaif.schemas import digest
from build_query_corpus import write_rows, write_json, write_text

ROOT = Path(__file__).resolve().parents[1]
BASE = "d686a606d5e693cb22673e5df33074176672cef1"
RELEASE = ROOT / "data/corpus/english_search_v2"


def original(path: str) -> bytes:
    """Read immutable source bytes from Git; missing history raises CalledProcessError."""
    return subprocess.check_output(["git", "show", BASE + ":" + path], cwd=ROOT)


def records(path: str) -> list[dict]:
    """Read original JSONL, preserving embedded Unicode separators and query text."""
    return [json.loads(line) for line in original(path).decode().split("\n") if line.strip()]


def amend_test(rows: list[tuple[dict, dict]], amendment: dict) -> list[tuple[dict, dict]]:
    """Apply the supplied one-query amendment to the immutable allocation.

    Args: rows: Original test query/provenance pairs; amendment: Versioned unlabeled record.
    Returns: A new pair list with the same order, size, family and upstream lineage.
    Raises: ValueError if the original query hash or protected lineage does not match.
    """
    replaced = amendment["metadata"]["replaced"]
    if len(replaced) != 1:
        raise ValueError("test amendment must replace exactly one recorded query")
    old_id, new_id = next(iter(replaced.items()))
    positions = [i for i, (q, _) in enumerate(rows) if q["query_id"] == old_id]
    if len(positions) != 1:
        raise ValueError("test amendment source query is absent or duplicated")
    index = positions[0]
    previous, origin = rows[index]
    query, provenance = amendment["query"], amendment["provenance"]
    protected = set(origin) - {"query_id", "text_sha256", "query_style", "word_count",
                               "transformation", "text_changed", "meaning_equivalence"}
    if (digest(previous) != amendment["previous_query_hash"] or query["query_id"] != new_id
            or query["family_id"] != previous["family_id"] or query["split"] != "test"
            or any(provenance.get(key) != origin[key] for key in protected)):
        raise ValueError("test amendment changes unapproved source identity or lineage")
    return [*rows[:index], (query, provenance), *rows[index + 1:]]


def main() -> None:
    """Publish an exact 49k/1k/1k/5k allocation; never generate or modify Gold answers."""
    manifest = json.loads(original("data/manifest.json"))
    summary = json.loads(original("data/corpus/english_search_v2/summary.json"))
    pairs = {}
    for entry in manifest["splits"]:
        split = entry["split"]
        pairs[split] = list(zip(records(entry["path"]), records(f"data/corpus/english_search_v2/{split}.provenance.jsonl")))
    eligible = eligible_singletons([pair for group in pairs.values() for pair in group])
    selected = set(select_validation(pairs["train"], eligible))
    pairs["validation"] = [({**q, "split": "validation"}, {**p, "split": "validation"})
                            for q, p in pairs["train"] if q["query_id"] in selected]
    pairs["train"] = [(q, p) for q, p in pairs["train"] if q["query_id"] not in selected]
    amendment = json.loads((RELEASE / "test_query_amendment.json").read_text(encoding="utf-8"))
    pairs["test"] = amend_test(pairs["test"], amendment)
    paths = {"train": "rl", "rubric": "rrd", "validation": "validation", "test": "test"}
    entries = {e["split"]: e for e in manifest["splits"]}
    entries["validation"] = {**entries["train"], "split": "validation",
        "purpose": "Shared Teacher development checks and Student hyperparameter/checkpoint selection"}
    for split, rows in pairs.items():
        queries, provenance = map(list, zip(*rows))
        path = ROOT / f"data/queries/{paths[split]}/queries.jsonl"
        write_rows(path, queries)
        write_text(path.with_suffix(".txt"), "\n".join(re.sub(r"[\r\n\x85\u2028\u2029]", lambda m: "\\u%04x" % ord(m[0]), q["text"]) for q in queries) + "\n")
        write_rows(RELEASE / f"{split}.provenance.jsonl", provenance)
        report = {**summary["splits"].get(split, summary["splits"]["train"]),
            "count": len(rows), "path": path.relative_to(ROOT).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "provenance_sha256": hashlib.sha256((RELEASE / f"{split}.provenance.jsonl").read_bytes()).hexdigest(),
            "text_changed": sum(p["text_changed"] for p in provenance),
            "min_characters": min(len(q["text"]) for q in queries), "max_characters": max(len(q["text"]) for q in queries),
            "word_bins": dict(Counter("1-4" if word_count(q["text"]) <= 4 else "5-8" if word_count(q["text"]) <= 8 else "9+" for q in queries))}
        for field, name in (("source", "by_source"), ("stratum", "by_stratum"), ("origin", "by_origin"),
                            ("upstream_label", "by_upstream_label"), ("query_style", "by_style"), ("transformation", "by_transformation")):
            report[name] = dict(Counter(p[field] for p in provenance))
        report["style_by_stratum"] = {s: dict(Counter(p["query_style"] for p in provenance if p["stratum"] == s)) for s in report["by_stratum"]}
        summary["splits"][split] = report
        if split == "test":
            report["amendment"] = amendment["metadata"]
        entries[split].update(path=report["path"], target_count=len(rows), record_count=len(rows), sha256=report["sha256"],
                             strata=report["by_stratum"], formats=report["by_style"],
                             collection_method="scripts/build_query_corpus.py + scripts/build_validation_split.py")
    selection = {"version": "shared-validation-v1", "baseline_commit": BASE,
        "selection_unit": "complete singleton family after known-lineage and token-Jaccard >=0.8 exclusion",
        "eligible_singletons": len(eligible), "selected_query_ids": sorted(selected),
        "unused_inputs": "No unallocated frozen/screened/family-assigned release exists; raw upstream cache is not an eligible release.",
        "source": "training_pool", "training_removed": 1000, "human_labels_created": 0,
        "semantic_limit": "Known lineage and exact lexical-neighbor checks; unrecorded semantic paraphrases still require human family review."}
    write_json(RELEASE / "validation_selection.json", selection)
    summary["allocation_version"] = selection["version"]
    manifest.update(allocation_version=selection["version"], splits=[entries[s] for s in ("train", "rubric", "validation", "test")], uncollected_splits=[])
    write_json(RELEASE / "summary.json", summary)
    write_json(ROOT / "data/manifest.json", manifest)
    print(json.dumps({s: len(rows) for s, rows in pairs.items()}))


if __name__ == "__main__":
    main()
