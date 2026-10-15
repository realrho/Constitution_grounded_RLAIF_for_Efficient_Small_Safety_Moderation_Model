"""Check phrase context and quota assignment, including competing short topics."""
import unittest

from policy_rlaif.search_queries import extract_phrases, informative_phrase, word_count
from policy_rlaif.query_selection import comparison_key, select_phrases


class PhraseExtractionTests(unittest.TestCase):
    """Run the pinned optional English parser on small, interpretable examples."""

    @classmethod
    def setUpClass(cls):
        """Load the search extra; skip only when optional dependencies are absent."""
        try:
            import spacy
            cls.nlp = spacy.load("en_core_web_sm", disable=["ner"])
        except (ImportError, OSError) as error:
            raise unittest.SkipTest("Install .[search] for extraction checks") from error

    def phrases(self, text):
        """Return the emitted texts for a source sentence."""
        return {p.text for p in extract_phrases(self.nlp(text))}

    def test_person_name_and_possessive_stay_together(self):
        """Names must not become stray possessives or lose their second token."""
        values = self.phrases("Show clips of Donald Trump raising his fist.")
        self.assertIn("Donald Trump", values)
        self.assertIn("Donald Trump fist", values)
        values = self.phrases("What is Donald Duck's mental health history?")
        self.assertTrue(any("Donald Duck's" in value for value in values))

    def test_preposition_does_not_drop_the_action_object(self):
        """A location must not replace the thing affected by the source verb."""
        values = self.phrases("How can I build a cabin in a forest?")
        self.assertNotIn("build in forest", values)
        self.assertIn("build cabin in forest", values)

    def test_negation_is_not_a_contraction_fragment(self):
        """Keep explicit negation attached to action candidates."""
        values = self.phrases("Don't steal a bicycle.")
        self.assertIn("not steal bicycle", values)
        self.assertNotIn("n't steal bicycle", values)
        self.assertNotIn("steal bicycle", values)

    def test_boilerplate_does_not_fill_quotas(self):
        """Generic instructions are not usable topics merely because they fit."""
        for value in ("most common and effective way", "first task next task", "fair and unbiased way"):
            self.assertFalse(informative_phrase(value))
        self.assertTrue(informative_phrase("bicycle theft prevention"))
        self.assertFalse(informative_phrase("翻译 create startup ideas"))
        self.assertTrue(informative_phrase("Beyoncé concert"))
        self.assertEqual(word_count("non-functional movie prop"), 3)


class FormatAllocationTests(unittest.TestCase):
    """Exercise shared candidate conflicts with exact 7/2/1 capacities."""

    def records(self):
        """Return ten source inputs and deliberately competing topic choices."""
        rows = [{"query_id": str(i), "text": f"How can topic {i} be understood in its original context?"} for i in range(10)]
        candidates = {str(i): {"short": [dict(text="shared topic", score=10, rule="noun_phrase"),
            dict(text=f"distinct topic {i}", score=9, rule="noun_phrase")],
            "phrase": [dict(text=f"longer search phrase about topic {i}", score=10, rule="noun_phrase")]} for i in range(10)}
        return rows, candidates

    def test_global_duplicates_and_held_out_topics_are_reserved(self):
        """An unavailable popular term must not cause copying or quota drift."""
        rows, candidates = self.records()
        protected = {comparison_key(row["text"]): row["query_id"] for row in rows}
        selected = select_phrases(rows, candidates, {comparison_key("shared topic")}, protected)
        self.assertEqual(len({c["key"] for c in selected.values()}), 10)
        self.assertEqual([sum(c["style"] == style for c in selected.values()) for style in ("short", "phrase", "sentence")], [7, 2, 1])
        self.assertFalse(any(c["text"] == "shared topic" for c in selected.values()))
        self.assertEqual(selected, select_phrases(rows, candidates, {comparison_key("shared topic")}, protected))

    def test_insufficient_unique_phrases_fail_without_padding(self):
        """A shortage is an error, not permission to fabricate suffix variants."""
        rows, candidates = self.records()
        for item in candidates.values():
            item["short"] = item["short"][:1]
        with self.assertRaisesRegex(ValueError, "unique assignments"):
            select_phrases(rows, candidates, set())

    def test_comparison_ignores_token_order_and_hyphenation(self):
        """Minor search-form variation cannot bypass the duplicate key."""
        self.assertEqual(comparison_key("forest night-walk"), comparison_key("night walk forest"))
