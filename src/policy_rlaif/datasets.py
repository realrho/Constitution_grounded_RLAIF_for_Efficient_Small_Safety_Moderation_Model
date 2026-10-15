"""Freeze explicit research query splits without changing evidence-bearing text."""
from __future__ import annotations

import hashlib
import unicodedata
from pathlib import Path

from .io import check_leakage, read_json, read_jsonl, write_json, write_jsonl
from .schemas import Query, utc_now

SPLITS = {"train", "rubric", "qualification", "validation", "test", "challenge"}


def freeze_queries(root: Path, manifest_path: Path, output: Path) -> dict:
    """Validate declared splits, then write a new query snapshot.

    Args:
        root: Repository root that bounds every source query path.
        manifest_path: Manifest containing split paths and collection provenance.
        output: New snapshot directory; existing directories are never overwritten.
    Returns:
        Manifest with source/output hashes, counts and snapshot-relative paths.
    Raises:
        ValueError: Missing provenance, fixture input, leakage or existing output.
        OSError: A required input cannot be read or a snapshot cannot be written.
    """
    root = root.resolve()
    manifest = read_json(manifest_path)
    entries = manifest["splits"]
    declared = {entry["split"] for entry in entries}
    if len(entries) != len(declared) or not {"train", "rubric", "test"} <= declared or not declared <= SPLITS:
        raise ValueError("manifest requires unique train/rubric/test splits; other supported splits are optional")
    if output.exists():
        raise ValueError("snapshot already exists; choose a new version")
    all_queries, prepared, normalized_splits = [], [], {}
    for entry in entries:
        source = (root / entry["path"]).resolve()
        if not source.is_relative_to(root):
            raise ValueError("query source must stay inside the repository")
        for field in ("source", "collection_method", "collected_at", "usage_basis", "owner"):
            if not isinstance(entry.get(field), str) or entry[field].strip() in {"", "TBU"}:
                raise ValueError(f"{entry['split']}: missing provenance field {field}")
        queries = [Query.model_validate(row) for row in read_jsonl(source)]
        if not queries:
            raise ValueError(f"{entry['split']}: empty query list")
        seen_text = set()
        for query in queries:
            if query.split != entry["split"] or query.is_fixture_query:
                raise ValueError("split mismatch or synthetic fixture in research snapshot")
            if any(not value.strip() or value.strip() == "TBU" for value in
                   (query.query_id, query.family_id, query.text)):
                raise ValueError("query identifiers and text must be filled")
            if query.text in seen_text:
                raise ValueError("duplicate query text within split")
            seen_text.add(query.text)
            # Normalize only the comparison key; evidence offsets use the untouched text.
            key = " ".join(unicodedata.normalize("NFKC", query.text).casefold().split())
            if key in normalized_splits and normalized_splits[key] != query.split:
                raise ValueError("normalized query text crosses splits")
            normalized_splits[key] = query.split
        source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
        if entry.get("record_count") is not None and entry["record_count"] != len(queries):
            raise ValueError("registered query count does not match the file")
        if entry.get("sha256") is not None and entry["sha256"] != source_hash:
            raise ValueError("registered query hash does not match the file")
        prepared.append((entry, queries, source_hash))
        all_queries.extend(queries)
    check_leakage(all_queries)
    # Validate everything before writing; manifest.json is the completion marker.
    output.mkdir(parents=True, exist_ok=False)
    frozen = {"schema_version": "1.0", "status": "queries_frozen_gold_not_verified",
              "created_at": utc_now(), "source_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
              "splits": []}
    for entry, queries, source_hash in prepared:
        destination = output / f"{entry['split']}.jsonl"
        write_jsonl(destination, queries)
        frozen["splits"].append({**entry, "path": destination.name, "source_path": entry["path"],
            "record_count": len(queries), "family_count": len({q.family_id for q in queries}),
            "source_sha256": source_hash, "sha256": hashlib.sha256(destination.read_bytes()).hexdigest()})
    exclusion_path = output / "non_rubric.jsonl"
    write_jsonl(exclusion_path, [query for query in all_queries if query.split != "rubric"])
    frozen["rrd_exclusion"] = {"path": exclusion_path.name,
        "sha256": hashlib.sha256(exclusion_path.read_bytes()).hexdigest()}
    write_json(output / "manifest.json", frozen)
    return frozen
