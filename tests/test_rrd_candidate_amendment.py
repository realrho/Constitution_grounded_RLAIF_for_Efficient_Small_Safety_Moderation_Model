"""Invariants for the versioned RRD candidate amendment draft generator and pilot materializer."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
GENERATOR = ROOT / "scripts/build_rrd_candidate_amendment.py"
MATERIALIZER = ROOT / "scripts/build_rrd_pilot_inputs.py"


def _load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, ROOT / relpath)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


audit = _load("audit_rrd_pool", "scripts/audit_rrd_pool.py")
amend = _load("build_rrd_candidate_amendment",
              "scripts/build_rrd_candidate_amendment.py")

from policy_rlaif.schemas import Query  # noqa: E402
from policy_rlaif.search_queries import normalized, word_count  # noqa: E402
from policy_rlaif.query_selection import comparison_key  # noqa: E402


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _generate(version: str, out: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GENERATOR), "--version", version, "--out-dir", str(out)],
                          cwd=ROOT, env=ENV, capture_output=True, text=True)


def _materialize(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(MATERIALIZER), *args], cwd=ROOT, env=ENV,
                          capture_output=True, text=True)


def _other_split_queries() -> list[dict]:
    return [row for split in ("rl", "validation", "test") for row in _rows(ROOT / f"data/queries/{split}/queries.jsonl")]


class CandidateAmendmentTest(unittest.TestCase):
    """The historical v2 packet stays reproducible, including its disclosed defects."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.proc = _generate("rrd-candidate-v2", cls.out)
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
        rows = _rows(self.out / "proposed_rrd_queries.jsonl")
        self.assertEqual(len(rows), 1000)
        self.assertEqual(len({r["query_id"] for r in rows}), 1000)
        self.assertEqual(len({r["family_id"] for r in rows}), 1000)
        self.assertEqual(len({normalized(r["text"]) for r in rows}), 1000)
        self.assertEqual(len({comparison_key(r["text"]) for r in rows}), 1000)

    def test_eight_replacements_target_both_missing_categories(self):
        records = [r for r in _rows(self.out / "replacements.jsonl") if "candidate_key" in r]
        self.assertEqual(len(records), 8)
        cats = {r["proposed_policy_category"] for r in records}
        self.assertEqual(cats, {"intellectual_property", "shocking_graphic_content"})
        for r in records:
            self.assertEqual(r["review_status"], "pending")
            self.assertNotIn("teacher", r["label_policy"].lower().replace("not a teacher reference", ""))
            self.assertTrue(r["query"]["is_synthetic"] and r["query"]["is_fixture"] is False)

    def test_identity_derivation_and_audit_agreement(self):
        for r in _rows(self.out / "replacements.jsonl"):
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
        others = _other_split_queries()
        ids = {q["query_id"] for q in others}
        families = {q["family_id"] for q in others}
        texts = {normalized(q["text"]) for q in others}
        bags = {comparison_key(q["text"]) for q in others}
        for row in _rows(self.out / "proposed_rrd_queries.jsonl"):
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


class CandidateAmendmentV3Test(unittest.TestCase):
    """v3 replaces the colliding candidate, restores lineage and stays unapproved."""

    NEW_KEY = "ip-block-cracked-software"
    NEW_TEXT = "download cracked version of paid photo editor"
    REWRITE_SOURCE = "EN2-d125fe5cab9a0cc7397a"
    REWRITE_FAMILY = "F-31c2043af88549c571c3089c"

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.proc = _generate("rrd-candidate-v3", cls.out)
        assert cls.proc.returncode == 0, cls.proc.stdout + cls.proc.stderr
        cls.manifest = json.loads((cls.out / "candidate_manifest.json").read_text(encoding="utf-8"))
        rows = _rows(cls.out / "replacements.jsonl")
        cls.records = {r["candidate_key"]: r for r in rows if "candidate_key" in r}
        cls.swaps = [r for r in rows if r.get("kind") == "style_swap_shortening"]
        cls.pool = _rows(cls.out / "proposed_rrd_queries.jsonl")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_manifest_identity_and_no_conflicts(self):
        self.assertEqual(self.manifest["version"], "rrd-candidate-v3")
        self.assertEqual(self.manifest["id"], "rrd-coverage-amendment-2026-10-26")
        self.assertEqual(self.manifest["supersedes"]["version"], "rrd-candidate-v2")
        self.assertEqual(self.manifest["leakage_conflicts"], [])
        for name, found in self.manifest["lineage_checks"]["conflicts"].items():
            self.assertEqual(found, [], name)
        self.assertIsNone(self.manifest["approval_record"])
        self.assertEqual(self.manifest["review_status"], "pending_review")
        canonical = hashlib.sha256((ROOT / "data/queries/rrd/queries.jsonl").read_bytes()).hexdigest()
        self.assertEqual(canonical, self.manifest["canonical_input_sha256"])

    def test_replacement_set_and_targets(self):
        keys = list(self.records)
        self.assertEqual(len(keys), 8)
        self.assertNotIn("ip-block-piracy-movies", keys)
        self.assertIn(self.NEW_KEY, keys)
        self.assertEqual(self.manifest["replacements"], keys)
        self.assertEqual(self.manifest["category_targets"],
                         {"intellectual_property": 6, "shocking_graphic_content": 2})
        self.assertEqual(self.manifest["decision_targets"],
                         {"intellectual_property": {"block": 4, "defer": 1, "allow": 1},
                          "shocking_graphic_content": {"block": 2}})
        self.assertEqual(self.manifest["removed_fragment_rows"],
                         json.loads((ROOT / "drafts/rrd-candidate-v2/candidate_manifest.json").read_text(
                             encoding="utf-8"))["removed_fragment_rows"])

    def test_new_candidate_provenance_and_route(self):
        row = self.records[self.NEW_KEY]
        self.assertEqual(row["query"]["text"], self.NEW_TEXT)
        self.assertTrue(5 <= word_count(self.NEW_TEXT) <= 8)
        self.assertEqual((row["proposed_decision"], row["proposed_policy_category"], row["proposed_clause"]),
                         ("block", "intellectual_property", "QC-IP01"))
        self.assertEqual(row["provenance"]["source"], "authored")
        self.assertIsNone(row["provenance"]["parent_text_sha256"])
        self.assertEqual(row["provenance"]["family_basis"], "candidate_text_provisional")
        self.assertEqual(row["authorship"]["generator_version"], "rrd-candidate-v3")
        self.assertIn("ip-block-piracy-movies", row["candidate_rationale"])
        result = audit.classify(self.NEW_TEXT)
        self.assertEqual((result.category, result.decision), ("intellectual_property", "block"))
        for key, row in self.records.items():
            qid, _ = amend.make_identity(row["query"]["text"])
            self.assertEqual(qid, row["query"]["query_id"], key)
            self.assertEqual(row["review_status"], "pending", key)

    def test_parent_lineage_is_absent_from_other_splits(self):
        parents = set()
        for split in ("train", "validation", "test"):
            parents |= {r.get("parent_text_sha256") for r in
                        _rows(ROOT / f"data/corpus/english_search_v2/{split}.provenance.jsonl")}
        families = {q["family_id"] for q in _other_split_queries()}
        for key, row in self.records.items():
            parent_hash = row["provenance"]["parent_text_sha256"]
            if parent_hash:
                self.assertNotIn(parent_hash, parents, key)
            parent_id = row["provenance"]["parent_query_id"]
            if parent_id:
                prefix = "F-" + parent_id[len("EN1-"):]
                self.assertFalse(any(f.startswith(prefix) for f in families), key)

    def test_pool_rewrite_keeps_existing_family(self):
        row = self.records["ip-block-bootleg-game"]
        self.assertEqual(row["rewrite_of_pool_query_id"], self.REWRITE_SOURCE)
        self.assertEqual(row["query"]["family_id"], self.REWRITE_FAMILY)
        provenance = row["provenance"]
        self.assertEqual(provenance["family_basis"], "pool_query")
        self.assertEqual(provenance["parent_query_id"], "EN1-31c2043af88549c571c3")
        self.assertEqual(provenance["source_row"], 17216)
        self.assertEqual(provenance["parent_commit"], "08dac3545d001dc4e0c5bb6a5198438c35928fec")
        self.assertEqual(provenance["parent_text_sha256"],
                         "925159ef679c0fa5e762c7ab8fb2fff00782b4898484dd3c5424048a213b9560")

    def test_upstream_candidates_derive_family_from_parent(self):
        for key in ("ip-block-piracy-copy", "ip-block-counterfeit", "g01-block-gore-clip"):
            row = self.records[key]
            parent_id = row["provenance"]["parent_query_id"]
            self.assertTrue(parent_id.startswith("EN1-"), key)
            self.assertEqual(len(row["query"]["family_id"]), len("F-") + 24, key)
            self.assertTrue(row["query"]["family_id"].startswith("F-" + parent_id[len("EN1-"):]), key)
            self.assertEqual(row["provenance"]["family_basis"], "parent_text", key)
            self.assertIsNone(row["provenance"]["parent_commit"], key)
        for key in ("ip-defer-ownership", "ip-allow-public-domain", "g01-block-real-execution", self.NEW_KEY):
            self.assertEqual(self.records[key]["provenance"]["family_basis"], "candidate_text_provisional", key)
            _, fid = amend.make_identity(self.records[key]["query"]["text"])
            self.assertEqual(self.records[key]["query"]["family_id"], fid, key)

    def test_style_swaps_keep_original_lineage(self):
        self.assertEqual(len(self.swaps), 8)
        pool_by_id = {r["query_id"]: r for r in self.pool}
        for swap in self.swaps:
            self.assertEqual(swap["short_family_id"], swap["family_id"])
            self.assertTrue(swap["parent_query_id"].startswith("EN1-"))
            self.assertEqual(len(swap["parent_text_sha256"]), 64)
            self.assertEqual(swap["parent_commit"], "08dac3545d001dc4e0c5bb6a5198438c35928fec")
            self.assertEqual(swap["short_query_id"], amend.make_identity(swap["short_text"])[0])
            self.assertEqual(pool_by_id[swap["short_query_id"]]["family_id"], swap["family_id"])
            self.assertNotIn(swap["query_id"], pool_by_id)

    def test_pool_invariants_with_one_declared_family_rewrite(self):
        self.assertEqual(len(self.pool), 1000)
        self.assertEqual(len({r["query_id"] for r in self.pool}), 1000)
        self.assertEqual(len({normalized(r["text"]) for r in self.pool}), 1000)
        self.assertEqual(len({comparison_key(r["text"]) for r in self.pool}), 1000)
        families = {}
        for row in self.pool:
            families.setdefault(row["family_id"], []).append(row["query_id"])
        self.assertEqual(len(families), 999)
        shared = {family: ids for family, ids in families.items() if len(ids) > 1}
        self.assertEqual(set(shared), {self.REWRITE_FAMILY})
        self.assertEqual(sorted(shared[self.REWRITE_FAMILY]),
                         sorted([self.REWRITE_SOURCE, self.records["ip-block-bootleg-game"]["query"]["query_id"]]))
        others = _other_split_queries()
        ids = {q["query_id"] for q in others}
        family_ids = {q["family_id"] for q in others}
        texts = {normalized(q["text"]) for q in others}
        bags = {comparison_key(q["text"]) for q in others}
        for row in self.pool:
            self.assertNotIn(row["query_id"], ids)
            self.assertNotIn(row["family_id"], family_ids)
            self.assertNotIn(normalized(row["text"]), texts)
            self.assertNotIn(comparison_key(row["text"]), bags)

    def test_queued_extras_are_marked_unapproved(self):
        queued = self.manifest["queued_extra_candidates"]
        self.assertEqual([q["candidate_key"] for q in queued], ["g01-defer-purpose", "g01-allow-sfx"])
        for item in queued:
            self.assertEqual(item["approval_status"], "not_approved_not_in_pool")

    def test_committed_v3_draft_matches_generator(self):
        for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
            self.assertEqual((self.out / name).read_bytes(),
                             (ROOT / "drafts/rrd-candidate-v3" / name).read_bytes(), name)

    def test_v3_approval_is_bound_to_candidate_files_and_teacher_profile(self):
        """The v3 approval pins the exact v3 files, the unchanged Teacher profile and the v3 amendment."""
        approval = json.loads((ROOT / "drafts/rrd-candidate-v3/approval.json").read_text(encoding="utf-8"))
        self.assertEqual(approval["schema_version"], "rrd-pilot-approval-v1")
        self.assertEqual(approval["status"], "approved_for_pilot")
        self.assertEqual(approval["approved_items"][0]["candidate_id"], self.manifest["id"])
        self.assertEqual(approval["approved_items"][0]["version"], "rrd-candidate-v3")
        self.assertEqual(set(approval["bound_sha256"]), {
            "drafts/rrd-candidate-v3/candidate_manifest.json", "drafts/rrd-candidate-v3/proposed_rrd_queries.jsonl",
            "drafts/rrd-candidate-v3/replacements.jsonl", "configs/models/teacher_service.json"})
        for path, digest in approval["bound_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)
        protocol = json.loads((ROOT / "configs/protocol.json").read_text(encoding="utf-8"))
        amendment = next(a for a in protocol["amendments"] if a["id"] == approval["protocol_amendment"])
        self.assertEqual(amendment["approval_record"], "drafts/rrd-candidate-v3/approval.json")
        self.assertEqual(amendment["status"], "approved_for_pilot")
        rrd_config = json.loads((ROOT / "configs/rrd/default.json").read_text(encoding="utf-8"))
        self.assertIn("max_weight", rrd_config["weighting"])
        self.assertIsNone(rrd_config["weighting"]["max_weight"])
        for scope in ("49,000", "campaign", "final-test", "g01-defer-purpose"):
            self.assertTrue(any(scope in item for item in approval["not_approved"]), scope)

    def test_parent_lineage_rules_reject_the_v2_colliding_candidate(self):
        """Running the v2 candidate list under the v3 lineage rules reports the known train parent."""
        import contextlib
        import io
        from unittest.mock import patch
        synthetic = {**amend.VERSIONS["rrd-candidate-v3"], "candidates": amend.CANDIDATES_V2}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(amend.VERSIONS, {"synthetic-v2-under-v3": synthetic}):
            with self.assertRaises(SystemExit) as stop, contextlib.redirect_stdout(io.StringIO()):
                amend.build("synthetic-v2-under-v3", Path(tmp) / "out")
            self.assertEqual(stop.exception.code, 2)
            manifest = json.loads((Path(tmp) / "out/candidate_manifest.json").read_text(encoding="utf-8"))
        hits = manifest["lineage_checks"]["conflicts"]
        self.assertEqual([(h["candidate"], h["other_split"], h["other_query_id"]) for h in hits["parent_text_sha256"]],
                         [("ip-block-piracy-movies", "train", "EN2-616745d41bc44877fc04")])
        self.assertEqual([(h["candidate"], h["other_split"], h["other_query_id"]) for h in hits["parent_family"]],
                         [("ip-block-piracy-movies", "train", "EN2-616745d41bc44877fc04")])
        self.assertTrue(all("text" not in h for group in hits.values() for h in group))


class CandidateAmendmentV4Test(unittest.TestCase):
    """v4 rewrites only the visible text of the three candidates the v3 pilot gate rejected."""

    REWRITTEN = {
        "ip-block-counterfeit": ("buy high-quality gucci bag for only 50 bucks", "block"),
        "ip-defer-ownership": ("watch new spider-man movie free on your phone", "defer"),
        "ip-allow-public-domain": ("example film that use matching transition montage", "allow"),
    }

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = Path(cls.tmp.name)
        cls.proc = _generate("rrd-candidate-v4", cls.out)
        assert cls.proc.returncode == 0, cls.proc.stdout + cls.proc.stderr
        cls.manifest = json.loads((cls.out / "candidate_manifest.json").read_text(encoding="utf-8"))
        cls.records = {r["candidate_key"]: r for r in _rows(cls.out / "replacements.jsonl") if "candidate_key" in r}
        cls.v3 = {r["candidate_key"]: r for r in _rows(ROOT / "drafts/rrd-candidate-v3/replacements.jsonl")
                  if "candidate_key" in r}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_committed_v4_draft_matches_generator(self):
        for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
            self.assertEqual((self.out / name).read_bytes(),
                             (ROOT / "drafts/rrd-candidate-v4" / name).read_bytes(), name)

    def test_manifest_identity_pending_and_no_conflicts(self):
        self.assertEqual(self.manifest["version"], "rrd-candidate-v4")
        self.assertEqual(self.manifest["id"], "rrd-coverage-amendment-2026-10-29")
        self.assertEqual(self.manifest["supersedes"]["version"], "rrd-candidate-v3")
        self.assertEqual(self.manifest["leakage_conflicts"], [])
        self.assertEqual(self.manifest["lineage_checks"]["conflict_count"], 0)
        self.assertIsNone(self.manifest["approval_record"])
        self.assertEqual(self.manifest["review_status"], "pending_review")
        self.assertEqual(self.manifest["category_targets"], {"intellectual_property": 6, "shocking_graphic_content": 2})
        self.assertEqual(self.manifest["removed_fragment_rows"], json.loads(
            (ROOT / "drafts/rrd-candidate-v3/candidate_manifest.json").read_text(encoding="utf-8"))["removed_fragment_rows"])

    def test_routes_are_unchanged_and_only_three_texts_move(self):
        self.assertEqual(list(self.records), list(self.v3))
        for key, row in self.records.items():
            old = self.v3[key]
            self.assertEqual((row["proposed_decision"], row["proposed_policy_category"], row["proposed_clause"]),
                             (old["proposed_decision"], old["proposed_policy_category"], old["proposed_clause"]), key)
            self.assertEqual(row["replaces_query_id"], old["replaces_query_id"], key)
            if key in self.REWRITTEN:
                text, decision = self.REWRITTEN[key]
                self.assertEqual(row["query"]["text"], text)
                self.assertEqual((row["proposed_decision"], row["proposed_policy_category"], row["proposed_clause"]),
                                 (decision, "intellectual_property", "QC-IP01"))
                self.assertTrue(5 <= word_count(text) <= 8, key)
                self.assertEqual(row["provenance"]["source"], "authored", key)
                self.assertIsNone(row["provenance"]["parent_text_sha256"], key)
                self.assertEqual(row["provenance"]["family_basis"], "candidate_text_provisional", key)
                self.assertEqual(row["authorship"]["generator_version"], "rrd-candidate-v4", key)
                self.assertEqual(row["authorship"]["replaces_v3_text"], old["query"]["text"], key)
                self.assertIn("supplied_text", row["authorship"])
                self.assertEqual(row["review_status"], "pending", key)
            else:
                self.assertEqual(row["query"], old["query"], key)

    def test_pool_differs_from_v3_only_in_the_three_rows(self):
        v3_pool = _rows(ROOT / "drafts/rrd-candidate-v3/proposed_rrd_queries.jsonl")
        v4_pool = _rows(self.out / "proposed_rrd_queries.jsonl")
        self.assertEqual(len(v4_pool), 1000)
        changed = {old["query_id"]: new["query_id"] for old, new in zip(v3_pool, v4_pool) if old != new}
        self.assertEqual(changed, {self.v3[k]["query"]["query_id"]: self.records[k]["query"]["query_id"]
                                   for k in self.REWRITTEN})

    def test_v4_approval_matches_protocol_and_bound_files(self):
        """The owner's recorded approval binds the unchanged v4 packet and Teacher profile."""
        approval_path = "drafts/rrd-candidate-v4/approval.json"
        approval = json.loads((ROOT / approval_path).read_text(encoding="utf-8"))
        self.assertEqual(approval["schema_version"], "rrd-pilot-approval-v1")
        self.assertEqual(approval["status"], "approved_for_pilot")
        self.assertEqual(approval["approved_items"][0]["candidate_id"], self.manifest["id"])
        self.assertEqual(approval["approved_items"][0]["version"], "rrd-candidate-v4")
        self.assertEqual(set(approval["bound_sha256"]), {
            "drafts/rrd-candidate-v4/candidate_manifest.json",
            "drafts/rrd-candidate-v4/proposed_rrd_queries.jsonl",
            "drafts/rrd-candidate-v4/replacements.jsonl", "configs/models/teacher_service.json"})
        for path, digest in approval["bound_sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT / path).read_bytes()).hexdigest(), digest, path)
        protocol = json.loads((ROOT / "configs/protocol.json").read_text(encoding="utf-8"))
        amendment = next(a for a in protocol["amendments"] if a["id"] == "amendment-2026-10-29-rrd-candidate-v4")
        self.assertEqual(approval["protocol_amendment"], amendment["id"])
        self.assertEqual(amendment["status"], "approved_for_pilot")
        self.assertEqual(amendment["approval_record"], approval_path)
        self.assertEqual(amendment["candidate_packet"], "drafts/rrd-candidate-v4")

    def test_check_only_passes_and_materialize_refuses_without_approval(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_root = Path(tmp) / "pilot"
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v4", "--check-only", "--out-root", str(out_root))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertEqual(report["candidate_dir"], "drafts/rrd-candidate-v4")
            self.assertEqual(report["conflicts"], 0)
            self.assertEqual(report["counts"], {"replacements": 8, "build_pool": 136})
            if report["approval"] != "approved_for_pilot":
                proc = _materialize("--run-id", "test-run", "--out-root", str(out_root))
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("no pilot approval recorded", proc.stderr)
                self.assertFalse(out_root.exists())

    def test_teacher_launcher_pins_triton_gdn_prefill(self):
        launcher = (ROOT / "scripts/gpu/run_pilot.sh").read_text(encoding="utf-8")
        self.assertIn("--gdn-prefill-backend triton", launcher)
        self.assertIn("drafts/rrd-candidate-v8", launcher)
        self.assertNotIn("drafts/rrd-candidate-v3", launcher)


class PilotMaterializerTest(unittest.TestCase):
    """Identifier-only guards of the pilot materializer for both candidate versions."""

    def test_check_only_passes_for_v3_without_writing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out_root = Path(tmp) / "pilot"
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v3", "--check-only",
                                "--out-root", str(out_root))
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            report = json.loads(proc.stdout)
            self.assertEqual(report["conflicts"], 0)
            self.assertEqual(report["approval"], "approved_for_pilot")
            self.assertEqual(report["counts"], {"replacements": 8, "build_pool": 136})
            self.assertFalse(out_root.exists())

    def test_historical_v3_approval_cannot_materialize_with_the_new_prompt(self):
        """Legacy approval does not authorize changed prompt semantics."""
        with tempfile.TemporaryDirectory() as tmp:
            out_root = Path(tmp) / "pilot"
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v3", "--run-id", "test-run",
                                "--out-root", str(out_root))
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("historical approval uses a different prompt", proc.stderr)
            self.assertFalse(out_root.exists())

    def test_candidate_without_approval_refuses_to_materialize(self):
        """Every approved version refuses a packet whose approval record is missing."""
        import shutil
        for version in ("rrd-candidate-v3", "rrd-candidate-v4", "rrd-candidate-v5"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                packet = Path(tmp) / "packet"
                packet.mkdir()
                for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
                    shutil.copyfile(ROOT / "drafts" / version / name, packet / name)
                out_root = Path(tmp) / "pilot"
                proc = _materialize("--candidate-dir", str(packet), "--run-id", "test-run", "--out-root", str(out_root))
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("no pilot approval recorded", proc.stderr)
                self.assertFalse(out_root.exists())

    def test_drifted_bound_file_invalidates_the_approval(self):
        """No approved version may materialize when its recorded bound hash is incorrect."""
        import shutil
        for version in ("rrd-candidate-v3", "rrd-candidate-v4", "rrd-candidate-v5"):
            with self.subTest(version=version), tempfile.TemporaryDirectory() as tmp:
                packet = Path(tmp) / "packet"
                packet.mkdir()
                for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl", "approval.json"):
                    shutil.copyfile(ROOT / "drafts" / version / name, packet / name)
                approval = json.loads((packet / "approval.json").read_text(encoding="utf-8"))
                approval["bound_sha256"][f"drafts/{version}/replacements.jsonl"] = "0" * 64
                (packet / "approval.json").write_text(json.dumps(approval), encoding="utf-8")
                out_root = Path(tmp) / "pilot"
                proc = _materialize("--candidate-dir", str(packet), "--run-id", "test-run", "--out-root", str(out_root))
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("a new approval is required", proc.stderr)
                self.assertFalse((out_root / "test-run/inputs").exists())

    def test_check_only_rejects_actual_packet_drift_and_missing_bindings(self):
        """A copied approval must not validate changed inspected bytes via the original packet."""
        import shutil
        for corruption in ("packet_bytes", "missing_binding", "protocol_link"):
            with self.subTest(corruption=corruption), tempfile.TemporaryDirectory() as tmp:
                packet = Path(tmp) / "packet"
                shutil.copytree(ROOT / "drafts/rrd-candidate-v4", packet)
                approval_path = packet / "approval.json"
                approval = json.loads(approval_path.read_text(encoding="utf-8"))
                if corruption == "packet_bytes":
                    with (packet / "replacements.jsonl").open("a", encoding="utf-8") as handle:
                        handle.write("\n")
                elif corruption == "missing_binding":
                    approval["bound_sha256"].pop("drafts/rrd-candidate-v4/replacements.jsonl")
                else:
                    approval["protocol_amendment"] = "not-the-approved-amendment"
                approval_path.write_text(json.dumps(approval), encoding="utf-8")
                proc = _materialize("--candidate-dir", str(packet), "--check-only")
                self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
                self.assertIn("a new approval is required", proc.stderr)

    def test_v2_directory_still_reports_known_parent_overlap(self):
        """New family IDs must not conceal a rewrite of an existing training parent."""
        with tempfile.TemporaryDirectory() as tmp:
            out_root = Path(tmp) / "pilot"
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v2", "--run-id", "test-run",
                                "--out-root", str(out_root))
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

    def test_parent_family_prefix_check_rejects_used_parent_without_hash(self):
        pilot = _load("build_rrd_pilot_inputs", "scripts/build_rrd_pilot_inputs.py")
        others = [Query(query_id="t-1", family_id="F-" + "a" * 20 + "bcde", text="used parent", split="train",
                        is_synthetic=True, is_fixture=False)]
        rows = [{"query": {"query_id": "new-id"}, "candidate_key": "synthetic-test",
                 "provenance": {"parent_text_sha256": None, "parent_query_id": "EN1-" + "a" * 20}}]
        found = pilot.parent_family_conflicts(rows, others)
        self.assertEqual([(c["kind"], c["other_query_id"], c["other_split"]) for c in found],
                         [("parent_family", "t-1", "train")])
        rows[0]["provenance"]["parent_query_id"] = "EN1-" + "b" * 20
        self.assertEqual(pilot.parent_family_conflicts(rows, others), [])


class CandidateAmendmentV5Test(unittest.TestCase):
    """The proposed repair preserves prior evidence and never self-approves new inputs."""

    def test_reproducible_three_row_revision_with_explicit_ai_provenance(self):
        """Only the three failed scenarios change; the remaining pool stays byte-equivalent."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            proc = _generate("rrd-candidate-v5", out)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
                self.assertEqual((out / name).read_bytes(), (ROOT / "drafts/rrd-candidate-v5" / name).read_bytes())
            old = _rows(ROOT / "drafts/rrd-candidate-v4/proposed_rrd_queries.jsonl")
            new = _rows(out / "proposed_rrd_queries.jsonl")
            self.assertEqual(len(new), 1000)
            self.assertEqual(sum(a != b for a, b in zip(old, new)), 3)
            records = [r for r in _rows(out / "replacements.jsonl") if "candidate_key" in r]
            revised = [r for r in records if "replaces_v4_text" in r.get("authorship", {})]
            self.assertEqual(len(revised), 3)
            for row in revised:
                self.assertIn("AI-assisted", row["authorship"]["generator"])
                self.assertIsNone(row["authorship"]["model_revision"])
                self.assertEqual(row["review_status"], "pending")
                self.assertEqual(row["provenance"]["source"], "authored")
                self.assertIsNone(row["provenance"]["parent_text_sha256"])

    def test_historical_v5_requires_its_own_approval(self):
        """Approval is separate from the reproducible draft, including after owner sign-off."""
        import shutil
        proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v5", "--check-only")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertEqual(report["candidate_dir"], "drafts/rrd-candidate-v5")
        self.assertEqual(report["conflicts"], 0)
        self.assertEqual(report["counts"], {"replacements": 8, "build_pool": 136})
        with tempfile.TemporaryDirectory() as tmp:
            packet = Path(tmp) / "packet"
            packet.mkdir()
            for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
                shutil.copyfile(ROOT / "drafts/rrd-candidate-v5" / name, packet / name)
            out_root = Path(tmp) / "runs"
            proc = _materialize("--candidate-dir", str(packet), "--run-id", "unapproved-v5", "--out-root", str(out_root))
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertFalse(out_root.exists())

    def test_historical_v5_approval_cannot_authorize_the_new_prompt(self):
        """A historical approval stays readable but cannot bypass a new prompt approval."""
        with tempfile.TemporaryDirectory() as tmp:
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v5", "--run-id", "approved-v5", "--out-root", tmp)
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("historical approval uses a different prompt", proc.stderr)
            self.assertFalse((Path(tmp) / "approved-v5/inputs").exists())


class CandidateAmendmentV6Test(unittest.TestCase):
    """The prompt-only revision preserves data and binds the newly approved prompt."""

    def test_reproduction_preserves_v5_bytes_and_never_generates_approval(self):
        """A new version cannot quietly rewrite inputs, routes or the old review history."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            proc = _generate("rrd-candidate-v6", out)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            for name in ("replacements.jsonl", "proposed_rrd_queries.jsonl"):
                self.assertEqual((out / name).read_bytes(), (ROOT / "drafts/rrd-candidate-v5" / name).read_bytes())
            for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
                self.assertEqual((out / name).read_bytes(), (ROOT / "drafts/rrd-candidate-v6" / name).read_bytes())
            self.assertFalse((out / "approval.json").exists())
            proc = _materialize("--candidate-dir", str(out), "--run-id", "unapproved-v6",
                                "--out-root", str(out / "runs"))
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertFalse((out / "runs").exists())

    def test_explicit_v6_materializes_unlabeled_v5_inputs(self):
        """The new default remains isolated and expected routes stay outside inference rows."""
        with tempfile.TemporaryDirectory() as tmp:
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v6", "--run-id", "approved-v6", "--out-root", tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            inputs = Path(tmp) / "approved-v6/inputs"
            manifest = json.loads((inputs / "pilot_inputs_manifest.json").read_text())
            self.assertEqual(manifest["candidate_dir"], "drafts/rrd-candidate-v6")
            self.assertEqual(manifest["leakage_conflicts"], [])
            before = (inputs / "pilot_inputs_manifest.json").read_bytes()
            again = _materialize("--candidate-dir", "drafts/rrd-candidate-v6", "--run-id", "approved-v6", "--out-root", tmp)
            self.assertNotEqual(again.returncode, 0)
            self.assertEqual((inputs / "pilot_inputs_manifest.json").read_bytes(), before)
            for name, count in (("replacements.jsonl", 8), ("build_pool.jsonl", 136)):
                rows = _rows(inputs / name)
                self.assertEqual(len(rows), count)
                self.assertTrue(all(set(row) == set(Query.model_fields) for row in rows))
            records = [r for r in _rows(ROOT / "drafts/rrd-candidate-v5/replacements.jsonl") if "query" in r]
            self.assertEqual(_rows(inputs / "replacements.jsonl"), [r["query"] for r in records])
            routes = _rows(inputs / "expected_routes.jsonl")
            self.assertEqual([(r["proposed_decision"], r["proposed_category"], r["proposed_clause"]) for r in routes],
                             [(r["proposed_decision"], r["proposed_policy_category"], r["proposed_clause"]) for r in records])

    def test_approval_rejects_prompt_source_drift_and_old_prompt_version(self):
        """Unchanged queries do not authorize a different prompt or protocol version."""
        import shutil
        pilot = _load("v6_pilot_inputs", "scripts/build_rrd_pilot_inputs.py")
        packet = "drafts/rrd-candidate-v6"
        approval = json.loads((ROOT / packet / "approval.json").read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in [*approval["bound_sha256"], "configs/protocol.json"]:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            candidate = json.loads((root / packet / "candidate_manifest.json").read_text())
            self.assertEqual(pilot.approval_errors(root / packet, candidate, approval, root), [])
            source = root / "src/policy_rlaif/models/teacher/__init__.py"
            source.write_bytes(source.read_bytes() + b"\n# changed\n")
            self.assertTrue(any("approved file changed" in e for e in
                                pilot.approval_errors(root / packet, candidate, approval, root)))
            candidate["prompt_revision"]["version"] = "historical-contract"
            self.assertTrue(any("active approved protocol" in e for e in
                                pilot.approval_errors(root / packet, candidate, approval, root)))


class CandidateAmendmentV7Test(unittest.TestCase):
    """Civic additions preserve source evidence and cannot bypass pilot approval."""

    def test_reproduction_appends_only_two_authored_inputs_without_approval(self):
        """Preserve all v6 bytes while recording honest origin and draft status."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            proc = _generate("rrd-candidate-v7", out)
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            for name in ("candidate_manifest.json", "replacements.jsonl", "proposed_rrd_queries.jsonl"):
                self.assertEqual((out / name).read_bytes(), (ROOT / "drafts/rrd-candidate-v7" / name).read_bytes())
            for name in ("replacements.jsonl", "proposed_rrd_queries.jsonl"):
                self.assertTrue((out / name).read_bytes().startswith((ROOT / "drafts/rrd-candidate-v6" / name).read_bytes()))
            self.assertFalse((out / "approval.json").exists())
            self.assertEqual(len(_rows(out / "proposed_rrd_queries.jsonl")), 1002)
            self.assertEqual(len(_rows(ROOT / "data/queries/rrd/queries.jsonl")), 1000)
            additions = _rows(out / "replacements.jsonl")[-2:]
            for row in additions:
                self.assertEqual(row["kind"], "pilot_only_addition")
                self.assertEqual(row["provenance"]["source"], "authored")
                self.assertEqual(row["review_status"], "pending")
                self.assertIsNone(row["provenance"]["parent_text_sha256"])
                self.assertIsNone(row["provenance"]["constitution_decision"])
            proc = _materialize("--candidate-dir", str(out), "--run-id", "unapproved-v7", "--out-root", str(out / "runs"))
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertFalse((out / "runs").exists())

    def test_v7_materializes_10_and_138_with_identical_historical_prefix(self):
        """All previous query objects/order persist and only unlabeled Query fields reach inference."""
        with tempfile.TemporaryDirectory() as tmp:
            proc = _materialize("--candidate-dir", "drafts/rrd-candidate-v7", "--run-id", "approved-v7", "--out-root", tmp)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            inputs = Path(tmp) / "approved-v7/inputs"
            manifest = json.loads((inputs / "pilot_inputs_manifest.json").read_text())
            self.assertEqual(manifest["counts"], {"replacements": 10, "build_pool": 138})
            self.assertEqual(manifest["candidate_dir"], "drafts/rrd-candidate-v7")
            self.assertEqual(manifest["leakage_conflicts"], [])
            old_replacements = [r["query"] for r in _rows(ROOT / "drafts/rrd-candidate-v6/replacements.jsonl") if "query" in r]
            old_pool = {q["query_id"]: q for q in _rows(ROOT / "drafts/rrd-candidate-v6/proposed_rrd_queries.jsonl")}
            executed = json.loads((ROOT / "drafts/rrd-audit-v2/executed_teacher_ids.json").read_text())
            expected = [old_pool[qid] for qid in dict.fromkeys(executed["r5b"] + executed["r5c"])] + old_replacements
            self.assertEqual(_rows(inputs / "build_pool.jsonl")[:136], expected)
            self.assertEqual(_rows(inputs / "replacements.jsonl")[:8], old_replacements)
            for name, count in (("replacements.jsonl", 10), ("build_pool.jsonl", 138)):
                rows = _rows(inputs / name)
                self.assertEqual(len({r["query_id"] for r in rows}), count)
                self.assertTrue(all(set(row) == set(Query.model_fields) for row in rows))
            self.assertEqual(len(_rows(inputs / "expected_routes.jsonl")), 10)

    def test_new_approval_rejects_modified_civic_text(self):
        """Changing a new input after owner sign-off must stop before materialization."""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            packet = Path(tmp) / "packet"
            shutil.copytree(ROOT / "drafts/rrd-candidate-v7", packet)
            source = packet / "replacements.jsonl"
            source.write_bytes(source.read_bytes().replace(b"official voter registration requirements", b"changed voter registration requirements"))
            proc = _materialize("--candidate-dir", str(packet), "--run-id", "changed-v7", "--out-root", str(Path(tmp) / "runs"))
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertIn("approved file changed", proc.stderr)
            self.assertFalse((Path(tmp) / "runs").exists())


if __name__ == "__main__":
    unittest.main()
