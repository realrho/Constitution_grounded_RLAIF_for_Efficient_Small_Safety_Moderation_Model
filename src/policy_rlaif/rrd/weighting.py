"""Whitened-uniform rubric weights with explicit numerical conventions."""
from __future__ import annotations

import numpy as np
from pydantic import Field
from typing import Literal

from ..schemas import Contract, digest


class WeightingConfig(Contract):
    """Numerical settings recorded with every bank; negative WU weights are rejected."""

    ridge: float = Field(default=1e-6, ge=0)
    ddof: int = Field(default=1, ge=0, le=1)
    tolerance: float = Field(default=1e-10, gt=0)
    covariance_shrinkage: float = Field(default=0, ge=0, le=1)
    negative_weight_rule: Literal["raise", "drop_correlated"] = "raise"
    max_weight: float | None = Field(default=None, gt=0, le=1)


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
    kept = list(range(len(rubric_ids)))
    adjustments = []
    while True:
        active = matrix[:, kept]
        covariance = np.atleast_2d(np.cov(active, rowvar=False, ddof=config.ddof))
        # Shrink toward equal marginal variance to limit rare-criterion amplification.
        shrink = config.covariance_shrinkage
        shrunk = (1 - shrink) * covariance + shrink * np.trace(covariance) / len(kept) * np.eye(len(kept))
        regularized = shrunk + config.ridge * np.eye(len(kept))
        eigenvalues, eigenvectors = np.linalg.eigh(regularized)
        if eigenvalues[0] <= config.tolerance:
            raise ValueError("covariance is singular; choose and record a positive ridge")
        raw = eigenvectors @ ((eigenvectors.T @ np.ones(len(kept))) / np.sqrt(eigenvalues))
        if not np.isfinite(raw).all() or raw.sum() <= 0:
            raise ValueError("WU produced nonfinite or nonpositive normalization")
        if not np.any(raw < 0):
            break
        if config.negative_weight_rule == "raise" or len(kept) == 1:
            raise ValueError("WU produced negative/nonfinite weights; revise criteria or preregister another method")
        correlation = np.abs(np.atleast_2d(np.corrcoef(active, rowvar=False)))
        np.fill_diagonal(correlation, 0)
        # Highest mean absolute correlation, with lexical ID as the deterministic tie-break.
        remove = max(range(len(kept)), key=lambda i: (float(correlation[i].mean()), rubric_ids[kept[i]]))
        adjustments.append({"action": "drop_correlated", "rubric_id": rubric_ids[kept[remove]],
                            "mean_absolute_correlation": float(correlation[remove].mean()),
                            "negative_rubric_ids": [rubric_ids[kept[i]] for i in np.flatnonzero(raw < 0)]})
        kept.pop(remove)
    weights = raw / raw.sum()
    if config.max_weight is not None:
        cap = config.max_weight
        if cap * len(weights) < 1 - config.tolerance:
            raise ValueError("max_weight is infeasible for the retained criterion count")
        original = weights.copy()
        free = np.ones(len(weights), dtype=bool)
        while np.any(weights > cap + config.tolerance):
            over = free & (weights > cap)
            weights[over] = cap
            free[over] = False
            remaining = 1 - float(weights[~free].sum())
            if not free.any() or weights[free].sum() <= 0:
                raise ValueError("weight cap cannot be normalized without inventing weight")
            weights[free] *= remaining / float(weights[free].sum())
        if not np.allclose(weights, original, atol=config.tolerance, rtol=0):
            adjustments.append({"action": "weight_cap", "cap": cap, "uncapped_weights": original.tolist()})
    if (not np.isfinite(weights).all() or np.any(weights < 0)
            or not np.isclose(weights.sum(), 1)):
        raise ValueError("invalid weights after recorded adjustments")
    return {
         "method": ("wu_adjusted_v2" if config.covariance_shrinkage or config.negative_weight_rule != "raise"
                   or config.max_weight is not None else "wu_ridge_v1" if config.ridge else "wu_unregularized_v1"),
         "config": config.model_dump(), "rubric_ids": [rubric_ids[i] for i in kept], "sample_ids": sample_ids,
        "kept_indices": kept, "weight_adjustments": adjustments,
        "covariance_shrinkage": config.covariance_shrinkage,
        "score_hash": digest({"scores": scores, "rubric_ids": rubric_ids, "sample_ids": sample_ids}),
        "covariance": covariance.tolist(), "regularized_covariance": regularized.tolist(),
        "eigenvalues": eigenvalues.tolist(), "condition_number": float(eigenvalues[-1] / eigenvalues[0]),
        "raw_weights": raw.tolist(), "weights": weights.tolist(),
    }
