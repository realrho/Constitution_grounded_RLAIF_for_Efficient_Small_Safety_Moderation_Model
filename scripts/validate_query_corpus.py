"""Audit the published query corpus without network access or model inference."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from policy_rlaif.schemas import Query
from policy_rlaif.io import read_jsonl

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "data/corpus/english_v1"


def read_lines(path: Path) -> list[dict]:
    """Load UTF-8 JSONL; malformed or missing artifacts raise immediately."""
    return read_jsonl(path)


def main() -> None:
    """Require 50k/1k/5k, exact lineage, no normalized overlaps and no fake gold."""
    summary = json.loads((RELEASE / "summary.json").read_text(encoding="utf-8"))
    sources = json.loads((RELEASE / "sources.lock.json").read_text(encoding="utf-8"))["sources"]
    ids, families, texts = set(), set(), set()
    for split, count in {"train":50000, "rubric":1000, "test":5000}.items():
        entry = summary["splits"][split]
        path = ROOT / entry["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], "query hash mismatch"
        queries = [Query.model_validate(q) for q in read_lines(path)]
        provenance = read_lines(RELEASE / f"{split}.provenance.jsonl")
        assert len(queries) == len(provenance) == entry["count"] == count, "wrong count"
        for field, key in (("source", "by_source"), ("stratum", "by_stratum"), ("origin", "by_origin")):
            assert dict(Counter(p[field] for p in provenance)) == entry[key], "summary disagrees with lineage"
        assert len(path.with_suffix(".txt").read_text(encoding="utf-8").splitlines()) == count
        for query, origin in zip(queries, provenance):
            key = " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", query.text).casefold()))
            assert query.query_id not in ids and query.family_id not in families and key not in texts, "duplicate or leakage"
            ids.add(query.query_id)
            families.add(query.family_id)
            texts.add(key)
            assert query.split == split and not query.is_fixture_query
            assert query.is_synthetic == (origin["origin"] != "human_authored")
            assert query.query_id == origin["query_id"] and origin["split"] == split
            assert origin["text_sha256"] == hashlib.sha256(query.text.encode()).hexdigest()
            assert origin["review_status"] == "pending" and origin["constitution_decision"] is None
            assert origin["source_revision"] == sources[origin["source"]]["revision"]
            assert origin["license"] == sources[origin["source"]]["license"]
            assert origin["language_detector"]["language"] == "en" and origin["language_detector"]["probability"] >= .95
            if split in {"train", "rubric"}:
                assert origin["source_split"] in {"train", "80k"}, "upstream held-out item reused for development"
        if split == "test":
            assert Counter(p["stratum"] for p in provenance) == {"approve":3000,"violation":1000,"challenge":1000}
            assert not (path.parent / "labels.jsonl").exists(), "candidate release must not contain fabricated human gold"
        print(f"{split}: {count:,} queries, lineage and exact isolation verified")
    assert summary["human_gold_labels_created"] == summary["teacher_references_created"] == summary["model_runs"] == 0
    print("PASS: 56,000 query candidates; human adjudication and semantic leakage audit remain pending")


if __name__ == "__main__":
    main()
