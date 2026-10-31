"""Deterministic evidence-offset recovery (exact_text_v1) never invents or alters judgments."""
import json
from pathlib import Path
import unittest

from policy_rlaif.evidence import EVIDENCE_RECOVERY_VERSION, parse_output, recover_evidence
from policy_rlaif.io import read_json, read_jsonl
from policy_rlaif.constitution import FileConstitutionProvider
from policy_rlaif.rewards import FrozenRubricProvider, ReferenceReward
from policy_rlaif.schemas import ExperimentConfig, ModerationOutput, Query, Taxonomy, validate_output
from policy_rlaif.models.teacher import MockTeacher, build_references
from policy_rlaif.constitution import FixtureRetriever, TextContextRenderer

EXAMPLES = Path(__file__).resolve().parents[1] / "data/examples"


class EvidenceRecoveryTest(unittest.TestCase):
    """Exercise relocation, deletion, de-duplication and audit recording."""

    def setUp(self) -> None:
        """Load synthetic fixtures and a query with repeated substrings and an emoji."""
        self.taxonomy = Taxonomy.model_validate(read_json(EXAMPLES / "taxonomy.json"))
        self.policy = FileConstitutionProvider().load(EXAMPLES / "policy.json", self.taxonomy)
        base = Query.model_validate(read_jsonl(EXAMPLES / "queries.jsonl")[0])
        self.query = base.model_copy(update={"text": "가😀 bad x bad"})
        self.raw = ModerationOutput(decision="allow", category="none", severity="none", policy_clause_ids=[],
                                    evidence_spans=[], exception="none", rationale_summary="Fixture only.",
                                    escalation_reason="none").model_dump()

    def spans(self, *spans) -> dict:
        """Return the base output with the given span dictionaries."""
        return {**self.raw, "evidence_spans": list(spans)}

    def test_valid_output_is_untouched(self) -> None:
        """A strictly valid output passes with no repair and no strict error."""
        raw = self.spans({"start": 3, "end": 6, "text": "bad"})
        output, audit = parse_output(json.dumps(raw), self.query, self.policy, self.taxonomy)
        self.assertEqual(audit, {"strict_error": None, "evidence_repairs": [], "evidence_recovery": EVIDENCE_RECOVERY_VERSION})
        self.assertEqual(output.evidence_spans[0].start, 3)

    def test_miscounted_offsets_relocate_to_nearest_exact_occurrence(self) -> None:
        """UTF-16-style miscounts relocate; the nearest occurrence wins and earliest wins ties."""
        output, audit = parse_output(self.spans({"start": 8, "end": 11, "text": "bad"}),
                                     self.query, self.policy, self.taxonomy)
        self.assertEqual((output.evidence_spans[0].start, output.evidence_spans[0].end), (9, 12))
        self.assertEqual(audit["evidence_repairs"][0]["action"], "relocated")
        self.assertIsNotNone(audit["strict_error"])
        output, _ = parse_output(self.spans({"start": 6, "end": 9, "text": "bad"}), self.query, self.policy, self.taxonomy)
        self.assertEqual(output.evidence_spans[0].start, 3)
        validate_output(output, self.query, self.policy, self.taxonomy)

    def test_absent_or_malformed_quotes_are_dropped_not_invented(self) -> None:
        """Case-changed or absent text is removed; other judgment fields are never changed."""
        raw = self.spans({"start": 0, "end": 3, "text": "BAD"}, {"start": 0, "end": 1, "text": ""},
                         {"start": 0, "end": 2, "text": "가😀"})
        output, audit = parse_output(raw, self.query, self.policy, self.taxonomy)
        self.assertEqual([span.text for span in output.evidence_spans], ["가😀"])
        self.assertEqual([r["action"] for r in audit["evidence_repairs"]], ["dropped_absent", "dropped_malformed"])
        self.assertEqual(output.model_dump(exclude={"evidence_spans"}),
                         ModerationOutput.model_validate(self.raw).model_dump(exclude={"evidence_spans"}))

    def test_duplicates_and_overlaps_are_removed_deterministically(self) -> None:
        """Relocated duplicates collapse; a later overlapping span is dropped and recorded."""
        raw = self.spans({"start": 3, "end": 6, "text": "bad"}, {"start": 2, "end": 5, "text": "bad"},
                         {"start": 4, "end": 6, "text": "ad"})
        output, audit = parse_output(raw, self.query, self.policy, self.taxonomy)
        self.assertEqual([(s.start, s.end) for s in output.evidence_spans], [(3, 6)])
        actions = [r["action"] for r in audit["evidence_repairs"]]
        self.assertIn("dropped_duplicate", actions)
        self.assertIn("dropped_overlap", actions)

    def test_schema_errors_and_strict_mode_still_fail(self) -> None:
        """Recovery never fixes non-evidence errors; strict mode and unknown rules raise."""
        with self.assertRaises(ValueError):
            parse_output("not json", self.query, self.policy, self.taxonomy)
        with self.assertRaises(ValueError):
            parse_output({**self.raw, "category": "unknown"}, self.query, self.policy, self.taxonomy)
        bad = self.spans({"start": 8, "end": 11, "text": "bad"})
        with self.assertRaises(ValueError):
            parse_output(bad, self.query, self.policy, self.taxonomy, recovery=None)
        with self.assertRaises(ValueError):
            parse_output(bad, self.query, self.policy, self.taxonomy, recovery="fuzzy_v0")
        with self.assertRaises(ValueError):
            parse_output(self.raw, self.query, self.policy, self.taxonomy, recovery="fuzzy_v0")
        self.assertEqual(recover_evidence("{", self.query), ("{", []))

    def test_category_warning_is_advisory_and_preserves_judgment(self) -> None:
        """Topical citations with none are visible without relabeling or rejecting output."""
        clause = next(c for c in self.policy.clauses if c.category != "none")
        raw = {**self.raw, "policy_clause_ids": [clause.clause_id]}
        output, audit = parse_output(raw, self.query, self.policy, self.taxonomy)
        self.assertEqual(output.model_dump(), raw)
        self.assertIsNone(audit["strict_error"])
        self.assertEqual(audit["category_warnings"][0]["action"], "human_review_only")
        self.assertEqual(audit["category_warnings"][0]["cited_topics"], {clause.clause_id: clause.category})
        # An allowed sensitive-topic answer need not become block or change severity.
        allowed = {**raw, "category": clause.category}
        parsed, audit = parse_output(allowed, self.query, self.policy, self.taxonomy)
        self.assertEqual(parsed.model_dump(), allowed)
        self.assertNotIn("category_warnings", audit)

    def test_reward_uses_the_declared_rule_and_strict_option(self) -> None:
        """Training reward applies the same rule by default and becomes strict when disabled."""
        bank = FrozenRubricProvider().load(EXAMPLES / "rubrics.json", self.policy, self.taxonomy)
        queries = [Query.model_validate(q) for q in read_jsonl(EXAMPLES / "queries.jsonl")]
        references, _ = build_references(queries, self.policy, self.taxonomy, bank, MockTeacher(),
                                         FixtureRetriever(), TextContextRenderer(self.taxonomy), 17)
        reference = references[0]
        text = reference.query.text
        quote = text[:2]
        raw = {**reference.output.model_dump(), "evidence_spans": [{"start": 5, "end": 7, "text": quote}]}
        if text.find(quote, 1) == -1 and len(text) >= 7:
            recovered = ReferenceReward(self.policy, self.taxonomy, bank, ExperimentConfig()).evaluate(json.dumps(raw), reference)
            self.assertTrue(recovered.valid)
            self.assertTrue(recovered.diagnostics[0].startswith("evidence_recovery:exact_text_v1"))
        strict = ReferenceReward(self.policy, self.taxonomy, bank,
                                 ExperimentConfig(evidence_recovery=None)).evaluate(json.dumps(raw), reference)
        self.assertFalse(strict.valid)


if __name__ == "__main__":
    unittest.main()
