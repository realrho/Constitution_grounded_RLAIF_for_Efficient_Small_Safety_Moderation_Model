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
            endpoint = parser.add_mutually_exclusive_group(required=True)
            endpoint.add_argument("--model", type=Path)
            endpoint.add_argument("--service", type=Path, help="Use the fixed Teacher service for development/evaluation")
            parser.add_argument("--kind", choices=["student", "teacher", "qwen_guard", "llama_guard"], required=True)
            parser.add_argument("--rubrics", type=Path)
            parser.add_argument("--protocol", type=Path, help="Frozen development decisions required for final test")
            parser.add_argument("--selection-record", type=Path,
                                help="Final test: results/selection/<arm>/seed-<seed>/selection_record.json of this adapter")
        elif name == "score":
            parser.add_argument("--gold", type=Path, required=True, help="Complete Gold release directory")
            parser.add_argument("--queries", type=Path, required=True, help="Authoritative unlabeled query snapshot")
            parser.add_argument("--protocol", type=Path)
            parser.add_argument("--selection-record", type=Path,
                                help="Final test: selection record whose adapter produced the predictions")
            parser.add_argument("--predictions", type=Path, required=True)
            parser.add_argument("--strata", type=Path, help="Query-ID/stratum JSONL for descriptive scoring only")
        elif name == "rrd-build":
            for option in ("config", "dataset", "service"):
                parser.add_argument("--" + option, type=Path, required=True)
            parser.add_argument("--exclude-queries", type=Path, nargs="+", required=True,
                                help="Every non-rubric query split (train, validation, test), checked for leakage")
            parser.add_argument("--resume", action="store_true")
        elif name == "train-external":
            for option in ("config", "model", "references", "rubrics"):
                parser.add_argument("--" + option, type=Path, required=True)
            parser.add_argument("--resume", type=Path)
            parser.add_argument("--stop-after-step", type=int,
                                help="Stop at an absolute checkpoint boundary without changing the locked budget")
            parser.add_argument("--check-only", action="store_true",
                                help="Validate artifacts and approval without loading weights or writing output")
        else:
            for option in ("queries", "teacher"):
                parser.add_argument("--" + option, type=Path, required=True)
            parser.add_argument("--seed", type=int, default=17)
            if name == "rrd-prepare":
                parser.add_argument("--student", type=Path, required=True)
                parser.add_argument("--samples-per-query", type=int, default=8)
                parser.add_argument("--stage", choices=["teacher", "student", "all"], default="all")
                parser.add_argument("--resume", action="store_true")
            else:
                parser.add_argument("--rubrics", type=Path, required=True)


def run_command(args) -> bool:
    """Execute recognized research command, returning False for unrelated CLI commands."""
    if args.command not in {"rrd-prepare", "rrd-build", "reference-generate", "train-external", "infer", "score"}:
        return False
    policy, taxonomy = load_inputs(args.policy, args.taxonomy)

    def final_selection(adapter_path=None, adapter_hash=None):
        """Verify the selection record bound to a final-test checkpoint, or return None."""
        if not getattr(args, "selection_record", None):
            return None
        if not args.protocol:
            raise ValueError("--selection-record requires --protocol")
        from .campaign import verify_selection_record
        record = verify_selection_record(args.protocol.resolve().parents[1], args.selection_record,
                                         adapter_path=adapter_path)
        if adapter_hash is not None and adapter_hash != record["adapter_hash"]:
            raise ValueError("predictions were not produced by the selected checkpoint")
        return record

    def service(path: Path, role: str) -> JSONModelService:
        """Keep request caches outside immutable stage output directories."""
        return JSONModelService(ServiceConfig.model_validate(read_json(path)),
                                args.out.parent / ".model-cache" / role)

    if args.command == "infer":
        from .models.student.qwen import ModelConfig
        from .evaluation.runner import infer
        from .evaluation.gold import require_final_protocol
        queries = load_queries(args.queries)
        model_profile = ModelConfig.model_validate(read_json(args.model)) if args.model else None
        if args.selection_record and (model_profile is None or not model_profile.adapter_path):
            raise ValueError("--selection-record applies to a Student profile with an adapter")
        require_final_protocol(queries, read_json(args.protocol) if args.protocol else None,
                               final_selection(adapter_path=model_profile.adapter_path if model_profile else None),
                               trained_adapter=bool(model_profile and model_profile.adapter_path))
        bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy) if args.rubrics else None
        if args.service:
            if args.kind != "teacher":
                raise ValueError("--service inference currently supports --kind teacher only")
            from .evaluation.runner import infer_teacher_service
            infer_teacher_service(queries, policy, taxonomy, service(args.service, "teacher"), args.out, bank)
        else:
            infer(queries, policy, taxonomy, model_profile, args.kind, args.out, bank)
    elif args.command == "score":
        from .evaluation.runner import score_predictions
        from .evaluation.gold import inspect_gold_release, require_final_protocol
        predictions = read_jsonl(args.predictions)
        require_final_protocol(load_queries(args.queries), read_json(args.protocol) if args.protocol else None,
                               final_selection(adapter_hash=predictions[0].get("adapter_hash") if predictions else None),
                               trained_adapter=bool(predictions and predictions[0].get("adapter_hash")))
        release = inspect_gold_release(args.gold, args.queries, policy, taxonomy)
        gold = release["records"]
        strata = None
        if args.strata:
            rows = read_jsonl(args.strata)
            strata = {row["query_id"]: row["stratum"] for row in rows}
            if len(strata) != len(rows):
                raise ValueError("duplicate stratum query ID")
        score_predictions(gold, predictions, policy, taxonomy, args.out, strata=strata,
                          excluded_query_ids=release["excluded_query_ids"])
    elif args.command == "rrd-prepare":
        prepare_construction(load_queries(args.queries), policy, taxonomy, service(args.teacher, "teacher"),
            service(args.student, "student"), args.samples_per_query, args.seed, args.out, stage=args.stage, resume=args.resume)
    elif args.command == "rrd-build":
        construct_bank(ConstructionDataset.model_validate(read_json(args.dataset)), policy, taxonomy,
            ConstructionConfig.model_validate(read_json(args.config)), service(args.service, "rrd"),
            args.out, [q for path in args.exclude_queries for q in load_queries(path)], args.resume)
    elif args.command == "reference-generate":
        bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy)
        generate_references(load_queries(args.queries), policy, taxonomy, bank, service(args.teacher, "teacher"), args.seed, args.out)
    else:
        from .training.runtime import ModelConfig, train_external, validate_training_request
        config = ExperimentConfig.model_validate(read_json(args.config))
        bank = FrozenRubricProvider().load(args.rubrics, policy, taxonomy)
        model = ModelConfig.model_validate(read_json(args.model))
        references = [AIReference.model_validate(row) for row in read_jsonl(args.references)]
        from .constitution.validation import validate_bundle
        validate_bundle(args.policy.parent, require_approved=True)
        release = read_json(args.policy.parent / "manifest.json")
        reward = ReferenceReward(policy, taxonomy, bank, config)
        validate_training_request(references, config, model, reward, release)
        if args.check_only:
            print("Training inputs and constitution approval validated; no model was loaded or training executed.")
        else:
            train_external(references, config, model, reward, args.out, args.resume, release, args.stop_after_step)
    return True
