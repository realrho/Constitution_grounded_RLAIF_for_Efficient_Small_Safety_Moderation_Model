"""Executable example of replacing retrieval and supplying an external frozen rubric artifact."""
from pathlib import Path

from policy_rlaif.io import read_json, read_jsonl
from policy_rlaif.policy import FileConstitutionProvider, TextContextRenderer
from policy_rlaif.rewards import FrozenRubricProvider, ReferenceReward
from policy_rlaif.schemas import ExperimentConfig, Query, Taxonomy
from policy_rlaif.teacher import MockTeacher, build_references


class SuppliedResultRetriever:
    """Adapt source-supplied retrieval results; this example does not implement retrieval ranking."""
    def __init__(self, results: dict[str, list[str]]):
        """Store query-to-clause results from the owning module; missing query IDs raise KeyError."""
        self.results = results

    def retrieve(self, query, policy, *, expanded=False):
        """Return supplied IDs and versioned metadata; the common renderer validates their identity."""
        return self.results[query.query_id], {"adapter": "supplied-results-example-v1", "expanded": expanded,
                                             "policy_hash": policy.content_hash}


def main() -> None:
    """Run a fixture through replacement ports and print its score; no external calls or model downloads."""
    examples = Path("data/examples")
    taxonomy = Taxonomy.model_validate(read_json(examples / "taxonomy.json"))
    policy = FileConstitutionProvider().load(examples / "policy.json", taxonomy)
    bank = FrozenRubricProvider().load(examples / "rubrics.json", policy, taxonomy)
    query = Query.model_validate(read_jsonl(examples / "queries.jsonl")[0])
    retriever = SuppliedResultRetriever({query.query_id: ["FIX-1"]})
    references, _ = build_references([query], policy, taxonomy, bank, MockTeacher(), retriever, TextContextRenderer(taxonomy), 17)
    reward = ReferenceReward(policy, taxonomy, bank, ExperimentConfig())
    print(reward.evaluate(references[0].output.model_dump_json(), references[0]).model_dump_json(indent=2))


if __name__ == "__main__":
    main()
