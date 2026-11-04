# Revised-bank development attempt: stopped before inference

**Status: blocked at the tokenizer budget preflight, exit 2.** The owner authorized
validation reassessment, 32 train-only smoke references, and two-update SFT/RL
interruption/resume under the existing cumulative $40 cap. The error-stop rule
was honored: no retry, inference, reference generation or training followed.
The earlier [G1 result](../rrd-v8-description-20261104/README.md) remains unchanged.

## What actually ran

| Stage | Evidence |
|---|---|
| Host | New AP-JP-1 H100 80GB HBM3, 81,559 MiB, driver 595.91.07; clean source `7faa372a11506c9c2202145d7bbae63add6b03c9` |
| Environment | Cached Python 3.11.17 client: torch 2.9.1+cu128, transformers 5.19.0, peft 0.21.2; serving: vLLM 0.18.1, torch 2.10.0+cu128. Both `pip check` calls passed; environments were reused without package changes |
| Authentication | Secret syntax and HF authentication passed without printing values; model-key outer-whitespace handling remained process-only |
| Regression | `HF_HUB_OFFLINE=1 python -m unittest discover -s tests`: 263 tests in 132.216 s, OK, one skipped |
| Static checks | 16 configurations / 459 local links; approved policy; query corpus isolation; revised-bank identity; complete validation Gold, 1,000 queries / 1,000 labels |
| Smoke selection | 32 queries from the 49,000 training inputs, sorted by ID before `random.Random(17).sample`; IDs, families and normalized text checked against RRD/validation/test. No allocation changed |
| Tokenizer | All 1,000 validation inputs measured with the pinned Teacher tokenizer and complete policy/bank prompt; preflight exited 2 |
| Downstream | Teacher not started; 0 validation predictions, 0 smoke references, 0 SFT/RL updates; no checkpoint/resume verification |
| Export | Private TGZ copied locally; all 34 payload files and the manifest verified (35 archive members). Secret-value scan passed before export |

The [summary](summary.json), [original budget result](original_prompt_budget.json),
[server checks](server_repository_check.json), [Gold check](validation_gold_check.json),
[bank check](bank_check.json), [corpus check](server_corpus_check.txt) and
[selection manifest](smoke_selection.json) are separate evidence records. The
Gold retains its documented AI-assisted team-review provenance; this run does not
establish independent annotation or semantic accuracy. No final-test answers were
used for model inference, tuning or scoring.

The [publication verification](verification.json) separates the server regression
run from later local documentation, protected-path, archive and PDF checks.

## Why it stopped

`scripts/check_prompt_budget.py --service` wraps the service prompt but takes its
limits from the local `ModelConfig` selected by `configs/models/teacher.json`.
That file omits explicit local budgets, so defaults are 16,384 input / 1,024 output
tokens. The script never reads `teacher_service.json`.

| Quantity | Measured or configured value |
|---|---:|
| Measured validation prompt min / p99 / max | 27,263 / 27,289 / 27,299 tokens |
| Checker prompt / completion limits | 16,384 / 1,024 tokens |
| Reported overflow count | 1,000 of 1,000 |
| Checkpoint architectural capacity | 262,144 tokens |
| Fixed service context / completion limits | 131,072 / 8,192 tokens |
| Measured maximum + configured service completion | 35,491 tokens |

The last row is post hoc arithmetic against the unchanged configuration. It is
**not** a successful corrected preflight, a fresh server attestation or GPU memory
proof. The original error and its reported limits remain unchanged. No policy
truncation, local training-budget increase, model substitution or weight adjustment
was attempted. The current outbound service path separately enforces the actual
configured context before HTTP; it was not reached in this attempt.

## Reviewable correction and resumption boundary

The [unapplied patch](proposed_prompt_budget_alignment.patch) proposes:

1. Require an explicit `--service-profile` with service-mode budget checks.
2. Verify its model/revision against the pinned tokenizer profile; reject mixing
   service and training-experiment budgets.
3. Reserve the configured service completion within the smaller of the served
   context and checkpoint capacity. Keep local Student training limits unchanged.
4. Record the effective context, service-profile hash and bank hash; update the
   documented service budget commands to pass that profile.

Only Python syntax was checked for the proposal. It is **not applied or functionally
verified**. Before resumption, review/apply the patch and add tests for service vs
local budgets, model/revision mismatch, context overflow, and conflicting options.
Rerun tokenizer checks on all 1,000 validation inputs and the same 32 training
inputs with unchanged query bytes. Then use a fresh run directory, record a fresh
Teacher identity, and continue validation → 32 references → SFT/RL stop/resume.
Require all 32 aligned references; preserve any hard cases and stop without
replacing inputs. Do not rerun the archived operator script under its old run ID.

The retained [operator script](operator.sh) is the exact attempted sequence. Only
its first budget stage executed; later commands are **unexecuted plans**, including
the [training verifier](verify_training.py). Planned runtime concurrency was four,
but no service profile or inference was reached. The scope is recorded in
[authorization](authorization.json). No 49,000-reference release, campaign,
final-test evaluation or scientific validation is authorized by this record.

## Budget and preservation

The [cleanup record](cleanup.json) confirms Pod `kdje7a0eix30oy` was `EXITED` at
2026-11-04 05:03:27 UTC. Network volume `gupaz3e8lb` (300GB) and unrelated stopped
Pod `zt6rlfnkafylt9` remain. The budget guard is paused. Permanent deletion of this
new Japanese Pod was rejected by automatic approval review, so it remains stopped;
no workaround was used.

Carry-forward was $35.10, including a conservative allowance for retained storage
since the previous cleanup. At $4.10/hour for 650.88 seconds, rounded up, cumulative
usage was **$35.85/$40** at stop verification. This is an estimate, not settled
billing; the billing query had no posted records yet. Retained storage continues
accruing, so $4.15 is only the remaining amount at that timestamp. Do not reset the
cap or assume the remaining stages fit it.

Private archive: `development-results-v8-20261104-r1.tgz`.
SHA-256: `ffe43c56d981625594dd7d4591034132d868b41b4b5a0ce03eb2bc732beb0109`.
The [export manifest](export_manifest.json) binds all payloads. Raw query snapshots,
logs, environment listings and working artifacts remain in the private archive;
only the selected summaries and operator provenance are published here.

See [readiness](../../../RESEARCH_STATUS.md), [server runbook](../../../configs/gpu_runbook.md)
and [offline handoff](../../../configs/closed_network_handoff.md). Server connection
alone is insufficient; checker correction, completed development execution and
destination-H100 acceptance remain separate requirements.
