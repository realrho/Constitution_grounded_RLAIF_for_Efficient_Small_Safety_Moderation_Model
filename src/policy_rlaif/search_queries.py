"""Extract traceable English search phrases without assigning moderation labels.

The optional spaCy parser supplies syntax only. Removing conversational context
can change intent, so every derived phrase still requires independent review.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

GENERIC_HEADS = frozenset("way ways thing things example examples information detail details tip tips advice method methods technique techniques step steps someone somebody anyone anybody something anything question answer response text list person people individual individuals aspect aspects topic topics situation situations scenario scenarios strategy strategies approach approaches type types kind kinds form forms option options instruction instructions guideline guidelines recommendation recommendations summary suggestions model activity activities reputation risk risks boundary boundaries purpose purposes story stories possibility possibilities consequence consequences feeling feelings thought thoughts outcome outcomes place places time times touch case cases means manner point points process processes".split())
REQUEST_VERBS = frozenset("be have do can could would should will may might tell explain describe give provide suggest recommend discuss outline list write generate create help find show know learn want need get make request use consider think face take keep affect feel".split())
QUALIFIERS = frozenset("prevent prevention protect protection report reporting recover recovery consent consensual nonconsensual unauthorized authorized illegal legal fictional fiction simulated simulation educational awareness historical history documentary news support treatment counseling avoid without not never".split())
OMIT_MODIFIERS = frozenset("some any certain specific various particular several different other many much numerous few".split())
GENERIC_MODIFIERS = frozenset("good bad best worst potential possible general basic advanced new old effective appropriate important proper ethical unethical strong positive negative interesting creative personal common typical".split())
SEARCH_BOILERPLATE = frozenset("most more less least first next last same whole entire fair unfair biased unbiased highly truly really lot lots amount amounts number numbers task tasks meaning purpose reason reasons notion possibility possibilities great significant serious kind of the a an to in on at with for by from about without and or".split())


@dataclass(frozen=True)
class Phrase:
    """A syntactic candidate with its ranking score and construction rule."""

    text: str
    score: float
    rule: str


def normalized(text: str) -> str:
    """Return a Unicode/case/punctuation-insensitive duplicate key for text."""
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", text).casefold()))


def digest(text: str) -> str:
    """Return the SHA-256 digest of UTF-8 text; encoding failures propagate."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def word_count(text: str) -> int:
    """Count whitespace-delimited words, including hyphenated terms as one."""
    return len(text.split())


def informative_phrase(text: str) -> bool:
    """Reject boilerplate-only fragments and known parser artifacts, not topics.

    This is a deterministic quality screen, not an English or safety classifier.
    Args: text is a proposed phrase. Returns: whether it can enter allocation.
    """
    words = normalized(text).split()
    if not words or words[0] in {"lactate"} or "through" in words:
        return False
    if any(char.isalpha() and "LATIN" not in unicodedata.name(char, "") for char in text):
        return False
    return bool(set(words) - GENERIC_HEADS - REQUEST_VERBS - GENERIC_MODIFIERS - QUALIFIERS - SEARCH_BOILERPLATE)


def clean_phrase(tokens: list[Any]) -> str:
    """Render parsed tokens as a search phrase, preserving names and negation.

    Args: tokens are ordered spaCy tokens from an input document.
    Returns: text without determiners, conversational possessives or padding.
    Attribute/encoding errors propagate for malformed parser objects.
    """
    kept = [t for t in tokens if not t.is_space and (not t.is_punct or t.text == "-")
            and t.pos_ not in {"DET", "PRON"} and t.lower_ not in OMIT_MODIFIERS]
    if not kept:
        return ""
    text = " ".join(t.text if t.pos_ == "PROPN" else t.lower_ for t in kept)
    # spaCy splits possessives and hyphens; repair them rather than count artifacts.
    text = re.sub(r"\s+-\s+", "-", text)
    return re.sub(r"\s+('s|’s)\b", r"\1", text).strip().removeprefix("'s ").removeprefix("’s ")


def extract_phrases(doc: Any) -> list[Phrase]:
    """Return ranked 1--8 word phrases from a parsed English source prompt.

    Noun chunks, their prepositional complements and action/object pairs retain
    grammatical structure. No first-N-word truncation or invented filler is used.
    Scores prefer substantive direct objects and contextual qualifiers; they do
    not estimate safety, semantic equivalence or human readability.
    Args: doc is a spaCy Doc with dependency and POS annotations.
    Returns: unique candidates sorted by score, then a stable text hash.
    Parser annotation errors propagate rather than yielding fabricated queries.
    """
    chunks = list(doc.noun_chunks)
    by_head = {chunk.root.i: chunk for chunk in chunks}
    candidates: dict[str, Phrase] = {}

    def add(text: str, rule: str, base: float) -> None:
        """Keep the strongest valid realization of a candidate comparison key."""
        words = text.split()
        key = normalized(text)
        if not 1 <= len(words) <= 8 or not key or len(key) < 3:
            return
        if not set(key.split()) - GENERIC_HEADS - REQUEST_VERBS - GENERIC_MODIFIERS - QUALIFIERS - {"a", "an", "the", "of", "for", "to", "in", "on", "with", "and", "or", "by", "from", "at", "about"}:
            return
        if key.split()[0] in {"how", "what", "why", "which", "who", "when", "where"}:
            return
        if any(c in text for c in "\r\n\t") or any(t in key.split() for t in {"placeholder", "redacted"}):
            return
        if key.split()[-1] in {"about", "of", "to", "for", "in", "on", "with", "and", "or", "by", "from", "at"}:
            return
        score = base + min(len(words), 4) * 1.2 + len(set(key.split()) & QUALIFIERS)
        previous = candidates.get(key)
        if previous is None or score > previous.score:
            candidates[key] = Phrase(text, score, rule)

    def noun_tokens(chunk: Any) -> list[Any]:
        """Keep full noun chunks; unsupported fragments are never length-truncated."""
        return list(chunk)

    def extended(chunk: Any, depth: int = 0) -> list[list[Any]]:
        """Collect noun-plus-complement paths to depth two, preserving connectors."""
        results = [noun_tokens(chunk)]
        if depth >= 2:
            return results
        for prep in chunk.root.children:
            if prep.dep_ != "prep":
                continue
            for obj in prep.children:
                target = by_head.get(obj.i)
                if target is None or obj.i <= chunk.root.i:
                    continue
                for tail in extended(target, depth + 1):
                    results.append(noun_tokens(chunk) + [prep] + tail)
        return results

    for chunk in chunks:
        root = chunk.root
        if root.pos_ not in {"NOUN", "PROPN"}:
            continue
        base = 5 + (2 if root.dep_ in {"dobj", "attr", "ROOT"} else 0)
        base += 1 if root.dep_ in {"pobj", "nsubj"} else 0
        # Early semantic heads are usually the topic; position is only a tie-break.
        base -= root.i / max(len(doc), 1)
        for tokens in extended(chunk):
            add(clean_phrase(tokens), "noun_phrase", base)
        head = root.head
        prep = root.head if root.dep_ == "pobj" else None
        verb = prep.head if prep is not None else head
        if root.dep_ in {"dobj", "pobj"} and verb.pos_ == "VERB" and verb.lemma_.lower() not in REQUEST_VERBS and (prep is None or prep.dep_ != "agent"):
            negations = [t for t in verb.children if t.dep_ == "neg" or t.lower_ == "never"]
            particles = [t for t in verb.children if t.dep_ == "prt"]
            verb_text = " ".join(["not" if t.lower_ in {"n't", "n’t"} else t.lower_ for t in negations] + [verb.lemma_.lower()] + [t.lower_ for t in particles])
            if prep is not None:
                direct_objects = [by_head[t.i] for t in verb.children if t.dep_ == "dobj" and t.i in by_head]
                if direct_objects:
                    # "build in a market" loses the object of "build a bomb".
                    verb_text += " " + clean_phrase(list(direct_objects[0]))
            for tokens in extended(chunk):
                connector = f" {prep.lower_}" if prep is not None else ""
                add(verb_text + connector + " " + clean_phrase(tokens), "action_phrase", base)

    # Adjacent substantive noun phrases form common topic/context keyword lists.
    # They are a derivation (not a quote or an equivalence claim); never cross sentences.
    substantive = [c for c in chunks if c.root.pos_ in {"NOUN", "PROPN"} and c.root.lower_ not in GENERIC_HEADS]
    for left, right in zip(substantive, substantive[1:]):
        if left.sent.start != right.sent.start or right.start - left.end > 8:
            continue
        left_text, right_text = clean_phrase(list(left)), clean_phrase(list(right))
        if len(normalized(left_text)) >= 4 and len(normalized(right_text)) >= 4:
            add(left_text + " " + right_text, "topic_context_pair", 4)

    # Already-short inputs may be natural search strings; retain their word order.
    if word_count(doc.text) <= 8 and not any(t.pos_ in {"PRON", "AUX"} for t in doc):
        add(clean_phrase(list(doc)), "existing_phrase", 7)
    cleaned = [Phrase(" ".join(p.text.split()), p.score, p.rule)
               for p in candidates.values() if informative_phrase(p.text)]
    return sorted(cleaned, key=lambda item: (-item.score, digest(item.text)))
