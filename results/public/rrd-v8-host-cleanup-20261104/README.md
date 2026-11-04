# Obsolete Pod cleanup and H100 precheck

**Outcome: cleanup and deployment completed; inference did not start.**
The owner explicitly requested deleting unnecessary previously deployed GPUs and
deploying a new H100 SXM to continue the existing G1-only task.

Four stopped Japanese project Pods were terminated after their results had been
preserved: `ytlutdksv8peuc`, `e4d4tkzvpvlxwq`, `db2aozc080bkaf` and `ay89nan6rp98cz`.
Each delete returned 204 and the complete Pod listing confirmed their absence.
The 300GB network volume `gupaz3e8lb` remains. Unrelated stopped Pod
`zt6rlfnkafylt9` was retained because its contents and purpose were not established
as disposable. This new cleanup authorization supersedes prior Pod-retention
instructions; historical records of earlier retention remain unchanged.

New Pod `e2q53ir3erxp46` was allocated in AP-IN-1 at $3.99/hour with a 300GB
temporary persistent disk and 30GB container disk. Host checks measured one H100
80GB HBM3, 81559 MiB, driver 595.91.07, zero initial GPU memory use and 279.397 GiB
free disk. The exact credential checker from clean source `3ef4106` was uploaded
before the repository or preparation archive.

The credential precheck exited **2** before installation, authentication requests
or model calls. `HF_TOKEN` now passes syntax; `MODEL_API_KEY` has outer whitespace,
no internal whitespace, and would pass syntax after outer whitespace removal.
Only these predicates were emitted. HF authentication and actual model access
remain unverified. No value was printed, saved, trimmed or substituted.

The owner subsequently [approved](wrapper_authorization.json) removing outer
whitespace only from `MODEL_API_KEY` in the process environment. The exact
[approved wrapper](approved_run_with_pod_env.py) is prepared locally and syntax
checked; it changes neither stored Secrets nor any other injected field. Its hash
is recorded, and the same change does not need repeat approval. The first failed
precheck remains unchanged.

The [next allocation request](capacity_after_approval.json) was refused for
unavailable capacity (HTTP 400) without creating a Pod or adding GPU cost. No
retry followed. The approved wrapper has **not executed on a Pod** and actual
HF authentication/model access remain unverified. Recheck capacity and cumulative
budget on an explicitly resumed attempt, then run the credential check through
this wrapper before installation or model calls.

[Local wrapper verification](wrapper_verification.json) checks the exact approved
diff and syntax, using synthetic values for the single normalization statement.
It does not execute the Pod environment reader or prove authentication.

All 11 archive members and checker identity were verified locally before deleting
the new Pod and temporary disk (204, then GET 404). The budget guard is paused.
Conservative cumulative usage at cleanup was **$26.51 of $40**, not settled billing;
retained network storage continues to accrue. No retry followed the failure.

Original Teacher 138 records and Student 548 responses remain unchanged. No new
G1 result, RRD bank, covariance, weights, training, 49,000-reference generation or
final-test evaluation exists. These are operational checks, not scientific results.

[Measured metadata and archive hash](summary.json) ·
[Previous prechecks](../rrd-v8-secret-precheck-20261104/README.md) ·
[Readiness](../../../RESEARCH_STATUS.md) · [Runbook](../../../configs/gpu_runbook.md)
