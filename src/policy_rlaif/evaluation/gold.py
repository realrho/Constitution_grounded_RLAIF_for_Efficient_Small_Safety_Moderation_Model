"""Gold releases bind an exact unlabeled snapshot to reviewed answers and recorded exclusions."""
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
    review_times = supplementary_review_times(manifest, set(answers))
    for row in rows:
        record = answers[row["query_id"]]
        mode = "explicit_decision" if row["label_basis"].startswith("human_decision/") else "bulk_approval"
        expected_at = review_times.get(row["query_id"], manifest["reviewed_at"])
        if (row["query_hash"] != digest(record.query) or row["reviewer_ids"] != record.annotator_ids
                or row["reviewed_at"] != expected_at or row["review_mode"] != mode):
            raise ValueError("Gold review provenance disagrees with query or reviewer metadata")
    if dict(Counter(row["label_basis"] for row in rows)) != manifest.get("label_basis_counts"):
        raise ValueError("Gold label-basis counts disagree with review provenance")


def supplementary_review_times(manifest: dict, answered: set[str]) -> dict[str, str]:
    """Map answers reviewed after the main approval to their own recorded review time.

    Each supplementary_reviews entry needs a revision, an ISO reviewed_at, reviewers drawn
    from the release reviewers and answered query IDs; an ID may appear in one entry only.
    Returns: query_id -> reviewed_at. Raises: ValueError on incomplete or conflicting entries.
    """
    times: dict[str, str] = {}
    for entry in manifest.get("supplementary_reviews", []):
        if (not isinstance(entry, dict) or not isinstance(entry.get("revision"), str) or not entry["revision"].strip()
                or not entry.get("reviewers") or not set(entry["reviewers"]) <= set(manifest.get("reviewers", []))
                or not isinstance(entry.get("query_ids"), list) or not entry["query_ids"]):
            raise ValueError("supplementary review requires a revision, release reviewers and query IDs")
        try:
            datetime.fromisoformat(entry["reviewed_at"])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("supplementary review date must be an ISO timestamp") from error
        for query_id in entry["query_ids"]:
            if query_id in times or query_id not in answered:
                raise ValueError("supplementary review IDs must be unique reviewed answers")
            times[query_id] = entry["reviewed_at"]
    return times


SCORING_EXCLUSION_RULE = "packet_recorded_deletion_v1"
COMPLETE_STATUSES = {"human_reviewed", "complete_with_recorded_exclusions"}


def validate_scoring_exclusions(manifest: dict, missing: list[str]) -> list[str]:
    """Return deterministic scoring exclusions taken only from the annotation packet record.

    Rule packet_recorded_deletion_v1: a source query without an answer is excluded from
    scoring only when the packet itself recorded its deletion. The source allocation and
    query bytes stay unchanged; every metric reports the excluded IDs. No label is read.
    Raises: ValueError when the exclusion record is incomplete, duplicated or does not
        equal the missing answer IDs exactly.
    """
    record = manifest.get("scoring_exclusions")
    packet = {row.get("query_id") for row in manifest.get("exclusions", []) if isinstance(row, dict)}
    if (not isinstance(record, dict) or record.get("rule") != SCORING_EXCLUSION_RULE
            or not isinstance(record.get("revision"), str) or not record["revision"].strip()
            or not isinstance(record.get("query_ids"), list)):
        raise ValueError("recorded exclusions require rule packet_recorded_deletion_v1 and a revision")
    ids = record["query_ids"]
    if not ids or len(ids) != len(set(ids)) or sorted(ids) != missing or not set(ids) <= packet:
        raise ValueError("recorded exclusions must equal the missing source IDs and the packet deletion record")
    return sorted(ids)


def inspect_gold_release(directory: Path, source: Path, policy, taxonomy, *, require_complete: bool = True) -> dict:
    """Validate pending, blocked, or completed query/answer releases without inventing labels.

    Args: directory: Gold release folder; source: Authoritative unlabeled Query JSONL;
        policy/taxonomy: Current snapshots; require_complete: Reject pending or blocked releases.
    Returns: Status/count metadata and validated GoldRecord objects for a completed release.
        Releases with packet-recorded exclusions also return excluded_query_ids; scoring
        drops exactly those predictions and reports them.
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
    if (status not in COMPLETE_STATUSES | {"blocked_query_alignment"} or not manifest.get("reviewers")
            or any(not isinstance(name, str) or name.strip() in {"", "TBU", "TBD"} for name in manifest["reviewers"])
            or manifest.get("reviewed_at") in {None, "", "TBU", "TBD"} or manifest.get("policy_hash") != policy.content_hash):
        raise ValueError("Gold requires recorded review provenance and the current constitution hash")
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
    if status == "complete_with_recorded_exclusions":
        excluded = validate_scoring_exclusions(manifest, missing)
        if manifest.get("unresolved_query_ids"):
            raise ValueError("a complete release cannot also declare unresolved query IDs")
        return {"status": status, "queries": len(queries), "labels": len(records), "records": records,
                "excluded_query_ids": excluded, "scoring_exclusion_rule": SCORING_EXCLUSION_RULE,
                "scoring_exclusion_revision": manifest["scoring_exclusions"]["revision"]}
    if missing or manifest.get("unresolved_query_ids") or manifest.get("scoring_exclusions"):
        raise ValueError("Gold requires exactly one reviewed answer per query")
    return {"status": "human_reviewed", "queries": len(queries), "labels": len(records), "records": records,
            "excluded_query_ids": []}


def require_final_protocol(queries, protocol: dict | None, selection: dict | None = None, *,
                           trained_adapter: bool = True) -> None:
    """Reject real final-test access before development decisions are frozen.

    Validation and fixture inputs have no approval gate. Final runs must supply the
    frozen protocol and the already-verified validation selection record of the evaluated
    checkpoint (policy_rlaif.campaign.verify_selection_record); this is not Teacher approval.
    trained_adapter=False marks untrained comparators (base Student, public guards, fixed
    Teacher) that have no checkpoint to select; they still need the frozen protocol.
    Rule-bound protocol strings ("rule:...") are decisions, not pending values.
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

    development = protocol.get("development_selection", {}) if isinstance(protocol, dict) else {}
    required = {"split", "selected_checkpoint", "learning_rate", "training_duration", "selection_record"}
    if (not isinstance(protocol, dict) or protocol.get("status") != "frozen" or not protocol.get("frozen_at")
            or not isinstance(development, dict) or not required <= development.keys()
            or development.get("split") != "validation" or pending(protocol)):
        raise ValueError("freeze development settings/checkpoint and protocol before final-test evaluation")
    if trained_adapter and (not isinstance(selection, dict) or selection.get("split") != "validation"
            or not selection.get("selected_checkpoint") or not selection.get("adapter_hash")):
        raise ValueError("final-test evaluation requires the validation selection record of the evaluated checkpoint")
