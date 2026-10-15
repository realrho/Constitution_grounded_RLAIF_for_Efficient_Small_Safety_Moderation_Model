"""Allocate search candidates to fixed format quotas without duplicating text."""
from __future__ import annotations

from collections import defaultdict
from collections import Counter

from .search_queries import digest, normalized


def comparison_key(text: str) -> str:
    """Return a conservative token-multiset key to reject word-order duplicates."""
    return " ".join(sorted(normalized(text).split()))


def select_phrases(records: list[dict], candidates: dict[str, dict], reserved: set[str], protected_parents: dict[str, str] | None = None) -> dict[str, dict]:
    """Match one distinct phrase per parent to 70/20/10 format capacities.

    Args:
        records: one split/stratum's parent Query dictionaries, in fixed order.
        candidates: parent ID to ranked short/phrase candidates.
        reserved: normalized texts assigned to earlier held-out groups.
        protected_parents: original text keys reserved for their own parent IDs.
    Returns:
        Parent ID to selected candidate, including style/rule and ranking score.
    Raises:
        ValueError: quotas cannot be met with available unique candidates.
        ImportError: the optional scipy data dependency is unavailable.

    Maximum flow resolves competing phrases instead of duplicating easy queries
    to fill quotas. Ranking orders edges; a same-style improvement pass then
    prefers higher scores. It is not a global semantic-quality optimization.
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import maximum_flow

    count = len(records)
    protected_parents = protected_parents or {}
    if count % 10:
        raise ValueError("Format allocation requires a group size divisible by ten")
    quotas = {"short": count * 7 // 10, "phrase": count * 2 // 10, "sentence": count // 10}
    options: list[list[dict]] = []
    pool: dict[str, list[dict]] = defaultdict(list)
    phrase_keys = {comparison_key(p["text"]) for row in records for style in ("short", "phrase")
                   for p in candidates[row["query_id"]][style]
                   if protected_parents.get(comparison_key(p["text"]), row["query_id"]) == row["query_id"]}
    for row in records:
        choices = []
        for style in ("short", "phrase"):
            for phrase in candidates[row["query_id"]][style]:
                key = comparison_key(phrase["text"])
                if key not in reserved and protected_parents.get(key, row["query_id"]) == row["query_id"]:
                    choice = {**phrase, "style": style, "key": key}
                    choices.append(choice)
                    pool[key].append(choice)
        key = comparison_key(row["text"])
        # A key cannot occupy both a phrase node and a retained-sentence node.
        if key not in reserved and key not in phrase_keys:
            choice = {"text": row["text"], "style": "sentence", "rule": "retained_original", "score": -100, "key": key}
            choices.append(choice)
            pool[key].append(choice)
        options.append(choices)

    # Hyphenated and unhyphenated forms can share tokens but have different word
    # counts. A comparison key must feed exactly one format-capacity node.
    canonical_style = {key: min((c["style"] for c in values), key={"short": 0, "phrase": 1, "sentence": 2}.get)
                       for key, values in pool.items()}
    pool = defaultdict(list)
    for index, choices in enumerate(options):
        distinct = {}
        for choice in choices:
            if choice["style"] == canonical_style[choice["key"]]:
                previous = distinct.get(choice["key"])
                if previous is None or choice["score"] > previous["score"]:
                    distinct[choice["key"]] = choice
        options[index] = list(distinct.values())
        for choice in options[index]:
            pool[choice["key"]].append(choice)

    keys = sorted(pool, key=lambda key: (-max(c["score"] for c in pool[key]) + 2 * len(pool[key]), digest(key)))
    nodes = {key: index + count + 1 for index, key in enumerate(keys)}
    styles = {style: count + 1 + len(keys) + index for index, style in enumerate(quotas)}
    sink = count + 1 + len(keys) + len(styles)
    starts, ends, capacities = [], [], []

    def edge(start: int, end: int, capacity: int) -> None:
        """Append a directed capacity edge to the sparse flow network."""
        starts.append(start)
        ends.append(end)
        capacities.append(capacity)

    for index, choices in enumerate(options):
        edge(0, index + 1, 1)
        for choice in choices:
            edge(index + 1, nodes[choice["key"]], 1)
    for key, node in nodes.items():
        edge(node, styles[pool[key][0]["style"]], 1)
    for style, node in styles.items():
        edge(node, sink, quotas[style])
    graph = coo_matrix((capacities, (starts, ends)), shape=(sink + 1, sink + 1), dtype="int32").tocsr()
    flow = maximum_flow(graph, 0, sink)
    if flow.flow_value != count:
        availability = {s: sum(any(c["style"] == s for c in options_) for options_ in options) for s in quotas}
        raise ValueError(f"Only {flow.flow_value}/{count} unique assignments; availability={availability}, quotas={quotas}")
    selected = []
    taken = set(reserved)
    for index, choices in enumerate(options):
        choice = next(c for c in choices if flow.flow[index + 1, nodes[c["key"]]] > 0)
        selected.append(choice)
        taken.add(choice["key"])
    for index, choices in enumerate(options):
        current = selected[index]
        for choice in sorted(choices, key=lambda c: (-c["score"], digest(c["text"]))):
            if choice["style"] == current["style"] and choice["score"] > current["score"] and choice["key"] not in taken:
                taken.remove(current["key"])
                taken.add(choice["key"])
                selected[index] = choice
                break
    if Counter(c["style"] for c in selected) != quotas or len({c["key"] for c in selected}) != count:
        raise ValueError("Allocation violated format or uniqueness contracts")
    return {row["query_id"]: choice for row, choice in zip(records, selected)}
