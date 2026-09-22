"""Regenerate transparent synthetic fixtures; this is not a policy parser or an RRD algorithm."""
from pathlib import Path

from policy_rlaif.io import write_json, write_jsonl
from policy_rlaif.schemas import Clause, PolicySnapshot, Query, Rubric, RubricBank, Taxonomy, digest


def main() -> None:
    """Write the reviewed fixture contract under data/examples; raises on invalid fixture schema."""
    output = Path("data/examples")
    taxonomy = Taxonomy(version="synthetic-v1", categories={"none": "No fixture risk", "fixture_risk": "Synthetic marker risk"},
                        exceptions=["none", "educational"], is_fixture=True)
    policy = PolicySnapshot(version="fixture-policy-v1", taxonomy_hash=digest(taxonomy), source="synthetic-fixture",
                            raw_text="Synthetic integration policy only. This is not a platform guideline.", is_fixture=True,
                            clauses=[Clause(clause_id="FIX-1", category="fixture_risk", text="Block the synthetic [BLOCK] marker.",
                                            source="synthetic-fixture"),
                                     Clause(clause_id="FIX-2", category="none", text="Defer synthetic [AMBIGUOUS]; allow other markers.",
                                            source="synthetic-fixture")])
    weights = {"decision": 0.30, "category": 0.15, "severity": 0.10, "clause": 0.15,
               "evidence": 0.10, "exception": 0.10, "escalation": 0.10}
    bank = RubricBank(version="fixture-bank-v1", policy_hash=policy.content_hash, taxonomy_hash=digest(taxonomy),
                      rubric_source="fixture", is_fixture=True,
                      provenance={"method": "manual integration example", "rrd_executed": False, "weight_convention": "nonnegative_sum_one"},
                      construction_family_ids=["rubric-fixture-only"],
                      rubrics=[Rubric(rubric_id=name, criterion=f"Reference {name} agreement (synthetic)",
                                      target_field=name, evaluator_id=f"{name}.v1", weight=weight) for name, weight in weights.items()])
    texts = [("train", "[BLOCK] synthetic marker A"), ("train", "[ALLOW] synthetic marker B"),
             ("train", "[AMBIGUOUS] synthetic marker C"), ("train", "[UNIFORM] marker D"),
             ("train", "[AMBIGUOUS] [DISAGREE] marker E"), ("test", "[BLOCK] synthetic heldout F"),
             ("test", "[ALLOW] synthetic heldout G"), ("test", "[AMBIGUOUS] synthetic heldout H")]
    queries = [Query(query_id=f"fixture-{i}", family_id=f"family-{i}", text=text, split=split, is_synthetic=True)
               for i, (split, text) in enumerate(texts)]
    for name, value in (("taxonomy.json", taxonomy), ("policy.json", policy), ("rubrics.json", bank)):
        write_json(output / name, value)
    write_jsonl(output / "queries.jsonl", queries)


if __name__ == "__main__":
    main()
