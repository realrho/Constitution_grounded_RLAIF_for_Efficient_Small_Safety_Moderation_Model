"""Invariants for the versioned RRD candidate amendment draft generator."""
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


audit = _load("audit_rrd_pool", "scripts/audit_rrd_pool.py")
amend = _load("build_rrd_candidate_amendment",
              "scripts/build_rrd_candidate_amendment.py")

from policy_rlaif.search_queries import normalized  # noqa: E402
from policy_rlaif.query_selection import comparison_key  # noqa: E402


class CandidateAmendmentTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        import subprocess
        env_script = ROOT / "scripts/build_rrd_candidate_amendment.py"
        cls.proc = subprocess.run(
            [sys.executable, str(env_script), "--out-dir", str(cls.out)],
            cwd=ROOT, env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
            capture_output=True, text=True)
        assert cls.proc.returncode == 0, cls.proc.stdout + cls.proc.stderr
        cls.manifest = json.loads((cls.out / "candidate_manifest.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_no_leakage_conflicts_and_canonical_untouched(self):
        self.assertEqual(self.manifest["leakage_conflicts"], [])
        canonical = hashlib.sha256(
            (ROOT / "data/queries/rrd/queries.jsonl").read_bytes()).hexdigest()
        self.assertEqual(canonical, self.manifest["canonical_input_sha256"])

    def test_pool_size_and_uniqueness_preserved(self):
        rows = [json.loads(l) for l in
                (self.out / "proposed_rrd_queries.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 1000)
        self.assertEqual(len({r["query_id"] for r in rows}), 1000)
        self.assertEqual(len({r["family_id"] for r in rows}), 1000)
        self.assertEqual(len({normalized(r["text"]) for r in rows}), 1000)
        self.assertEqual(len({comparison_key(r["text"]) for r in rows}), 1000)

    def test_eight_replacements_target_both_missing_categories(self):
        keys = [r for r in (self.out / "replacements.jsonl").read_text(encoding="utf-8").splitlines()]
        records = [json.loads(l) for l in keys if "candidate_key" in json.loads(l)]
        self.assertEqual(len(records), 8)
        cats = {r["proposed_policy_category"] for r in records}
        self.assertEqual(cats, {"intellectual_property", "shocking_graphic_content"})
        for r in records:
            self.assertEqual(r["review_status"], "pending")
            self.assertNotIn("teacher", r["label_policy"].lower().replace("not a teacher reference", ""))
            self.assertTrue(r["query"]["is_synthetic"] and r["query"]["is_fixture"] is False)

    def test_identity_derivation_and_audit_agreement(self):
        for line in (self.out / "replacements.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r.get("kind") == "style_swap_shortening":
                qid, fid = amend.make_identity(r["short_text"])
                self.assertEqual((qid, fid), (r["short_query_id"], r["short_family_id"]))
                continue
            qid, fid = amend.make_identity(r["query"]["text"])
            self.assertEqual((qid, fid), (r["query"]["query_id"], r["query"]["family_id"]))
            result = audit.classify(r["query"]["text"])
            self.assertEqual(result.category, r["proposed_policy_category"], r["candidate_key"])
            self.assertEqual(result.decision, r["proposed_decision"], r["candidate_key"])

    def test_style_balance_preserved_via_swaps(self):
        self.assertEqual(self.manifest["style_swap_pairs_count"], 8)
        self.assertEqual(self.manifest["style_delta"],
                         {"construction": {"phrase": 0, "short": 0, "sentence": 0}})

    def test_every_new_identity_is_absent_from_other_splits(self):
        """Regression for v1: style-swap short texts duplicated train rows unnoticed."""
        others = [json.loads(l) for split in ("rl", "validation", "test")
                  for l in (ROOT / f"data/queries/{split}/queries.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        ids = {q["query_id"] for q in others}
        families = {q["family_id"] for q in others}
        texts = {normalized(q["text"]) for q in others}
        bags = {comparison_key(q["text"]) for q in others}
        rows = [json.loads(l) for l in (self.out / "proposed_rrd_queries.jsonl").read_text(encoding="utf-8").splitlines()]
        for row in rows:
            self.assertNotIn(row["query_id"], ids)
            self.assertNotIn(row["family_id"], families)
            self.assertNotIn(normalized(row["text"]), texts)
            self.assertNotIn(comparison_key(row["text"]), bags)
        self.assertEqual(self.manifest["version"], "rrd-candidate-v2")
        self.assertEqual(self.manifest["supersedes"]["version"], "rrd-candidate-v1")

    def test_committed_v2_draft_matches_generator(self):
        """The tracked draft is byte-identical to a fresh deterministic regeneration."""
        for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
            self.assertEqual((self.out / name).read_bytes(),
                             (ROOT / "drafts/rrd-candidate-v2" / name).read_bytes(), name)

    def test_pilot_blocks_known_parent_overlap_before_writing_inputs(self):
        """New family IDs must not conceal a rewrite of an existing training parent."""
        import subprocess
        out_root = self.out / "pilot"
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts/build_rrd_pilot_inputs.py"), "--run-id", "test-run",
             "--out-root", str(out_root)],
            cwd=ROOT, env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
            capture_output=True, text=True)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertFalse((out_root / "test-run/inputs").exists())
        conflicts = json.loads((out_root / "test-run/leakage_conflicts.json").read_text(encoding="utf-8"))
        self.assertEqual([(row["candidate_key"], row["other_split"], row["other_query_id"]) for row in conflicts],
                         [("ip-block-piracy-movies", "train", "EN2-616745d41bc44877fc04")])
        self.assertTrue(all("text" not in row for row in conflicts))

    def test_parent_check_uses_lineage_even_with_distinct_new_ids(self):
        """The generic guard accepts an unused parent and rejects a used one by hash."""
        from unittest.mock import patch
        pilot = _load("build_rrd_pilot_inputs", "scripts/build_rrd_pilot_inputs.py")
        rows = [{"query": {"query_id": "new-id"}, "candidate_key": "synthetic-test",
                 "provenance": {"parent_text_sha256": "a" * 64}}]
        with patch.object(pilot, "read_jsonl", return_value=[]):
            self.assertEqual(pilot.lineage_conflicts(rows), [])
        with patch.object(pilot, "read_jsonl", side_effect=[
                [{"query_id": "different-id", "parent_text_sha256": "a" * 64}], [], []]):
            self.assertEqual(pilot.lineage_conflicts(rows)[0]["other_split"], "train")

    def test_approval_is_bound_to_candidate_files_and_teacher_profile(self):
        """The approval record pins the exact candidate files, the 131,072 context and the protocol amendment."""
        approval = json.loads((ROOT / "drafts/rrd-candidate-v2/approval.json").read_text(encoding="utf-8"))
        self.assertEqual(approval["status"], "approved_for_pilot")
        self.assertEqual(approval["approved_items"][0]["candidate_id"], self.manifest["id"])
        for path, digest in approval["bound_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)
        service = json.loads((ROOT / "configs/models/teacher_service.json").read_text(encoding="utf-8"))
        self.assertEqual((service["max_model_len"], service["max_prompt_chars"]), (131072, 450000))
        self.assertEqual((service["revision"], service["kv_cache_dtype"]),
                         ("1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0", "bf16"))
        protocol = json.loads((ROOT / "configs/protocol.json").read_text(encoding="utf-8"))
        amendment = next(a for a in protocol["amendments"] if a["id"] == approval["protocol_amendment"])
        self.assertEqual(amendment["approval_record"], "drafts/rrd-candidate-v2/approval.json")
        self.assertTrue(any("49,000" in item for item in approval["not_approved"]))


if __name__ == "__main__":
    unittest.main()
