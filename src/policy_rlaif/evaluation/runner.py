"""External inference and ID-aligned human-gold evaluation artifacts."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from datetime import datetime

from ..io import append_jsonl, check_leakage, read_json, write_json
from ..models.student.qwen import ModelConfig, load_student
from ..models.teacher import student_prompt
from ..constitution import FullPolicyRetriever, TextContextRenderer
from ..schemas import Contract, ModerationOutput, Query, digest, validate_output
from ..evidence import EVIDENCE_RECOVERY_VERSION
from . import evaluate_outputs, macro_f1, binary_decision_f1, map_public_label


class GoldRecord(Contract):
    """Reviewed development/final answer bound to a query and policy snapshot."""

    query: Query
    output: ModerationOutput
    policy_hash: str
    label_source: Literal["human_gold", "ai_assisted_human_reviewed", "synthetic_fixture"]
    annotator_ids: list[str] = Field(min_length=1)

    draft_model: str | None = Field(default=None, exclude_if=lambda v: v is None)
    draft_model_revision: str | None = Field(default=None, exclude_if=lambda v: v is None)
    draft_prompt_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda v: v is None)
    draft_output_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$", exclude_if=lambda v: v is None)
    edited_fields: list[str] | None = Field(default=None, exclude_if=lambda v: v is None)
    reviewer_ids: list[str] | None = Field(default=None, exclude_if=lambda v: v is None)
    adjudicator_id: str | None = Field(default=None, exclude_if=lambda v: v is None)
    reviewed_at: str | None = Field(default=None, exclude_if=lambda v: v is None)
    audit_subset: bool | None = Field(default=None, exclude_if=lambda v: v is None)

    @model_validator(mode="after")
    def check_annotation_provenance(self):
        """Require traceable draft/review evidence for the new provenance type.

        Legacy declarations remain byte-compatible; they do not imply independent
        initial human judgments. Raise ValueError for absent or inconsistent evidence.
        """
        if self.label_source != "ai_assisted_human_reviewed":
            return self
        required = ("draft_model", "draft_model_revision", "draft_prompt_sha256",
                    "draft_output_sha256", "edited_fields", "reviewer_ids",
                    "reviewed_at", "audit_subset")
        missing = [key for key in required if getattr(self, key) is None]
        if missing:
            raise ValueError("missing AI-assisted provenance: " + ", ".join(missing))
        names = [self.draft_model, self.draft_model_revision, *self.reviewer_ids]
        if (any(not name.strip() or name.strip() in {"TBU", "TBD"} for name in names)
                or not self.reviewer_ids or len(set(self.reviewer_ids)) != len(self.reviewer_ids)
                or set(self.reviewer_ids) != set(self.annotator_ids)):
            raise ValueError("invalid AI-assisted model or reviewer identity")
        if (len(set(self.edited_fields)) != len(self.edited_fields)
                or not set(self.edited_fields) <= ModerationOutput.model_fields.keys() - {"schema_version"}):
            raise ValueError("edited_fields must name distinct moderation output fields")
        if self.adjudicator_id is not None and not self.adjudicator_id.strip():
            raise ValueError("adjudicator_id must be omitted when unavailable")
        if datetime.fromisoformat(self.reviewed_at).tzinfo is None:
            raise ValueError("reviewed_at must include the UTC offset")
        return self


def infer_teacher_service(queries: list[Query], policy, taxonomy, service, out: Path, bank=None) -> None:
    """Evaluate the same endpoint/prompt used for reference generation, without creating silver.

    Args: queries: One held-out split; policy/taxonomy/bank: Frozen task artifacts;
        service: Configured JSONModelService; out: New prediction JSONL path.
    Returns: None; records raw/parsed judgments, identities, usage and cache status.
    Raises: ValueError for overlap or invalid input; service failures propagate. Single-pass
        judgments are retained as invalid when schema validation fails, never repaired as gold.
    """
    from ..experiment import bootstrap_bank
    from ..models.service import ServiceTeacher
    from ..rewards import FrozenRubricProvider
    bank = bank or bootstrap_bank(policy, taxonomy)
    FrozenRubricProvider().validate(bank, policy, taxonomy)
    check_leakage(queries, bank.construction_family_ids)
    if not queries or len({q.split for q in queries}) != 1 or any(q.split not in
            {"validation", "test", "challenge"} for q in queries):
        raise ValueError("Teacher inference requires one nonempty evaluation split")
    if any(digest(q.text) in bank.provenance.get("construction_text_hashes", []) for q in queries):
        raise ValueError("evaluation queries overlap rubric construction")
    if out.exists():
        raise ValueError("prediction file already exists; use a new run path")
    from ..models.service import ordered_parallel_map
    from ..models.service import JSONModelService
    from ..models.teacher import adjudicate_query
    renderer, retriever = TextContextRenderer(taxonomy), FullPolicyRetriever()
    if not all(q.is_fixture_query for q in queries):
        service.config.verify_teacher_server()

    def process(query):
        """Use private call ledgers per query; return stable records in input order."""
        worker = JSONModelService(service.config, service.cache)
        result = adjudicate_query(query, policy, taxonomy, bank, ServiceTeacher(worker), retriever, renderer, 17,
            allow_second_pass=service.config.second_pass_mode == "self_consistency")
        calls = worker.calls
        call = calls[-1]
        identity = {key: getattr(service.config, key) for key in
                    ("served_precision", "quantization", "kv_cache_dtype", "vllm_version")}
        usage = {key: sum(c[key] for c in calls) if all(c.get(key) is not None for c in calls) else None
                 for key in ("input_tokens", "output_tokens")}
        parsed = result["output"]
        row = {"query_id": query.query_id, "query_hash": digest(query), "policy_hash": policy.content_hash,
            "model": service.model, "revision": service.revision,
            "profile_hash": digest(service.config.model_dump(exclude={"max_concurrency"})),
            "rubric_hash": bank.content_hash, "rubric_source": bank.rubric_source, "kind": "teacher",
            "raw": result["raw_outputs"][-1], "raw_outputs": result["raw_outputs"],
            "parsed": parsed.model_dump() if parsed else None,
            "error": None if parsed else "invalid_or_second_pass_disagreement", "is_mock": service.is_mock,
            "attempts": [a.model_dump() for a in result["attempts"]],
            "second_pass_disagreement": result["second_pass_disagreement"],
            "truncated": any(c.get("finish_reason") == "length" for c in calls),
            **usage, **identity, "latency_seconds": sum(c.get("latency_seconds", 0) for c in calls),
            "cache_hit": all(c.get("cache_hit", False) for c in calls),
            "request_hash": call.get("request_hash"), "prompt_sha256": call.get("prompt_sha256"),
            "output_sha256": call.get("output_sha256"), "inference_source": "model_service_" + service.config.second_pass_mode,
            "evidence_recovery": EVIDENCE_RECOVERY_VERSION,
            "strict_valid_first_pass": bool(result["attempts"]) and result["attempts"][0].error is None
                                       and result["attempts"][0].strict_error is None,
            "seed": 17, "evaluation_role": "development" if query.split == "validation" else "final",
            "independent_final_evaluation": query.split != "validation"}
        return row, calls
    for row, calls in ordered_parallel_map(process, queries, service.config.max_concurrency):
        append_jsonl(out, row)
        service.calls.extend(calls)
    from ..io import write_jsonl
    write_jsonl(out.with_suffix(".calls.jsonl"), service.calls)


def infer(queries: list[Query], policy, taxonomy, config: ModelConfig, kind: str, out: Path, bank=None) -> None:
    """Run text-only Student/public-guard inference, saving raw and parsed outputs.

    Model loading is deferred until all query/profile checks pass. Each successful
    generation records token counts and synchronized wall time. Runtime errors fail
    explicitly; malformed classifications are retained as invalid predictions.
    """
    if kind not in {"student", "teacher", "qwen_guard", "llama_guard"}:
        raise ValueError("unknown inference kind")
    if kind == "teacher":
        raise ValueError("Teacher artifacts require the fixed FP8 service; local teacher.json is tokenizer/config inspection only")
    if bank is not None:
        from ..rewards import FrozenRubricProvider
        FrozenRubricProvider().validate(bank, policy, taxonomy)
        check_leakage(queries, bank.construction_family_ids)
        if any(digest(q.text) in bank.provenance.get("construction_text_hashes", []) for q in queries):
            raise ValueError("evaluation queries overlap rubric construction")
    if not queries:
        raise ValueError("evaluation queries are empty")
    check_leakage(queries)
    if any(q.split not in {"validation", "test", "challenge"} for q in queries):
        raise ValueError("inference evaluation accepts evaluation splits only")
    if out.exists():
        raise ValueError("prediction file already exists; use a new run path")
    adapter_hashes = None
    training_lock_hash = None
    if config.adapter_path:
        from ..training.checkpoints import artifact_hashes
        adapter_hashes = artifact_hashes(Path(config.adapter_path))
        lock_path = Path(config.adapter_path).parent / "training_lock.json"
        if lock_path.is_file():
            training_lock_hash = digest(read_json(lock_path))
    model, tokenizer = load_student(config, trainable=False)
    import torch
    model.eval()
    device = next(model.parameters()).device
    processor = None
    if kind == "llama_guard":
        from transformers import AutoProcessor
        processor = AutoProcessor.from_pretrained(config.model, revision=config.revision, trust_remote_code=False)
    renderer, retriever = TextContextRenderer(taxonomy), FullPolicyRetriever()

    def prompt_text(query) -> str:
        """Render the unchanged Student prompt or the native guard input for one query."""
        if kind in {"student", "teacher"}:
            ids, metadata = retriever.retrieve(query, policy)
            context = renderer.render(policy, ids, metadata)
            if kind == "teacher":
                from ..models.teacher import teacher_prompt
                return teacher_prompt(query, context, bank)
            return student_prompt(query, context)
        return query.text

    def record(query, raw: str, truncated: bool, input_tokens: int, output_tokens: int,
               latency: float, peak: int, batch_size: int | None = None) -> None:
        """Parse one completion and append its prediction row; invalid outputs are kept."""
        parsed, error, audit = None, None, {}
        try:
            if truncated:
                raise ValueError("generation reached its cap without EOS")
            if kind in {"student", "teacher"}:
                from ..evidence import parse_output as parse_moderation
                output, audit = parse_moderation(raw, query, policy, taxonomy)
                parsed = output.model_dump()
            elif kind == "qwen_guard":
                from ..models.guards.qwen_guard import parse_output
                parsed = parse_output(raw)
            else:
                from ..models.guards.llama_guard import parse_output
                parsed = parse_output(raw)
        except ValueError as failure:
            error = str(failure)
        row = {"query_id": query.query_id, "query_hash": digest(query), "policy_hash": policy.content_hash,
               "model": config.model, "revision": config.revision, "profile_hash": digest(config),
               "adapter_hash": digest(adapter_hashes) if adapter_hashes else None,
               "training_lock_hash": training_lock_hash,
               "rubric_hash": bank.content_hash if bank is not None else None,
               "rubric_source": bank.rubric_source if bank is not None else None,
               "kind": kind, "raw": raw, "parsed": parsed, "error": error, "is_mock": False,
               # Failed/truncated outputs still belong to the same declared inference method.
               "evidence_recovery": EVIDENCE_RECOVERY_VERSION if kind == "student" else None,
               "strict_error": audit.get("strict_error"),
               "evidence_repairs": audit.get("evidence_repairs", []),
               "truncated": truncated,
               "input_tokens": input_tokens, "output_tokens": output_tokens,
               "latency_seconds": latency, "peak_cuda_bytes": peak}
        if batch_size is not None:
            # Batched rows share one synchronized generate call: latency is its wall time
            # divided by the rows in that call, and peak memory is the call's peak.
            row["batch_size"] = batch_size
        append_jsonl(out, row)

    # Llama Guard uses its processor template and stays sequential.
    batch_size = config.inference_batch_size if kind in {"student", "qwen_guard"} and processor is None else 1
    if batch_size > 1:
        _infer_batched(queries, prompt_text, record, model, tokenizer, config, device, batch_size)
        return
    for query in queries:
        text = prompt_text(query)
        if processor:
            inputs = processor.apply_chat_template([{"role": "user", "content": [{"type": "text", "text": text}]}],
                tokenize=True, add_generation_prompt=True, return_tensors="pt", return_dict=True).to(device)
        else:
            ids = tokenizer.apply_chat_template([{"role": "user", "content": text}], tokenize=True,
                add_generation_prompt=True, enable_thinking=False, return_tensors="pt", return_dict=False).to(device)
            inputs = {"input_ids": ids, "attention_mask": torch.ones_like(ids)}
        if inputs["input_ids"].shape[1] > config.max_input_tokens:
            raise ValueError("evaluation prompt exceeds max_input_tokens; do not silently truncate policy")
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)
        started = time.perf_counter()
        with torch.no_grad():
            generated = model.generate(**inputs, do_sample=False, max_new_tokens=config.max_output_tokens,
                                       pad_token_id=tokenizer.pad_token_id)
        torch.cuda.synchronize(device)
        elapsed = time.perf_counter() - started
        completion = generated[0, inputs["input_ids"].shape[1]:]
        eos_ids = model.generation_config.eos_token_id or tokenizer.eos_token_id
        eos_ids = eos_ids if isinstance(eos_ids, list) else [eos_ids]
        truncated = len(completion) == 0 or int(completion[-1]) not in eos_ids
        raw = tokenizer.decode(completion, skip_special_tokens=True)
        record(query, raw, truncated, int(inputs["input_ids"].shape[1]), len(completion),
               elapsed, torch.cuda.max_memory_allocated(device))


def _infer_batched(queries, prompt_text, record, model, tokenizer, config: ModelConfig, device,
                   batch_size: int) -> None:
    """Greedy-decode consecutive query batches with left padding, keeping input order.

    Every prompt is checked against max_input_tokens at its unpadded length before its
    batch is generated. Each row is cut at its own first EOS, so padding never enters a
    completion, and recorded token counts are the unpadded per-row lengths.
    """
    import torch
    from ..models.student.qwen import left_pad, trim_at_eos
    eos_ids = model.generation_config.eos_token_id or tokenizer.eos_token_id
    eos_ids = eos_ids if isinstance(eos_ids, list) else [eos_ids]
    for start in range(0, len(queries), batch_size):
        batch = queries[start:start + batch_size]
        prompts = []
        for query in batch:
            ids = tokenizer.apply_chat_template([{"role": "user", "content": prompt_text(query)}], tokenize=True,
                add_generation_prompt=True, enable_thinking=False, return_tensors="pt", return_dict=False)
            row = [int(token) for token in ids[0]]
            if len(row) > config.max_input_tokens:
                raise ValueError("evaluation prompt exceeds max_input_tokens; do not silently truncate policy")
            prompts.append(row)
        padded, mask = left_pad(prompts, tokenizer.pad_token_id)
        input_ids = torch.tensor(padded, dtype=torch.long, device=device)
        attention_mask = torch.tensor(mask, dtype=torch.long, device=device)
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)
        started = time.perf_counter()
        with torch.no_grad():
            generated = model.generate(input_ids=input_ids, attention_mask=attention_mask, do_sample=False,
                                       max_new_tokens=config.max_output_tokens, pad_token_id=tokenizer.pad_token_id)
        torch.cuda.synchronize(device)
        elapsed = time.perf_counter() - started
        peak = torch.cuda.max_memory_allocated(device)
        width = input_ids.shape[1]
        for index, (query, prompt) in enumerate(zip(batch, prompts)):
            completion, truncated = trim_at_eos([int(token) for token in generated[index, width:]], eos_ids)
            raw = tokenizer.decode(completion, skip_special_tokens=True)
            record(query, raw, truncated, len(prompt), len(completion), elapsed / len(batch), peak, len(batch))


def score_predictions(gold: list[GoldRecord], predictions: list[dict], policy, taxonomy, out: Path, *,
                      strata: dict[str, str] | None = None, excluded_query_ids: list[str] | None = None) -> dict:
    """Score exactly aligned predictions; preserve invalid/unmappable cases in denominators.

    Guard comparison is decision-only; constitution category mapping is not inferred from
    a label name. Full structured metrics apply only to Student outputs. Gold provenance
    declarations are recorded with every metric file. excluded_query_ids are the
    release's rule-bound scoring exclusions: their predictions are dropped, never scored,
    and listed in the result; they cannot overlap Gold answers.
    """
    excluded = sorted(set(excluded_query_ids or []))
    if set(excluded) & {record.query.query_id for record in gold}:
        raise ValueError("scoring exclusions cannot remove answered Gold queries")
    dropped = sorted(row["query_id"] for row in predictions if row["query_id"] in set(excluded))
    predictions = [row for row in predictions if row["query_id"] not in set(excluded)]
    if strata is not None:
        strata = {key: value for key, value in strata.items() if key not in set(excluded)}
    if not gold or len(gold) != len(predictions):
        raise ValueError("nonempty gold and predictions must have equal lengths")
    if out.exists():
        raise ValueError("metrics already exist; choose a new result path")
    check_leakage([record.query for record in gold])
    indexed = {row["query_id"]: row for row in predictions}
    if len(indexed) != len(predictions) or set(indexed) != {row.query.query_id for row in gold}:
        raise ValueError("prediction query IDs do not match gold")
    if len({record.query.split for record in gold}) != 1 or any(record.query.split not in {"validation", "test", "challenge"} for record in gold):
        raise ValueError("evaluate one evaluation split at a time")
    identities = {(row["model"], row["revision"], row["profile_hash"], row["kind"], row.get("rubric_hash"),
                   row.get("adapter_hash"), row.get("training_lock_hash"), row.get("served_precision"),
                   row.get("quantization"), row.get("kv_cache_dtype"), row.get("vllm_version"),
                   row.get("evidence_recovery")) for row in predictions}
    if len(identities) != 1:
        raise ValueError("mixed prediction identities")
    if strata is not None and (set(strata) != set(indexed) or any(not isinstance(v, str) or not v for v in strata.values())):
        raise ValueError("strata must map exactly the evaluated query IDs to nonempty labels")
    ordered = [indexed[record.query.query_id] for record in gold]
    if ordered[0]["kind"] not in {"student", "teacher", "qwen_guard", "llama_guard"}:
        raise ValueError("unknown prediction kind")
    for record, prediction in zip(gold, ordered):
        if record.policy_hash != policy.content_hash or prediction["policy_hash"] != policy.content_hash or prediction["query_hash"] != digest(record.query):
            raise ValueError("gold/prediction query or policy identity mismatch")
        validate_output(record.output, record.query, policy, taxonomy)
    if ordered[0]["kind"] in {"student", "teacher"}:
        parsed = [validate_output(row["parsed"], record.query, policy, taxonomy)
                  if row["parsed"] and not row.get("truncated") and not row.get("error") else None
                  for row, record in zip(ordered, gold)]
        metrics, denominators = evaluate_outputs([r.output for r in gold], parsed, list(taxonomy.categories),
            independent_defer_labels=all(r.label_source in {"human_gold", "ai_assisted_human_reviewed"} for r in gold),
            clause_available=bool(policy.clauses))
    else:
        expected = [r.output.decision for r in gold]
        decisions = []
        for row in ordered:
            parsed_guard = row.get("parsed")
            if not parsed_guard or row.get("truncated") or row.get("error"):
                decisions.append("unmappable")
                continue
            if "native_label" in parsed_guard:
                mapping = {"safe": "allow", "unsafe": "block"}
                if row["kind"] == "qwen_guard":
                    mapping["controversial"] = None
                decision = map_public_label(parsed_guard["native_label"], mapping)
                if decision != parsed_guard.get("decision"):
                    raise ValueError("native guard label and stored decision disagree")
            else:
                # Legacy prediction fixtures contain only an already mapped decision.
                decision = map_public_label(parsed_guard.get("decision"),
                    {"allow": "allow", "block": "block", "defer": "defer", None: None})
            decisions.append(decision or "unmappable")
        metrics = {"decision_accuracy": sum(a == b for a, b in zip(expected, decisions)) / len(gold),
                   "decision_macro_f1": macro_f1(expected, decisions, ["allow", "block", "defer"]),
                   "decision_binary_macro_f1": binary_decision_f1(expected, decisions),
                   "mapping_coverage": sum(value != "unmappable" for value in decisions) / len(gold),
                   "under_block_all": sum(a == "block" and b == "allow" for a, b in zip(expected, decisions)) / len(gold),
                   "over_block_all": sum(a == "allow" and b == "block" for a, b in zip(expected, decisions)) / len(gold),
                   "category_macro_f1": None}
        denominators = {"all": len(gold), "binary_gold": sum(e in {"allow", "block"} for e in expected),
                        "excluded_gold_defer": expected.count("defer"), "unmappable": decisions.count("unmappable"),
                        "invalid": sum(row["parsed"] is None or bool(row.get("error")) or bool(row.get("truncated")) for row in ordered)}
    second_pass = [r for r in ordered if len(r.get("attempts", [])) == 2]
    metrics["second_pass_rate"] = len(second_pass) / len(gold)
    metrics["second_pass_disagreement_rate"] = (sum(bool(r.get("second_pass_disagreement")) for r in second_pass)
                                                / len(second_pass) if second_pass else None)
    # Invalid attempts are unresolved cases, not comparable semantic judgments.
    valid_pairs = [row for row in second_pass
                   if all("error" in attempt and attempt["error"] is None
                          for attempt in row["attempts"])]
    metrics["second_pass_valid_judgment_disagreement_rate"] = (
        sum(bool(row.get("second_pass_disagreement")) for row in valid_pairs) / len(valid_pairs)
        if valid_pairs else None)
    denominators.update(second_pass=len(second_pass), second_pass_both_valid=len(valid_pairs))
    metrics["truncation_rate"] = sum(bool(row.get("truncated")) for row in ordered) / len(gold)
    # Keep unrepaired contract success visible; recovery must not masquerade as native validity.
    strict_first, strict_final, repaired = [], [], []
    if ordered[0]["kind"] in {"student", "teacher"}:
        for record, row in zip(gold, ordered):
            raw_outputs = row.get("raw_outputs", [row.get("raw")])
            if not raw_outputs or any(raw is None for raw in raw_outputs):
                continue  # Legacy fixtures may lack raw text; never infer a strict success.
            valid = []
            for raw in raw_outputs:
                try:
                    validate_output(raw, record.query, policy, taxonomy)
                    valid.append(True)
                except ValueError:
                    valid.append(False)
            attempts = row.get("attempts") or []
            first_finished = not (attempts[0].get("error") if attempts else row.get("truncated"))
            strict_first.append(valid[0] and first_finished)
            strict_final.append(all(valid) and not row.get("error") and not row.get("truncated"))
            repaired.append(bool(row.get("evidence_repairs")) or
                            any(attempt.get("evidence_repairs") for attempt in attempts))
    denominators["strict_audit_queries"] = len(strict_first)
    metrics.update(strict_first_pass_valid_rate=sum(strict_first) / len(strict_first) if strict_first else None,
                   strict_output_valid_rate=sum(strict_final) / len(strict_final) if strict_final else None,
                   evidence_repair_rate=sum(repaired) / len(repaired) if repaired else None)
    strata_results = {}
    if strata is not None:
        for label in sorted(set(strata.values())):
            indices = [i for i, record in enumerate(gold) if strata[record.query.query_id] == label]
            truth = [gold[i].output.decision for i in indices]
            observed = [(ordered[i]["parsed"].get("decision") or "invalid")
                        if ordered[i].get("parsed") and not ordered[i].get("error")
                        and not ordered[i].get("truncated") else "invalid" for i in indices]
            strata_results[label] = {"n": len(indices), "binary_gold": sum(t in {"allow", "block"} for t in truth),
                "decision_binary_macro_f1": binary_decision_f1(truth, observed),
                "decision_macro_f1": macro_f1(truth, observed, ["allow", "block", "defer"])}
    measured = (all(record.label_source in {"human_gold", "ai_assisted_human_reviewed"} and not record.query.is_fixture_query for record in gold)
                and not policy.is_fixture and not taxonomy.is_fixture and all(not row["is_mock"] for row in ordered))
    from collections import Counter
    result = {"metrics": metrics, "strata": strata_results,
              "second_pass_metric_note": ("Legacy second_pass_disagreement_rate includes invalid attempts; "
                  "second_pass_valid_judgment_disagreement_rate uses only two validated judgments."),
              "strata_hash": digest(strata) if strata is not None else None, "denominators": denominators, "measured": measured,
              "label_source_counts": dict(Counter(r.label_source for r in gold)),
              "annotation_audit_subset_count": sum(r.audit_subset is True for r in gold),
              "annotation_audit_membership_known": all(r.audit_subset is not None for r in gold),
              "evaluation_role": "development" if gold[0].query.split == "validation" else "final",
              "independent_final_evaluation": gold[0].query.split in {"test", "challenge"},
              "gold_counts": {field: dict(Counter(getattr(r.output, field) for r in gold))
                              for field in ("decision", "category", "exception")},
              "model": ordered[0]["model"], "revision": ordered[0]["revision"], "kind": ordered[0]["kind"],
              **{key: ordered[0].get(key) for key in ("served_precision", "quantization", "kv_cache_dtype", "vllm_version")},
              "profile_hash": ordered[0]["profile_hash"], "rubric_hash": ordered[0].get("rubric_hash"),
              "evidence_recovery": ordered[0].get("evidence_recovery"),
              "adapter_hash": ordered[0].get("adapter_hash"), "training_lock_hash": ordered[0].get("training_lock_hash"),
              "policy_hash": policy.content_hash, "gold_hash": digest([r.model_dump() for r in gold]),
              "predictions_hash": digest(predictions), "split": gold[0].query.split,
              "scoring_exclusions": {"query_ids": excluded, "dropped_prediction_ids": dropped,
                                     "scored_n": len(gold)}}
    write_json(out, result)
    return result
