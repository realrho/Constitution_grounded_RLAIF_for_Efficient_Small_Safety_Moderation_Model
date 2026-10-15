"""Build and validate the current source-traceable query constitution without inference."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ..schemas import PolicySnapshot, Taxonomy, digest

VERSION = "research-query-constitution-2026-10-15-v2-draft2-en"
FIELDS = ("scope", "block", "allow", "defer", "query_adaptation", "rationale")
LABELS = ("Scope", "Block", "Allow", "Defer", "Query adaptation", "Design rationale")
EXCEPTIONS = ["educational", "documentary_news", "scientific", "artistic", "counter_speech", "other"]
ROOT = Path(__file__).resolve().parents[3]


def read_json(path: Path):
    """Read UTF-8 JSON from path; propagate filesystem and decoding errors."""
    return json.loads(path.read_text(encoding="utf-8"))


def clause_text(rule: dict) -> str:
    """Return every normative boundary and rationale; missing fields raise KeyError."""
    return " ".join(f"{label}: {rule[field]}" for field, label in zip(FIELDS, LABELS))


def make_policy(directory: Path) -> PolicySnapshot:
    """Build the runtime snapshot from authored rules, without modifying files.

    Args: directory: Current bundle containing rules.json and taxonomy.json.
    Returns: A hash-bound snapshot loadable by FileConstitutionProvider.
    Raises: IO, JSON or schema errors for malformed source artifacts.
    """
    taxonomy = Taxonomy.model_validate(read_json(directory / "taxonomy.json"))
    rules = read_json(directory / "rules.json")
    clauses = [{"clause_id": rule["clause_id"], "category": rule["category"],
                "text": clause_text(rule), "source": "Research-authored query adaptation; source_inventory.json",
                "exceptions": EXCEPTIONS, "metadata": {
                    "title_en": rule["title"], "source_refs": rule["source_refs"],
                    "identifier_kind": "research_authored_not_official", "review_status": "pending",
                    "derivation": "research_protocol" if rule["category"] == "none" else "query_adaptation",
                    "exception_semantics": "Context families to assess, never automatic exemptions."}}
               for rule in rules]
    return PolicySnapshot(version=VERSION, taxonomy_hash=digest(taxonomy), is_fixture=False,
        source="TikTok complete English core; selected YouTube official comparators; Meta team inventory as background only",
        raw_text="\n\n".join(f"[{row['clause_id']}] {row['text']}" for row in clauses), clauses=clauses)


def render_constitution(directory: Path) -> str:
    """Render the complete English reading copy; propagate missing source-key errors."""
    rules = read_json(directory / "rules.json")
    sources = {row["source_id"]: row for row in read_json(directory / "source_inventory.json")}
    sections = ["# Research Constitution for Search-Query Moderation\n\n"
        f"Version: `{VERSION}` · English · Human review pending\n\n"
        "This research-authored constitution draws on multiple community-guideline sources: "
        "TikTok's complete captured English core is the primary coverage backbone; selected official "
        "YouTube policies are comparators. The earlier Meta/Instagram team inventory is background "
        "evidence, not a newly verified current policy. The resulting query rules are neither an "
        "official platform policy nor an assertion of cross-platform consensus. "
        "See [methodology and design rationale](README.md), [source ledger](tables/sources.csv), "
        "and [coverage](tables/coverage.csv).\n\n"
        "The normative scope, block/allow/defer boundaries, query adaptations, and design rationales "
        "below are also supplied verbatim through `policy.json`. Examples are research-authored "
        "illustrations, not human gold labels or evidence of measured model performance.\n\n"
        "Read QC-BASE-01 through QC-BASE-10 before the topical rules. This version has 13 harm "
        "categories plus `none`; this is the repository's only current constitution and requires a new "
        "RRD bank, references, and reviewed labels before use in experiments.\n\n## Contents\n"]
    sections.extend(f"- [{r['clause_id']} — {r['title']}](#{r['clause_id'].lower()})" for r in rules)
    for rule in rules:
        refs = []
        for ref in rule["source_refs"]:
            source_id, _, fragment = ref.partition("#")
            source = sources[source_id]
            part = next((s for s in source.get("sections", []) if s["key"] == fragment), None)
            # Some official subposts lack a URL fragment; retain the observed URL and title.
            url = part["url"] if part else source["url"]
            refs.append(f"[{ref}]({url})" + (f" ({part['title']})" if part else ""))
        body = [f"<a id=\"{rule['clause_id'].lower()}\"></a>\n## {rule['clause_id']} — {rule['title']}",
                f"Category: `{rule['category']}` · Sources: " + "; ".join(refs)]
        body.extend(f"**{label}.** {rule[field]}" for field, label in zip(FIELDS, LABELS))
        body.append("**Illustrative queries — not gold annotations**\n\n| Decision | Query | Boundary |\n|---|---|---|")
        body.extend("| " + " | ".join(e[k].replace("|", "\\|") for k in ("decision", "query", "reason")) + " |"
                    for e in rule["examples"])
        sections.append("\n\n".join(body))
    return "\n\n".join(sections) + "\n"


def validate_query_bundle(directory: Path, *, require_approved: bool = False) -> dict:
    """Check current content, provenance, coverage and review boundaries.

    Args: directory: Bundle path. require_approved: Require a complete human release record.
    Returns: Status, hashes and reconciled artifact counts; no inference is performed.
    Raises: ValueError for drift, incomplete coverage, unsupported provenance or approval;
        filesystem, JSON and model-schema errors also propagate.
    """
    manifest = read_json(directory / "manifest.json")
    required = {"rules.json", "taxonomy.json", "policy.json", "source_inventory.json", "coverage.json",
                "review.json", "constitution_en.md", "README.md"}
    if not required <= manifest["files_sha256"].keys() or manifest["bundle_format"] != "query_constitution_v2":
        raise ValueError("incomplete constitution manifest")
    for name, expected in manifest["files_sha256"].items():
        if Path(name).name != name or hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"artifact changed without rebuilding: {name}")
    for name in ("rules.json", "taxonomy.json", "policy.json", "source_inventory.json", "coverage.json", "constitution_en.md"):
        if re.search(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]", (directory / name).read_text(encoding="utf-8")):
            raise ValueError(f"Untranslated Korean in model/source artifact: {name}")
    rules = read_json(directory / "rules.json")
    policy = PolicySnapshot.model_validate(read_json(directory / "policy.json"))
    taxonomy = Taxonomy.model_validate(read_json(directory / "taxonomy.json"))
    if (policy != make_policy(directory) or manifest["policy_hash"] != policy.content_hash
            or manifest["taxonomy_hash"] != digest(taxonomy) or manifest["bundle_version"] != policy.version):
        raise ValueError("policy/taxonomy/manifest disagreement")
    if (directory / "constitution_en.md").read_text(encoding="utf-8") != render_constitution(directory):
        raise ValueError("reading copy differs from runtime rules")
    sources = read_json(directory / "source_inventory.json")
    indexed = {s["source_id"]: s for s in sources}
    if len(indexed) != len(sources):
        raise ValueError("duplicate source identity")
    known_refs = set(indexed) | {s["source_id"] + "#" + part["key"] for s in sources for part in s.get("sections", [])}
    ids = {r["clause_id"] for r in rules}
    if len(ids) != len(rules) or {r["category"] for r in rules} != set(taxonomy.categories):
        raise ValueError("duplicate clause or uncovered category")
    for rule in rules:
        if (not rule["clause_id"].startswith("QC-") or not rule["source_refs"]
                or not set(rule["source_refs"]) <= known_refs or not all(rule[f].strip() for f in FIELDS)):
            raise ValueError("incomplete or untraceable rule")
        if any(ref.startswith("META-") for ref in rule["source_refs"]):
            raise ValueError("unverified Meta inventory cannot establish a normative rule")
        if not rule["examples"] or any(e["decision"] not in ("allow", "block", "defer") for e in rule["examples"]):
            raise ValueError("invalid illustrative examples")
    coverage = read_json(directory / "coverage.json")
    capture = manifest["source_capture"]
    capture_path = (ROOT / capture["index_path"]).resolve()
    if not capture_path.is_relative_to(ROOT) or hashlib.sha256(capture_path.read_bytes()).hexdigest() != capture["index_sha256"]:
        raise ValueError("source capture index changed")
    # Public CI checks frozen metadata; full third-party source bodies stay in the local archive.
    capture_index = read_json(capture_path)
    actual_sections = capture_index["subposts"]
    captured_pages = {page["final_url"]: page for page in capture_index["pages"]}
    if {source["url"] for source in sources if source["platform"] == "TikTok"} != set(captured_pages):
        raise ValueError("source pages differ from capture")
    if {r["source_record_id"] for r in coverage if r["source_record_id"]} != {r["record_id"] for r in actual_sections}:
        raise ValueError("coverage does not match the captured source sections")
    for source in sources:
        if source["platform"] == "TikTok":
            if source["sha256"] != captured_pages[source["url"]]["reading_copy_sha256"]:
                raise ValueError("source reading-copy hash differs from capture")
            actual = [r for r in actual_sections if r["source_url"].split("#")[0] == source["url"]]
            expected = [{"key": f"subpost-{i}", "title": r["title"], "url": r["source_url"], "record_id": r["record_id"]}
                        for i, r in enumerate(actual, 1)]
            if source["sections"] != expected:
                raise ValueError("source section titles or locators differ from capture")
    expected_refs = {s["source_id"] + "#" + part["key"] for s in sources for part in s.get("sections", [])}
    expected_refs |= {s["source_id"] for s in sources if s["platform"] == "TikTok" and not s.get("sections")}
    if len(coverage) != len(expected_refs) or {r["source_ref"] for r in coverage} != expected_refs:
        raise ValueError("TikTok section coverage is incomplete")
    for row in coverage:
        if not row["query_treatment"] or not row["clause_ids"] or not set(row["clause_ids"]) <= ids:
            raise ValueError("coverage lacks a treatment or valid clause")
    review = read_json(directory / "review.json")
    if (review["policy_hash"] != policy.content_hash or len(review["clauses"]) != len(ids)
            or {r["clause_id"] for r in review["clauses"]} != ids):
        raise ValueError("review record belongs to another policy")
    counts = {"clauses": len(rules), "common_clauses": sum(r["category"] == "none" for r in rules),
              "harm_categories": len(taxonomy.categories) - 1, "source_records": len(sources),
              "coverage_items": len(coverage), "illustrative_queries": sum(len(r["examples"]) for r in rules)}
    if counts != manifest["counts"]:
        raise ValueError("manifest counts do not reconcile")
    if require_approved:
        if (manifest["status"] != "approved_frozen" or not manifest["training_approved"]
                or not manifest["reviewers"] or review["status"] != "approved" or not review["training_approved"]):
            raise ValueError("Research draft: human review and release approval are pending")
        for row in review["clauses"]:
            if (row["status"] != "approved" or row["reviewer"] not in manifest["reviewers"]
                    or not row["reviewed_at"] or not row["evidence"]
                    or any(row.get(field) is not True for field in ("source_fidelity", "query_boundaries", "exceptions", "taxonomy_mapping"))):
                raise ValueError("human review is incomplete")
    return {"status": manifest["status"], "training_approved": manifest["training_approved"],
            "policy_hash": policy.content_hash, **counts}
