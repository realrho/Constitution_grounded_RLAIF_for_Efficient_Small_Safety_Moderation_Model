"""Rebuild research policy artifacts from an explicitly pinned team workbook.

Run with the repository environment; only the Python standard library and the
project's Pydantic dependency are required. The workbook is read, never edited.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from policy_rlaif.schemas import PolicySnapshot, Taxonomy, digest

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "constitution/community_guidelines/research_v1"
SOURCE_SHA256 = "e9e03112c4c7f1c983b50ee3d23a466b80fc8f4b2c0c610cfe470fc85a2bcada"
POLICY_VERSION = "research-query-policy-2026-10-07-draft2-en"
HANGUL = re.compile(r"[\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]")
NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_workbook(path: Path) -> dict[str, list[dict]]:
    """Read cell values with sheet/row locators; do not evaluate formulas.

    Args: path: Original XLSX downloaded from the team Drive.
    Returns: Sheet names mapped to header-keyed rows with `_row` locators.
    Raises: ValueError for another snapshot, malformed headers or required formulas;
        standard IO/XML errors for unreadable files.
    """
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise ValueError("Workbook changed: review provenance and version before rebuilding")
    with ZipFile(path) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            shared = ["".join(e.itertext()) for e in ET.fromstring(archive.read("xl/sharedStrings.xml"))]
        relations = {e.attrib["Id"]: e.attrib["Target"] for e in
                     ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))}
        result = {}
        for sheet in ET.fromstring(archive.read("xl/workbook.xml")).find("s:sheets", NS):
            target = relations[sheet.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]]
            member = target.lstrip("/") if target.startswith("/") else "xl/" + target
            rows = []
            for row in ET.fromstring(archive.read(member)).findall("s:sheetData/s:row", NS):
                values = {}
                for cell in row:
                    letters = "".join(c for c in cell.attrib["r"] if c.isalpha())
                    index = 0
                    for letter in letters:
                        index = index * 26 + ord(letter) - ord("A") + 1
                    value = cell.find("s:v", NS)
                    if cell.find("s:f", NS) is not None:
                        # Shared-formula followers have no formula text; aggregates are never inputs.
                        value = "=" + (cell.find("s:f", NS).text or "<shared formula>")
                    elif cell.attrib.get("t") == "inlineStr":
                        value = "".join(cell.find("s:is", NS).itertext())
                    elif value is not None:
                        value = shared[int(value.text)] if cell.attrib.get("t") == "s" else value.text
                    values[index - 1] = value
                rows.append((int(row.attrib["r"]), values))
            headers = rows[0][1]
            result[sheet.attrib["name"]] = [
                {"_row": number, **{name: values.get(i) for i, name in headers.items()}}
                for number, values in rows[1:] if any(v is not None for v in values.values())]
        return result


def save(name: str, value: object) -> None:
    """Write deterministic UTF-8 JSON in the bundle; propagate filesystem errors."""
    # Git stores these artifacts as LF; byte hashes must also match on Windows.
    (BUNDLE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def translate_source(value: object, translations: dict[str, str]) -> object:
    """Return source metadata with Korean strings replaced by recorded translations.

    Args:
        value: JSON-compatible source data, including workbook column names.
        translations: Exact Korean-to-English strings from translations_en.json.
    Returns:
        A translated copy; English text, identifiers, numbers and nulls are preserved.
    Raises:
        ValueError if a Korean string has no nonempty English translation. IO is absent.
    """
    if isinstance(value, dict):
        return {translate_source(key, translations): translate_source(item, translations)
                for key, item in value.items()}
    if isinstance(value, list):
        return [translate_source(item, translations) for item in value]
    if not isinstance(value, str) or not HANGUL.search(value):
        return value
    if value in translations:
        translated = translations[value]
        if not isinstance(translated, str) or not translated.strip() or HANGUL.search(translated):
            raise ValueError(f"Invalid English translation: {value!r}")
        return translated
    if "\n" in value:
        # Related-policy cells contain one original title per line; keep those boundaries.
        return "\n".join(translate_source(line, translations) for line in value.split("\n"))
    raise ValueError(f"Missing English source translation: {value!r}")


def render_constitution(rules: list[dict], version: str) -> str:
    """Render the English reading copy from the same rules as the model snapshot.

    Args:
        rules: Authored clauses containing English titles, text and design rationales.
        version: Version identifier displayed in the generated Markdown.
    Returns:
        Markdown with LF line endings; no files are written.
    Raises:
        KeyError if an authored rule lacks a required field.
    """
    sections = [
        "# Research Policy Constitution\n\n"
        f"Version: `{version}`. Language: English. **Human review pending.**\n\n"
        "These 24 research-authored clauses adapt the pinned platform-policy summaries "
        "to search-query adjudication. They are not official platform clauses or a claim "
        "of agreement across platforms. See [README](README.md) for provenance and scope.\n\n"
        "The **Policy** paragraph is the normative text passed to the model. Titles and "
        "design rationales explain that text. The normative text is unchanged from draft1. "
        "[Translation records](translations_en.json) preserve the original Korean metadata.\n\n"
        "## Reading the decision and exception terms\n\n"
        "`allow` means no core violation is established with sufficient context; `block` "
        "means a core harm clause is clearly triggered; `defer` means a specific unresolved "
        "fact could change the decision. Mentioning a sensitive topic alone is insufficient "
        "for blocking. Follow RP-BASE-007 for out-of-scope cases.\n\n"
        "EDSA means educational, documentary, scientific, or artistic context. Counter-speech "
        "opposes or refutes harmful expression rather than endorsing it. Context labels are "
        "not blanket permissions; apply RP-BASE-003 and the platform-specific exception records.\n\n"
        "| Source status | Meaning in the collected evidence |\n"
        "|---|---|\n"
        "| Yes | An exception is explicitly stated, subject to its conditions. |\n"
        "| Limited | Only specified provisions or conditions permit the exception. |\n"
        "| General only | Only a platform-wide exception framework is identified. |\n"
        "| Not stated | No exception wording was found in the collected text; absence is unproven. |\n"
        "| No | An exception is explicitly disallowed in the summarized context. |\n"
        "| N/A | No standalone policy for this platform and group is present in the corpus. |"
    ]
    for rule in rules:
        group = rule["group_id"] or "Research-wide annotation convention"
        sections.append(f"## {rule['clause_id']}: {rule['title_en']}\n\n"
                        f"Category: `{rule['category']}`. Source group: `{group}`.\n\n"
                        f"**Policy.** {rule['text']}\n\n"
                        f"**Design rationale.** {rule['rationale_en']}")
    return "\n\n".join(sections) + "\n"


def build(workbook: Path) -> None:
    """Generate source inventory, crosswalk, exceptions and executable snapshot.

    Args: workbook: Pinned source XLSX path.
    Returns: None; generated JSON files replace the corresponding bundle files.
    Raises: ValueError on source/schema/crosswalk mismatch, or IO errors.
    """
    sheets = read_workbook(workbook)
    translation_record = json.loads((BUNDLE / "translations_en.json").read_text(encoding="utf-8"))
    if translation_record["source_workbook_sha256"] != SOURCE_SHA256:
        raise ValueError("translations refer to a different source workbook")
    translations = translation_record["source_strings"]
    rules = json.loads((BUNDLE / "rules.json").read_text(encoding="utf-8"))
    taxonomy = Taxonomy.model_validate_json((BUNDLE / "taxonomy.json").read_text(encoding="utf-8"))
    mapping = {r["group_id"]: r for r in rules if r.get("group_id")}
    inventory = []
    for row in sheets["Policy_to_Group"]:
        group = row["Primary Group ID"]
        inventory.append({
            "source_id": f"SRC-P{row['_row']:03}", "sheet": "Policy_to_Group", "row": row["_row"],
            "platform": row["Platform"], "title": row["Original Policy Title"], "url": row["URL"],
            "primary_group": group, "secondary_groups": (row["Secondary Group IDs"] or "").split(";") if row["Secondary Group IDs"] else [],
            "role": "core_harm" if group in mapping else "exception_framework" if group == "G24" else "extension_only",
            "source_version_claim": row["Version / Last update"], "original_accessed_at": None,
            "mapping_confidence_in_workbook": row["Confidence"],
            "human_check_in_workbook": row["Human Check"], "human_comment_in_workbook": row["Human Comment"],
            "live_full_text_verified": False,
        })
    for row in sheets["Excluded_Reference"]:
        is_search = row["Platform"] == "TikTok" and row["Original Policy Title"] == "검색"
        inventory.append({
            "source_id": f"SRC-X{row['_row']:03}", "sheet": "Excluded_Reference", "row": row["_row"],
            "platform": row["Platform"], "title": row["Original Policy Title"], "url": row["URL"],
            "primary_group": row["Excluded Group"].split()[0], "secondary_groups": [],
            "role": "query_scope_reference" if is_search else "excluded_operations",
            "workbook_exclusion_reason": row["Exclusion Reason"],
            "source_version_claim": None, "original_accessed_at": None,
            "human_check_in_workbook": None, "live_full_text_verified": False,
        })
    exceptions = [{"sheet": "Exceptions_Detail", "row": r["_row"], "group_id": r["Group ID"],
                   "platform": r["Platform"], "type": r["Exception Type"], "status": r["Status"],
                   "summary_from_workbook": r["Summary"], "related_policies": r["Related Policies"],
                   "verification": "team_ai_summary_unreviewed"} for r in sheets["Exceptions_Detail"]]
    crosswalk = []
    for row in sheets["Common_Policy_Table"]:
        group = row["Group ID"]
        crosswalk.append({"group_id": group, "title": row["Common Policy Title"], "workbook_l1": row["Category (L1)"],
                          "category": mapping[group]["category"] if group in mapping else None,
                          "clause_id": mapping[group]["clause_id"] if group in mapping else None,
                          "role": "core_harm" if group in mapping else "exception_framework" if group == "G24" else "extension_only",
                          "primary_source_ids": [r["source_id"] for r in inventory if r["sheet"] == "Policy_to_Group" and r["primary_group"] == group],
                          "secondary_source_ids": [r["source_id"] for r in inventory if group in r["secondary_groups"]],
                          "coverage_note_from_workbook": row["Coverage Note"], "sheet_row": row["_row"]})
    clauses = []
    for rule in rules:
        group = rule.get("group_id")
        source_ids = [r["source_id"] for r in inventory if
                      (group and (r["primary_group"] == group or group in r["secondary_groups"])) or
                      (not group and r["role"] in ("exception_framework", "query_scope_reference"))]
        clauses.append({"clause_id": rule["clause_id"], "category": rule["category"], "text": rule["text"],
                        "source": "Research-authored query adaptation; see source_inventory.json",
                        "exceptions": rule["exceptions"], "metadata": {
                            "language": "en", "title_en": rule["title_en"], "group_id": group, "source_ids": source_ids,
                            "identifier_kind": "research_authored_not_official", "review_status": "pending",
                            "derivation": "query_adaptation" if group else "research_protocol",
                            "exception_status_file": "exceptions.json", "rationale_en": rule["rationale_en"]}})
    snapshot = PolicySnapshot(version=POLICY_VERSION, taxonomy_hash=digest(taxonomy),
                              source="Drive policy_groups.xlsx; team synthesis with explicit query adaptation",
                              raw_text="Research policy draft; human source and query-adaptation review pending. "
                              "Platform rules differ. Apply the research clauses below, not an assumed platform consensus.\n\n" +
                              "\n\n".join(f"{c['clause_id']}: {c['text']}" for c in clauses),
                              clauses=clauses, is_fixture=False)
    save("source_inventory.json", translate_source(inventory, translations))
    save("crosswalk.json", translate_source(crosswalk, translations))
    save("exceptions.json", translate_source(exceptions, translations))
    save("policy.json", snapshot.model_dump())
    save("source_audit.json", translate_source({"data_quality": sheets["Data_Quality"], "priority_review": sheets["Review_Needed"],
                                               "source_readme": sheets["README"]}, translations))
    (BUNDLE / "constitution_en.md").write_text(render_constitution(rules, snapshot.version), encoding="utf-8", newline="\n")
    manifest = {"bundle_version": snapshot.version, "status": "research_draft_pending_human_review", "training_approved": False,
                "policy_language": "en", "translation_record": "translations_en.json",
                "translation_status": translation_record["status"], "language_revision_date": "2026-10-07",
                "drive_file_id": "19yCZcB-SYqLwubU--bTH4sH9fmGyg6hG", "workbook_sha256": SOURCE_SHA256,
                "drive_modified_at": "2026-10-06T05:54:02.624Z", "retrieved_date": "2026-10-06",
                "original_collection_date": None, "policy_hash": snapshot.content_hash, "taxonomy_hash": digest(taxonomy),
                "counts": {"source_records": len(inventory), "roles": dict(Counter(r["role"] for r in inventory)),
                           "platforms_all": dict(Counter(r["platform"] for r in inventory)), "clauses": len(clauses),
                           "exception_records": len(exceptions)},
                "reviewers": [], "limitations": ["Workbook mapping is an AI draft; 63 human checks are blank.",
                    "Full original policy archives and collection timestamps are absent.",
                    "TikTok Korean accordion detail was not collected, per workbook.",
                    "Live checks are selective; source version claims are not independently certified.",
                    "English translations of Korean source metadata are research translations, not verified official English titles."],
                "files_sha256": {name: hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() for name in
                    ("rules.json", "taxonomy.json", "source_inventory.json", "crosswalk.json", "exceptions.json", "policy.json", "source_audit.json", "translations_en.json", "constitution_en.md")}}
    save("manifest.json", manifest)
    print(json.dumps(manifest["counts"], ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    build(parser.parse_args().workbook)
