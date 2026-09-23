"""Reward-aware group selection after generation; no DataLoader sampler masquerading as DAPO."""
import math
import random
import statistics
from collections.abc import Callable

from ..schemas import ExperimentConfig


def advantages(rewards: list[float], threshold: float = 1e-8) -> list[float]:
    """Return population-std normalized advantages; near-zero groups map to zero, nonfinite fails."""
    if len(rewards) < 2 or not all(math.isfinite(reward) for reward in rewards):
        raise ValueError("a finite reward group of size >=2 is required")
    variance = statistics.pvariance(rewards)
    if variance <= threshold:
        return [0.0] * len(rewards)
    mean = statistics.mean(rewards)
    return [(reward - mean) / (math.sqrt(variance) + 1e-8) for reward in rewards]


def select_groups(make_group: Callable[[int], dict], config: ExperimentConfig) -> tuple[list[dict], dict]:
    """Generate/score then select groups with a hard cap; return accepted groups and all-attempt stats.

    Args: make_group(attempt) returns query_id and finite rewards; config controls budget/mix.
    Uniform slots are chosen before observing rewards. At cap, return a flagged partial batch.
    A real trainer must decide whether to skip that batch; this helper never performs an update.
    """
    accepted, informative = [], 0
    randomizer = random.Random(config.seed)
    uniform_slots = set(randomizer.sample(range(config.target_groups), math.ceil(config.target_groups * config.uniform_fraction)))
    attempted = 0
    while len(accepted) < config.target_groups and attempted < config.max_attempted_groups:
        group = make_group(attempted)
        group["advantages"] = advantages(group["rewards"], config.variance_threshold)
        nonzero = any(value != 0 for value in group["advantages"])
        informative += int(nonzero)
        group["informative"] = nonzero
        attempted += 1
        if not config.dynamic_sampling or len(accepted) in uniform_slots or nonzero:
            accepted.append(group)
    accepted_informative = sum(group["informative"] for group in accepted)
    return accepted, {"attempted_groups": attempted, "accepted_groups": len(accepted),
                      "discarded_groups": attempted - len(accepted), "informative_attempts": informative,
                      "informative_all_attempts_ratio": informative / attempted,
                      "zero_advantage_all_attempts_ratio": 1 - informative / attempted,
                      "informative_accepted_ratio": accepted_informative / len(accepted) if accepted else None,
                      "cap_reached": len(accepted) < config.target_groups,
                      "effective_gradient_ratio_definition": "nonzero_advantage_group_proxy_not_gradient_norm"}
