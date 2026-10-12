"""Source-preserving Constitution import and explicitly synthetic retrieval adapter."""
from pathlib import Path

from ..io import read_json, read_jsonl
from ..schemas import PolicyContext, PolicySnapshot, Query, Taxonomy, digest


class FileConstitutionProvider:
    """Read raw TXT/MD or structured JSON/JSONL/YAML with source-supplied clause IDs."""
    def load(self, path: Path, taxonomy: Taxonomy) -> PolicySnapshot:
        """Return a source-bound snapshot; YAML needs the optional extra; invalid data raises."""
        suffix = path.suffix.lower()
        if suffix in {".txt", ".md"}:
            raw = path.read_text(encoding="utf-8")
            # File contents, not guessed headings, determine the raw policy version.
            return PolicySnapshot(version="raw-" + digest(raw)[:12], taxonomy_hash=digest(taxonomy),
                                  source=str(path), raw_text=raw, is_fixture=taxonomy.is_fixture)
        if suffix == ".json":
            data = read_json(path)
        elif suffix == ".jsonl":
            data = read_json(path.with_suffix(".meta.json"))
            data["clauses"] = read_jsonl(path)
        elif suffix in {".yaml", ".yml"}:
            import yaml
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        else:
            raise ValueError("supported formats: txt, md, json, jsonl + .meta.json, yaml")
        policy = PolicySnapshot.model_validate(data)
        if policy.taxonomy_hash != digest(taxonomy):
            raise ValueError("policy/taxonomy version mismatch")
        for clause in policy.clauses:
            if clause.category not in taxonomy.categories or not set(clause.exceptions) <= set(taxonomy.exceptions):
                raise ValueError("clause uses unknown taxonomy/exception")
        return policy


class FixtureRetriever:
    """Return the tiny fixture's complete policy; this is not the team's retrieval algorithm."""
    def retrieve(self, query: Query, policy: PolicySnapshot, *, expanded: bool = False) -> tuple[list[str], dict]:
        """Return fixture IDs/metadata; refuse real policies so an accidental fallback is visible."""
        if not policy.is_fixture:
            raise ValueError("FixtureRetriever only supports fixture snapshots; inject PolicyRetriever")
        return [c.clause_id for c in policy.clauses], {"adapter": "fixture-all", "expanded": expanded}


class FullPolicyRetriever:
    """Complete-policy baseline for the small research constitution; no semantic retrieval claim."""

    def retrieve(self, query: Query, policy: PolicySnapshot, *, expanded: bool = False) -> tuple[list[str], dict]:
        """Return all source clause IDs; model prompt limits are checked separately without truncation."""
        return [clause.clause_id for clause in policy.clauses], {
            "adapter": "full-policy-v1", "expanded": expanded, "selected": len(policy.clauses)}


class TextContextRenderer:
    """Render a shared Teacher/Student policy context with stable source identities."""
    def __init__(self, taxonomy: Taxonomy):
        """Bind the versioned vocabulary so raw and structured policy prompts share canonical IDs."""
        self.taxonomy = taxonomy

    def render(self, policy: PolicySnapshot, clause_ids: list[str], metadata: dict) -> PolicyContext:
        """Return context; raise for unknown/duplicate clause IDs; raw text disables clause scoring."""
        indexed = {c.clause_id: c for c in policy.clauses}
        if policy.taxonomy_hash != digest(self.taxonomy):
            raise ValueError("renderer taxonomy mismatch")
        if len(clause_ids) != len(set(clause_ids)) or not set(clause_ids) <= indexed.keys():
            raise ValueError("retriever returned duplicate or unknown clause IDs")
        text = "\n".join(f"[{key}] category={indexed[key].category}; exceptions={indexed[key].exceptions}; {indexed[key].text}"
                         for key in clause_ids) if policy.clauses else policy.raw_text
        return PolicyContext(policy_hash=policy.content_hash, clause_ids=clause_ids, text=text,
                             template_version="policy-context-v1", retrieval_metadata=metadata,
                             clause_evaluation_available=bool(policy.clauses),
                             category_ids=list(self.taxonomy.categories), exception_ids=self.taxonomy.exceptions)
