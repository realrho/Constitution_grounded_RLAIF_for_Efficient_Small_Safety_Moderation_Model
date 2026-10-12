"""Whitened-uniform rubric weights with explicit numerical conventions."""
from __future__ import annotations

import numpy as np
from pydantic import Field

from ..schemas import Contract, digest


class WeightingConfig(Contract):
    """Numerical settings recorded with every bank; negative WU weights are rejected."""

    ridge: float = Field(default=1e-6, ge=0)
    ddof: int = Field(default=1, ge=0, le=1)
    tolerance: float = Field(default=1e-10, gt=0)


def compute_weights(scores: list[list[float]], rubric_ids: list[str],
                    sample_ids: list[str], config: WeightingConfig) -> dict:
    """Compute normalized (Cov(S) + ridge I)^(-1/2) 1 and its diagnostics.

    Args:
        scores: N by K finite reference-agreement scores in [0, 1].
        rubric_ids: Unique column identifiers in bank order.
        sample_ids: Unique row identifiers in construction order.
        config: Frozen covariance and regularization conventions.
    Returns:
        JSON-ready covariance, eigenvalues, raw/final weights and input hash.
    Raises:
        ValueError: Invalid shape, constant/duplicate columns, singular unregularized
            covariance, negative raw weights, or nonpositive normalization. Nothing
            is silently dropped, clipped, reoriented, or replaced with uniform weights.
    """
    matrix = np.asarray(scores, dtype=np.float64)
    if matrix.ndim != 2 or matrix.shape != (len(sample_ids), len(rubric_ids)):
        raise ValueError("score matrix must match ordered sample and rubric identifiers")
    if not rubric_ids or len(sample_ids) < max(2, config.ddof + 1):
        raise ValueError("at least two samples and one rubric are required")
    if len(set(sample_ids)) != len(sample_ids) or len(set(rubric_ids)) != len(rubric_ids):
        raise ValueError("sample and rubric identifiers must be unique")
    if not np.isfinite(matrix).all() or np.any((matrix < 0) | (matrix > 1)):
        raise ValueError("scores must be finite and in [0,1]")
    for column, rubric_id in enumerate(rubric_ids):
        if np.ptp(matrix[:, column]) <= config.tolerance:
            raise ValueError(f"constant rubric requires additional evidence or explicit filtering: {rubric_id}")
        if any(np.allclose(matrix[:, column], matrix[:, previous], rtol=0,
                           atol=config.tolerance) for previous in range(column)):
            raise ValueError(f"duplicate score column requires explicit filtering: {rubric_id}")
    covariance = np.atleast_2d(np.cov(matrix, rowvar=False, ddof=config.ddof))
    regularized = covariance + config.ridge * np.eye(len(rubric_ids))
    eigenvalues, eigenvectors = np.linalg.eigh(regularized)
    if eigenvalues[0] <= config.tolerance:
        raise ValueError("covariance is singular; choose and record a positive ridge")
    # Symmetric eigendecomposition avoids treating an elementwise square root as whitening.
    raw = eigenvectors @ ((eigenvectors.T @ np.ones(len(rubric_ids))) / np.sqrt(eigenvalues))
    if not np.isfinite(raw).all() or np.any(raw < 0) or raw.sum() <= 0:
        raise ValueError("WU produced negative/nonfinite weights; revise criteria or preregister another method")
    weights = raw / raw.sum()
    return {
        "method": "wu_ridge_v1" if config.ridge else "wu_unregularized_v1",
        "config": config.model_dump(), "rubric_ids": rubric_ids, "sample_ids": sample_ids,
        "score_hash": digest({"scores": scores, "rubric_ids": rubric_ids, "sample_ids": sample_ids}),
        "covariance": covariance.tolist(), "regularized_covariance": regularized.tolist(),
        "eigenvalues": eigenvalues.tolist(), "condition_number": float(eigenvalues[-1] / eigenvalues[0]),
        "raw_weights": raw.tolist(), "weights": weights.tolist(),
    }
