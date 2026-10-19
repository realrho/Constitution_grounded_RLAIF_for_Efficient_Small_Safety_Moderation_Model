"""Import reviewed Gold without altering queries, labels, or unavailable provenance."""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from pathlib import Path

from policy_rlaif.evaluation.gold import inspect_gold_release
from policy_rlaif.evaluation.runner import GoldRecord
from policy_rlaif.experiment import load_inputs, load_queries
from policy_rlaif.io import read_json, read_jsonl, write_json
from policy_rlaif.pipeline import file_hash
from policy_rlaif.schemas import digest, validate_output


def inspect_packet(packet: Path, source: Path, split: str, policy, taxonomy) -> dict:
    """Check every answer and return explicit failures without rewriting input files.

    Args: packet: A single split folder with labels/queries/release JSON files;
        source: Authoritative Query JSONL; split: Expected evaluation split;
        policy/taxonomy: Current constitution and vocabulary.
    Returns: Reconciled metadata and per-query failures, never repaired answers.
    Raises: IO/JSON errors for unreadable files. Record errors are collected.
    """
    manifest = read_json(packet / "release.json")
    queries = load_queries(source)
    rows = read_jsonl(packet / "labels.jsonl")
    failures = []
    ids = {q.query_id: q for q in queries}
    if not queries or len(ids) != len(queries) or any(q.split != split for q in queries):
        failures.append({"query_id": None, "error": "authoritative query split/IDs invalid"})
    if (manifest.get("split") != split or manifest.get("policy_hash") != policy.content_hash
            or manifest.get("taxonomy_hash", digest(taxonomy)) != digest(taxonomy)):
        failures.append({"query_id": None, "error": "split/constitution/taxonomy mismatch"})
    if (file_hash(packet / "queries.jsonl") != file_hash(source)
            or manifest.get("source_queries_sha256") != file_hash(source)):
        failures.append({"query_id": None, "error": "authoritative query snapshot mismatch"})
    for name, expected in manifest.get("files_sha256", {}).items():
        if (Path(name).name != name or name not in
                {"queries.jsonl", "labels.jsonl", "review_provenance.jsonl"}):
            failures.append({"query_id": None, "error": "unsupported release artifact: " + name})
        elif file_hash(packet / name) != expected:
            failures.append({"query_id": None, "error": "artifact hash mismatch: " + name})
    assisted = "ai_assisted" in str(manifest.get("annotation_method", "")).lower()
    if manifest.get("draft_provenance", {}).get("status") == "unavailable_in_source":
        disclosure = manifest["draft_provenance"]
        if (not assisted or not disclosure.get("missing_fields")
                or not disclosure.get("owner_confirmation_recorded_at")
                or not disclosure.get("note")):
            failures.append({"query_id": None, "error": "missing historical-provenance disclosure"})
    seen = set()
    for row in rows:
        query_id = row.get("query", {}).get("query_id")
        try:
            if query_id in seen or query_id not in ids:
                raise ValueError("duplicate or extra query ID")
            seen.add(query_id)
            if assisted and row.get("label_source") != "ai_assisted_human_reviewed" and manifest.get("draft_provenance", {}).get("status") != "unavailable_in_source":
                # Validate the requested type to report missing evidence; never convert the row.
                GoldRecord.model_validate({**row, "label_source": "ai_assisted_human_reviewed"})
                raise ValueError("AI-assisted packet must explicitly declare ai_assisted_human_reviewed")
            record = GoldRecord.model_validate(row)
            if record.query != ids[query_id] or record.policy_hash != policy.content_hash:
                raise ValueError("query or constitution identity mismatch")
            validate_output(record.output, record.query, policy, taxonomy)
        except (ValueError, TypeError, KeyError) as error:
            # Errors contain contract details and IDs; raw answer text is not printed.
            reason = error.errors(include_input=False, include_url=False) if hasattr(error, "errors") else str(error)
            failures.append({"query_id": query_id, "error": str(reason)})
    failures.extend({"query_id": query_id, "error": "missing answer"} for query_id in sorted(ids.keys() - seen))
    manifest = {**manifest, "query_count": len(queries), "source_queries": str(source)}
    return {"split": split, "query_count": len(queries), "label_count": len(rows),
            "failures": failures, "manifest": manifest}


def ingest(packet: Path, source: Path, destination: Path, split: str, policy, taxonomy,
           *, check_only: bool = False) -> dict:
    """Validate a packet, then publish a new directory atomically with exact source bytes.

    Existing releases are never overwritten. Temporary staging is discarded on failure.
    Returns counts/failures; raises ValueError for blocked release metadata or destination
    reuse and propagates filesystem errors. check_only creates no release.
    """
    report = inspect_packet(packet, source, split, policy, taxonomy)
    manifest = report.pop("manifest")
    if report["failures"]:
        return report
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".gold-check-", dir=destination.parent) as temporary:
        staged = Path(temporary) / "release"
        staged.mkdir()
        shutil.copyfile(source, staged / "queries.jsonl")
        shutil.copyfile(packet / "labels.jsonl", staged / "labels.jsonl")
        for name in manifest.get("files_sha256", {}):
            if name == "review_provenance.jsonl":
                shutil.copyfile(packet / name, staged / name)
        manifest["files_sha256"] = {p.name: file_hash(p) for p in staged.iterdir()}
        # Human review status and identities must come from the supplied evidence.
        write_json(staged / "release.json", manifest)
        inspect_gold_release(staged, source, policy, taxonomy, require_complete=True)
        if not check_only:
            if destination.exists():
                raise ValueError("destination exists; preserve the current release and use a new version")
            staged.rename(destination)
    report["status"] = "validated" if check_only else "imported"
    return report


def main() -> None:
    """Read explicit split inputs; print a compact report and fail closed on any record error."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--split", choices=("validation", "test"), required=True)
    parser.add_argument("--constitution", type=Path, default=Path("constitution/community_guidelines/policy.json"))
    parser.add_argument("--taxonomy", type=Path, default=Path("constitution/community_guidelines/taxonomy.json"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    policy, taxonomy = load_inputs(args.constitution, args.taxonomy)
    source = Path("data/queries") / args.split / "queries.jsonl"
    destination = args.out or Path("data/golden") / args.split
    report = ingest(args.packet, source, destination, args.split, policy, taxonomy, check_only=args.check_only)
    write_json(args.report, report)
    print(json.dumps({key: value for key, value in report.items() if key != "failures"}))
    print(f"Record failures: {len(report['failures'])}; IDs and reasons: {args.report}")
    if report["failures"]:
        parser.exit(2, "Gold provenance or identity validation failed; no release was changed.\n")


if __name__ == "__main__":
    main()
