# V5 setup attempt before the RRD pilot

**Setup exited 1 before A. No Teacher or Student calls, G1 gate result, bank or training result exist for this attempt.** The v5 inputs and resource budget were approved; this failure does not revoke that approval or constitute a BLOCKED gate result.

The source was `da084d3fa08fb69d60c7d6b66b68a42f7145f1c1`, with a clean server worktree. Local candidate/approval tests (38), check-only (approved, 8/136 inputs, zero known conflicts), 16 configurations and 241 local links passed. GitHub Actions run 41161335972 passed CPU and paper checks. These are separate from server checks.

On the new H100, the client environment installed successfully and passed `pip check`; PyTorch reported 2.9.1+cu128, CUDA 12.8, H100 and bf16 support. Setup then failed at the serving environment's `pip check`, before its version-import check, unit tests or validators. No model was loaded.

## Reproduced cause

The operator wrapper exported the new repository's `src` directory as `PYTHONPATH` for the entire setup process. This made the serving interpreter discover client package metadata requiring `pydantic==2.13.5`. The separate vLLM 0.18.1 environment has pydantic 2.14.1, satisfying its own `pydantic>=2.12.0` requirement, and has no installed `policy-rlaif` distribution.

| Read-only reproduction | Exit | Result |
|---|---:|---|
| Serving `pip check` without caller `PYTHONPATH` | 0 | No broken requirements |
| Same command with client `src` on `PYTHONPATH` | 1 | Client pydantic pin incorrectly included |

This is operator environment contamination, not evidence that the repository or vLLM dependency pins must be changed. The initial dependency-conflict diagnosis was corrected after these measurements. The proposed fix removes only that global path injection from the operator setup/launch wrappers; the new client venv already has an editable install of this exact source. No fix or retry was applied because the execution instruction requires preserving errors and stopping before changes. A separate owner confirmation was requested for this narrow correction.

## Preservation and limits

The raw setup archive is retained privately as `setup-results-rrd-v5-20261031-r1.tgz`, SHA-256 `f51f0d053a2a407dbac961a0669cd4fbc066204375294d05fac48dbd4599d17d`. Server/local hashes, all 27 archive members and the internal hash manifest were verified. A limited HF-token/private-key signature scan found no matches; it is not a comprehensive secret audit. Raw working logs, venvs and caches are excluded from Git.

Pod `e4d4tkzvpvlxwq` was stopped and independently read back as EXITED after local preservation. Network volume `gupaz3e8lb` remains 300GB. Allocation lasted approximately 27 minutes; the conservative GPU/storage estimate is $1.83, not an invoice. The $40 cap was not reached. Continuing volume retention remains billable.

[Machine-readable record](summary.json), [approval](../../../drafts/rrd-candidate-v5/approval.json), [readiness](../../../RESEARCH_STATUS.md), [runbook](../../../configs/gpu_runbook.md). The 49,000-reference release, complete RRD bank, real learning/resume and scientific performance remain unverified.

## Later resolution (2026-10-31)

The owner instructed continuation after this diagnosis. Removing global client
`PYTHONPATH` from the operator wrappers resolved setup; 226 server tests passed.
The [subsequent A run](../rrd-v5-a-20261031/README.md) stopped at the unchanged
route gate with 7/8 matches. The original setup-failure evidence above is retained
as recorded; its proposed next action is historical, not the current readiness state.
