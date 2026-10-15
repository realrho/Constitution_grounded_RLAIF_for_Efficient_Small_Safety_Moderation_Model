# Research readiness and repository audit

Audit date: **2026-10-16**. Inspected baseline: `9b563dc` on `codex/search-query-corpus`; the working tree was clean at entry. This report records the audited source and local verification; publishing these changes does not establish GPU execution. Older reports were treated as claims and checked against current code.

**Verdict: conditionally ready for an external server smoke test. Server connection is not the only remaining requirement.** The current SFT/DAPO implementation and repository integration have local verification, but real model access, policy approval, qualified Teacher, independent evaluation data, a real RRD bank/reference release, and CUDA execution remain prerequisites. A full scientific experiment also requires a frozen protocol.

## End-to-end status

| Stage | Implemented and locally verified | External verification or missing prerequisite |
|---|---|---|
| Environment/configuration | Strict config schemas, pinned dependencies, preflight, no-weight checks | Actual driver/CUDA/NF4/BF16/VRAM, model access/licenses, serving software and credentials; local torch is CPU-only |
| Data | 56,000 published query candidates; counts, 70/20/10 style allocation, parent lineage, exact isolation and snapshot freezing checked | Semantic-family/naturalness/privacy review; independent qualification and validation inputs; Human Gold labels |
| Constitution/retrieval | 41 clauses, 13 harm categories, source/coverage/hash/table checks; full-policy context and overflow rejection | Human clause-level approval remains pending; no learned/semantic retriever is claimed |
| Teacher/service | JSON service, bounded retries/cache/attempt ledger, actual-endpoint qualification inference, train-only reference generation and hard-case handling | Verify deployed weight revision and serving options, freeze qualification criteria, evaluate independent Gold and record a reviewed pass |
| RRD | Bounded construction/filtering/coverage, executable catalog, WU covariance weighting, provenance and resume tests | Real bank absent. Actual proposal quality, category coverage, score variation and nonnegative WU weights remain untested |
| Student/SFT | Pinned loader and adapter identity, completion-only loss, actual CPU tensor/optimizer and tiny Qwen LoRA backward tests | Real 4B pretrained weights, long-context backward, NF4 and GPU checkpoint saves/reloads untested; B2 checkpoint absent |
| Rewards/sampling/RL | Scalar matrix, structured criteria/penalties, raw-softmax sampling, advantage/loss math, post-reward bounded selection, truncation masking and production-loop CPU tests | Real rollout reward variation, dynamic-batch completion, nonzero GPU gradients, memory/throughput and cost unmeasured |
| Checkpoint/resume | Staged publication, byte hashes, source/library/input locks, optimizer/RNG restore; CPU uninterrupted/resumed updates agree | Actual PEFT/NF4 adapter reload and GPU numerical reproducibility need server checks |
| Evaluation | Native Guard parsers, actual Teacher service path, ID/hash alignment, invalid/truncated denominators, adapter identity, Gold counts and seed summaries | Real Guard/Teacher/Student inference, independent annotation quality, measured latency/VRAM and all scientific results outstanding |
| Campaign analysis | Protocol and qualification templates retain unresolved fields | Validation selection rules, compute matching, seeds/budgets, paired family interval/multiplicity decisions; automatic campaign checkpoint selection and inferential statistics await those decisions |

“Implemented” does not mean “successfully executed on the intended server.” “Measured” evaluation requires declared real predictions and independent Gold; it does not establish annotation correctness or scientific validity. No full campaign or real model generation/training was launched during this audit.

## Repository-side fixes

1. **Prompt budget:** The pinned Qwen3.5-4B tokenizer measured all 1,000 rubric prompts at **10,908–11,019 tokens**. All exceeded the old 8,192 limit. Real experiment profiles now use 16,384; rechecking the same 1,000 inputs produced zero overflow, with a 512-token completion allowance. This downloaded only tokenizer/config assets, not model weights. Teacher/final-bank and full campaign inputs still need their exact budget checks.
2. **RRD request overflow:** The old minimum RRD payload was **134,086 characters before examples**, above the default 100,000-character cap. Structured clause text already contains the full Constitution, so construction now omits the duplicate `raw_text` representation, versions the prompt as `moderation-rrd-v2`, and records service configuration in its lock. The Teacher profile explicitly allows 300,000 characters. This is a request guard, not a claim of token/VRAM fit.
3. **On-policy sampling:** Reset inherited generation filters and penalties to an unfiltered temperature-one softmax. A real local HF generation test checks that generation scores equal raw logits. Backward uses activation checkpointing in train mode after rejecting nonzero RL dropout.
4. **Training and provenance gates:** Continued-SFT now requires B2 initialization; base initialization cannot silently load an adapter. Adapter metadata must match the base ID/revision. References must bind a pinned Teacher, consistent prompt provenance and context reconstructed from the frozen Constitution. Unsupported full-parameter resume/float16 training fails explicitly.
5. **Checkpoint evidence:** Atomically publish complete checkpoint directories with hashes, optimizer, RNG and update metrics. Resume checks the latest complete checkpoint, step, source/dependency/input identity and bytes, recovers a missing last metrics-log record, and rejects conflicting metrics. `--stop-after-step` permits a genuine interruption under a fixed step budget; no-op resume is rejected. SFT token usage and per-step peak memory are recorded. Large files are hashed as streams.
6. **Evaluation/service integration:** Added `infer --kind teacher --service ...` for the deployed Teacher; predictions bind adapter-content and training-lock hashes. Truncated output gets no credit, independent-Gold defer precision is enabled, and Gold counts are retained. Prediction writing is linear append rather than repeated whole-file rewriting. Restarted failed service calls retain earlier attempt ledgers. Existing metric files cannot be overwritten silently.
7. **One active training backend:** Removed the unused legacy TRL implementation, its conflicting dependency extra and `train` command. It lacked configured dynamic sampling and the current approval path. All maintained arms use `train-external` and the full bundle approval gate. Historical code and citations remain in Git/bibliography.

These changes retain the research design: the same fixed Teacher references, common B2 initialization, scalar/RRD comparisons, uniform/manual controls, invalid-output floor, category coverage, rejection of negative weights, and independent test boundaries. No policies were approved and no results or labels were invented.

## Local verification evidence

The local environment is Python 3.12.14, torch 2.9.1+cpu, Transformers 5.19.0, PEFT 0.21.2, Accelerate 1.15.0, numpy 2.2.6 and pydantic 2.13.5, with the pinned search dependencies installed. CUDA and bitsandbytes were not available here.

| Check | Observed result |
|---|---|
| `python -m unittest discover -s tests -v` | 85 tests passed, no skips; CPU loss/optimizer, tiny random-weight HF model, production-loop test substitutes, service/contract/data/evaluation tests |
| Production-loop resume | Two SFT and two RL updates on tiny CPU substitutes; interrupted/resumed final tensors equal uninterrupted tensors; missing last metrics recovered; conflicting metrics, changed inputs/bytes, no-op resume, all-truncated groups and exhausted caps rejected |
| `policy-rlaif demo` | Completed with `is_mock=true`, `research_results_measured=false`; no real training |
| Schema export / compileall / pip check | Passed; no broken installed requirements |
| Policy and generated-table validators | Passed; policy hash remains `22b38b22ac50f5a6fbb322ee890c4a17e4602a2fb7c59c3448dfa74b8e7da707`; `training_approved=false` |
| Corpus validator with `--verify-parent` | All 56,000 candidates passed lineage/count/style/exact-isolation checks; no semantic-independence or Human-Gold claim |
| Query freezing | New ignored audit snapshot contains train 50,000 / rubric 1,000 / test 5,000 and completion manifest |
| Pinned Student tokenizer check | 1,000 complete policy prompts fit the corrected 16,384-token budget; no model weights or CUDA used |
| Preflight / approved-policy gate | Expected nonzero failures for unresolved settings, approval, qualification, CUDA/dependencies and campaign protocol |
| Repository checks | 130 local Markdown targets/anchors, 17 configuration schemas and remaining-Korean exceptions checked; external URLs are not exhaustively re-fetched |
| English manuscript | XeLaTeX/BibTeX build succeeded, 16 pages rendered and visually reviewed; no missing glyphs, unresolved citations or overfull boxes; minor underfull-spacing/font-substitution warnings remain |
| Git whitespace check | `git diff --check` passed |

Initial Windows sandbox runs encountered temporary-file access/atomic-replacement errors. The complete suite was rerun with normal local temporary-file access; those environmental failures are not reported as successful tests. Detailed local logs are in ignored `tmp/audit-*`; those are software-verification artifacts, not research results.

## Documentation inventory and retained Korean

The maintained entry points are [README](README.md), this report, [setup](configs/README.md), [server handoff](configs/gpu_smoke.md), [architecture](src/policy_rlaif/README.md), [data/annotation](data/annotation.md), and the unique [Constitution](constitution/community_guidelines/README.md) and [corpus](data/corpus/english_search_v2/README.md) methodologies. Fifteen repetitive folder READMEs were folded into these guides; location-specific release/privacy indexes remain. The duplicate Korean manuscript was removed because the maintained English manuscript already contains its translated research content. The original proposal, citations, source ledger, dataset text/provenance, licenses and experiment records were preserved.

All maintained repository-authored Korean explanations were translated. Remaining tracked Korean is intentional:

- Original author names in the English manuscript source/PDF; verified romanizations were not supplied.
- Two Unicode-offset test-data lines, needed to test mixed Hangul/emoji code points.
- Two `.gitignore` entries naming an existing local source directory; changing the names would break ignore compatibility.
- The original Korean `references/research_proposal.pdf`, preserved as supplied source evidence.

The two ignored historical slide decks in `output/pptx/`, the ignored local proposal copy, original source captures, and preexisting local generated artifacts were inventoried and left intact. They are historical/private assets outside the maintained tracked documentation, and may still contain Korean. No notebooks are tracked. `scripts/check_repository.py` reports the explicit text exceptions and detects new untranslated explanations.

## Remaining decisions and exact next action

1. **Policy reviewers:** complete clause-level review, evidence, dates and approved release hashes. Validate with `python scripts/validate_policy_bundle.py --require-approved`.
2. **Data/annotation owners:** obtain independent qualification/validation sets; audit semantic families, privacy, naturalness and coverage; label current queries under the approved Constitution and preserve adjudication evidence. Upstream labels cannot fill this gap.
3. **Research lead:** freeze Teacher thresholds/counts/exception slices, assess the actual service, and record a pass. Decide pilot RRD coverage/weighting adjustments if actual construction fails; do not substitute manual/uniform banks for B4.
4. **Server operator:** supply the GPU host, credentials and licensed/pinned models, provision compatible services, fill environment/profile paths, then execute [runbook sections 2–5](configs/gpu_smoke.md#2-install-and-record-the-environment) to produce a real bank and shared references.
5. **Experiment owner:** execute the exact two-step SFT/RL pause/resume and validation-evaluation commands in [runbook sections 6–8](configs/gpu_smoke.md#6-sft-with-a-genuine-interruption-and-resume). Success requires actual updates, finite/nonzero gradients, verified checkpoints, bounded sampling and aligned independent-Gold evaluation.
6. **Before the first scientific run:** freeze seeds, sample/compute budgets, matched continued-SFT, checkpoint selection/ties/stopping, family-based interval method and multiplicity rule in `configs/protocol.json`. Use a new run and preserve final-test isolation. The current one-update DAPO adaptation means clipping is normally inactive; changing to repeated updates is a scientific method change, not an audit fix.

No remaining repository placeholder silently stands in for real training. The unresolved scientific methods and external approvals/assets above are explicitly pending; successful server execution and scientific validation have not occurred.
