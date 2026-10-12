"""Research commands kept separate from fixture demonstration stages."""
from pathlib import Path

from .experiment import generate_references, load_inputs, load_queries, prepare_construction
from .io import read_json, read_jsonl
from .models.service import JSONModelService, ServiceConfig
from .rewards import FrozenRubricProvider, ReferenceReward
from .rrd.construction import ConstructionConfig, ConstructionDataset, construct_bank
from .schemas import AIReference, ExperimentConfig


def add_commands(subparsers) -> None:
    """Register preparation, construction, reference, and external-training commands."""
    for name in ("rrd-prepare", "rrd-build", "reference-generate", "train-external", "infer", "score"):
        parser = subparsers.add_parser(name)
        parser.add_argument("--constitution", "--policy", dest="policy", metavar="CONSTITUTION", type=Path, required=True,
                            help="Community-guideline snapshot (legacy --policy alias accepted)")
        for option in ("taxonomy", "out"):
            parser.add_argument("--" + option, type=Path, required=True)
        if name == "infer":
            parser.add_argument("--queries", type=Path, required=True)
            parser.add_argument("--model", type=Path, required=True)
            parser.add_argument("--kind", choices=["student", "teacher", "qwen_guard", "llama_guard"], required=True)
            parser.add_argument("--rubrics", type=Path)
        elif name == "score":
            parser.add_argument("--gold", type=Path, required=True)
            parser.add_argument("--predictions", type=Path, required=True)
        elif name == "rrd-build":
            for option in ("config", "dataset", "service"):
                parser.add_argument("--" + option, type=Path, required=True)
            parser.add_argument("--exclude-queries", type=Path, required=True,
                                help="All non-rubric query splits, checked for leakage")
            parser.add_argument("--resume", action="store_true")
        elif name == "train-external":
            for option in ("config", "model", "references", "rubrics"):
                parser.add_argument("--" + option, type=Path, required=True)
            parser.add_argument("--resume", type=Path)
        else:
            for option in ("queries", "teacher"):
                parser.add_argument("--" + option, type=Path, required=True)
            parser.add_argument("--seed", type=int, default=17)
            if name == "rrd-prepare":
                parser.add_argument("--student", type=Path, required=True)
                parser.add_argument("--samples-per-query", type=int, default=8)
            else:
                parser.add_argument("--rubrics", type=Path, required=True)


def run_command(args) -> bool:
    """Execute recognized research command, returning False for unrelated CLI commands."""
    if args.command not in {"rrd-prepare", "rrd-build", "reference-generate", "train-external", "infer", "score"}:
        return False
    policy, taxonomy = load_inputs(args.policy, args.taxonomy)

    def service(path: Path, role: str) -> JSONModelService:
        """Keep request caches outside immutable stage output directories."""
        return JSONModelService(ServiceConfig.model_validate(read_json(path)),
                                args.out.parent / ".model-cache" / role)

    if args.command == "infer":
        from .models.student.qwen import ModelConfig
        from .evaluation.runner import infer
        bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy) if args.rubrics else None
        infer(load_queries(args.queries), policy, taxonomy, ModelConfig.model_validate(read_json(args.model)), args.kind, args.out, bank)
    elif args.command == "score":
        from .evaluation.runner import GoldRecord, score_predictions
        score_predictions([GoldRecord.model_validate(row) for row in read_jsonl(args.gold)],
                          read_jsonl(args.predictions), policy, taxonomy, args.out)
    elif args.command == "rrd-prepare":
        prepare_construction(load_queries(args.queries), policy, taxonomy, service(args.teacher, "teacher"),
            service(args.student, "student"), args.samples_per_query, args.seed, args.out)
    elif args.command == "rrd-build":
        construct_bank(ConstructionDataset.model_validate(read_json(args.dataset)), policy, taxonomy,
            ConstructionConfig.model_validate(read_json(args.config)), service(args.service, "rrd"),
            args.out, load_queries(args.exclude_queries), args.resume)
    elif args.command == "reference-generate":
        bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy)
        generate_references(load_queries(args.queries), policy, taxonomy, bank, service(args.teacher, "teacher"), args.seed, args.out)
    else:
        from .training.runtime import ModelConfig, train_external
        config = ExperimentConfig.model_validate(read_json(args.config))
        bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy)
        model = ModelConfig.model_validate(read_json(args.model))
        references = [AIReference.model_validate(row) for row in read_jsonl(args.references)]
        from .constitution.validation import validate_bundle
        validate_bundle(args.policy.parent, require_approved=True)
        train_external(references, config, model, ReferenceReward(policy, taxonomy, bank, config), args.out, args.resume,
                       read_json(args.policy.parent / "manifest.json"))
    return True
