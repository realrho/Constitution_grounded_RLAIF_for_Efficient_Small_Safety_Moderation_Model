# Main campaign: run `fast1`

The final campaign ran from 2026-11-16 to 2026-11-25 on a closed-network server with
one H100 80GB, under the protocol amended by `amendment-2026-11-10-schedule-reduction`.
Its 12 result records are in the [results registry](../../README.md). This folder
records the [approval of the amendment](approval.json), the
[execution events](operations.json) and the [checks](verification.json) made when the
records entered this repository.

## Executed scope

| Arm | Frozen seeds | Executed seeds |
|---|---|---|
| B2-1 AI-SFT, 2,000 steps | 17, 29, 43 | 17, 29, 43 |
| B2-2 AI-SFT, 4,000 steps | 17, 29, 43 | 17 |
| B3 scalar RLAIF | 17, 29, 43 | 17, 29, 43 |
| B3p scalar RLAIF with penalties | 17, 29, 43 | not run |
| B4 RRD RLAIF | 17, 29, 43 | 17 |
| B4_no_dynamic RRD RLAIF without Dynamic Sampling | 17, 29, 43 | not run |

The evaluation-only arms B0 (untrained Student), B1 (Qwen3Guard-Gen 4B and 8B) and B5
(Teacher) are registered as well. The amendment also changed three execution settings:
the Student loads bf16 base weights with LoRA instead of NF4 QLoRA, evaluation decodes
left-padded batches of eight queries, and each RL group samples its four candidates in
one generate call. Steps, learning rates, rewards, the RRD bank and its weights, the
Teacher, seed values, the evaluation grid, checkpoint selection, the statistical plan
and the test access boundary are unchanged.

The campaign ran commit `e76411b` plus the execution patch. The source archive named
in the run's operator lock is byte-identical to that commit with the 16 patched files
of this repository, and [`configs/protocol.json`](../../../configs/protocol.json) keeps
the executed bytes (SHA-256 `f7923faeef3326b79809b5024e90e7d474e40ee66c86ca6b1ea5d69106b9f9fc`).
Its amendment entry therefore still reads `proposed`; the approval is stated in
[approval.json](approval.json).

## Final-test results

Binary decision macro-F1 on the 5,000 final-test queries, scored against the Gold
release, from [the index](../../index.jsonl):

| Arm | Model | Seed | Macro-F1 |
|---|---|---|---:|
| B0 (untrained Student) | Qwen3.5-4B | fixed | 0.8296 |
| B1 (public guard) | Qwen3Guard-Gen-4B | fixed | 0.8288 |
| B1 (public guard) | Qwen3Guard-Gen-8B | fixed | 0.8247 |
| B2-1 (AI-SFT, 2,000 steps) | Qwen3.5-4B | 17 | 0.8831 |
| B2-1 (AI-SFT, 2,000 steps) | Qwen3.5-4B | 29 | 0.8609 |
| B2-1 (AI-SFT, 2,000 steps) | Qwen3.5-4B | 43 | 0.8833 |
| B2-2 (AI-SFT, 4,000 steps) | Qwen3.5-4B | 17 | 0.8782 |
| B3 (scalar RLAIF) | Qwen3.5-4B | 17 | 0.8620 |
| B3 (scalar RLAIF) | Qwen3.5-4B | 29 | 0.8729 |
| B3 (scalar RLAIF) | Qwen3.5-4B | 43 | 0.8604 |
| B4 (RRD RLAIF) | Qwen3.5-4B | 17 | 0.8746 |
| B5 (Teacher) | Qwen3.8-27B | fixed | 0.8747 |

Seed means: B2-1 0.8758 (sample SD 0.0129) and B3 0.8651 (sample SD 0.0068). B2-2 and
B4 have one seed, so they have no standard deviation.

The frozen Holm family has 12 confirmatory tests. Four were observed: B3 vs. B2-1 at
seeds 17, 29 and 43, and B3 vs. B2-2 at seed 17. The other eight need arms or seeds
that were not run and count as p = 1. After the Holm correction one test rejects the
null hypothesis, and it is against RLAIF: B3 is lower than B2-1 at seed 43. The
comparison reports ([with the 4B guard](../../comparisons/final_test_comparisons-qwen_guard_4b.json),
[with the 8B guard](../../comparisons/final_test_comparisons-qwen_guard_8b.json)) hold
every interval and p-value; the [manuscript](../../../paper/README.md) reports the full
results and their limits.

## Execution notes

- **Stages.** By the stage receipts, acceptance took 0.7 h of wall-clock time, the SFT
  stage 56.4 h, the RL stage 119.9 h and the final evaluation 37.4 h.
- **Reference release.** Training used the release that run `first` generated before
  the amendment: 47,693 accepted references and 1,307 hard cases from 49,000 inputs.
  Run `fast1` registered that release instead of regenerating it.
- **Completion cap.** Three accepted references were longer than the Student
  completion cap of 512 tokens. The operator moved them to hard cases and kept the cap
  and the protocol; the counts above include this move.
- **Pre-campaign check.** On 32 validation queries, batch sizes 1 and 8 gave the same
  decision and category for 31 rows and the same raw output for 21. The pass threshold
  of 29 rows was set by the operator and is not part of the protocol.
- **Export.** The repository's export refused the transfer manifest as larger than
  10 MiB, so the results left the server as a plain tar.

## Kept outside this repository

The eight selected LoRA adapters, per-query predictions, rollout and training logs,
the Teacher request cache, the reference release and the operator's logs and notes are
private. The run records carry their hashes, and [verification.json](verification.json)
lists the adapter identities. The operator's notes contain infrastructure details and
are not reproduced here.
