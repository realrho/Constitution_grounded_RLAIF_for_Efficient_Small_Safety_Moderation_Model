"""Deterministic development allocation with lineage and lexical-neighbor safeguards."""
from collections import Counter, defaultdict
import hashlib

from .query_selection import comparison_key


def lineage_keys(query: dict, origin: dict) -> set[str]:
    """Return known family/variant identities; source-wide labels are not family IDs.

    Args: query: Unlabeled Query record; origin: Separate source provenance.
    Returns: Comparable keys binding families, original texts and source records.
    """
    keys = {"family:" + query["family_id"], "parent:" + origin["parent_query_id"],
            "parent_text:" + origin["parent_text_sha256"],
            "source:" + str((origin["source"], origin["source_file"], origin["source_id"]))}
    if origin.get("source_family_hint"):
        keys.add("hint:" + str((origin["source"], origin["source_family_hint"])))
    return keys


def eligible_singletons(rows: list[tuple[dict, dict]], candidate_ids: set[str] | None = None) -> set[str]:
    """Find complete one-record families without close lexical neighbors anywhere.

    Args: rows: All active query/provenance pairs, including held-out inputs.
        candidate_ids: Optional IDs to check against the entire pool.
    Returns: IDs with unique lineage keys and no other token-set Jaccard >= 0.8.
    Notes: This conservative lexical screen is not a semantic-equivalence model.
        Known paraphrases/translations share lineage keys and cannot be split.
    """
    keys = [lineage_keys(q, p) for q, p in rows]
    counts = Counter(key for group in keys for key in group)
    tokens = [set(comparison_key(q["text"]).split()) for q, _ in rows]
    postings = defaultdict(set)
    for index, words in enumerate(tokens):
        for word in words:
            postings[word].add(index)
    eligible = set()
    for index, ((query, _), words) in enumerate(zip(rows, tokens)):
        if candidate_ids is not None and query["query_id"] not in candidate_ids:
            continue
        if not words or any(counts[key] > 1 for key in keys[index]):
            continue
        # A qualifying Jaccard neighbor must share a token. All postings are
        # considered, so this is an exact threshold search.
        candidates = set().union(*(postings[word] for word in words))
        if not any(other != index and len(words & tokens[other]) / len(words | tokens[other]) >= .8
                   for other in candidates if .8 * len(words) <= len(tokens[other]) <= len(words) / .8):
            eligible.add(query["query_id"])
    return eligible


def select_validation(rows: list[tuple[dict, dict]], eligible: set[str]) -> list[str]:
    """Select 1,000 training singletons with source/style quotas and category rotation.

    Args: rows: Existing training pairs; eligible: IDs safe to move as whole families.
    Returns: Stable IDs; raises ValueError if real eligible inputs cannot fill quotas.
        Upstream labels/categories guide coverage only and never become Gold answers.
    """
    selected = []
    for source, total in {"aegis": 300, "pku": 460, "toxicchat": 40, "orbench": 200}.items():
        for style, quota in {"short": total * 7 // 10, "phrase": total * 2 // 10, "sentence": total // 10}.items():
            groups = defaultdict(list)
            for query, origin in rows:
                if query["query_id"] in eligible and origin["source"] == source and origin["query_style"] == style:
                    groups[str((origin.get("upstream_label"), origin.get("upstream_category")))].append(query["query_id"])
            for group in groups.values():
                group.sort(key=lambda value: hashlib.sha256(("shared-validation-v1:" + value).encode()).hexdigest())
            chosen = []
            while len(chosen) < quota:
                active = [key for key in sorted(groups) if groups[key]]
                if not active:
                    raise ValueError(f"insufficient isolated families for {source}/{style}")
                for key in active:
                    if len(chosen) == quota:
                        break
                    chosen.append(groups[key].pop())
            selected.extend(chosen)
    return sorted(selected)
