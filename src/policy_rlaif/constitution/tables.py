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
    policy, manifest = read_json(bundle / "policy.json"), read_json(bundle / "manifest.json")
    sources = read_json(bundle / "source_inventory.json")
    urls = {source["source_id"]: source["url"] for source in sources}
    clauses = []
    for clause in policy["clauses"]:
        metadata = clause["metadata"]
        clauses.append({"clause_id": clause["clause_id"], "title_en": metadata["title_en"],
            "category": clause["category"], "group_id": metadata["group_id"],
            "text": clause["text"], "exceptions": clause["exceptions"],
            "rationale_en": metadata["rationale_en"], "source_ids": metadata["source_ids"],
            "source_urls": [urls[source_id] for source_id in metadata["source_ids"]],
            "policy_hash": policy["content_hash"], "release_status": manifest["status"]})
    records = {"guidelines.csv": clauses, "sources.csv": sources,
               "crosswalk.csv": read_json(bundle / "crosswalk.json"),
               "exceptions.csv": read_json(bundle / "exceptions.json")}
    tables = {}
    for name, rows in records.items():
        # Selective source checks add optional fields; retain their union, not only row one's columns.
        headers = list(dict.fromkeys(key for row in rows for key in row))
        tables[name] = [headers] + [[cell_text(row.get(key)) for key in headers] for row in rows]
    return tables


def reading_markdown(bundle: Path) -> str:
    """Return a compact GitHub index of every clause and links to complete CSV text."""
    rules = read_json(bundle / "rules.json")
    lines = ["# Community guideline tables", "",
        "기준 JSON에서 생성한 열람용 자료다. CSV의 본문·제목·근거는 영문을 그대로 보존한다.", "",
        "| 파일 | 행 수 | 내용 |", "|---|---:|---|",
        "| [guidelines.csv](guidelines.csv) | 24 | 전체 조항·예외·작성 근거·출처 ID와 URL |",
        "| [sources.csv](sources.csv) | 85 | 플랫폼 원천 목록·워크북 위치·검증 상태 |",
        "| [crosswalk.csv](crosswalk.csv) | 21 | 원 그룹 → 연구 범주·조항 및 포함/제외 역할 |",
        "| [exceptions.csv](exceptions.csv) | 126 | 플랫폼·그룹·예외 종류별 조건과 미검증 기록 |", "",
        "CSV는 UTF-8, 첫 행은 열 이름이다. 목록은 JSON 배열로 표시한다. `null`은 미확보, "
        "빈 문자열은 원래 빈 텍스트, `false`는 명시적인 false다. `Not stated`를 `No`로 바꾸지 않는다.", "",
        "이 표는 요약 색인이며 전체 규범은 [영문 본문](../constitution_en.md)과 guidelines.csv의 text에 있다. "
        "원본은 상위 JSON이며 CSV를 직접 수정하지 않는다. `python scripts/export_guidelines.py`로 다시 만들고 "
        "`--check`로 불일치를 검사한다. [생성 manifest](manifest.json)가 입력·출력 hash를 연결한다.", "",
        "| Research clause | English title | Category |", "|---|---|---|"]
    for rule in rules:
        values = [rule["clause_id"], rule["title_en"], rule["category"]]
        lines.append("| " + " | ".join(value.replace("|", "\\|").replace("\n", " ") for value in values) + " |")
    return "\n".join(lines) + "\n"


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
