"""Measured cost accounting for proposal Table 5 and equations 41--47."""
import math
from statistics import mean
import numpy as np


def aggregate_costs(training, teacher_calls, predictions, *, accounting=None) -> dict:
    """Aggregate observed work without inventing missing timings or dollar prices.

    Args: per-update training metrics, complete Teacher attempt ledger, inference rows;
        accounting may provide teacher_queries, teacher_gpu_hours, inference_wall_seconds,
        hourly_usd, performance_delta, and validation_curve (samples/gpu_hours/f1).
    Returns: tokens, latency, throughput, costs and target milestones; absent evidence is None.
    Raises: ValueError for duplicate updates, negative/nonfinite observations or bad accounting.
        Cached calls incur no new Teacher tokens. Failed attempts remain chargeable.
        gpu_seconds is synchronized update wall time, not kernel time or total billed time.
    """
    accounting = accounting or {}
    steps = [row["step"] for row in training]
    if len(steps) != len(set(steps)):
        raise ValueError("duplicate training steps would double count resumed work")

    def number(value):
        """Validate an observed nonnegative scalar, retaining unavailable values."""
        if value is None:
            return None
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("cost observations must be finite and nonnegative")
        return value

    def total(rows, key):
        """Return no aggregate when even one required observation is missing."""
        values = [number(row.get(key)) for row in rows]
        return sum(values) if values and all(v is not None for v in values) else None

    def divide(numerator, denominator):
        """Keep zero or missing denominator ratios undefined."""
        return numerator / denominator if numerator is not None and denominator else None

    calls = [row for row in teacher_calls if not row.get("cache_hit", False)]
    input_tokens, output_tokens = total(calls, "input_tokens"), total(calls, "output_tokens")
    tokens = input_tokens + output_tokens if input_tokens is not None and output_tokens is not None else (0 if not calls else None)
    training_seconds = total(training, "gpu_seconds")
    training_hours = divide(training_seconds, 3600)
    teacher_hours = number(accounting.get("teacher_gpu_hours"))
    price = number(accounting.get("hourly_usd"))
    inference_seconds = number(accounting.get("inference_wall_seconds"))
    latencies = [number(row.get("latency_seconds")) for row in predictions if not row.get("cache_hit", False)]
    latency_complete = bool(latencies) and all(v is not None for v in latencies)
    cost_teacher = teacher_hours * price if teacher_hours is not None and price is not None else None
    cost_student = training_hours * price if training_hours is not None and price is not None else None
    delta = accounting.get("performance_delta")
    if delta is not None and (type(delta) not in (int, float) or not math.isfinite(delta)):
        raise ValueError("performance delta must be finite")
    attempted = total(training, "attempted_groups")
    zero_count = (sum(row["attempted_groups"] * row["zero_advantage_all_attempts_ratio"] for row in training)
                  if training and all(row.get("zero_advantage_all_attempts_ratio") is not None for row in training) else None)
    peak = [number(row.get("peak_cuda_bytes")) for row in training + predictions]
    target = accounting.get("target_f1")
    curve = accounting.get("validation_curve", [])
    reached = next((row for row in curve if target is not None and row["f1"] >= target), None)
    return {"teacher_calls_uncached": len(calls), "teacher_input_tokens": input_tokens,
            "teacher_output_tokens": output_tokens, "teacher_tokens": tokens,
            "teacher_tokens_per_query": divide(tokens, number(accounting.get("teacher_queries"))),
            "teacher_request_seconds_sum": total(calls, "latency_seconds"),
            "teacher_gpu_hours": teacher_hours, "training_gpu_hours": training_hours,
            "training_update_wall_seconds": training_seconds,
            "generated_tokens_including_discarded": total(training, "generated_tokens_including_discarded"),
            "processed_prompt_tokens": total(training, "processed_prompt_tokens"),
            "processed_completion_tokens": total(training, "processed_completion_tokens"),
            "forward_tokens": total(training, "forward_tokens"), "backward_tokens": total(training, "backward_tokens"),
            "zero_advantage_rate": divide(zero_count, attempted),
            "effective_gradient_ratio": 1-divide(zero_count, attempted) if attempted and zero_count is not None else None,
            "peak_vram_gib": max(peak)/2**30 if peak and all(v is not None for v in peak) else None,
            "latency_p50_seconds": float(np.quantile(latencies, .5)) if latency_complete else None,
            "latency_p95_seconds": float(np.quantile(latencies, .95)) if latency_complete else None,
            "inference_throughput_queries_per_second": divide(len(latencies), inference_seconds),
            "cost_per_1000_queries_usd": divide(inference_seconds/3600 * price * 1000, len(latencies))
                if inference_seconds is not None and price is not None else None,
            "teacher_reference_cost_usd": cost_teacher, "student_training_cost_usd": cost_student,
            "total_training_cost_usd": cost_teacher + cost_student if cost_teacher is not None and cost_student is not None else None,
            "performance_gain_per_gpu_hour": divide(delta, training_hours),
            "performance_gain_per_teacher_token": divide(delta, tokens),
            "samples_to_target_f1": reached.get("samples") if reached else None,
            "gpu_hours_to_target_f1": reached.get("gpu_hours") if reached else None,
            "rollout_and_rl_update_cost_separated": False,
            "note": "Equations 43--45 use shared Teacher cost plus Student work. Current timer combines rollout/update; no fabricated split. Throughput requires elapsed wall time, not summed concurrent request latencies."}
