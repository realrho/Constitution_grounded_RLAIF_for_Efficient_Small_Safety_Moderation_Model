# H100 handoff before 49,000-reference generation

**Current state (2026-11-03): v8 A passed; B reached 14/14 categories and 10/10
routes, then failed during Student server readiness.** See the
[B evidence](../results/public/rrd-v8-b-20261103/README.md). Runpod nginx occupied
port 8001 and returned HTML; Student inference and RRD build did not run.
The Pod is stopped and the 300GB network volume retained. All 567 A/B archive
members and actual request/prompt identities were verified locally.

The [transport/readiness correction](../results/public/rrd-v8-b-20261103/startup_correction.md)
is now authorized, implemented and locally checked. Runpod rejected the same Pod's
restart because its host had no free GPU. This continuation made no model calls;
see the [current report](../results/public/rrd-v8-continuation-20261103/README.md).
The stop-on-error rule remains. The explicit import preserves all 138 Teacher
records, including the exclusion, without resampling or changing policy, Teacher,
query/gate or weighting settings. The later
[India addendum](../drafts/rrd-candidate-v8/india_continuation_authorization_20261103.json)
authorizes one replacement and post-verification cleanup. When LOW stock reappeared,
one creation request still failed for depleted capacity; no new Pod was allocated.
Stop on a new error; no automatic retry of
a failed model run is authorized.

**Not experiment-ready:** a real bank, its existing G1 measured-weight review,
shared-validation reassessment, 32-reference learning/resume and destination-host
acceptance remain. Commands below are instructions, **unexecuted unless a run
record explicitly supplies evidence**. A ZIP or passing CPU tests is not GPU evidence.

## 1. Finish bounded preparation on the connected host

1. Obtain live stock for the already-approved India configuration. Use the
   implemented startup correction and explicit import
   from [the preserved B result](../results/public/rrd-v8-b-20261103/README.md), as
   documented in [RUNPOD_PILOT](../RUNPOD_PILOT.md#0-required-checks).
   Do not repeat A or resample the 138 Teacher records to obtain a different result.
   Keep historical locks unchanged; any transport migration needs explicit provenance.
2. Complete Student preparation and `rrd-build`. The 14-category Teacher/gate
   pass is already measured; it is not a complete bank. Stop and preserve any new
   failure. The canonical RRD split remains 1000 and is not automatically promoted
   from the 1002-row proposal or 138-row pilot.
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
