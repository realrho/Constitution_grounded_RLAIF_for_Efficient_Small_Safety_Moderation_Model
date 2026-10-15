"""Lossless reading tables derived from the canonical constitution bundle."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

from ..io import read_json, write_json
from .validation import validate_bundle


def cell_text(value) -> str:
    """Encode a scalar/list as CSV text; preserve null, false and empty distinctly."""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def reading_tables(bundle: Path) -> dict[str, list[list[str]]]:
    """Return four header-first tables from a validated bundle; raise on invalid sources.

    The English wording is copied verbatim. Lists and nulls use JSON notation so
    missing source evidence cannot accidentally become a negative policy assertion.
    """
    validate_bundle(bundle)
    policy = read_json(bundle / "policy.json")
    rules = read_json(bundle / "rules.json")
    records = {"guidelines.csv": [{**rule, "policy_hash": policy["content_hash"]} for rule in rules],
               "sources.csv": read_json(bundle / "source_inventory.json"),
               "coverage.csv": read_json(bundle / "coverage.json"),
               "examples.csv": [{"clause_id": rule["clause_id"], **example,
                                 "status": "illustration_not_human_gold"}
                                for rule in rules for example in rule["examples"]]}
    return _record_tables(records)


def _record_tables(records: dict[str, list[dict]]) -> dict[str, list[list[str]]]:
    """Serialize records losslessly into header-first tables; JSON encodes nested values."""
    tables = {}
    for name, rows in records.items():
        # Selective source checks add optional fields; retain their union, not only row one's columns.
        headers = list(dict.fromkeys(key for row in rows for key in row))
        tables[name] = [headers] + [[cell_text(row.get(key)) for key in headers] for row in rows]
    return tables


def reading_markdown(bundle: Path) -> str:
    """Return a compact GitHub index of every clause and links to complete CSV text."""
    tables = reading_tables(bundle)
    lines = ["# Constitution reading tables", "",
             "Generated from the canonical rule JSON without shortening English conditions. "
             "Arrays use JSON notation; null means unavailable. Examples are not Human Gold.", "",
             "| File | Rows |", "|---|---:|"]
    lines.extend(f"| [{name}]({name}) | {len(rows) - 1} |" for name, rows in tables.items())
    lines.extend(["", "The authored source is [rules.json](../rules.json); the reading copy is "
                  "[constitution_en.md](../constitution_en.md). Do not edit derived CSVs directly. "
                  "Run `python scripts/export_guidelines.py --check` to compare them with canonical JSON.", ""])
    return "\n".join(lines)


def export_tables(bundle: Path, *, check: bool = False) -> dict:
    """Write derived CSV/Markdown or check exact content and recorded hashes.

    Args: bundle: Canonical release directory; check: inspect without writing.
    Returns: Source policy hash and row counts for all four tables.
    Raises: ValueError on drift; OSError on missing or unwritable files.
    """
    tables = reading_tables(bundle)
    destination = bundle / "tables"
    content = {"README.md": reading_markdown(bundle)}
    for name, rows in tables.items():
        buffer = io.StringIO(newline="")
        csv.writer(buffer, lineterminator="\n").writerows(rows)
        content[name] = buffer.getvalue()
    source = read_json(bundle / "manifest.json")
    manifest = {"schema_version": "1.0", "policy_hash": source["policy_hash"],
        "source_files_sha256": source["files_sha256"],
        "rows": {name: len(rows) - 1 for name, rows in tables.items()},
        "files_sha256": {name: hashlib.sha256(text.encode("utf-8")).hexdigest() for name, text in content.items()}}
    if check:
        for name, expected in content.items():
            if (destination / name).read_bytes() != expected.encode("utf-8"):
                raise ValueError(f"reading table drift: {name}")
        if read_json(destination / "manifest.json") != manifest:
            raise ValueError("reading table manifest drift")
    else:
        destination.mkdir(parents=True, exist_ok=True)
        for name, value in content.items():
            (destination / name).write_text(value, encoding="utf-8", newline="\n")
        write_json(destination / "manifest.json", manifest)
    return {"policy_hash": source["policy_hash"], "rows": manifest["rows"]}
