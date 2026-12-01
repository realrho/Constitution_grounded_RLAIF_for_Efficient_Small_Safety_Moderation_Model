# H100 deployment and credential precheck failures

**Outcome: two authorized deployments succeeded; both stopped before installation
or model execution.** These are host/credential checks, not new G1 results.

| Attempt | Observed injected credential format | Outcome |
|---|---|---|
| R2, Pod `rxyq55j43gt07k` | Both values were the same public variable identifier | Precheck exit 2; no installation, download or model call |
| R3, Pod `jdamr75ile0xbv`, after the user confirmed editing the values | Distinct values, both containing internal whitespace; removing outer whitespace would not fix their format | Precheck exit 2; only the small hash-verified checker was uploaded; no repository/model transfer or model call |

Both deployments used AP-IN-1 H100 80GB HBM3 at $3.99/hour, a 300GB temporary
persistent disk and a 30GB container disk. `nvidia-smi` reported 81559 MiB, driver
595.91.07 and initial memory use 0 MiB. Initial free disk was 279.397 GiB, above
the required 120 GiB. This does not establish PyTorch/vLLM or model execution.

The credential checker was byte-identical to source `f290bbd`. It rejected
syntax before contacting Hugging Face. Diagnostic output contained only format
predicates, never values, secret hashes, lengths or reviewer/account identities.
No automatic trimming, credential substitution or fallback authentication occurred.

R2 evidence has 10 verified archive members and the byte-identical original
1,451-member preparation archive. R3 has 11 verified members. Both were copied
locally and all hashes verified before terminating only the new Pods and temporary
disks (204 responses, then GET 404). Original resources and the Japanese network
volume remain. The budget guard is paused. Conservative cumulative cost at the
last cleanup was **$26.11 of $40**, including prior carry-forward and storage
allowances; this is not a settled bill. Retained storage continues to accrue.

The original **138 Teacher records and 548 Student responses remain unchanged**.
No new RRD proposal, bank, covariance, weights, learning, validation reassessment,
49,000-reference generation or final-test evaluation ran. Earlier capacity refusal
and model failures remain preserved separately.

After R3, the user again confirmed correcting the actual values. The authorized
R4 allocation request was rejected for unavailable capacity (HTTP 400); no Pod
was created and no automatic retry followed. The latest correction therefore
remains unverified. This allocation refusal added no GPU cost.

Next: verify the corrected Secret **Value** fields on the next approved boot.
`HF_TOKEN` must be an issued Hugging Face token, and `MODEL_API_KEY` a distinct
random secret of at least 32 characters; neither may contain whitespace, instructions
or variable names. Do not put secret values in chat, logs, Git or the handoff.
Then follow the [approved continuation](../../../docs/archive/runpod-pilot-v8.md#0-required-checks),
with the cumulative budget carried forward and the same stop-on-error boundary.

[Publication checks](verification.json) rechecked both archives and the unchanged
parent, configuration and documentation links. Both manuscripts were rebuilt and
their changed pages inspected. The preceding 255-test local suite is historical
verification; it was not rerun for these documentation-only changes.

[Measured metadata and hashes](summary.json) ·
[Prior contract correction](../rrd-v8-contract-20261104/README.md) ·
[Readiness](../../../RESEARCH_STATUS.md) · [Runbook](../../../configs/gpu_runbook.md)
