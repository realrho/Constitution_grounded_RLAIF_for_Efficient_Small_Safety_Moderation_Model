"""Validate the single current research constitution without model inference."""
from pathlib import Path

from .query_bundle import validate_query_bundle

BUNDLE = Path(__file__).resolve().parents[3] / "constitution/community_guidelines"


def validate_bundle(directory: Path = BUNDLE, *, require_approved: bool = False) -> dict:
    """Check the current bundle's content, provenance, coverage and approval status.

    Args:
        directory: Constitution directory, or an isolated copy for validation.
        require_approved: Require the approved_frozen release status before experiments.
    Returns:
        Reconciled counts, policy identity and approval status.
    Raises:
        ValueError: Artifacts disagree or required approval is incomplete.
        OSError: A required artifact cannot be read. JSON/schema errors propagate.
    """
    return validate_query_bundle(directory, require_approved=require_approved)
