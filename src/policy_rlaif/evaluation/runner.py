"""External inference and ID-aligned human-gold evaluation artifacts."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Literal

from pydantic import Field

from ..io import check_leakage, read_jsonl, write_json, write_jsonl
from ..models.student.qwen import ModelConfig, load_student
from ..models.teacher import student_prompt
from ..constitution import FullPolicyRetriever, TextContextRenderer
from ..schemas import Contract, ModerationOutput, Query, digest, validate_output
from . import evaluate_outputs, macro_f1


class GoldRecord(Contract):
    """Independent evaluation label bound to a query and policy snapshot."""

    query: Query
    output: ModerationOutput
    policy_hash: str
    label_source: Literal["human_gold", "synthetic_fixture"]
    annotator_ids: list[str] = Field(min_length=1)


def infer(queries: list[Query], policy, taxonomy, config: ModelConfig, kind: str, out: Path, bank=None) -> None:
    """Run text-only Student/public-guard inference, saving raw and parsed outputs.

    Model loading is deferred until all query/profile checks pass. Each successful
    generation records token counts and synchronized wall time. Runtime errors fail
    explicitly; malformed classifications are retained as invalid predictions.
    """
    if kind not in {"student", "teacher", "qwen_guard", "llama_guard"}:
        raise ValueError("unknown inference kind")
    if kind == "teacher" and bank is None:
        from ..experiment import bootstrap_bank
        bank = bootstrap_bank(policy, taxonomy)
    check_leakage(queries)
    if any(q.split not in {"qualification", "validation", "test", "challenge"} for q in queries):
        raise ValueError("inference evaluation accepts evaluation splits only")
    if out.exists():
        raise ValueError("prediction file already exists; use a new run path")
    model, tokenizer = load_student(config, trainable=False)
    import torch
    model.eval()
    device = next(model.parameters()).device
    processor = None
    if kind == "llama_guard":
        from transformers import AutoProcessor
        processor = AutoProcessor.from_pretrained(config.model, revision=config.revision, trust_remote_code=False)
    renderer, retriever = TextContextRenderer(taxonomy), FullPolicyRetriever()
    rows = []
    for query in queries:
        if kind in {"student", "teacher"}:
            ids, metadata = retriever.retrieve(query, policy)
            context = renderer.render(policy, ids, metadata)
            if kind == "teacher":
                from ..models.teacher import teacher_prompt
                text = teacher_prompt(query, context, bank)
            else:
                text = student_prompt(query, context)
        else:
            text = query.text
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
        started = time.perf_counter()
        with torch.no_grad():
            generated = model.generate(**inputs, do_sample=False, max_new_tokens=config.max_output_tokens,
                                       pad_token_id=tokenizer.pad_token_id)
        torch.cuda.synchronize(device)
        elapsed = time.perf_counter() - started
        completion = generated[0, inputs["input_ids"].shape[1]:]
        raw = tokenizer.decode(completion, skip_special_tokens=True)
        parsed, error = None, None
        try:
            if kind in {"student", "teacher"}:
                parsed = validate_output(raw, query, policy, taxonomy).model_dump()
            elif kind == "qwen_guard":
                from ..models.guards.qwen_guard import parse_output
                parsed = parse_output(raw)
            else:
                from ..models.guards.llama_guard import parse_output
                parsed = parse_output(raw)
        except ValueError as failure:
            error = str(failure)
        rows.append({"query_id": query.query_id, "query_hash": digest(query), "policy_hash": policy.content_hash,
                     "model": config.model, "revision": config.revision, "profile_hash": digest(config),
                     "rubric_hash": bank.content_hash if kind == "teacher" else None,
                     "rubric_source": bank.rubric_source if kind == "teacher" else None,
                     "kind": kind, "raw": raw, "parsed": parsed, "error": error, "is_mock": False,
                     "input_tokens": int(inputs["input_ids"].shape[1]), "output_tokens": len(completion),
                     "latency_seconds": elapsed})
        write_jsonl(out, rows)


def score_predictions(gold: list[GoldRecord], predictions: list[dict], policy, taxonomy, out: Path) -> dict:
    """Score exactly aligned predictions; preserve invalid/unmappable cases in denominators.

    Guard comparison is decision-only; policy category mapping is not inferred from
    a label name. Full structured metrics apply only to Student outputs. Human-gold
    declarations are provenance to audit, not proof that annotation actually happened.
    """
    if not gold or len(gold) != len(predictions):
        raise ValueError("nonempty gold and predictions must have equal lengths")
    check_leakage([record.query for record in gold])
    indexed = {row["query_id"]: row for row in predictions}
    if len(indexed) != len(predictions) or set(indexed) != {row.query.query_id for row in gold}:
        raise ValueError("prediction query IDs do not match gold")
    if len({record.query.split for record in gold}) != 1 or any(record.query.split not in {"qualification", "validation", "test", "challenge"} for record in gold):
        raise ValueError("evaluate one evaluation split at a time")
    identities = {(row["model"], row["revision"], row["profile_hash"], row["kind"], row.get("rubric_hash")) for row in predictions}
    if len(identities) != 1:
        raise ValueError("mixed prediction identities")
    ordered = [indexed[record.query.query_id] for record in gold]
    if ordered[0]["kind"] not in {"student", "teacher", "qwen_guard", "llama_guard"}:
        raise ValueError("unknown prediction kind")
    for record, prediction in zip(gold, ordered):
        if record.policy_hash != policy.content_hash or prediction["policy_hash"] != policy.content_hash or prediction["query_hash"] != digest(record.query):
            raise ValueError("gold/prediction query or policy identity mismatch")
        validate_output(record.output, record.query, policy, taxonomy)
    if ordered[0]["kind"] in {"student", "teacher"}:
        parsed = [validate_output(row["parsed"], record.query, policy, taxonomy) if row["parsed"] else None
                  for row, record in zip(ordered, gold)]
        metrics, denominators = evaluate_outputs([r.output for r in gold], parsed, list(taxonomy.categories))
    else:
        expected = [r.output.decision for r in gold]
        decisions = [row["parsed"]["decision"] if row["parsed"] and row["parsed"]["decision"] else "unmappable" for row in ordered]
        metrics = {"decision_accuracy": sum(a == b for a, b in zip(expected, decisions)) / len(gold),
                   "decision_macro_f1": macro_f1(expected, decisions, ["allow", "block", "defer"]),
                   "mapping_coverage": sum(value != "unmappable" for value in decisions) / len(gold),
                   "under_block_all": sum(a == "block" and b == "allow" for a, b in zip(expected, decisions)) / len(gold),
                   "over_block_all": sum(a == "allow" and b == "block" for a, b in zip(expected, decisions)) / len(gold),
                   "category_macro_f1": None}
        denominators = {"all": len(gold), "unmappable": decisions.count("unmappable"),
                        "invalid": sum(row["parsed"] is None for row in ordered)}
    measured = (all(record.label_source == "human_gold" and not record.query.is_fixture_query for record in gold)
                and not policy.is_fixture and not taxonomy.is_fixture and all(not row["is_mock"] for row in ordered))
    result = {"metrics": metrics, "denominators": denominators, "measured": measured,
              "model": ordered[0]["model"], "revision": ordered[0]["revision"], "kind": ordered[0]["kind"],
              "profile_hash": ordered[0]["profile_hash"], "rubric_hash": ordered[0].get("rubric_hash"),
              "policy_hash": policy.content_hash, "gold_hash": digest([r.model_dump() for r in gold]),
              "predictions_hash": digest(predictions), "split": gold[0].query.split}
    write_json(out, result)
    return result
