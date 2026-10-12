"""Single-device token-level DAPO loss and bounded reward-aware group selection."""
from __future__ import annotations

from .groups import advantages


def token_loss(log_probs, old_log_probs, advantage: float, token_mask,
               epsilon_low: float, epsilon_high: float, denominator: int):
    """Return a differentiable clipped surrogate contribution normalized over batch tokens.

    Inputs are aligned one-dimensional torch tensors for completion tokens only.
    Old log probabilities must be detached; EOS remains trainable, padding and
    truncated completions have zero masks. beta=0 and one update per rollout batch
    are the supported adaptation; this does not implement an arbitrary PPO trainer.
    Raises: ValueError for shape/denominator mismatch or nonfinite probabilities.
    """
    import torch
    if log_probs.shape != old_log_probs.shape or log_probs.shape != token_mask.shape or denominator <= 0:
        raise ValueError("invalid token-loss shape or batch token denominator")
    if not torch.isfinite(log_probs).all() or not torch.isfinite(old_log_probs).all():
        raise ValueError("nonfinite token log probability")
    ratio = torch.exp(log_probs - old_log_probs.detach())
    clipped = torch.clamp(ratio, 1 - epsilon_low, 1 + epsilon_high)
    surrogate = torch.minimum(ratio * advantage, clipped * advantage)
    return -(surrogate * token_mask).sum() / denominator
