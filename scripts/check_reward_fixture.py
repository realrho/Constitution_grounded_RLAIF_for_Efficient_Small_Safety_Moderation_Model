"""Validate the documented rubric files and score synthetic outputs without model calls."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from policy_rlaif.io import read_json, read_jsonl, write_json
from policy_rlaif.constitution import FileConstitutionProvider, TextContextRenderer
from policy_rlaif.rewards import FrozenRubricProvider, ReferenceReward
from policy_rlaif.schemas import AIReference, ExperimentConfig, Query, Taxonomy, digest, utc_now, validate_output
from policy_rlaif.models.teacher import PROMPT_VERSION, teacher_prompt
from policy_rlaif.training.groups import advantages

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "tests/fixtures/reward_walkthrough"


def run_example(directory: Path = EXAMPLE, *, out: Path | None = None) -> dict:
    """Check the fixture bank, render a Teacher prompt, and verify known reward values.

    Args:
        directory: Folder containing the documented manual fixture and synthetic cases.
        out: Optional directory for generated prompt, mock reference, and score report.
    Returns:
        A JSON-compatible report containing component scores and CPU advantages.
    Raises:
        ValueError for provenance, schema, identity, or expected-score mismatches;
        filesystem and JSON decoding errors propagate. No Teacher or trainer is called.
    """
    policy_dir = ROOT / "constitution/community_guidelines/research_v1"
    taxonomy = Taxonomy.model_validate(read_json(policy_dir / "taxonomy.json"))
    policy = FileConstitutionProvider().load(policy_dir / "policy.json", taxonomy)
    bank = FrozenRubricProvider().load(directory / "rubric_bank.json", policy, taxonomy)
    query = Query.model_validate(read_json(directory / "query.json"))
    config = ExperimentConfig.model_validate(read_json(directory / "reward_config.json"))
    if bank.rubric_source != "manual" or not bank.is_fixture or not query.is_synthetic or query.split != "rubric":
        raise ValueError("This walkthrough requires a manual fixture bank and synthetic rubric-split query")
    if config.backend != "mock" or config.rubric_source_required != "manual":
        raise ValueError("This walkthrough requires mock execution and manual rubric provenance")

    # The example supplies clause IDs explicitly; this is not a retrieval algorithm.
    clause_ids = [clause.clause_id for clause in policy.clauses if clause.clause_id.startswith("RP-BASE-")]
    clause_ids.append("RP-G03")
    context = TextContextRenderer(taxonomy).render(
        policy, clause_ids, {"adapter": "manual-walkthrough-v1", "expanded": False})
    output = validate_output(read_json(directory / "reference_output.json"), query, policy, taxonomy)
    reference = AIReference(
        query=query, context=context, output=output,
        policy_version=policy.version, policy_hash=policy.content_hash,
        rubric_version=bank.version, rubric_hash=bank.content_hash, taxonomy_hash=digest(taxonomy),
        teacher_model="manual-reference-example-no-model-called", teacher_revision="example-v1",
        prompt_version=PROMPT_VERSION, seed=config.seed, attempts=[], generated_at=utc_now(),
        dataset_hash=digest([query.model_dump()]), is_mock=True)
    prompt = teacher_prompt(query, context, bank)
    saved_prompt = (directory / "teacher_reference_prompt.txt").read_text(encoding="utf-8")
    if prompt != saved_prompt:
        raise ValueError("Saved Teacher prompt differs from the current rendering; review the example version")

    evaluator = ReferenceReward(policy, taxonomy, bank, config)
    candidates = read_jsonl(directory / "student_candidates.jsonl")
    ids = [candidate["candidate_id"] for candidate in candidates]
    if len(ids) != len(set(ids)) or len(candidates) != config.group_size:
        raise ValueError("Candidate IDs must be unique and the group must match group_size")
    scored = [(candidate["candidate_id"], evaluator.evaluate(json.dumps(candidate["output"]), reference))
              for candidate in candidates]
    expected = read_json(directory / "expected_scores.json")
    if set(ids) != set(expected["totals"]) or set(ids) != set(expected["valid"]):
        raise ValueError("Expected results must cover exactly the documented candidates")
    for identifier, result in scored:
        if not math.isclose(result.total, expected["totals"][identifier], rel_tol=0, abs_tol=1e-12):
            raise ValueError(f"Unexpected reward for {identifier}: {result.total}")
        if result.valid != expected["valid"][identifier]:
            raise ValueError(f"Unexpected output validity for {identifier}")
    group_advantages = advantages([result.total for _, result in scored], config.variance_threshold)
    report = {
        "status": "synthetic_manual_walkthrough_verified", "is_fixture": True, "is_mock": True,
        "measured_model_performance": False, "teacher_calls": 0, "gpu_updates": 0,
        "policy_hash": policy.content_hash, "rubric_hash": bank.content_hash,
        "query_id": query.query_id,
        "advantage_definition": "CPU helper: population standard deviation; not verified TRL runtime values",
        "candidates": [{"candidate_id": identifier, "reward": result.model_dump(), "advantage": advantage}
                       for (identifier, result), advantage in zip(scored, group_advantages)],
    }
    if out is not None:
        # Runtime receipts stay in the ignored runs/ directory by default.
        out.mkdir(parents=True, exist_ok=True)
        (out / "teacher_reference_prompt.txt").write_text(prompt, encoding="utf-8", newline="\n")
        write_json(out / "mock_reference.json", reference)
        write_json(out / "reward_breakdown.json", report)
    return report


def main() -> None:
    """Run the local walkthrough and print scores; propagate validation and IO failures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "runs/rrd-file-example")
    args = parser.parse_args()
    print(json.dumps(run_example(out=args.out), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
