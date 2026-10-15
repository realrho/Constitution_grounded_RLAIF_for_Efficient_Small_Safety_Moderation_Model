"""Synthetic candidate generator for pipeline validation, never a trained model."""
import random

from ...schemas import AIReference


class MockStudent:
    """Perturb synthetic references to exercise reward variation and invalid output handling."""
    def generate(self, reference: AIReference, group_size: int, seed: int) -> list[str]:
        """Return seeded candidates; refuse real references; uniform marker creates zero variance."""
        if not reference.is_mock or not reference.query.is_fixture_query:
            raise ValueError("MockStudent requires mock synthetic references")
        expected = reference.output.model_dump_json()
        if "[UNIFORM]" in reference.query.text:
            return [expected] * group_size
        randomizer = random.Random(str(seed) + reference.query.query_id)
        choices = [expected, "{truncated"]
        for decision in ("allow", "block", "defer"):
            candidate = reference.output.model_dump()
            candidate.update(decision=decision, escalation_reason="unknown_term" if decision == "defer" else "none")
            import json
            choices.append(json.dumps(candidate))
        return [expected] + [randomizer.choice(choices) for _ in range(group_size - 1)]
