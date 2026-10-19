"""Known-effect statistical checks and exact accounting fixtures."""
import unittest
import numpy as np
from policy_rlaif.evaluation.statistics import paired_family_bootstrap, holm_adjust
from policy_rlaif.evaluation.costs import aggregate_costs

class StatisticsCostTests(unittest.TestCase):
    """These synthetic experiments validate estimators, not moderation performance."""

    def test_coverage_for_known_mean_effect(self):
        """Fixed-seed simulation: nominal 95% coverage must be within 0.10 over 80 trials."""
        randomizer = np.random.default_rng(31)
        covered = 0
        for trial in range(80):
            effects = randomizer.normal(.3, 1, 60).tolist()
            result = paired_family_bootstrap([0]*60, [0]*60, effects, [str(i) for i in range(60)],
                iterations=400, seed=trial, metric=lambda gold, values: float(np.mean(values)))
            covered += result["lower"] <= .3 <= result["upper"]
        self.assertLessEqual(abs(covered/80 - .95), .10)

    def test_pairing_and_holm(self):
        """Whole-family pairing preserves identical predictions; Holm is monotone."""
        result = paired_family_bootstrap(["allow","block"]*2, ["allow","block"]*2,
            ["allow","block"]*2, ["a","a","b","b"], iterations=100)
        self.assertEqual((result["lower"], result["upper"]), (0,0))
        self.assertEqual(holm_adjust({"a": .01, "b": .04, "c": .03}), {"a": .03, "b": .06, "c": .06})
        with self.assertRaisesRegex(ValueError, "independent families"):
            paired_family_bootstrap(["allow"]*2, ["allow"]*2, ["block"]*2, ["a"]*2)

    def test_costs_count_failed_attempts_and_exclude_cache(self):
        """Missing costs stay null; resumed duplicate updates are rejected."""
        train = [{"step":1, "gpu_seconds":3600, "generated_tokens_including_discarded":50,
                  "attempted_groups":4, "zero_advantage_all_attempts_ratio":.25}]
        calls = [{"input_tokens":10,"output_tokens":5,"error":"ValueError","cache_hit":False},
                 {"input_tokens":10,"output_tokens":5,"cache_hit":True}]
        result = aggregate_costs(train, calls, [{"latency_seconds":2},{"latency_seconds":4}],
            accounting={"hourly_usd":4,"teacher_gpu_hours":.5,"teacher_queries":1,"inference_wall_seconds":4})
        self.assertEqual(result["teacher_tokens"],15)
        self.assertEqual(result["total_training_cost_usd"],6)
        self.assertEqual(result["inference_throughput_queries_per_second"],.5)
        self.assertEqual(result["generated_tokens_including_discarded"],50)
        self.assertIsNone(result["samples_to_target_f1"])
        self.assertIsNone(aggregate_costs([],[],[])["total_training_cost_usd"])
        with self.assertRaisesRegex(ValueError,"duplicate"):
            aggregate_costs(train+train,[],[])
