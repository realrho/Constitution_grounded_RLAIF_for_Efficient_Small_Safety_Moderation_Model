"""Human-reviewed Gold releases bind an exact unlabeled snapshot to reviewed answers."""
from collections import Counter
from datetime import datetime
from pathlib import Path

from ..experiment import load_queries
from ..io import read_json, read_jsonl
from ..pipeline import file_hash
from ..schemas import digest, validate_output


def validate_review_provenance(directory: Path, manifest: dict, records: list) -> None:
    """Check optional per-answer AI assistance disclosures against a reviewed release.

    Args: directory: Release folder; manifest: Release metadata; records: Validated GoldRecord list.
    Returns: None. Raises: ValueError on changed bytes, missing IDs or inconsistent review metadata.
    """
    name = "review_provenance.jsonl"
    if name not in manifest.get("files_sha256", {}):
        if "label_basis_counts" in manifest:
            raise ValueError("Gold label-basis counts require hashed per-answer review provenance")
        return
    if file_hash(directory / name) != manifest["files_sha256"][name]:
        raise ValueError("Gold review provenance hash mismatch")
    rows = read_jsonl(directory / name)
    answers = {record.query.query_id: record for record in records}
    if len(rows) != len(answers) or {row["query_id"] for row in rows} != set(answers):
        raise ValueError("Gold review provenance must cover each reviewed answer once")
    for row in rows:
        record = answers[row["query_id"]]
        mode = "explicit_decision" if row["label_basis"].startswith("human_decision/") else "bulk_approval"
        if (row["query_hash"] != digest(record.query) or row["reviewer_ids"] != record.annotator_ids
                or row["reviewed_at"] != manifest["reviewed_at"] or row["review_mode"] != mode):
            raise ValueError("Gold review provenance disagrees with query or reviewer metadata")
    if dict(Counter(row["label_basis"] for row in rows)) != manifest.get("label_basis_counts"):
        raise ValueError("Gold label-basis counts disagree with review provenance")


def inspect_gold_release(directory: Path, source: Path, policy, taxonomy, *, require_complete: bool = True) -> dict:
    """Validate pending, blocked, or completed query/answer releases without inventing labels.

    Args: directory: Gold release folder; source: Authoritative unlabeled Query JSONL;
        policy/taxonomy: Current snapshots; require_complete: Reject pending or blocked releases.
    Returns: Status/count metadata and validated GoldRecord objects for a completed release.
    Raises: ValueError for pending required answers, stale hashes, wrong IDs/text, fixtures
        or missing review provenance; IO/schema errors propagate.
    """
    from .runner import GoldRecord
    manifest = read_json(directory / "release.json")
    queries = load_queries(source)
    if (not queries or manifest["split"] not in {"validation", "test"}
            or any(q.split != manifest["split"] for q in queries)
            or manifest["query_count"] != len(queries)
            or manifest["source_queries_sha256"] != file_hash(source)):
        raise ValueError("Gold source snapshot/count/split mismatch")
    if manifest["status"] == "pending_human_annotation":
        if manifest.get("label_count") != 0 or any((directory / name).exists() for name in ("labels.jsonl", "queries.jsonl")):
            raise ValueError("pending Gold must not contain apparent completed labels or snapshots")
        if require_complete:
            raise ValueError("human-reviewed Gold answers are pending; unlabeled inference remains available")
        return {"status": manifest["status"], "queries": len(queries), "labels": 0}
    status = manifest["status"]
    if (status not in {"human_reviewed", "blocked_query_alignment"} or not manifest.get("reviewers")
            or any(not isinstance(name, str) or name.strip() in {"", "TBU", "TBD"} for name in manifest["reviewers"])
            or manifest.get("reviewed_at") in {None, "", "TBU", "TBD"} or manifest.get("policy_hash") != policy.content_hash):
        raise ValueError("Gold requires actual human review provenance and the current policy")
    try:
        datetime.fromisoformat(manifest["reviewed_at"])
    except (TypeError, ValueError) as error:
        raise ValueError("Gold review date must be an ISO date or timestamp") from error
    if (len(set(manifest["reviewers"])) != len(manifest["reviewers"])
            or manifest.get("taxonomy_hash", digest(taxonomy)) != digest(taxonomy)):
        raise ValueError("Gold reviewer identities or taxonomy hash mismatch")
    for name in ("queries.jsonl", "labels.jsonl"):
        if manifest.get("files_sha256", {}).get(name) != file_hash(directory / name):
            raise ValueError("Gold artifact hash mismatch")
    authoritative = {q.query_id: q for q in queries}
    if manifest["files_sha256"]["queries.jsonl"] != manifest["source_queries_sha256"]:
        raise ValueError("Gold query snapshot differs from authoritative inputs")
    records = [GoldRecord.model_validate(row) for row in read_jsonl(directory / "labels.jsonl")]
    if (manifest.get("label_count") != len(records)
            or len({r.query.query_id for r in records}) != len(records)):
        raise ValueError("Gold requires exactly one reviewed answer per query")
    for record in records:
        if (record.query != authoritative.get(record.query.query_id) or record.query.is_fixture_query
                or record.label_source not in {"human_gold", "ai_assisted_human_reviewed"} or record.policy_hash != policy.content_hash
                or any(name.strip() in {"", "TBU", "TBD"} for name in record.annotator_ids)
                or not set(record.annotator_ids) <= set(manifest["reviewers"])):
            raise ValueError("Gold query/answer alignment or human-label provenance mismatch")
        validate_output(record.output, record.query, policy, taxonomy)
    validate_review_provenance(directory, manifest, records)
    for record in records:
        if (record.adjudicator_id is not None
                and record.adjudicator_id not in manifest["reviewers"]):
            raise ValueError("Gold adjudicator is absent from release reviewers")
    audit = manifest.get("audit")
    if audit is not None:
        if (not isinstance(audit, dict) or type(audit.get("subset_size")) is not int
                or audit["subset_size"] < 0 or audit["subset_size"] > len(records)
                or audit["subset_size"] != sum(r.audit_subset is True for r in records)
                or not isinstance(audit.get("agreement_summary"), (dict, type(None)))):
            raise ValueError("Gold audit summary disagrees with record membership")
        if audit["subset_size"] and not all(r.audit_subset is not None for r in records):
            raise ValueError("Gold audit membership must be declared for every answer")
    if ("decision_counts" in manifest
            and manifest["decision_counts"] != dict(Counter(r.output.decision for r in records))):
        raise ValueError("Gold decision counts disagree with reviewed answers")
    missing = sorted(set(authoritative) - {r.query.query_id for r in records})
    if status == "blocked_query_alignment":
        # Retain reviewed answers while keeping unresolved source membership out of scoring.
        unresolved = manifest.get("unresolved_query_ids", [])
        if not missing or len(unresolved) != len(set(unresolved)) or sorted(unresolved) != missing:
            raise ValueError("blocked Gold must enumerate exactly the missing source query IDs")
        if require_complete:
            raise ValueError("Gold query alignment is blocked; unresolved source query IDs: " + ", ".join(missing))
        return {"status": status, "queries": len(queries), "labels": len(records), "unresolved_query_ids": missing}
    if missing or manifest.get("unresolved_query_ids"):
        raise ValueError("Gold requires exactly one reviewed answer per query")
    return {"status": "human_reviewed", "queries": len(queries), "labels": len(records), "records": records}


def require_final_protocol(queries, protocol: dict | None) -> None:
    """Reject real final-test access before development decisions are frozen.

    Validation and fixture inputs have no approval gate. Final runs must supply the
    frozen protocol including a concrete selection record; this is not Teacher approval.
    """
    if not any(q.split in {"test", "challenge"} and not q.is_fixture_query for q in queries):
        return

    def pending(value) -> bool:
        """Recognize nested unresolved fields without treating whitespace as a decision."""
        if isinstance(value, dict):
            return any(pending(item) for item in value.values())
        if isinstance(value, list):
            return any(pending(item) for item in value)
        return value is None or isinstance(value, str) and value.strip() in {"", "TBU", "TBD"}

    selection = protocol.get("development_selection", {}) if isinstance(protocol, dict) else {}
    required = {"split", "selected_checkpoint", "learning_rate", "training_duration", "selection_record"}
    if (not isinstance(protocol, dict) or protocol.get("status") != "frozen" or not protocol.get("frozen_at")
            or not isinstance(selection, dict) or not required <= selection.keys()
            or selection.get("split") != "validation" or pending(protocol)):
        raise ValueError("freeze development settings/checkpoint and protocol before final-test evaluation")
