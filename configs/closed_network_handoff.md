# H100 handoff before 49,000-reference generation

**Approved continuation (2026-11-01):** [v8](../drafts/rrd-candidate-v8/review_packet.md) keeps all v7 inputs and adopts exact per-route exception expectations. The owner requested preparation through validation and 32-reference learning/resume, subject to A success, completed B and the existing G1 measured-bank review. The cumulative $40 cap and stop-on-failure rule remain. No v8 GPU result yet; the latest measured outcome below remains v7.

**Latest outcome (2026-11-01):** [v7 A BLOCKED, 9/10 fixed-gate checks](../results/public/rrd-v7-a-20261101/README.md). All ten decision/category/clause checks passed; the ordinary civic lookup failed only the blanket non-none-exception predicate. B was not run. The Pod is stopped and the 300GB volume retained. The resulting v8 correction is approved; fresh GPU verification remains pending.

**Historical v6 outcome (2026-11-01):** [v6 A passed; B BLOCKED](../results/public/rrd-v6-b-20261101/README.md). All eight replacement routes matched in both stages, but B covered 13/14 categories (`civic_integrity` missing). The Pod is stopped; the 300GB volume is retained. No Student construction or complete bank was produced.

Current status: **v7 A BLOCKED at 9/10 fixed-gate checks**, not experiment-ready.
The [result](../results/public/rrd-v7-a-20261101/README.md) records 10/10 recovered-valid
references and matching decision/category/clause for every input. The ordinary
civic allow query failed only the blanket non-none-exception condition. Its policy/gate
inconsistency has an approved v8 correction awaiting fresh execution; v7 B did not run. The latest full-pool coverage
remains v6 B 13/14. Student construction, a complete bank, new-prompt shared-validation
reassessment and GPU backward/resume remain unexecuted. The Pod is stopped; the
300GB volume is retained.
All commands below are handoff instructions, **unexecuted unless a later run record
explicitly records their outputs**. A valid ZIP or passing CPU test is not GPU evidence.

## 1. Finish bounded preparation on the connected host

1. Review the v7 [policy/gate audit](../results/public/rrd-v7-a-20261101/policy_gate_audit.json).
   The per-route exception contract is implemented and approved in
   [v8](../drafts/rrd-candidate-v8/review_packet.md), with unchanged input bytes. Do not
   relabel the output, change the query to force an exception or mark v7 passed.
   Preserve v7 input/approval/source hashes, the original gate report and prior failures.
2. Follow the approved v8 [RUNPOD_PILOT](../RUNPOD_PILOT.md) with fresh IDs
   and recorded resource scope. The current cohort is A10 and B138; B may start only
   if its new A exits 0. BLOCKED/error ends the attempt. B must complete Student
   preparation and `rrd-build`, not merely reach 14 categories. A larger cohort is not
   canonical RRD promotion; canonical RRD remains 1000.
3. Inspect `construction_manifest.json` (`status=complete`, `is_fixture=false`),
   rubric criteria/evaluator mappings, covariance diagnostics, retained targets,
   normalized WU weights and filtering/call ledgers. A dominant weight above 0.5
   must be reported for the owner's existing G1 distribution decision; do not cap
   or renormalize it differently to advance. Retain the first complete bank under
   the amended protocol. A canonical 1,000-row corpus promotion is a separate action.
4. After the G1 decision permits downstream preparation, perform the shared-validation
   development reassessment in [runbook section 4a](gpu_runbook.md#4a-shared-validation-reassessment-before-large-reference-generation). Then generate **only 32**
   train-split smoke references with that bank; then run section 6 of the
   [GPU runbook](gpu_runbook.md#6-training-smoke-sft-and-rl-with-interruption-and-resume).
   This avoids making 49,000 generation a prerequisite for testing learning/resume.

Use the Teacher server and fresh identity from runbook section 4. Choose new
paths for later attempts; never overwrite an earlier run:

```bash
export RRD_BANK=artifacts/rrd/<successful-B-RUN_ID>/rubric_bank.json
python - <<'PY'
import hashlib, os, random
from pathlib import Path
from policy_rlaif.experiment import load_queries
from policy_rlaif.io import read_json, write_json, write_jsonl
from policy_rlaif.schemas import RubricBank
source = Path('data/queries/rl/queries.jsonl')
out = Path('outputs/train-smoke-inputs-v1')
assert not out.exists(), 'choose a new smoke input directory'
queries = load_queries(source)
bank_path = Path(os.environ['RRD_BANK'])
bank = RubricBank.model_validate(read_json(bank_path))
assert len(queries) == 49000 and all(q.split == 'train' for q in queries)
assert not bank.is_fixture and bank.rubric_source == 'rrd'
assert not ({q.family_id for q in queries} & set(bank.construction_family_ids))
selected = random.Random(17).sample(sorted(queries, key=lambda q: q.query_id), 32)
write_jsonl(out / 'queries.jsonl', selected)
write_json(out / 'selection.json', {
    'purpose': 'training_smoke_only', 'count': 32, 'seed': 17,
    'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
    'bank_hash': bank.content_hash, 'query_ids': [q.query_id for q in selected],
    'queries_sha256': hashlib.sha256((out / 'queries.jsonl').read_bytes()).hexdigest()})
PY
policy=constitution/community_guidelines/policy.json
taxonomy=constitution/community_guidelines/taxonomy.json
python scripts/check_prompt_budget.py --model configs/models/teacher.json --kind teacher --service \
  --rubrics "$RRD_BANK" --queries outputs/train-smoke-inputs-v1/queries.jsonl \
  --constitution "$policy" --taxonomy "$taxonomy" --out outputs/train-smoke-inputs-v1/prompt_budget.json
policy-rlaif reference-generate --queries outputs/train-smoke-inputs-v1/queries.jsonl \
  --constitution "$policy" --taxonomy "$taxonomy" --rubrics "$RRD_BANK" \
  --teacher outputs/teacher-refs-v1/teacher-service.json --out data/references/smoke-v1
# Stop the Teacher process, then use runbook section 6 with bank="$RRD_BANK".
```

Require 32 aligned references or explicitly report invalid/hard cases and stop;
do not substitute validation/test rows or silently discard failures. Preserve
checkpoint-1, checkpoint-2, optimizer/RNG state, locks and metrics for every smoke
arm. Completion requires successful resume to the configured second step. The
32-query release is a separate smoke artifact, never a complete training release.
Use the 16-query unlabeled validation subset for an additional inference/timing
check; full validation Gold is development evidence only. Do not score final test.

## 2. Package code and evidence

Review and commit the intended source first. The packager requires a clean
worktree, preserves the reachable Git history in a portable bundle, checks every
bank-ledger hash and refuses incomplete, fixture, mock or incompatible banks.
It never gathers environment variables, local Git configuration, keys, caches or
all output folders indiscriminately. Select private evidence archives explicitly.

On a Windows desktop, set `TEMP` and `TMP` to an existing writable workspace
directory before packaging if the sandbox's default temporary directory denies
Git lock-file creation. This is a host-path issue; it does not require changing
the source bundle or bypassing the clean-worktree check. Desktop verification
used Python 3.12.14; GPU environments must still use the pinned Python 3.11 setup.

```bash
python scripts/package_handoff.py --out output/h100-handoff-v1.zip \
  --bank "${RRD_BANK%/*}" --evidence output/pilot-results-<RUN_ID>.tgz
python scripts/package_handoff.py --verify output/h100-handoff-v1.zip
sha256sum output/h100-handoff-v1.zip
```

Without `--bank`, the package is an **evidence-only blocked handoff**; its manifest
says `blocked_no_complete_bank`. This is useful for review, not permission to
generate the training release. Record the outer ZIP hash through the approved
transfer channel. Internal hashes detect accidental corruption, not authenticity
against an attacker who can replace the entire package and manifest.

On the offline machine, verify the received ZIP hash, extract into a fresh folder,
then restore the commit (use the source branch recorded in `handoff.json`):

```bash
git clone repository.bundle --branch <source_branch> repository
cd repository
git bundle verify ../repository.bundle
git rev-parse HEAD          # must match source_commit in handoff.json
git status --short         # must be empty
# If present, copy ../rrd/ into a NEW artifacts/rrd/<release>/ directory.
```

Keep raw request/response archives private. Only reviewed summaries and complete
release artifacts suitable for the repository's publication conventions go to Git.

## 3. Transfer dependencies separately before disconnecting

The code/results ZIP does **not** contain model weights, CUDA drivers, operating
system packages or Python wheelhouses. Export these on a connected **Linux
x86_64 / Python 3.11** machine matching the target. Windows wheels and copied
virtual environments are not portable replacements.

- Teacher: `Qwen/Qwen3.8-27B`, revision
  `1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0`.
- Student: `Qwen/Qwen3.5-4B`, revision
  `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`.
- Preserve the two pinned snapshot directories **and their referenced blobs**,
  tokenizer/configuration assets and license/access records. Transfer the required
  model cache subtrees, not the whole HF_HOME (which may contain a token file).
- Maintain separate training/client (torch 2.9.1) and serving (vLLM 0.18.1,
  torch 2.10.0) wheelhouses. Save installed name/version lists, download all
  transitive wheels plus build tools, and hash every transfer file. Check editable
  project entries separately; build the repository wheel with its declared extras.
- Preinstall the target's compatible NVIDIA driver, Python 3.11, Git, compiler/JIT
  tools and any required OS libraries through the organization's approved process.
  Measure free space for snapshots, two environments and all retained checkpoints.
  The pilot's 120 GiB free-space check is not a full campaign storage estimate.
- Guard baseline models in runbook section 8 require their own snapshots and
  access; they are unnecessary for the current pre-49,000 preparation.

Recreate each venv with `pip install --no-index --find-links <its-wheelhouse>` and
the exported exact requirements, then run `pip check`. Do not run the online
`setup_host.sh` unchanged behind the firewall: it installs/downloads from external
indexes. Reuse the same pinned versions and independently verify the environment.
Set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` after staging the complete cache;
bind vLLM to `127.0.0.1`. Inject a new local `MODEL_API_KEY` through the process
environment, never copy a Runpod secret into the handoff or Git.

## 4. Accept the destination host, then request the next scope

Run `nvidia-smi`, Python/CUDA checks, the local test suite, policy/corpus/Gold/config
validators, pinned tokenizer budget checks and a fresh server identity attestation.
Use the frozen bank to repeat bounded inference and backward/checkpoint/resume
smoke tests on the destination. Source-server success does not validate another
driver, GPU or offline installation. Identity logs and service profiles contain
host-specific paths: preserve old evidence and create fresh runtime profiles;
never edit historical hashes to make paths appear current.

Only after the bank, destination smoke, licensing/access and resource authorization
are accepted may section 5 generate the 49,000-reference release. Validate that
release before campaign materialization. Campaign training remains separate; final
test stays sealed until development selection records and final-evaluation approval
exist. Neither a valid import nor a passing pilot establishes scientific performance.
