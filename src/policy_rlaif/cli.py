"""CLI entry point: independent CPU stages, schema export, real training, and paper artifact gating."""
import argparse
import json
from pathlib import Path

from . import schemas
from .io import read_json, read_jsonl, write_json
from .pipeline import evaluation_stage, prepare, references_stage, rollout_stage


def main() -> None:
    """Dispatch a validated CLI command; errors return nonzero with an explicit explanation."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("demo", "prepare", "references", "rollout", "evaluate"):
        stage = sub.add_parser(command)
        stage.add_argument("--out", type=Path, default=Path("runs/cpu-demo"))
        if command in {"demo", "prepare"}:
            stage.add_argument("--examples", type=Path, default=Path("data/examples"))
            stage.add_argument("--config", type=Path, default=Path("configs/mock.json"))
    schema_parser = sub.add_parser("schemas")
    schema_parser.add_argument("--out", type=Path, default=Path("schemas"))
    paper = sub.add_parser("paper-artifacts")
    paper.add_argument("--result", type=Path, required=True)
    paper.add_argument("--manifest", type=Path, required=True)
    paper.add_argument("--out", type=Path, required=True)
    train = sub.add_parser("train")
    train.add_argument("--constitution", "--policy", dest="policy", type=Path, required=True)
    for option in ("config", "references", "taxonomy", "rubrics", "out"):
        train.add_argument("--" + option, type=Path, required=True)
    train.add_argument("--resume")
    from .research_cli import add_commands, run_command
    add_commands(sub)
    args = parser.parse_args()
    try:
        if run_command(args):
            return
        if args.command in {"demo", "prepare"}:
            prepare(args.examples, args.config, args.out)
        if args.command in {"demo", "references"}:
            references_stage(args.out)
        if args.command in {"demo", "rollout"}:
            rollout_stage(args.out)
        if args.command in {"demo", "evaluate"}:
            result = evaluation_stage(args.out)
            print(json.dumps({"run_id": result.run_id, "n": result.n, "is_mock": result.is_mock,
                              "research_results_measured": result.measured}, indent=2))
        if args.command == "schemas":
            for value in vars(schemas).values():
                if isinstance(value, type) and issubclass(value, schemas.Contract) and value is not schemas.Contract:
                    write_json(args.out / f"{value.__name__}.schema.json", value.model_json_schema())
        if args.command == "paper-artifacts":
            from .paper_artifacts import export_results
            export_results(args.result, args.manifest, args.out)
        if args.command == "train":
            from .constitution import FileConstitutionProvider
            from .rewards import FrozenRubricProvider, ReferenceReward
            from .training.trl_backend import TRLBackend
            config = schemas.ExperimentConfig.model_validate(read_json(args.config))
            taxonomy = schemas.Taxonomy.model_validate(read_json(args.taxonomy))
            policy = FileConstitutionProvider().load(args.policy, taxonomy)
            bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy)
            references = [schemas.AIReference.model_validate(item) for item in read_jsonl(args.references)]
            print(TRLBackend(ReferenceReward(policy, taxonomy, bank, config)).train(references, config, args.out, args.resume))
    except (ValueError, OSError, ImportError, RuntimeError, NotImplementedError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main()
