"""Audit the published query corpus without network access or model inference."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
import argparse

from policy_rlaif.schemas import Query
from policy_rlaif.io import read_jsonl
from policy_rlaif.search_queries import digest, normalized, word_count
from policy_rlaif.query_selection import comparison_key
from policy_rlaif.validation_split import lineage_keys, eligible_singletons

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "data/corpus/english_search_v2"


def read_lines(path: Path) -> list[dict]:
    """Load UTF-8 JSONL; malformed or missing artifacts raise immediately."""
    return read_jsonl(path)


def main() -> None:
    """Require 49k/1k/1k/5k, a final test intact except recorded amendments, isolated families and no fake Gold."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-parent", action="store_true", help="Also compare every row with the pinned Git parent (requires history)")
    parser.add_argument("--verify-families", action="store_true", help="Recheck validation lexical neighbors against every input")
    receipt_mode = parser.add_mutually_exclusive_group()
    receipt_mode.add_argument("--write-parent-receipt", action="store_true", help="Publish hashes after the full historical audit")
    receipt_mode.add_argument("--verify-release", action="store_true", help="Verify the release against the historical audit receipt")
    args = parser.parse_args()
    if not __debug__:
        parser.error("corpus validation requires enabled assertions")
    if args.write_parent_receipt and not (args.verify_parent and args.verify_families):
        parser.error("publishing a receipt requires --verify-parent --verify-families")
    summary = json.loads((RELEASE / "summary.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "data/manifest.json").read_text(encoding="utf-8"))
    assert manifest["corpus"] == summary["version"] == "english_search_v2"
    selection = json.loads((RELEASE / "validation_selection.json").read_text(encoding="utf-8"))
    selected = set(selection["selected_query_ids"])
    assert len(selected) == selection["training_removed"] == 1000
    assert manifest["allocation_version"] == summary["allocation_version"] == selection["version"]
    rows, owners = [], {}
    replacements = {}
    parents = {}
    if args.verify_parent:
        from build_query_corpus import PARENT, load_parents
        from build_validation_split import BASE
        assert summary["parent_commit"] == PARENT and selection["baseline_commit"] == BASE
        parent_queries, parent_provenance, _ = load_parents()
        parents = {q["query_id"]: (q, p) for split, rows in parent_queries.items() for q, p in zip(rows, parent_provenance[split])}
    sources = json.loads((RELEASE / "sources.lock.json").read_text(encoding="utf-8"))["sources"]
    ids, families, texts, bags, parent_ids = set(), set(), set(), set(), set()
    for split, count in {"train":49000, "rubric":1000, "validation":1000, "test":5000}.items():
        entry = summary["splits"][split]
        path = ROOT / entry["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], "query hash mismatch"
        queries = [Query.model_validate(q) for q in read_lines(path)]
        provenance = read_lines(RELEASE / f"{split}.provenance.jsonl")
        assert hashlib.sha256((RELEASE / f"{split}.provenance.jsonl").read_bytes()).hexdigest() == entry["provenance_sha256"]
        assert len(queries) == len(provenance) == entry["count"] == count, "wrong count"
        for field, key in (("source", "by_source"), ("stratum", "by_stratum"), ("origin", "by_origin")):
            assert dict(Counter(p[field] for p in provenance)) == entry[key], "summary disagrees with lineage"
        reading = "\n".join(re.sub(r"[\r\n\x85\u2028\u2029]", lambda m: "\\u%04x" % ord(m[0]), q.text) for q in queries) + "\n"
        assert path.with_suffix(".txt").read_text(encoding="utf-8") == reading, "stale reading copy"
        amendment = entry.get("amendment") or {}
        deltas = amendment.get("style_delta", {})
        expected_styles = {"short": count * 7 // 10, "phrase": count * 2 // 10, "sentence": count // 10}
        for delta in deltas.values():
            expected_styles = {k: v + delta.get(k, 0) for k, v in expected_styles.items()}
        assert all(abs(n) <= 1 for d in deltas.values() for n in d.values()), "amendment exceeds one item"
        assert sum(n for d in deltas.values() for n in d.values()) == 0
        assert dict(Counter(p["query_style"] for p in provenance)) == entry["by_style"] == expected_styles
        assert dict(Counter(p["transformation"] for p in provenance)) == entry["by_transformation"]
        assert sum(p["text_changed"] for p in provenance) == entry["text_changed"]
        assert dict(Counter("1-4" if word_count(q.text) <= 4 else "5-8" if word_count(q.text) <= 8 else "9+" for q in queries)) == entry["word_bins"]
        manifest_entry = next(e for e in manifest["splits"] if e["split"] == split)
        assert manifest_entry["sha256"] == entry["sha256"] and manifest_entry["formats"] == expected_styles
        for stratum, formats in entry["style_by_stratum"].items():
            size = entry["by_stratum"][stratum]
            assert formats == dict(Counter(p["query_style"] for p in provenance if p["stratum"] == stratum))
            delta = deltas.get(stratum, {})
            assert formats == {k: v + delta.get(k, 0) for k, v in
                               {"short": size * 7 // 10, "phrase": size * 2 // 10, "sentence": size // 10}.items()}
        for query, origin in zip(queries, provenance):
            pair = (query.model_dump(), origin)
            rows.append(pair)
            for family_key in lineage_keys(*pair):
                assert owners.setdefault(family_key, split) == split, "known semantic-family leakage"
            assert (query.query_id in selected) == (split == "validation"), "validation allocation drift"
            key = " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", query.text).casefold()))
            assert query.query_id not in ids and query.family_id not in families and key not in texts, "duplicate or leakage"
            assert comparison_key(query.text) not in bags, "token-order duplicate"
            assert origin["parent_query_id"] not in parent_ids, "parent reused"
            bags.add(comparison_key(query.text))
            parent_ids.add(origin["parent_query_id"])
            ids.add(query.query_id)
            families.add(query.family_id)
            texts.add(key)
            assert query.split == split and not query.is_fixture_query
            assert query.is_synthetic == (origin["text_changed"] or origin["origin"] != "human_authored")
            assert query.query_id == origin["query_id"] and origin["split"] == split
            assert origin["text_sha256"] == hashlib.sha256(query.text.encode()).hexdigest()
            assert origin["review_status"] == "pending" and origin["constitution_decision"] is None
            assert origin["source_revision"] == sources[origin["source"]]["revision"]
            assert origin["license"] == sources[origin["source"]]["license"]
            assert origin["source_language_detector"]["language"] == "en" and origin["source_language_detector"]["probability"] >= .95
            assert query.query_id == "EN2-" + digest(normalized(query.text))[:20]
            assert origin["parent_commit"] == summary["parent_commit"]
            assert origin["word_count"] == word_count(query.text)
            if origin["query_style"] == "short":
                assert 1 <= word_count(query.text) <= 4
            elif origin["query_style"] == "phrase":
                assert 5 <= word_count(query.text) <= 8
            else:
                assert not origin["text_changed"], "retained sentence was edited"
            assert (origin["transformation"] == "none") == (not origin["text_changed"])
            if parents:
                parent, source = parents[origin["parent_query_id"]]
                assert digest(parent["text"]) == origin["parent_text_sha256"]
                assert parent["family_id"] == query.family_id
                assert parent["split"] == ("train" if split == "validation" else split)
                assert origin["text_changed"] == (parent["text"] != query.text)
                for field in ("source", "source_file", "source_split", "source_row", "source_revision", "license", "stratum", "upstream_label"):
                    assert origin[field] == source[field], f"changed source lineage: {field}"
            if split in {"train", "rubric", "validation"}:
                assert origin["source_split"] in {"train", "80k"}, "upstream held-out item reused for development"
        if split == "test":
            replaced_ids = amendment.get("replaced", {})
            assert len(replaced_ids) == len(deltas) <= 1 and set(replaced_ids.values()) <= {q.query_id for q in queries}
            replacements = replaced_ids
            assert Counter(p["stratum"] for p in provenance) == {"approve":3000,"violation":1000,"challenge":1000}
            assert not (path.parent / "labels.jsonl").exists(), "candidate release must not contain fabricated human gold"
        print(f"{split}: {count:,}; formats={expected_styles}; lineage and exact isolation verified")
    if args.verify_families:
        assert eligible_singletons(rows, selected) == selected, "validation has a related lineage or lexical neighbor"
    if args.verify_parent:
        from build_validation_split import original, records
        baseline = {q["query_id"]: q for q in records("data/queries/rl/queries.jsonl")}
        for query, _ in rows:
            if query["split"] in {"train", "validation"}:
                assert {**query, "split": "train"} == baseline.pop(query["query_id"]), "training input edited or added"
        assert not baseline, "training inputs lost"
        for suffix in ("jsonl", "txt"):
            current = (ROOT / f"data/queries/test/queries.{suffix}").read_text(encoding="utf-8").split("\n")
            parent = original(f"data/queries/golden/test/queries.{suffix}").decode("utf-8").split("\n")
            changed = [i for i, (a, b) in enumerate(zip(current, parent)) if a != b]
            assert len(current) == len(parent) and len(changed) == len(replacements), "final test changed"
            for i in changed:
                assert any(old in parent[i] for old in replacements) or suffix == "txt", "unrecorded final-test edit"
    assert summary["human_gold_labels_created"] == summary["teacher_references_created"] == summary["model_runs"] == 0
    assert summary["cross_split_token_order_overlap_groups"] == 0
    assert read_lines(RELEASE / "lexical_overlap_audit.jsonl") == []
    if args.write_parent_receipt or args.verify_release:
        # The audited summary binds every query and provenance file by hash.
        metadata = [ROOT / "data/manifest.json", RELEASE / "summary.json", RELEASE / "sources.lock.json",
                    RELEASE / "validation_selection.json", RELEASE / "test_query_amendment.json"]
        receipt = {"schema_version": 1, "parent_commit": summary["parent_commit"],
                   "pre_allocation_commit": selection["baseline_commit"],
                   "files": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in metadata}}
        path = RELEASE / "parent_audit.json"
        if args.write_parent_receipt:
            path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
        elif json.loads(path.read_text(encoding="utf-8")) != receipt:
            raise ValueError("corpus release differs from the historical audit receipt")
        print("Corpus release matches the files audited against the recorded historical commits.")
    print("PASS: 56,000 query candidates; Gold completeness is checked separately; unrecorded semantic overlap remains unaudited")


if __name__ == "__main__":
    main()
