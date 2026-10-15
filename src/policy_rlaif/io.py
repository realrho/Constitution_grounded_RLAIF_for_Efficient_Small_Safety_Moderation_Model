"""Canonical artifact IO and leakage checks, shared by CLI, tests, and model adapters."""
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from .schemas import Query


def read_json(path: str | Path) -> Any:
    """Read UTF-8 JSON from path; propagate IO/JSON errors without fallback defaults."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path: str | Path, value: Any) -> None:
    """Atomically replace a JSON artifact; model values are serialized with their schema fields."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def read_jsonl(path: str | Path) -> list[dict]:
    """Return nonblank JSONL records; raise with malformed JSON rather than skipping records."""
    # Unicode paragraph separators inside JSON strings are text, not record boundaries.
    with Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def write_jsonl(path: str | Path, records: list) -> None:
    """Atomically write dictionaries/models as UTF-8 JSONL; propagate serialization/IO errors."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    values = [r.model_dump(mode="json") if isinstance(r, BaseModel) else r for r in records]
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text("".join(json.dumps(r, ensure_ascii=False, allow_nan=False) + "\n" for r in values), encoding="utf-8")
    temporary.replace(path)


def append_jsonl(path: str | Path, record: dict) -> None:
    """Append and flush one audit record without rewriting previous predictions.

    Args: path: Single-writer JSONL artifact; record: JSON-compatible dictionary.
    Raises: IO/serialization errors. A crash can leave a partial final line, which the
        strict reader rejects; callers must never treat a partial run as complete.
    """
    path = Path(path)
    line = json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(line)
        stream.flush()


def check_leakage(queries: list[Query], rubric_families: list[str] = ()) -> None:
    """Reject duplicate query IDs/text across splits and family/rubric leakage; return None."""
    ids, families, texts = set(), {}, {}
    for query in queries:
        if query.query_id in ids:
            raise ValueError("duplicate query_id")
        ids.add(query.query_id)
        for key, lookup in ((query.family_id, families), (query.text, texts)):
            if key in lookup and lookup[key] != query.split:
                raise ValueError("split leakage: query text or family crosses splits")
            lookup[key] = query.split
        if query.split in {"validation", "test", "qualification", "challenge"} and query.family_id in rubric_families:
            raise ValueError("rubric construction overlaps held-out evaluation")
