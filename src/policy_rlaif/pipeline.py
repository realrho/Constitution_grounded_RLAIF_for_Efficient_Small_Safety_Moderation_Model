"""Resumable CPU integration stages with artifact locking and explicit fixture provenance."""
import hashlib
import platform
import random
from pathlib import Path

from .evaluation import evaluate_outputs
from .io import check_leakage, read_json, read_jsonl, write_json, write_jsonl
from .constitution import FileConstitutionProvider, FixtureRetriever, TextContextRenderer
from .rewards import FrozenRubricProvider, ReferenceReward
from .schemas import (AIReference, EvaluationResult, ExperimentConfig, PolicySnapshot, Query,
                      RubricBank, RunManifest, Taxonomy, digest, utc_now, validate_output)
from .models.student import MockStudent
from .models.teacher import PROMPT_VERSION, MockTeacher, build_references
from .training.groups import select_groups


def file_hash(path: Path) -> str:
    """Return SHA-256 of file bytes; propagate missing-file errors to detect partial/tampered runs."""
    # Checkpoints may be large; streaming avoids an additional model-sized RAM allocation.
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_run(output: Path) -> RunManifest:
    """Validate manifest and every registered artifact; raise on changed or missing frozen files."""
    manifest = RunManifest.model_validate(read_json(output / "manifest.json"))
    for name, expected in manifest.artifact_hashes.items():
        path = (output / name).resolve()
        if not path.is_relative_to(output.resolve()) or file_hash(path) != expected:
            raise ValueError(f"frozen artifact changed: {name}")
    if digest(read_json(output / "config.json")) != manifest.config_hash:
        raise ValueError("manifest config mismatch")
    return manifest


def register(output: Path, names: list[str]) -> None:
    """Register newly completed artifacts in the manifest; existing inputs must remain unchanged."""
    manifest = verify_run(output)
    hashes = dict(manifest.artifact_hashes)
    hashes.update({name: file_hash(output / name) for name in names})
    write_json(output / "manifest.json", manifest.model_copy(update={"artifact_hashes": hashes}))


def prepare(examples: Path, config_path: Path, output: Path) -> None:
    """Freeze fixture inputs into a run; same run resumes, conflicting inputs fail without overwrite."""
    config = ExperimentConfig.model_validate(read_json(config_path))
    if config.backend != "mock":
        raise ValueError("CPU fixture pipeline requires backend=mock")
    taxonomy = Taxonomy.model_validate(read_json(examples / "taxonomy.json"))
    policy = FileConstitutionProvider().load(examples / "policy.json", taxonomy)
    bank = FrozenRubricProvider().load(examples / "rubrics.json", policy, taxonomy)
    queries = [Query.model_validate(item) for item in read_jsonl(examples / "queries.jsonl")]
    check_leakage(queries, bank.construction_family_ids)
    if not queries or not all(q.is_fixture_query for q in queries) or not (bank.is_fixture and policy.is_fixture and taxonomy.is_fixture):
        raise ValueError("CPU demo accepts only labeled synthetic fixtures")
    dataset_hash = digest([query.model_dump() for query in queries])
    if (output / "manifest.json").exists():
        old = verify_run(output)
        if (old.config_hash, old.dataset_hash, old.policy_hash, old.rubric_hash, old.taxonomy_hash) != (
                digest(config), dataset_hash, policy.content_hash, bank.content_hash, digest(taxonomy)):
            raise ValueError("run directory is bound to different inputs; choose a new --out")
        return
    if output.exists() and any(output.iterdir()):
        raise ValueError("nonempty run directory without manifest; choose a fresh --out")
    output.mkdir(parents=True, exist_ok=True)
    for name, value in (("config.json", config), ("policy.json", policy), ("taxonomy.json", taxonomy), ("rubrics.json", bank)):
        write_json(output / name, value)
    write_jsonl(output / "queries.jsonl", queries)
    artifact_hashes = {path.name: file_hash(path) for path in output.iterdir() if path.is_file()}
    run_id = "mock-" + digest([digest(config), dataset_hash, policy.content_hash, bank.content_hash])[:16]
    write_json(output / "manifest.json", RunManifest(
        run_id=run_id, created_at=utc_now(), seed=config.seed, config_hash=digest(config),
        dataset_hash=dataset_hash, policy_hash=policy.content_hash, rubric_hash=bank.content_hash,
        taxonomy_hash=digest(taxonomy), artifact_hashes=artifact_hashes,
        is_mock=True, is_synthetic=True, is_fixture=True, rubric_source=bank.rubric_source, measured=False,
        model_revision="fixture-v1", prompt_version=PROMPT_VERSION,
        costs={name: None for name in ("teacher_input_tokens", "teacher_output_tokens", "second_pass_tokens",
               "rubric_gpu_hours", "sft_warmstart_gpu_hours", "discarded_rollout_tokens", "rollout_gpu_hours",
               "rl_update_gpu_hours", "evaluation_gpu_hours", "wall_seconds", "usd")},
        environment={"python": platform.python_version(), "platform": platform.platform()}))


def load_run(output: Path) -> tuple:
    """Load verified config/policy/taxonomy/rubric artifacts; return a stable dependency bundle."""
    manifest = verify_run(output)
    config = ExperimentConfig.model_validate(read_json(output / "config.json"))
    taxonomy = Taxonomy.model_validate(read_json(output / "taxonomy.json"))
    policy = FileConstitutionProvider().load(output / "policy.json", taxonomy)
    bank = FrozenRubricProvider().load(output / "rubrics.json", policy, taxonomy)
    return manifest, config, policy, taxonomy, bank


def references_stage(output: Path) -> None:
    """Build mock references/hard cases once; completed artifacts are reused only after hash checks."""
    _, config, policy, taxonomy, bank = load_run(output)
    if (output / "references.jsonl").exists():
        if "references.jsonl" not in verify_run(output).artifact_hashes:
            raise ValueError("unregistered reference file from interrupted stage; use a new run")
        return
    queries = [Query.model_validate(q) for q in read_jsonl(output / "queries.jsonl")]
    references, hard = build_references(queries, policy, taxonomy, bank, MockTeacher(), FixtureRetriever(), TextContextRenderer(taxonomy), config.seed)
    write_jsonl(output / "references.jsonl", references)
    write_jsonl(output / "hard_cases.jsonl", hard)
    register(output, ["references.jsonl", "hard_cases.jsonl"])


def rollout_stage(output: Path) -> None:
    """Generate synthetic TRAIN groups and reward diagnostics; performs no gradient updates."""
    _, config, policy, taxonomy, bank = load_run(output)
    references = [AIReference.model_validate(r) for r in read_jsonl(output / "references.jsonl")]
    train = [r for r in references if r.query.split == "train"]
    if not train:
        raise ValueError("no train references")
    scorer = ReferenceReward(policy, taxonomy, bank, config)
    generator, randomizer, attempted = MockStudent(), random.Random(config.seed), []

    def make_group(attempt: int) -> dict:
        """Generate and score one uniformly selected train prompt, retaining discarded attempts."""
        reference = randomizer.choice(train)
        candidates = generator.generate(reference, config.group_size, config.seed + attempt)
        rewards = [scorer.evaluate(candidate, reference) for candidate in candidates]
        record = {"attempt": attempt, "query_id": reference.query.query_id, "split": "train",
                  "candidates": candidates, "rewards": [r.total for r in rewards],
                  "reward_breakdowns": [r.model_dump() for r in rewards], "is_mock": True, "is_fixture": True}
        attempted.append(record)
        return record

    accepted, diagnostics = select_groups(make_group, config)
    write_json(output / "groups.json", {"attempts": attempted, "accepted_attempts": [r["attempt"] for r in accepted],
                                        "diagnostics": diagnostics, "is_mock": True, "is_fixture": True,
                                        "gradient_update_performed": False})
    register(output, ["groups.json"])


def evaluation_stage(output: Path) -> EvaluationResult:
    """Evaluate held-out synthetic queries; explicitly mark mock-teacher agreement as unmeasured research."""
    manifest, config, policy, taxonomy, _ = load_run(output)
    references = [AIReference.model_validate(r) for r in read_jsonl(output / "references.jsonl")]
    test = [r for r in references if r.query.split == "test"]
    predicted = []
    for reference in test:
        raw = MockStudent().generate(reference, config.group_size, config.seed)[-1]
        try:
            predicted.append(validate_output(raw, reference.query, policy, taxonomy))
        except ValueError:
            predicted.append(None)
    metrics, denominators = evaluate_outputs([r.output for r in test], predicted, list(taxonomy.categories),
                                             clause_available=bool(policy.clauses))
    result = EvaluationResult(run_id=manifest.run_id, n=len(test), split="test", label_source="synthetic_mock_teacher",
                              metrics=metrics, denominators=denominators, is_mock=True, is_synthetic=True,
                              is_fixture=True, measured=False, config_hash=manifest.config_hash, dataset_hash=manifest.dataset_hash)
    write_json(output / "evaluation.json", result)
    register(output, ["evaluation.json"])
    return result
