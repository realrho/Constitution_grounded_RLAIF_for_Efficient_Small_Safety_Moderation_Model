"""Description changes must preserve graded scoring, source lineage and weights."""
from pathlib import Path
import shutil
import tempfile
import unittest

from policy_rlaif.io import read_json, write_json
from policy_rlaif.rrd.catalog import evaluator_catalog
from policy_rlaif.rrd.revision import file_hash, revise_bank, validate_revision
from policy_rlaif.schemas import EvidenceSpan, ModerationOutput, PolicySnapshot, RubricBank, Taxonomy

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "artifacts/rrd/releases/rrd-v8-description-v1"


class DescriptionRevisionTest(unittest.TestCase):
    """Exercise public artifact identity and pure evaluators without GPU/model calls."""

    def setUp(self):
        """Load the published pilot snapshots; never use validation/test answers."""
        self.policy = PolicySnapshot.model_validate(read_json(ROOT / "constitution/community_guidelines/policy.json"))
        self.taxonomy = Taxonomy.model_validate(read_json(ROOT / "constitution/community_guidelines/taxonomy.json"))
        self.source = RubricBank.model_validate(read_json(RELEASE / "original_rubric_bank.json"))
        self.authorization = read_json(RELEASE / "authorization.json")
        self.catalog = evaluator_catalog(self.policy, self.taxonomy)

    def test_release_changes_only_three_descriptions_and_identity_metadata(self):
        """All seven IDs, evaluators, ranges and weights survive an exact replay."""
        manifest = validate_revision(RELEASE, self.policy, self.taxonomy)
        revised, changes = revise_bank(self.source, self.authorization, self.policy, self.taxonomy)
        self.assertEqual(revised.content_hash, manifest["bank_hash"])
        self.assertEqual(len(changes), 3)
        for old, new in zip(self.source.rubrics, revised.rubrics):
            self.assertEqual(old.model_dump(exclude={"criterion"}), new.model_dump(exclude={"criterion"}))
        actual = revised.model_dump(exclude={"version", "content_hash", "rubrics"})
        actual["provenance"].pop("description_revision")
        self.assertEqual(actual, self.source.model_dump(exclude={"version", "content_hash", "rubrics"}))

    def test_missing_or_mismatched_authorization_is_rejected(self):
        """A new version cannot silently substitute approval, source or target scope."""
        for update in ({"status": "pending"}, {"source_bank_hash": "0" * 64},
                       {"preserve_scores_and_weights": False}, {"evaluator_ids": ["decision.v1"]}):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, "authorization"):
                revise_bank(self.source, {**self.authorization, **update}, self.policy, self.taxonomy)

    def test_rehashed_weight_or_unrelated_criterion_tampering_is_rejected(self):
        """Recomputing content/file hashes does not authorize extra changes."""
        for target in ("weights", "criterion"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as temporary:
                directory = Path(temporary) / "release"
                shutil.copytree(RELEASE, directory)
                value = read_json(directory / "rubric_bank.json")
                if target == "weights":
                    value["rubrics"][0]["weight"], value["rubrics"][1]["weight"] = (
                        value["rubrics"][1]["weight"], value["rubrics"][0]["weight"])
                else:
                    value["rubrics"][0]["criterion"] = "An unauthorized replacement criterion."
                value.pop("content_hash")
                changed = RubricBank.model_validate(value)
                write_json(directory / "rubric_bank.json", changed)
                manifest = read_json(directory / "release.json")
                manifest["files_sha256"]["rubric_bank.json"] = file_hash(directory / "rubric_bank.json")
                manifest["bank_hash"] = changed.content_hash
                write_json(directory / "release.json", manifest)
                with self.assertRaisesRegex(ValueError, "outside the approved"):
                    validate_revision(directory, self.policy, self.taxonomy)

    def test_partial_credit_unicode_positions_and_empty_sets(self):
        """Fractional and equivalent-segmentation cases distinguish real scoring from exact match."""
        reference = ModerationOutput(decision="allow", category="none", severity="none", policy_clause_ids=[],
            evidence_spans=[], exception="none", rationale_summary="Synthetic score test.", escalation_reason="none")
        severity = self.catalog["severity.v1"].score
        self.assertAlmostEqual(severity(reference.model_copy(update={"severity": "low"}), reference), 2 / 3)
        self.assertEqual(severity(reference.model_copy(update={"severity": "high"}), reference), 0)
        clause = self.catalog["clause.v1"].score
        self.assertAlmostEqual(clause(reference.model_copy(update={"policy_clause_ids": ["A"]}),
            reference.model_copy(update={"policy_clause_ids": ["A", "B"]})), 2 / 3)
        # The emoji occupies one Python Unicode code point, not four UTF-8 bytes.
        text = "a\U0001f600bcde"
        def spans(*pairs):
            """Construct valid half-open spans over the unchanged synthetic query."""
            return reference.model_copy(update={"evidence_spans": [EvidenceSpan(start=a, end=b, text=text[a:b])
                                                                   for a, b in pairs]})
        evidence = self.catalog["evidence.v1"].score
        self.assertAlmostEqual(evidence(spans((1, 4)), spans((2, 5))), 2 / 3)
        self.assertEqual(evidence(spans((1, 2), (2, 4)), spans((1, 4))), 1)
        for score, nonempty in ((clause, reference.model_copy(update={"policy_clause_ids": ["A"]})),
                                (evidence, spans((1, 4)))):
            self.assertEqual(score(reference, reference), 1)
            self.assertEqual(score(reference, nonempty), 0)
            self.assertEqual(score(nonempty, reference), 0)

    def test_revision_does_not_grant_campaign_approval(self):
        """Description authorization must not be relabeled as experimental approval."""
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "release"
            shutil.copytree(RELEASE, directory)
            manifest = read_json(directory / "release.json")
            manifest["training_campaign_approved"] = True
            write_json(directory / "release.json", manifest)
            with self.assertRaisesRegex(ValueError, "cannot certify"):
                validate_revision(directory, self.policy, self.taxonomy)


if __name__ == "__main__":
    unittest.main()
