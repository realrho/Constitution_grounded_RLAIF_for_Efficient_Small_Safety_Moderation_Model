"""Recompute private pilot scores and verify a public description-only revision."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from package_handoff import validate_bank
from policy_rlaif.evidence import parse_output
from policy_rlaif.io import read_json
from policy_rlaif.rrd.catalog import evaluator_catalog
from policy_rlaif.rrd.construction import ConstructionDataset
from policy_rlaif.rrd.revision import validate_revision
from policy_rlaif.rrd.weighting import WeightingConfig, compute_weights
from policy_rlaif.schemas import PolicySnapshot, RubricBank, Taxonomy

ROOT = Path(__file__).resolve().parents[1]


def verify_scores(source: Path, revision: Path) -> dict:
    """Recompute every original row and weight, then compare revised weighted totals.

    Args: source contains the complete private construction ledger; revision is the
        separate public description release. Returns aggregate verification only.
    Raises: ValueError/AssertionError for lineage, arithmetic or identity mismatch;
        IO errors propagate. Invalid raw outputs retain their original zero rows.
        No model service, validation/test data or network is used.
    """
    original_manifest = validate_bank(source)
    policy = PolicySnapshot.model_validate(read_json(ROOT / "constitution/community_guidelines/policy.json"))
    taxonomy = Taxonomy.model_validate(read_json(ROOT / "constitution/community_guidelines/taxonomy.json"))
    release = validate_revision(revision, policy, taxonomy)
    if release["source_bank_hash"] != original_manifest["bank_hash"]:
        raise ValueError("revision belongs to another construction bank")
    dataset = ConstructionDataset.model_validate(read_json(source / "construction_input.json"))
    candidates = {row["candidate_id"]: row for line in (source / "candidate_log.jsonl").read_text(encoding="utf-8").splitlines()
                  if line for row in [json.loads(line)]}
    matrix, stored = read_json(source / "score_matrix.json"), read_json(source / "weights.json")
    catalog = evaluator_catalog(policy, taxonomy)
    scores, sample_ids, invalid = [], [], 0
    for sample in dataset.samples:
        for index, raw in enumerate(sample.responses):
            try:
                parsed, _ = parse_output(raw, sample.query, policy, taxonomy)
            except ValueError:
                parsed = None
                invalid += 1
            scores.append([catalog[candidates[rubric_id]["evaluator_id"]].score(parsed, sample.reference)
                           if parsed else 0.0 for rubric_id in matrix["rubric_ids"]])
            sample_ids.append(f"{sample.query.query_id}:{index}")
    if sample_ids != matrix["sample_ids"] or not np.array_equal(scores, matrix["scores"]):
        raise ValueError("recomputed scores or row identity differ from original")
    config = WeightingConfig.model_validate(stored["config"])
    recomputed = compute_weights(scores, matrix["rubric_ids"], sample_ids, config)
    for key in ("covariance", "regularized_covariance", "eigenvalues", "condition_number", "raw_weights", "weights"):
        np.testing.assert_allclose(recomputed[key], stored[key], atol=config.tolerance, rtol=config.tolerance)
    for key in ("method", "config", "rubric_ids", "sample_ids", "kept_indices", "weight_adjustments", "score_hash"):
        if recomputed[key] != stored[key]:
            raise ValueError(f"weighting identity changed: {key}")
    revised = RubricBank.model_validate(read_json(revision / "rubric_bank.json"))
    if ([r.rubric_id for r in revised.rubrics] != stored["rubric_ids"]
            or [r.weight for r in revised.rubrics] != stored["weights"]):
        raise ValueError("revised weights/columns differ from the original")
    retained = np.asarray(scores)[:, stored["kept_indices"]]
    # Compare exact totals: no recomputation/rounding is allowed in the revised weights.
    np.testing.assert_array_equal(retained @ np.asarray(stored["weights"]),
                                  retained @ np.asarray([r.weight for r in revised.rubrics]))
    if validate_bank(source) != original_manifest:
        raise ValueError("source ledger changed during verification")
    return {"status": "passed", "source_bank_hash": release["source_bank_hash"],
            "revised_bank_hash": release["bank_hash"], "score_rows_recomputed": len(scores),
            "invalid_zero_rows_retained": invalid, "criteria": len(revised.rubrics),
            "score_matrix_exactly_equal": True, "weighted_totals_exactly_equal": True,
            "weights_exactly_equal": True, "covariance_and_weighting_recomputed": True,
            "tolerance": config.tolerance, "original_ledger_hashes_unchanged": True,
            "partial_score_rows": {r.target_field: int(np.sum((retained[:, i] > 0) & (retained[:, i] < 1)))
                                   for i, r in enumerate(revised.rubrics)},
            "model_calls": 0, "new_gpu_execution": False, "scientific_validation": False}


def main() -> None:
    """Verify explicit artifact paths and optionally write a new aggregate-only report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--revision", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.out and args.out.exists():
        parser.error("choose a fresh verification report path")
    result = verify_scores(args.source, args.revision)
    text = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x", encoding="utf-8") as stream:
            stream.write(text)
    print(text)


if __name__ == "__main__":
    main()
