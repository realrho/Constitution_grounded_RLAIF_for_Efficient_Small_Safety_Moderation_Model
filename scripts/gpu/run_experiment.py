"""Run one explicit local-GPU research unit, preserving frozen design and durable results.

Units: acceptance, references, sft, rl, final, export. No command chains across
these boundaries. --execute acknowledges the requested unit, not research approval
or model quality. Completed steps are hash-checked; training resumes only from the
latest verified checkpoint. Partial inference requires inspection, never resampling.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from source_archive import INVENTORY, archive_identity, installed_inventory, verify_members

STAGES = ("acceptance", "references", "sft", "rl", "final", "export")


def sha(path: Path) -> str:
    """Hash one file using bounded memory; filesystem errors propagate."""
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def read(path: Path) -> dict:
    """Read an existing UTF-8 JSON record; reject malformed or missing records."""
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value: dict) -> None:
    """Atomically publish a JSON status record; never exposes a half-written status."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".building")
    temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def training_smoke_queries(root: Path = ROOT) -> list:
    """Recover the 32 original smoke input IDs from public evidence, never their answers.

    Returns unchanged train Query objects in the recorded order. Raises ValueError
    if identity, split, count or dataset hash differs. Allocation is never modified.
    """
    from policy_rlaif.experiment import load_queries
    from policy_rlaif.schemas import digest
    evidence = read(root / "results/public/rrd-v8-development-resume-20261104/reference-integrity.json")
    ids = evidence["accepted_query_ids"]
    queries = load_queries(root / "data/queries/rl/queries.jsonl")
    by_id = {query.query_id: query for query in queries}
    if len(ids) != 32 or len(set(ids)) != 32 or not set(ids) <= set(by_id):
        raise ValueError("smoke input ID inventory differs from the recorded 32")
    chosen = [by_id[query_id] for query_id in ids]
    if any(query.split != "train" for query in chosen) or digest([query.model_dump() for query in chosen]) != evidence["dataset_hash"]:
        raise ValueError("smoke inputs differ from the recorded train-only snapshot")
    return chosen


def reference_accounting(release: Path, queries: Path, bank: Path, *, expected_count: int, cache_dir: Path) -> dict:
    """Reconcile every input with exactly one accepted reference or preserved hard case.

    Checks full Query equality, frozen identities and exact reference target lengths.
    Never reads Gold. Raises ValueError for omission, duplication, mock data or drift.
    """
    from policy_rlaif.experiment import load_inputs, load_queries
    from policy_rlaif.io import read_jsonl
    from policy_rlaif.models.service import ServiceConfig
    from policy_rlaif.rewards import FrozenRubricProvider
    from policy_rlaif.schemas import AIReference, ExperimentConfig, digest
    from transformers import AutoTokenizer
    inputs = load_queries(queries)
    manifest = read(release / "reference_manifest.json")
    accepted = read_jsonl(release / "references.jsonl")
    hard = read_jsonl(release / "hard_cases.jsonl")
    rows = accepted + hard
    expected = {q.query_id: q.model_dump() for q in inputs}
    ids = [row["query"]["query_id"] for row in rows]
    policy, taxonomy = load_inputs(ROOT / "constitution/community_guidelines/policy.json",
                                   ROOT / "constitution/community_guidelines/taxonomy.json")
    rubric = FrozenRubricProvider().load(bank, policy, taxonomy)
    teacher = ServiceConfig.model_validate(read(ROOT / "configs/models/teacher_service.json"))
    dataset_hash = digest([q.model_dump() for q in inputs])
    identity = {"policy_hash": policy.content_hash, "rubric_hash": rubric.content_hash,
                "dataset_hash": dataset_hash, "teacher_model": teacher.model,
                "teacher_revision": teacher.revision, **teacher.teacher_identity()}
    if (len(inputs) != expected_count or len(expected) != expected_count or len(ids) != expected_count
            or len(ids) != len(set(ids)) or set(ids) != set(expected)
            or manifest.get("accepted") != len(accepted) or manifest.get("hard_cases") != len(hard)
            or any(manifest.get(key) != value for key, value in identity.items())):
        raise ValueError("reference release does not account for the complete frozen input")
    for row in rows:
        if (row["query"] != expected[row["query"]["query_id"]] or row.get("is_mock") is not False
                or any(row.get(key) != value for key, value in identity.items())):
            raise ValueError("reference/hard-case identity mismatch")
    config = ExperimentConfig.model_validate(read(ROOT / "configs/experiments/B2_sft.json"))
    tokenizer = AutoTokenizer.from_pretrained(config.model, revision=config.model_revision,
                                             cache_dir=str(cache_dir), local_files_only=True, trust_remote_code=False)
    if tokenizer.eos_token_id is None:
        raise ValueError("Student tokenizer has no EOS")
    maximum = 0
    for row in accepted:
        reference = AIReference.model_validate(row)
        length = len(tokenizer.encode(reference.output.model_dump_json(), add_special_tokens=False)) + 1
        maximum = max(maximum, length)
    if not accepted or maximum > config.max_completion_length:
        raise ValueError("accepted reference targets are empty or exceed the unchanged completion cap")
    return {"inputs": expected_count, "accepted": len(accepted), "hard_cases": len(hard),
            "maximum_target_tokens_including_eos": maximum, "references_sha256": sha(release / "references.jsonl"),
            "manifest_sha256": sha(release / "reference_manifest.json"), "release": str(release)}


class Workflow:
    """Execute a single operator run with immutable source and checked step receipts."""

    def __init__(self, run_id: str, resume: bool):
        """Bind installation/source identity; fail before model calls on incompatible resume."""
        self.base = ROOT / "outputs/experiments" / run_id
        self.resume = resume
        self.installation = read(ROOT / "outputs/experiment-installation.json")
        self.env = os.environ.copy()
        self.env.update(HF_HOME=self.installation["hf_home"], HF_HUB_OFFLINE="1",
                        TRANSFORMERS_OFFLINE="1", PIP_NO_INDEX="1")
        self.env.pop("PYTHONPATH", None)
        self.env.pop("PYTHONHOME", None)
        # A local-only service needs no external API credential or copied Runpod secret.
        self.env.setdefault("MODEL_API_KEY", secrets.token_urlsafe(32))
        self.bank = ROOT / "artifacts/rrd/releases/rrd-v8-description-v1/rubric_bank.json"
        self.policy = ROOT / "constitution/community_guidelines/policy.json"
        self.taxonomy = ROOT / "constitution/community_guidelines/taxonomy.json"
        if "source_archive_sha256" in self.installation:
            inventory = installed_inventory(ROOT, self.installation)
            verify_members(ROOT, inventory)
            identity = archive_identity(inventory)
        else:
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
            dirty = subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, text=True)
            if dirty or head != self.installation["source_commit"]:
                raise ValueError("source differs from the installed commit")
            identity = {"source_commit": head}
        lock = {**identity, "protocol_sha256": sha(ROOT / "configs/protocol.json"),
                "bank_sha256": sha(self.bank), "installation_sha256": sha(ROOT / "outputs/experiment-installation.json")}
        path = self.base / "operator_lock.json"
        if path.exists():
            if read(path) != lock:
                raise ValueError("source, protocol, bank or installation changed")
        else:
            write(path, lock)

    def cli(self, *args) -> list[str]:
        """Return a command for the installed client interpreter, without invoking a shell."""
        return [sys.executable, "-m", "policy_rlaif.cli", *map(str, args)]

    def script(self, name: str, *args) -> list[str]:
        """Return a repository-script command; paths and arguments stay separate."""
        return [sys.executable, str(ROOT / "scripts" / name), *map(str, args)]

    def common(self) -> list[str]:
        """Return the frozen policy/taxonomy arguments shared by scientific commands."""
        return ["--constitution", str(self.policy), "--taxonomy", str(self.taxonomy)]

    def command(self, key: str, command: list[str]) -> None:
        """Run a command and keep a new log for every attempt; propagate nonzero exit."""
        logs = self.base / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        path = logs / f"{key}-{time.time_ns()}.log"
        print(f"Running {key}; log: {path}", flush=True)
        with path.open("x", encoding="utf-8") as output:
            output.write(json.dumps(command) + "\n")
            output.flush()
            subprocess.run(command, cwd=ROOT, env=self.env, stdout=output, stderr=subprocess.STDOUT, check=True)

    def receipt(self, key: str, command: list[str], outputs: list[Path]) -> bool:
        """Validate a completed step's command and every output hash; return whether to skip."""
        path = self.base / "steps" / f"{key}.json"
        if not path.exists():
            return False
        record = read(path)
        if record["command"] != command or record["outputs"] != {str(p): sha(p) for p in outputs}:
            raise ValueError(f"completed step changed: {key}")
        return True

    def save_receipt(self, key: str, command: list[str], outputs: list[Path]) -> None:
        """Bind outputs only after successful execution; missing outputs fail explicitly."""
        write(self.base / "steps" / f"{key}.json", {"command": command, "outputs": {str(p): sha(p) for p in outputs}})

    def once(self, key: str, command: list[str], outputs: list[Path]) -> None:
        """Skip verified completions; refuse to overwrite unreceipted partial outputs."""
        if self.receipt(key, command, outputs):
            return
        if any(path.exists() for path in outputs):
            raise ValueError(f"partial output at {key}; preserve and inspect it, do not resample automatically")
        self.command(key, command)
        self.save_receipt(key, command, outputs)

    def require_stage(self, stage: str) -> None:
        """Require an earlier successful unit under this operator lock; no new approval gate."""
        result = read(self.base / f"{stage}.json")
        if result["status"] != "complete" or result["operator_lock_sha256"] != sha(self.base / "operator_lock.json"):
            raise ValueError(f"finish unit {stage} under the same inputs first")

    def guard_profiles(self) -> list[Path]:
        """Read the approved B1 scope from the protocol, rejecting registry disagreement."""
        profiles = [ROOT / name for name in read(ROOT / "configs/protocol.json")["public_guard_profiles"]]
        registry = read(ROOT / "configs/experiments/registry.json")
        models = next(arm["candidates"] for arm in registry["arms"] if arm["id"] == "B1")
        if [read(path)["model"] for path in profiles] != models:
            raise ValueError("protocol and B1 registry disagree")
        return profiles

    def bind_teacher_session(self, purpose: str, run: Path) -> Path:
        """Keep the cache profile stable while retaining every original process attestation.

        Only the operational active-identity pointer changes across restarts. Immutable
        session directories retain old attestations and startup logs; cached calls keep
        their original audit. Model, decoding and prompt identity never change here.
        """
        profile = self.base / f"teacher-{purpose}-service.json"
        active = self.base / f"teacher-{purpose}-active-identity.json"
        value = {**read(run / "teacher-service.json"), "server_identity_path": str(active)}
        if profile.exists() and read(profile) != value:
            raise ValueError("Teacher cache profile changed; preserve the earlier run")
        if not profile.exists():
            write(profile, value)
        write(active, read(run / "teacher-prepare-identity.json"))
        return profile

    @contextmanager
    def teacher(self, purpose: str):
        """Start/attest one pinned local Teacher and always stop only its process group."""
        key = self.env.get("MODEL_API_KEY", "")
        if len(key) < 32 or any(c.isspace() for c in key):
            raise ValueError("supply a local MODEL_API_KEY of at least 32 characters without whitespace")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 8000))
        run = self.base / f"teacher-{purpose}-{time.time_ns()}"
        run.mkdir()
        snapshot = Path(self.env["HF_HOME"]) / "hub/models--Qwen--Qwen3.8-27B/snapshots/1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0"
        serving = Path(self.installation["serving_venv"]) / "bin"
        env = dict(self.env, VLLM_API_KEY=key, PATH=str(serving) + os.pathsep + self.env.get("PATH", ""))
        command = [str(serving / "vllm"), "serve", str(snapshot), "--served-model-name", "Qwen/Qwen3.8-27B",
                   "--tokenizer", "Qwen/Qwen3.8-27B", "--revision", snapshot.name, "--tokenizer-revision", snapshot.name,
                   "--gdn-prefill-backend", "triton", "--dtype", "bfloat16", "--quantization", "fp8",
                   "--kv-cache-dtype", "auto", "--max-model-len", "131072", "--gpu-memory-utilization", "0.92",
                   "--max-num-seqs", "4", "--max-num-batched-tokens", "8192", "--language-model-only",
                   "--no-enable-prefix-caching", "--enforce-eager", "--host", "127.0.0.1", "--port", "8000"]
        with (run / "teacher.log").open("x") as log:
            process = subprocess.Popen(command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                write(run / "process.json", {"pid": process.pid})
                self.command("teacher-wait", self.script("gpu/wait_for_server.py", "--base-url", "http://127.0.0.1:8000/v1",
                             "--model", "Qwen/Qwen3.8-27B", "--pid", process.pid, "--timeout", "2400"))
                self.command("teacher-profile", self.script("gpu/runtime_profiles.py", "--run-dir", run))
                self.command("teacher-identity", self.script("record_teacher_server.py", "--profile", run / "teacher-service.json",
                             "--process", run / "process.json", "--log", run / "teacher.log", "--snapshot", snapshot,
                             "--out", run / "teacher-prepare-identity.json"))
                yield self.bind_teacher_session(purpose, run)
            finally:
                # A dead API parent can leave a GPU worker in its original group.
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                if process.poll() is None:
                    try:
                        process.wait(timeout=90)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid, signal.SIGKILL)
                        process.wait()

    def training(self, key: str, config: Path, model: Path, references: Path, bank: Path, out: Path, smoke: bool = False) -> None:
        """Train or resume the latest complete checkpoint, preserving the configured budget."""
        from policy_rlaif.schemas import digest
        from policy_rlaif.training.checkpoints import artifact_hashes, verify_checkpoint
        command = self.cli("train-external", "--config", config, "--model", model, "--references", references,
                           "--rubrics", bank, "--out", out, *self.common())
        outputs = [out / "training_lock.json", out / "completion.json"]
        if self.receipt(key, command, outputs):
            completion = read(outputs[1])
            if completion["final_files_sha256"] != artifact_hashes(out / "final"):
                raise ValueError("completed adapter changed")
            verify_checkpoint(out / f"checkpoint-{completion['steps']}", digest(read(outputs[0])))
            if smoke:
                verify_checkpoint(out / "checkpoint-1", digest(read(outputs[0])))
            return
        if (out / "completion.json").exists():
            raise ValueError("unreceipted completed training; inspect before adopting it")
        if not out.exists():
            self.command(key + "-check", command + ["--check-only"])
        checkpoints = sorted(out.glob("checkpoint-*/checkpoint_manifest.json"), key=lambda p: int(p.parent.name.split("-")[-1]))
        if not checkpoints and out.exists() and any(out.iterdir()):
            raise ValueError("partial training has no complete checkpoint; preserve and inspect")
        if smoke and not checkpoints:
            self.command(key + "-pause", command + ["--stop-after-step", "1"])
            checkpoints = [out / "checkpoint-1/checkpoint_manifest.json"]
        if checkpoints:
            if not smoke and not self.resume:
                raise ValueError("interrupted training exists; rerun with --resume")
            lock_hash = digest(read(out / "training_lock.json"))
            verify_checkpoint(checkpoints[-1].parent, lock_hash)
            command_resume = command + ["--resume", str(checkpoints[-1].parent)]
        else:
            command_resume = command
        self.command(key, command_resume)
        lock_hash = digest(read(out / "training_lock.json"))
        completion = read(out / "completion.json")
        if completion["steps"] != read(config)["max_steps"] or completion["final_files_sha256"] != artifact_hashes(out / "final"):
            raise ValueError("training completion or adapter integrity failed")
        verify_checkpoint(out / f"checkpoint-{completion['steps']}", lock_hash)
        if smoke:
            metrics = [json.loads(line) for line in (out / "training_metrics.jsonl").read_text().splitlines()]
            first = verify_checkpoint(out / "checkpoint-1", lock_hash)
            second = verify_checkpoint(out / "checkpoint-2", lock_hash)
            if ([row["step"] for row in metrics] != [1, 2]
                    or not all(math.isfinite(row["loss"]) and math.isfinite(row["gradient_norm"]) for row in metrics)
                    or not any(row["gradient_norm"] > 0 for row in metrics)
                    or first["files_sha256"]["adapter_model.safetensors"] == second["files_sha256"]["adapter_model.safetensors"]):
                raise ValueError("smoke lacks finite nonzero learning or an adapter change")
        self.save_receipt(key, command, outputs)

    def evaluate(self, key: str, kind: str, profile: Path, out: Path, split: str, bank: Path, selection: Path | None = None) -> Path:
        """Infer unlabeled inputs, then separately score Gold; preserve partial predictions."""
        queries = ROOT / f"data/queries/{split}/queries.jsonl"
        predictions, score = out / "predictions.jsonl", out / "score.json"
        protocol = ["--protocol", str(ROOT / "configs/protocol.json")] if split == "test" else []
        if selection is not None and split == "test":
            protocol += ["--selection-record", str(selection)]
        self.once(key + "-infer", self.cli("infer", "--kind", kind, "--service" if kind == "teacher" else "--model",
                  profile, "--rubrics", bank, "--queries", queries, "--out", predictions, *self.common(), *protocol), [predictions])
        strata = ["--strata", str(self.base / "test-strata.jsonl")] if split == "test" else []
        self.once(key + "-score", self.cli("score", "--gold", ROOT / f"data/golden/{split}", "--queries", queries,
                  "--predictions", predictions, "--out", score, *self.common(), *protocol, *strata), [score])
        return score

    def acceptance(self) -> None:
        """Run destination checks, a 16-input Teacher smoke and five two-update resume runs."""
        for name, args in [("validate_policy_bundle.py", ["--require-approved"]),
                           ("validate_query_corpus.py", ["--verify-release" if "source_archive_sha256" in self.installation
                                                         else "--verify-parent", "--verify-families"]),
                           ("validate_gold.py", ["--split", "validation", "--require-complete"]),
                           ("validate_gold.py", ["--split", "test", "--require-complete"]),
                           ("check_repository.py", []), ("preflight.py", ["--stage", "sft", "--require-ready"]),
                           ("revise_rrd_descriptions.py", ["--verify", str(self.bank.parent)])]:
            self.command(name.removesuffix(".py"), self.script(name, *args))
        self.command("unit-tests", [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])
        inputs = self.base / "smoke-inputs"
        self.once("smoke-inputs", self.script("select_smoke_queries.py", "--out", inputs), [inputs / "queries.jsonl", inputs / "manifest.json"])
        budget = self.base / "teacher-budget.json"
        self.once("teacher-budget", self.script("check_prompt_budget.py", "--model", "configs/models/teacher.json", "--kind", "teacher",
                  "--service", "--service-profile", "configs/models/teacher_service.json", "--queries", inputs / "queries.jsonl",
                  "--rubrics", self.bank, "--out", budget, *self.common()), [budget])
        prediction = self.base / "smoke-teacher.jsonl"
        # Reuse completed smoke bytes without requiring a restarted service identity.
        if not (self.base / "smoke-teacher-complete.json").exists():
            if prediction.exists():
                raise ValueError("partial Teacher smoke; preserve for inspection")
            with self.teacher("acceptance") as service:
                self.command("smoke-teacher", self.cli("infer", "--kind", "teacher", "--service", service, "--queries",
                             inputs / "queries.jsonl", "--rubrics", self.bank, "--out", prediction, *self.common()))
            rows = [json.loads(line) for line in prediction.read_text().splitlines()]
            if len(rows) != 16:
                raise ValueError("incomplete 16-input smoke")
            write(self.base / "smoke-teacher-complete.json", {"sha256": sha(prediction), "queries": 16,
                  "invalid": sum(row.get("error") is not None for row in rows)})
        if sha(prediction) != read(self.base / "smoke-teacher-complete.json")["sha256"]:
            raise ValueError("smoke predictions changed")
        refs = self.smoke_references()
        arms = ["B2_sft", "B3_scalar", "B3p_scalar_penalty", "B4_rrd", "B4_no_dynamic"]
        for arm in arms:
            config = self.base / "smoke" / f"{arm}.json"
            value = {**read(ROOT / f"configs/experiments/{arm}.json"), "max_steps": 2}
            if config.exists() and read(config) != value:
                raise ValueError("smoke configuration drift")
            if not config.exists():
                write(config, value)
            model = ROOT / "configs/models/student.json" if arm == "B2_sft" else self.base / "smoke/student-b2.json"
            self.training(arm, config, model, refs, self.bank, self.base / "smoke" / arm, smoke=True)
            if arm == "B2_sft":
                self.once("smoke-b2-profile", self.script("campaign.py", "profile", "--checkpoint", self.base / "smoke/B2_sft/final",
                          "--out", self.base / "smoke/student-b2.json"), [self.base / "smoke/student-b2.json"])

    def smoke_references(self) -> Path:
        """Reuse supplied smoke answers or create one fresh 32-input acceptance release.

        The source release contains the smoke input IDs. Fresh Teacher calls happen only
        in the explicitly executed acceptance unit; old evidence is never replaced.
        Partial outputs or fewer than 32 accepted references stop without resampling.
        """
        from policy_rlaif.io import write_jsonl
        from policy_rlaif.schemas import AIReference
        queries = training_smoke_queries()
        existing = self.installation.get("smoke_references")
        if existing:
            refs = Path(existing)
            if sha(refs) != self.installation["smoke_references_sha256"]:
                raise ValueError("supplied smoke reference bytes changed after setup")
        else:
            inputs = self.base / "smoke-train-queries.jsonl"
            expected = [query.model_dump() for query in queries]
            if inputs.exists():
                if [json.loads(line) for line in inputs.read_text().splitlines()] != expected:
                    raise ValueError("smoke input snapshot changed")
            else:
                write_jsonl(inputs, queries)
            release = self.base / "smoke-reference-release"
            refs = release / "references.jsonl"
            service = self.base / "teacher-smoke-references-service.json"
            command = self.cli("reference-generate", "--queries", inputs, "--teacher", service,
                               "--rubrics", self.bank, "--out", release, *self.common())
            outputs = [release / name for name in ["references.jsonl", "hard_cases.jsonl", "reference_manifest.json", "model_calls.jsonl"]]
            if not self.receipt("smoke-references", command, outputs):
                if release.exists():
                    raise ValueError("partial smoke references; preserve and inspect before any retry")
                with self.teacher("smoke-references"):
                    self.once("smoke-references", command, outputs)
            reference_accounting(release, inputs, self.bank, expected_count=32, cache_dir=Path(self.env["HF_HOME"]) / "hub")
        rows = [AIReference.model_validate_json(line) for line in refs.read_text(encoding="utf-8").splitlines()]
        expected = {query.query_id: query for query in queries}
        if (len(rows) != 32 or len({row.query.query_id for row in rows}) != 32
                or any(row.is_mock or row.query != expected.get(row.query.query_id) for row in rows)):
            raise ValueError("acceptance requires the original 32 train inputs with valid non-mock references; inspect hard cases")
        return refs

    def references(self) -> None:
        """Generate the train release once; preserve failed attempts and reuse exact request caches."""
        self.require_stage("acceptance")
        result_path = self.base / "references-release.json"
        if result_path.exists():
            record = read(result_path)
            current = reference_accounting(Path(record["release"]), ROOT / "data/queries/rl/queries.jsonl", self.bank,
                                           expected_count=49000, cache_dir=Path(self.env["HF_HOME"]) / "hub")
            if current != record:
                raise ValueError("frozen training reference release changed")
            return
        prefix = f"{self.base.name}-train-"
        attempts = list((ROOT / "data/references").glob(prefix + "*"))
        if attempts and not self.resume:
            raise ValueError("reference attempts exist; inspect and use --resume for an exact-cache continuation")
        release = ROOT / "data/references" / f"{prefix}{len(attempts) + 1:03d}"
        self.command("train-budget", self.script("check_prompt_budget.py", "--model", "configs/models/teacher.json", "--kind", "teacher",
                     "--service", "--service-profile", "configs/models/teacher_service.json", "--queries", "data/queries/rl/queries.jsonl",
                     "--rubrics", self.bank, "--out", self.base / f"references-budget-{len(attempts)+1}.json", *self.common()))
        # Mark even a failed pre-output generation attempt without inventing reference rows.
        release.mkdir(parents=True)
        with self.teacher("references") as service:
            self.command("references", self.cli("reference-generate", "--queries", "data/queries/rl/queries.jsonl",
                         "--teacher", service, "--rubrics", self.bank, "--out", release, *self.common()))
        write(result_path, reference_accounting(release, ROOT / "data/queries/rl/queries.jsonl", self.bank,
                                               expected_count=49000, cache_dir=Path(self.env["HF_HOME"]) / "hub"))

    def campaign(self, family: str) -> None:
        """Run all frozen seeds of SFT or RL, scoring the full validation grid and selecting once."""
        from policy_rlaif.campaign import campaign_plan, candidate_steps, verify_selection_record
        self.require_stage("references")
        if family == "rl":
            self.require_stage("sft")
        release = Path(read(self.base / "references-release.json")["release"])
        if reference_accounting(release, ROOT / "data/queries/rl/queries.jsonl", self.bank,
                                expected_count=49000, cache_dir=Path(self.env["HF_HOME"]) / "hub") != read(self.base / "references-release.json"):
            raise ValueError("reference release drift")
        for entry in campaign_plan(ROOT):
            arm, seed = entry["arm"], entry["seed"]
            if (arm in {"B2-1", "B2-2"}) != (family == "sft"):
                continue
            key = f"{arm}-{seed}"
            run = ROOT / f"outputs/campaign/{arm}/seed-{seed}"
            selection = ROOT / entry["selection_record"]
            inputs = run / "inputs"
            self.once(key + "-inputs", self.script("campaign.py", "materialize", "--arm", arm, "--seed", seed,
                      "--references-manifest", release / "reference_manifest.json", "--rubrics", self.bank, "--out", inputs),
                      [inputs / name for name in ["experiment.json", "model.json", "rubric_bank.json", "materialization.json"]])
            # Keep the existing validation grid plus latest recovery state; do not alter pruning.
            checkpoint = self.base / "smoke/B2_sft/checkpoint-1"
            measured = sum(path.stat().st_size for path in checkpoint.rglob("*") if path.is_file())
            experiment = read(inputs / "experiment.json")
            interval = experiment.get("checkpoint_retention_interval")
            retained = len(candidate_steps(entry["max_steps"], interval)) + 2 if interval else entry["max_steps"] + 1
            if not (run / "run/completion.json").exists() and shutil.disk_usage(ROOT).free < measured * retained * 1.2 + 20 * 1024**3:
                raise ValueError(f"insufficient checkpoint space for {key}; no automatic checkpoint deletion")
            self.training(key, inputs / "experiment.json", inputs / "model.json", release / "references.jsonl",
                          inputs / "rubric_bank.json", run / "run")
            interval = read(ROOT / f"configs/experiments/campaign/{arm}.json")["evaluation_interval_steps"]
            scores = []
            for step in candidate_steps(entry["max_steps"], interval):
                evaluation = run / f"eval/step-{step}"
                profile = evaluation / "model.json"
                self.once(f"{key}-{step}-profile", self.script("campaign.py", "profile", "--checkpoint", run / f"run/checkpoint-{step}", "--out", profile), [profile])
                score = self.evaluate(f"{key}-{step}", "student", profile, evaluation, "validation", inputs / "rubric_bank.json")
                scores += ["--score", f"{step}={score}"]
            self.once(key + "-selection", self.script("select_checkpoint.py", "--arm", arm, "--seed", seed, "--run", run / "run", *scores), [selection])
            verify_selection_record(ROOT, selection)

    def final(self) -> None:
        """Evaluate the frozen selections and all baselines, then register and compare results."""
        from policy_rlaif.campaign import campaign_plan, verify_selection_record
        self.require_stage("sft")
        self.require_stage("rl")
        # Do not touch final-test inference until the entire comparison is provisioned.
        for path in self.guard_profiles():
            profile = read(path)
            snapshot = Path(self.env["HF_HOME"]) / f"hub/models--{profile['model'].replace('/', '--')}/snapshots/{profile['revision']}"
            if not (snapshot / "model.safetensors.index.json").is_file():
                raise ValueError(f"missing baseline snapshot: {profile['model']}; final test remains unopened")
            shards = set(read(snapshot / "model.safetensors.index.json")["weight_map"].values())
            if any(not (snapshot / name).is_file() for name in shards) or not (snapshot / "tokenizer_config.json").is_file():
                raise ValueError(f"incomplete baseline snapshot: {profile['model']}; final test remains unopened")
        plan = campaign_plan(ROOT)
        for entry in plan:
            verify_selection_record(ROOT, ROOT / entry["selection_record"])
        strata = self.base / "test-strata.jsonl"
        self.once("test-strata", self.script("build_strata.py", "--split", "test", "--out", strata), [strata])
        for entry in plan:
            arm, seed = entry["arm"], entry["seed"]
            key = f"final-{arm}-{seed}"
            run = ROOT / f"outputs/campaign/{arm}/seed-{seed}"
            selection = ROOT / entry["selection_record"]
            record = read(selection)
            profile = run / "final/model.json"
            self.once(key + "-profile", self.script("campaign.py", "profile", "--checkpoint", ROOT / record["selected_checkpoint"],
                      "--selection-record", selection, "--out", profile), [profile])
            score = self.evaluate(key, "student", profile, run / "final", "test", run / "inputs/rubric_bank.json", selection)
            validation = run / f"eval/step-{record['selected_step']}/score.json"
            self.register(key, ["--arm", arm, "--seed", str(seed), "--score", f"validation={validation}", "--score", f"test={score}",
                          "--predictions", f"test={run / 'final/predictions.jsonl'}", "--run", str(run / "run"),
                          "--inputs", str(run / "inputs"), "--selection-record", str(selection)])
        for arm, name, kind in [("B0", "student", "student")] + [("B1", path.stem, "qwen_guard") for path in self.guard_profiles()]:
            self.baseline(arm, name, kind, ROOT / f"configs/models/{name}.json")
        # A fresh Teacher identity is required on restart; never rerun a completed B5 evaluation.
        if not (self.base / "steps/B5-teacher-register.json").exists():
            with self.teacher("final") as service:
                self.baseline("B5", "teacher", "teacher", service)
        for arm in sorted({entry["arm"] for entry in plan}):
            self.once(f"summary-{arm}", self.script("aggregate_results.py", "--registry", "--arm", arm, "--split", "test",
                      "--protocol", "configs/protocol.json", "--out", f"results/summaries/{arm}-test.json"), [ROOT / f"results/summaries/{arm}-test.json"])
        self.command("validate-results", self.script("validate_results.py"))
        # Report both approved Guard sizes, without selecting the better test score.
        for path in self.guard_profiles():
            name, model = path.stem, read(path)["model"]
            out = ROOT / f"results/comparisons/final_test_comparisons-{name}.json"
            self.once(f"comparisons-{name}", self.script("compare_arms.py", "--split", "test", "--model", f"B1={model}", "--out", out), [out])
        self.once("figures", self.script("plot_results.py", "--out", "paper/figures/generated"), [ROOT / "paper/figures/generated/figures.json"])

    def register(self, key: str, args: list[str]) -> None:
        """Register a result once; registry validation detects altered registered bytes."""
        command = self.script("record_run.py", *args)
        receipt = self.base / "steps" / f"{key}-register.json"
        if receipt.exists():
            if read(receipt)["command"] != command:
                raise ValueError("registry invocation changed")
            self.command("registry-recheck", self.script("validate_results.py"))
            return
        self.command(key + "-register", command)
        write(receipt, {"command": command})

    def baseline(self, arm: str, name: str, kind: str, profile: Path) -> None:
        """Score validation and test for one evaluation-only model and register both."""
        base = self.base / "baselines" / name
        scores = {split: self.evaluate(f"{arm}-{name}-{split}", kind, profile, base / split, split, self.bank)
                  for split in ["validation", "test"]}
        self.register(f"{arm}-{name}", ["--arm", arm, "--score", f"validation={scores['validation']}",
                      "--score", f"test={scores['test']}", "--predictions", f"test={base / 'test/predictions.jsonl'}"])

    def export(self, destination: Path, include_checkpoints: bool) -> None:
        """Export this run's evidence and campaign results with exact payload hashes.

        Default excludes adapter/optimizer binaries but retains raw JSONL and logs.
        --include-checkpoints exports full restart state; no source files are deleted.
        """
        if destination.exists() or destination.with_suffix(destination.suffix + ".building").exists():
            raise ValueError("choose a new export path")
        sources = [self.base, ROOT / "outputs/campaign", ROOT / "results/selection", ROOT / "results/runs",
                   ROOT / "results/comparisons", ROOT / "results/summaries", ROOT / "results/index.jsonl",
                   ROOT / "paper/figures/generated", ROOT / "data/references/.model-cache",
                   ROOT / "outputs/experiment-installation.json"]
        if evidence := getattr(self, "installation", {}).get("setup_evidence"):
            sources.append(Path(evidence))
        if "source_archive_sha256" in getattr(self, "installation", {}):
            sources.append(ROOT / INVENTORY)
        # Failed attempts can contain useful raw answers even without a frozen release.
        sources.extend((ROOT / "data/references").glob(f"{self.base.name}-train-*"))
        files = []
        for source in sources:
            if destination.resolve().is_relative_to(source.resolve()):
                raise ValueError("export must be outside its source directories")
            for path in ([source] if source.is_file() else source.rglob("*") if source.exists() else []):
                if path.is_symlink():
                    raise ValueError("export source contains a symlink")
                if path.is_file() and (include_checkpoints or path.suffix not in {".pt", ".bin", ".safetensors"}):
                    files.append(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        records = [{"path": p.relative_to(ROOT).as_posix(), "size": p.stat().st_size, "sha256": sha(p)} for p in sorted(set(files))]
        manifest = self.base / "export-manifest.json"
        # Do not recursively include an older manifest or mutable stage status.
        records = [r for r in records if r["path"] not in {manifest.relative_to(ROOT).as_posix(), (self.base / 'export.json').relative_to(ROOT).as_posix()}]
        write(manifest, {"files": records, "includes_checkpoints": include_checkpoints, "private_research_outputs": True})
        partial = destination.with_suffix(destination.suffix + ".building")
        with tarfile.open(partial, "x") as archive:
            for record in records:
                archive.add(ROOT / record["path"], arcname=record["path"], recursive=False)
            archive.add(manifest, arcname="export-manifest.json", recursive=False)
        from verify_transfer import verify_transfer
        checksum = sha(partial)
        report = verify_transfer(partial, checksum)
        partial.replace(destination)
        destination.with_suffix(destination.suffix + ".sha256").write_text(f"{checksum}  {destination.name}\n")
        print(json.dumps(report, indent=2))


def main() -> None:
    """Dispatch a requested unit; plan/status never start models or change infrastructure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=(*STAGES, "plan", "status"))
    parser.add_argument("--run-id", default="first")
    parser.add_argument("--execute", action="store_true", help="Confirm this unit is within the operator's authorized scope")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--include-checkpoints", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.run_id):
        parser.error("run-id must be a simple name, not a path")
    if args.stage == "plan":
        print(json.dumps({"units": list(STAGES), "starts_models": False,
                         "sequence": "acceptance -> references -> sft -> rl -> final; export at any boundary",
                         "training_inputs": 49000, "final_test_inputs": 5000}, indent=2))
        return
    if args.stage == "status":
        base = ROOT / "outputs/experiments" / args.run_id
        print(json.dumps({s: read(base / f"{s}.json") if (base / f"{s}.json").exists() else {"status": "not_started"} for s in STAGES}, indent=2))
        return
    if not args.execute or sys.platform != "linux":
        parser.error("execution requires Linux and explicit --execute; plan/status are read-only")
    if args.stage == "export" and args.archive is None:
        parser.error("export requires --archive /path/on/storage/results.tar")
    import fcntl
    lock_path = ROOT / "outputs/experiments/.execution.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        flow = Workflow(args.run_id, args.resume)
        status_path = flow.base / f"{args.stage}.json"
        status = {"status": "running", "started_at_unix": time.time(), "operator_lock_sha256": sha(flow.base / "operator_lock.json")}
        if status_path.exists() and not args.resume:
            parser.error("unit already has a record; inspect status and use --resume to verify/reuse completed steps")
        if status_path.exists():
            write(flow.base / "attempts" / f"{args.stage}-{time.time_ns()}.json", read(status_path))
        write(status_path, status)
        try:
            if args.stage in {"sft", "rl"}:
                flow.campaign(args.stage)
            elif args.stage == "export":
                flow.export(args.archive.resolve(), args.include_checkpoints)
            else:
                getattr(flow, args.stage)()
        except BaseException as error:
            write(status_path, {**status, "status": "failed", "ended_at_unix": time.time(), "error_type": type(error).__name__})
            raise
        write(status_path, {**status, "status": "complete", "ended_at_unix": time.time()})
        print(f"Completed {args.stage}. Results: {flow.base}. No following unit was started.")


if __name__ == "__main__":
    main()
