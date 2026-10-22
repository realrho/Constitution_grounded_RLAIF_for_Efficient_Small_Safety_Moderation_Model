"""Gate measured research results before emitting traceable LaTeX tables and SVG figures."""
import html
from pathlib import Path

from .io import check_leakage, read_json, read_jsonl, write_json
from .pipeline import file_hash
from .schemas import EvaluationResult, ExperimentConfig, PolicySnapshot, Query, RubricBank, RunManifest, Taxonomy, digest


def export_results(result_path: Path, manifest_path: Path, output: Path) -> None:
    """Validate measured result/provenance and emit table, figure, and hash trace; reject fixtures.

    This gate verifies artifact identity and provenance flags, not scientific truth. Gold labels
    are the released Human Gold (including disclosed AI-assisted, human-reviewed answers).
    """
    result = EvaluationResult.model_validate(read_json(result_path))
    manifest = RunManifest.model_validate(read_json(manifest_path))
    for artifact in (result, manifest):
        if artifact.is_fixture or artifact.is_mock or not artifact.measured:
            raise ValueError("paper export refuses fixture, mock, or unmeasured artifacts")
    if result.label_source not in {"human_gold", "human_challenge", "ai_assisted_human_reviewed"}:
        raise ValueError("paper export requires independently annotated evaluation labels")
    if (result.run_id, result.config_hash, result.dataset_hash) != (manifest.run_id, manifest.config_hash, manifest.dataset_hash):
        raise ValueError("result/manifest identity mismatch")
    if manifest.artifact_hashes.get(result_path.name) != file_hash(result_path):
        raise ValueError("evaluation artifact hash mismatch")
    required = {"config.json", "policy.json", "taxonomy.json", "rubrics.json", "queries.jsonl"}
    if not required <= manifest.artifact_hashes.keys():
        raise ValueError("paper export requires registered config, policy, taxonomy, rubric, and evaluation queries")
    for name, expected in manifest.artifact_hashes.items():
        path = (manifest_path.parent / name).resolve()
        if not path.is_relative_to(manifest_path.parent.resolve()) or file_hash(path) != expected:
            raise ValueError(f"run artifact changed: {name}")
    root = manifest_path.parent
    config = ExperimentConfig.model_validate(read_json(root / "config.json"))
    policy = PolicySnapshot.model_validate(read_json(root / "policy.json"))
    taxonomy = Taxonomy.model_validate(read_json(root / "taxonomy.json"))
    bank = RubricBank.model_validate(read_json(root / "rubrics.json"))
    queries = [Query.model_validate(value) for value in read_jsonl(root / "queries.jsonl")]
    if config.backend == "mock" or policy.is_fixture or taxonomy.is_fixture or bank.is_fixture or bank.rubric_source == "fixture":
        raise ValueError("paper export refuses fixture inputs even when result flags were changed")
    if any(artifact.is_synthetic != any(q.is_synthetic for q in queries) for artifact in (result, manifest)):
        raise ValueError("synthetic provenance must agree with the underlying query origins")
    if (not queries or any(query.is_fixture_query or query.split != result.split for query in queries)
            or result.split not in {"test", "challenge"} or len(queries) != result.n):
        raise ValueError("paper export requires aligned real held-out evaluation queries")
    check_leakage(queries, bank.construction_family_ids)
    if (policy.content_hash, digest(taxonomy), bank.content_hash, bank.rubric_source) != (
            manifest.policy_hash, manifest.taxonomy_hash, manifest.rubric_hash, manifest.rubric_source):
        raise ValueError("frozen artifact/manifest mismatch")
    if bank.policy_hash != policy.content_hash or bank.taxonomy_hash != digest(taxonomy) or policy.taxonomy_hash != digest(taxonomy):
        raise ValueError("incompatible frozen artifacts")
    if digest([query.model_dump() for query in queries]) != result.dataset_hash:
        raise ValueError("evaluation dataset hash mismatch")
    if digest(config) != result.config_hash:
        raise ValueError("config provenance mismatch")
    keys = ("decision_macro_f1", "under_block_all", "over_block_all", "defer_rate")
    if any(result.metrics.get(key) is None or not 0 <= result.metrics[key] <= 1 for key in keys):
        raise ValueError("required measured metrics are missing or out of range")
    output.mkdir(parents=True, exist_ok=True)
    rows = [key.replace("_", r"\_") + f" & {result.metrics[key]:.4f} " + r"\\" for key in keys]
    (output / "metrics.tex").write_text("% Generated from verified artifacts; see trace.json\n" +
                                       "\\begin{tabular}{lr}\nMetric & Value \\\\\n\\hline\n" +
                                       "\n".join(rows) + "\n\\end{tabular}\n", encoding="utf-8")
    bars = []
    for index, key in enumerate(keys):
        y = 40 + index * 50
        value = result.metrics[key]
        bars.append(f'<text x="10" y="{y + 17}" font-size="14">{html.escape(key)}</text>'
                    f'<rect x="220" y="{y}" width="{value * 280:.2f}" height="25" fill="#285a83"/>'
                    f'<text x="510" y="{y + 17}" font-size="14">{value:.4f}</text>')
    (output / "metrics.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="260" viewBox="0 0 600 260">'
                                       '<rect width="600" height="260" fill="white"/>'
                                       '<text x="10" y="22" font-size="14">Measured metrics (scale 0 to 1)</text>'
                                       + "".join(bars) + '</svg>', encoding="utf-8")
    write_json(output / "trace.json", {"run_id": result.run_id, "config_hash": result.config_hash,
                                       "dataset_hash": result.dataset_hash, "evaluation_hash": file_hash(result_path),
                                       "manifest_hash": file_hash(manifest_path), "rubric_source": manifest.rubric_source})
