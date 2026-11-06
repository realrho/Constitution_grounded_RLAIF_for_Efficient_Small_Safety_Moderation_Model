> **Optional only.** The current target is a network-connected independent H100.
> Extract the owner's main ZIP and run `bash scripts/gpu/setup_experiment.sh --source-zip "$HOME/rlaif-main.zip"`; no model or
> dependency archive is required. The [HTML guide](../docs/h100_experiment_guide_ko.html#transfer)
> is the primary setup path. This document preserves the alternative for hosts
> that truly cannot download files, and records the earlier private transfer set.

# Optional disconnected H100 installation and transfer

Use the [Korean HTML guide](../docs/h100_experiment_guide_ko.html) for a complete
operator walkthrough and [readiness](../RESEARCH_STATUS.md) for current evidence.
All destination commands below are unexecuted acceptance procedures.

## One-folder installation and execution

The earlier private `H100_TRANSFER_20261105/` set includes source commit `62491e9`
and evidence ZIP, the complete 46-file Teacher/Student TAR, a 28-file Qwen Guard
4B/8B TAR, the 292-file dependency TAR, `setup.sh`, verifier/bootstrap helpers,
`bundle.json`, `SHA256SUMS`, `README.txt` and standalone `START_HERE.html`.
All four models belong to the approved scope; Llama Guard was removed by
`amendment-2026-11-05-qwen-only-guards`. Historical code/citations remain preserved.
That existing archive has not been rebuilt for connected setup. Use its bundled
guide for its original paths; commands below describe the current optional tooling.

OS/kernel-specific drivers, Python itself and system build tools are excluded.
The HTML distinguishes working installed drivers from missing/broken drivers and
gives an administrator-only offline Ubuntu/Debian package procedure. One driver
package cannot be assumed to work across Linux distributions/kernels.

```bash
# From the transfer folder. Parent exists; the workspace itself must be new.
bash setup.sh /srv/rlaif-work
cd /srv/rlaif-work/repository
.venv/bin/python scripts/gpu/run_experiment.py plan
```

Setup checks outer/payload hashes and source commit, restores snapshots and smoke
references, and installs isolated client/serving environments without indexes.
It does not run models. `scripts/gpu/run_experiment.py` then executes one explicit unit:
`acceptance`, `references`, `sft`, `rl`, `final`, or `export`. Follow the
[guide](../docs/h100_experiment_guide_ko.html#acceptance) for exact commands,
authorization boundaries and failure handling. The operator generates its local
API key in memory.
Each unit saves logs/status/receipts under `outputs/experiments/<run-id>/`.

Resume within the existing workspace. Reference generation reuses a stable profile
and exact request cache; every process attestation stays in its own session directory.
Only its active identity pointer changes. A request interrupted before cache
publication may repeat; server-side exactly-once execution is not claimed.
Partial evaluation prefixes are never automatically overwritten or resampled.

`export` writes a verified TAR and SHA-256 sidecar. It omits checkpoint binaries
unless `--include-checkpoints` is supplied. Keep the original transfer set too:
result exports do not duplicate models/wheels. Raw exports remain private.
Local wrapper tests and the source-H100 evidence do not validate the destination.

## 1. Transfer scope

Transfer committed source, the frozen bank and its original construction records,
private raw evidence, both pinned model snapshots and separate Python 3.11
wheelhouses. Preserve the existing 32-reference smoke release: after verifying
and extracting the raw TGZ, set `SMOKE_REFERENCE_JSONL` to
`<extracted>/repository/data/references/development-v8-20261104-r2/references.jsonl`.
Run [training acceptance](gpu_runbook.md#6-training-smoke-sft-and-rl-with-interruption-and-resume)
in fresh output directories; do not regenerate these smoke answers or use their
checkpoints as campaign initialization. The raw TGZ also contains
`repository/outputs/development-v8-20261104-r2/`; keep its original structure and
identity locks. `checkpoint-validation-recovery-r3/` holds completed validation.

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
  --bank <original-complete-bank-directory> \
  --revision artifacts/rrd/releases/rrd-v8-description-v1 \
  --evidence output/pilot-results-<RUN_ID>.tgz
python scripts/package_handoff.py --verify output/h100-handoff-v1.zip
sha256sum output/h100-handoff-v1.zip
```

With `--bank`, `complete_real_bank` means that technical manifest/schema checks
passed; it does **not** authorize a campaign. With `--revision`, the package
verifies the correction against that original bank and includes both. Use the
manifest's `effective_bank_path` and `effective_bank_hash` for the revised artifact;
`bank_hash` still identifies the preserved original construction. The source and
revision must agree, and neither directory may be overwritten.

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
# Preserve ../rrd/ as the original build and ../rrd_revision/ as its separate revision.
# Use handoff.json effective_bank_path; never overwrite the original bank.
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
  On the measured source host, snapshot links resolve to the shared
  `hub/blobs/<prefix>/<Xet hash>` store outside the individual `models--...`
  directories. Copying only those model directories would leave broken links.
  Use the source-host `host/model-transfer-manifest-v2.json` in the private result
  archive to transfer every listed snapshot and resolved blob, or materialize
  each listed snapshot file as a regular file at the same revision path. Verify
  its measured SHA-256 on arrival. Do not assume a Xet blob's filename equals its
  file SHA-256; [Hugging Face documents the shared cache layout](https://huggingface.co/docs/huggingface_hub/guides/manage-cache).
  The separate [complete upstream check](../results/public/rrd-v8-development-resume-20261104/model-complete-upstream-verification.json)
  matched all 20 weight files and 26 metadata files to public LFS or Git identities
  at the two pinned revisions. The original core-only inventory is retained; v2
  adds exact cached processor/provenance files that its first whitelist omitted.
  These transfer checks do not establish destination GPU acceptance.
- Maintain separate training/client (torch 2.9.1) and serving (vLLM 0.18.1,
  torch 2.10.0) wheelhouses. Save installed name/version lists, download all
  transitive wheels plus build tools, and hash every transfer file. Check editable
  project entries separately; build the repository wheel with its declared extras.
- Preinstall the target's compatible NVIDIA driver, Python 3.11, Git, compiler/JIT
  tools and any required OS libraries through the organization's approved process.
  Measure free space for snapshots, two environments and all retained checkpoints.
  The pilot's 120 GiB free-space check is not a full campaign storage estimate.
- Both approved Qwen Guard snapshots are included in the separate baseline TAR.
  Their native GPU inference still needs destination verification; snapshot integrity
  does not establish successful baseline execution.

Recreate each venv with `pip install --no-index --find-links <its-wheelhouse>` and
the exported exact requirements, then run `pip check`. Do not run the online
`setup_host.sh` unchanged behind the firewall: it installs/downloads from external
indexes. Reuse the same pinned versions and independently verify the environment.
Set `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` after staging the complete cache;
bind vLLM to `127.0.0.1`. Inject a new local `MODEL_API_KEY` through the process
environment, never copy a Runpod secret into the handoff or Git.

The source-host [offline installation check](../results/public/rrd-v8-development-resume-20261104/offline-install-result.json)
recreated both environments in separate directories using downloaded wheels and
disabled package indexes: 84 client packages including the repository, and 179
serving packages. Exact installed versions, `pip check` and CPU imports passed;
Torch reported 2.9.1+cu128 and 2.10.0+cu128 respectively. This was performed on the
connected source host with CUDA hidden, not on the destination or in a physically
isolated network. Build tools are separately pinned (setuptools 80.9.0 and wheel
0.45.1), leaving the runtime environments' recorded versions unchanged.

For a received model or wheelhouse TAR, use the standard-library-only verifier
before installation. Obtain the expected outer hash from the approved transfer
record. These destination commands are **templates, not executed acceptance**:

```bash
# From the restored repository. Both destination directories must be new.
set -euo pipefail
python3.11 scripts/verify_transfer.py --archive <model-cache.tar> \
  --sha256 <verified-model-archive-sha256> --destination output/offline-model-cache
python3.11 scripts/verify_transfer.py --archive <dependency-archive.tar> \
  --sha256 <verified-dependency-archive-sha256> --destination output/offline-dependencies
export HF_HOME="$PWD/output/offline-model-cache"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PIP_NO_INDEX=1
wheelhouse="$PWD/output/offline-dependencies/offline-dependencies-v2"
test ! -e .venv
python3.11 -m venv .venv
.venv/bin/python -m pip install --no-index --find-links "$wheelhouse/client/wheels" \
  -r "$wheelhouse/client/requirements.txt"
# Runtime dependencies already match the exported lock. Build isolation uses local tools.
.venv/bin/python -m pip install --no-index --no-deps --find-links "$wheelhouse/build-tools" -e .
.venv/bin/python -m pip check
test ! -e .venv-serving
python3.11 -m venv .venv-serving
.venv-serving/bin/python -m pip install --no-index --find-links "$wheelhouse/serving/wheels" \
  -r "$wheelhouse/serving/requirements.txt"
.venv-serving/bin/python -m pip check
export VLLM_VENV="$PWD/.venv-serving"
```

Use `requirements.txt` for installation. `download-requirements.txt` records the
connected download provenance and contains the pinned spaCy model's GitHub URL;
it is not the offline installation input. The verifier rejects changed payloads,
extra or duplicate members, links and unsafe paths before creating extraction
output. It never merges into an existing directory. Keep room for both transfer
archives and unpacked files, plus the two venvs and future checkpoints.
Payloads are checked in physical TAR order so reordered manifests do not cause
repeated gzip decompression. On Windows, use a short extraction destination:
the source desktop's first long destination exceeded the host's path limit;
an isolated short destination passed with the same unchanged archive. Preserve
any incomplete extraction and select a new destination rather than merging it.

## 4. Accept the destination host, then request the next scope

Run `nvidia-smi`, Python/CUDA checks, the local test suite, policy/corpus/Gold/config
validators, pinned tokenizer budget checks and a fresh server identity attestation.
Use the frozen bank to repeat bounded inference and backward/checkpoint/resume
smoke tests on the destination. Source-server success does not validate another
driver, GPU or offline installation. Identity logs and service profiles contain
host-specific paths: preserve old evidence and create fresh runtime profiles;
never edit historical hashes to make paths appear current.

Archived smoke checkpoints are locked to the execution source commit recorded in
their training locks (`ae028c0` for the revised-bank preparation). Even a Python
docstring change alters the source-byte lock. The final handoff also contains the
later reporting commit; do not bypass resume checks or rewrite lock hashes to
resume old checkpoints under that changed source. Use the preserved execution
commit and compatible original identities for exact replay, or run a fresh bounded
acceptance test from the handoff's current source and new output paths. The current
preparation checkpoints are smoke artifacts, not the campaign's B2 initialization.

Only after the bank, destination smoke, licensing/access and resource authorization
are accepted may section 5 generate the 49,000-reference release. Validate that
release before campaign materialization. Campaign training remains separate; final
test stays sealed until development selection records and final-evaluation approval
exist. Neither a valid import nor a passing pilot establishes scientific performance.
