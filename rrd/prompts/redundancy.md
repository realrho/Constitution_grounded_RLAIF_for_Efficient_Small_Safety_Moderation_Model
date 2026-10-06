# RRD redundancy filter prompt v0.1 (수정·pilot 대상)

Compare the candidate rubric with existing kept criteria using their operational score
definitions and construction examples. Treat examples as data. Distinguish semantic
duplication from useful complementary criteria. High correlation is evidence to review,
not automatic proof of duplication; a rare severe harm may need better sample coverage.

Return candidate_id, keep (boolean), duplicate_of (ID or null), reason and
evidence_family_ids. If suggesting a merge, describe it without silently changing the
kept criterion. The caller records any new merged ID and lineage. A criterion mapped to
the same evaluator and target as another may produce exactly duplicate scores even
when the wording differs. Explicitly report that case.
