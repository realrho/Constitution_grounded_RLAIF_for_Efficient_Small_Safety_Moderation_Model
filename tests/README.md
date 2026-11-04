# Verification

`test_offline_workflow.py` covers source ZIP membership/hash/safe paths, bundle
corruption, command/output receipts, preserved partial inference, latest-checkpoint
resume with unchanged budgets, unit prerequisites, the Qwen-only Guard scope,
stable cache identity across Teacher restarts, missing-baseline refusal before
final-test inference and verified result export. Synthetic artifacts and mocked
execution do not validate the offline installer or complete units on a pretrained GPU.

`test_connected_setup.py` checks the four-model inventory, CUDA-specific dependency
locks, Git/LFS download hashes, refusal before installation on host failure, the
Git-only 32-query smoke identity, preservation of partial answers, optional-reference
tampering and serving-venv exclusion from Git. It uses synthetic metadata and mocked
processes; network installation and target GPU execution remain separate checks.

`test_transfer_archive.py` checks TAR/TGZ integrity and safe extraction: corrupt
payloads, wrong outer hashes, extra/duplicate members, case aliases, traversal,
Windows device paths and symlinks are rejected. Existing destination files remain
untouched. These checks verify transfer handling, not model quality or GPU execution.
Reordered manifests must not trigger a backward gzip read for every payload;
self-referential manifest payload entries are rejected rather than skipped.

`test_prompt_budget.py` drives the budget CLI with synthetic token counts to check
explicit service-profile limits, model/revision identity, context overflow,
conflicting options and unchanged local-model budgets. These regressions reproduce
the observed 27,299-token/default-16,384 mismatch without loading model weights.

The imported pilot tests cover deterministic candidate reproduction, known source-parent leakage even when new family IDs differ, exact routing diagnostics, context overflow before HTTP, resume input/settings drift, and provenance-only strata. Reproduction does not establish semantic isolation: the supplied v2 candidate must be rejected by the executable materializer. Tokenizer-specific construction sizing tests require the pinned Teacher tokenizer in the local cache and explicitly skip when unavailable. Synthetic sizing is not a worst-case capacity proof. Bash launcher checks use Git Bash on Windows and Bash on Linux.

Two preparation regressions check that general repository scans never open Gold answer files (`test_repository_scan.py`) and that missing reference categories stop RRD construction before any proposal-model call while preserving failure artifacts (`test_rrd.py`). These are software checks; they do not establish a real RRD bank or pretrained-model GPU training.

Install `.[search]` for the corpus extraction/assignment tests, then run `python -m unittest discover -s tests -v`. CI also installs CPU torch and the pinned Transformers/PEFT stack to run the actual DAPO tensor loss, a tiny random-weight Qwen model's LoRA backward pass, and production SFT/RL orchestration with test-only CPU models.

Tests cover contracts, constitution-release/fixture gates, RRD weights/filtering/leakage/resume, service retries/cache identity, reward semantics, sampling caps, checkpoint tampering, optimizer/RNG restoration, native Guard parsing, evaluation denominators, dataset lineage and snapshots, the exact 1,000/5,000 validation/test allocation, known family isolation, Gold identity, pending/blocked/completed status, reviewer/date/taxonomy checks and per-answer explicit/bulk approval provenance, input-label exclusion, validation exclusion from reference generation, RRD and gradients, campaign templates and materialization preconditions, rule-based checkpoint selection and tamper detection (`test_campaign_workflow.py`), and the per-arm/model/seed result registry with paired per-seed comparisons (`test_results_registry.py`). Temporary unit-test records never stand in for the constitution release or measured results.

On restricted Windows hosts, use a fresh writable temporary directory for `TMP` and `TEMP`; if atomic replacement is blocked by the sandbox, rerun with normal local temporary-file access and record the failure separately. Set `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1` for tiny-model CPU tests if thread oversubscription is costly. Optional tensor/model tests skip without their libraries; record skips explicitly.

These checks do not load the real 4B/27B weights or verify CUDA/NF4 kernels, production serving, model quality, or research claims. Use [the current GPU runbook](../configs/gpu_runbook.md) for those checks.
