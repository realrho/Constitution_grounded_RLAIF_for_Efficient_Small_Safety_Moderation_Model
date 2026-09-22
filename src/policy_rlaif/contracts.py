"""Explicit replacement ports; external algorithms are supplied by their owning team members."""
from pathlib import Path
from typing import Protocol

from .schemas import (AIReference, ExperimentConfig, ModerationOutput, PolicyContext,
                      PolicySnapshot, Query, RewardBreakdown, RubricBank, Taxonomy)


class ConstitutionProvider(Protocol):
    """Load source policy without inventing official clause identities."""
    def load(self, path: Path, taxonomy: Taxonomy) -> PolicySnapshot:
        """Return a validated snapshot for path/taxonomy; raise ValueError on malformed source."""
        ...


class PolicyRetriever(Protocol):
    """Select clause IDs from the explicitly supplied policy snapshot."""
    def retrieve(self, query: Query, policy: PolicySnapshot, *, expanded: bool = False) -> tuple[list[str], dict]:
        """Return IDs and provenance; expanded requests second-pass context, not a new policy."""
        ...


class PolicyContextRenderer(Protocol):
    """Render retrieved evidence with a versioned template."""
    def render(self, policy: PolicySnapshot, clause_ids: list[str], metadata: dict) -> PolicyContext:
        """Return context; reject unknown or duplicate IDs instead of silently dropping them."""
        ...


class RubricProvider(Protocol):
    """Import a bank generated outside the training loop."""
    def load(self, path: Path, policy: PolicySnapshot, taxonomy: Taxonomy) -> RubricBank:
        """Return compatible executable criteria; reject unsupported evaluators and provenance."""
        ...


class TeacherClient(Protocol):
    """Teacher boundary; actual model service implementations must report identity and usage."""
    model: str
    revision: str
    is_mock: bool
    def adjudicate(self, query: Query, context: PolicyContext, bank: RubricBank, seed: int) -> tuple[str, dict]:
        """Return raw JSON and {input_tokens, output_tokens}; raise on service failure."""
        ...


class StudentGenerator(Protocol):
    """Generate candidate groups; a real training implementation samples the current policy."""
    def generate(self, reference: AIReference, group_size: int, seed: int) -> list[str]:
        """Return exactly group_size raw completions for the prompt; raise on generation failure."""
        ...


class RewardEvaluator(Protocol):
    """Score fixed-reference agreement without online Teacher calls."""
    def evaluate(self, raw: str, reference: AIReference) -> RewardBreakdown:
        """Return bounded reward and diagnostics, including invalid output penalties."""
        ...


class TrainingBackend(Protocol):
    """Training adapter with explicit checkpoint/resume rather than a configuration-only stub."""
    def train(self, references: list[AIReference], config: ExperimentConfig,
              output: Path, resume: str | None = None) -> Path:
        """Train and return checkpoint directory; reject unsupported settings before allocation."""
        ...
