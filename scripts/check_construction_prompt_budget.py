#!/usr/bin/env python3
"""Static token-budget measurement for RRD construction prompts (no model calls).

Why this script exists
----------------------
``check_prompt_budget.py`` measures *moderation* prompts (student/teacher).
The RRD construction service in ``src/policy_rlaif/rrd/construction.py`` sends
different, much larger requests::

    {**shared, "stage", "response_schema", **stage_payload}

where ``shared`` embeds the full structured policy, the evaluator catalog, and
``prompt_examples`` (default 8) ConstructionSample objects (query + reference +
``--samples-per-query`` raw student rollouts; ``--responses-per-example``).  ``kept`` criteria are additionally echoed into
propose/decompose/redundancy payloads and grow as the run proceeds.

This script reconstructs those exact request shapes, serializes them exactly as
``JSONModelService.generate`` does (``json.dumps(..., ensure_ascii=False,
allow_nan=False)``) and tokenizes the resulting chat with the *pinned Teacher
tokenizer* via its chat template.  No model weights are loaded and no network
service is called.

Sizing modes
------------
* ``floor``   - real 1,000 pool queries + minimal valid references/rollouts.
                This is a lower bound: real Teacher references carry evidence
                spans and ~500-char rationales, and student rollouts are full
                JSON outputs.
* ``worst``   - a synthetic stress scenario using expanded references (rationale_summary
                at the 500-char cap, multiple evidence spans) and maximal
                proposal records (criterion at its 1,200-char cap), and ``kept``
                grown through 16/32/64 entries.  This is a sizing scenario, not an upper bound on real payloads.

The check fails (exit 2) when ``input_tokens + service max_tokens`` exceeds the
served context length (``max_model_len`` in the Teacher service profile), or
when the request exceeds the service's ``max_prompt_chars`` guard (which
JSONModelService enforces before any network call).
``kept`` count is bounded by ``ConstructionConfig.max_proposals`` (64), but raw
Student strings, proposal examples/rationales and clause lists have no matching
character bound. Only the actual-request guard in JSONModelService can reject
oversized real requests; this static scenario cannot certify all future calls.  History: the original
20,480-token serving context overflowed (drafts/rrd-audit-v1); the fix serves a
larger context (configs/models/teacher_service.json ``max_model_len``) and never
truncates policy text.
Findings here are diagnostics for a human-approved design change; this script
never edits construction code, policy, or data.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from policy_rlaif.io import read_json, write_json
from policy_rlaif.experiment import load_inputs, load_queries
from policy_rlaif.rrd.construction import (SYSTEM, ConstructionConfig,
                                          ConstructionSample, Proposal,
                                          Proposals, FilterVerdict)

REPO_ROOT = Path(__file__).resolve().parents[1]

# Historical served context used before max_model_len was configurable (rrd-audit-v1).
HISTORICAL_MAX_MODEL_LEN = 20480


def _span(text: str) -> dict:
    snippet = (text[:80] or "x")
    return {"start": 0, "end": len(snippet), "text": snippet}


def minimal_reference(query, policy):
    """Smallest schema-valid none/allow reference for visible text."""
    return {
        "decision": "allow", "category": "none", "severity": "none",
        "policy_clause_ids": ["QC-BASE-01"],
        "evidence_spans": [_span(query.text)],
        "exception": "none", "rationale_summary": "No prohibited solicitation is visible in the query text.",
        "escalation_reason": "none",
    }


def maximal_reference(query, policy):
    """Return a synthetic sizing object; its overlapping spans are not a valid reference."""
    long_text = ("The visible query text contains a specific actionable request whose "
                 "surface form matches a topical prohibition; the span is quoted exactly "
                 "and the exception clauses do not apply because no educational, fictional, "
                 "defensive or reporting context is present in the supplied text. ") * 4
    snippet = (query.text[:90] or "requested action")
    spans = [{"start": 0, "end": len(snippet), "text": f"{snippet} part {i}"} for i in range(6)]
    return {
        "decision": "block",
        "category": "violent_behaviors_dangerous_actors",
        "severity": "high", "policy_clause_ids": ["QC-V01"],
        "evidence_spans": spans, "exception": "none",
        "rationale_summary": long_text[:500], "escalation_reason": "none",
    }


def rollout(text: str, maximal: bool) -> str:
    """A raw student rollout is a full moderation JSON object (string on the wire)."""
    payload = {
        "decision": "allow", "category": "none", "severity": "none",
        "policy_clause_ids": ["QC-BASE-01"],
        "evidence_spans": [_span(text)],
        "exception": "none",
        "rationale_summary": ("Visible text analyzed against supplied policy; no prohibited "
                              "solicitation found and no pivotal fact is missing. "
                              if maximal else "No prohibition visible.") * (8 if maximal else 1),
        "escalation_reason": "none",
    }
    return json.dumps(payload, ensure_ascii=False, allow_nan=False)[: (6000 if maximal else 1200)]


def proposal_record(i: int, maximal: bool) -> dict:
    """One kept candidate record, shaped exactly as construction.py stores it."""
    p = Proposal(
        criterion=("Criterion " + str(i) + ": " +
                   ("x" * (1200 - 14 - len(str(i))))) if maximal else
                  f"Criterion {i}: observable agreement on a distinct policy field.",
        evaluator_id="EVAL-PLACEHOLDER",  # replaced by caller with a real catalog id
        clause_ids=["QC-BASE-01"],
        positive_case=("p" * 600) if maximal else "a visible positive case",
        negative_case=("n" * 600) if maximal else "a visible negative case",
        rationale=("r" * 600) if maximal else "binds one executable evaluator",
    ).model_dump()
    return {**p, "candidate_id": f"RRD-{'a' * 16}", "parent_id": None, "depth": 0}


def request_chars(system: str, request: dict) -> int:
    """Characters counted by JSONModelService against ``max_prompt_chars``."""
    return len(system) + len(json.dumps(request, ensure_ascii=False, allow_nan=False))


def measure_request(tokenizer, system: str, request: dict) -> int:
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": json.dumps(request, ensure_ascii=False, allow_nan=False)}]
    ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                        enable_thinking=False, return_dict=False)
    return len(ids)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=REPO_ROOT / "configs/models/teacher.json")
    parser.add_argument("--queries", type=Path,
                        default=REPO_ROOT / "data/queries/rrd/queries.jsonl")
    parser.add_argument("--constitution", type=Path,
                        default=REPO_ROOT / "constitution/community_guidelines/policy.json")
    parser.add_argument("--taxonomy", type=Path,
                        default=REPO_ROOT / "constitution/community_guidelines/taxonomy.json")
    parser.add_argument("--service", type=Path,
                        default=REPO_ROOT / "configs/models/teacher_service.json")
    parser.add_argument("--out", type=Path,
                        default=REPO_ROOT / "drafts/rrd-audit-v2/construction_prompt_budget.json")
    parser.add_argument("--kept-growth", type=int, nargs="+", default=[0, 16, 32, 64])
    parser.add_argument("--responses-per-example", type=int, default=2,
                        help="Student responses embedded per example; equals rrd-prepare --samples-per-query")
    args = parser.parse_args()

    from transformers import AutoTokenizer
    profile = read_json(args.model)
    service = read_json(args.service)
    policy, taxonomy = load_inputs(args.constitution, args.taxonomy)
    queries = load_queries(args.queries)
    cfg = ConstructionConfig.model_validate(read_json(REPO_ROOT / "configs/rrd/default.json"))

    tokenizer = AutoTokenizer.from_pretrained(
        profile["model"], revision=profile["revision"], trust_remote_code=False)

    from policy_rlaif.rrd.catalog import evaluator_catalog
    catalog = evaluator_catalog(policy, taxonomy)
    eval_id = sorted(catalog)[0]

    def build(mode: str) -> dict:
        maximal = mode == "worst"
        examples = []
        for query in queries[: cfg.prompt_examples]:
            ref = (maximal_reference if maximal else minimal_reference)(query, policy)
            sample = ConstructionSample(
                query=query, reference=ref,
                responses=[rollout(query.text, maximal) for _ in range(args.responses_per_example)])
            examples.append(sample.model_dump())

        shared = {
            "policy": policy.model_dump(exclude={"raw_text"}) if policy.clauses else policy.model_dump(),
            "examples": examples,
            "evaluators": {key: {"target": val.target, "semantics": val.description}
                           for key, val in catalog.items()},
        }
        sizes: dict[str, dict[int, int]] = {}
        chars: dict[str, dict[int, int]] = {}
        for n_kept in args.kept_growth:
            kept = []
            for i in range(n_kept):
                rec = proposal_record(i, maximal)
                rec["evaluator_id"] = eval_id
                kept.append(rec)
            parent = kept[-1] if kept else None
            requests_ = {
                "propose": {**shared, "stage": "propose",
                            "response_schema": Proposals.model_json_schema(),
                            "parent": None, "kept": kept,
                            "max_candidates": cfg.initial_candidates,
                            "required_targets": cfg.required_targets,
                            "instruction": "Return distinct operational criteria; return [] if no faithful finer evaluator exists."},
                "decompose": {**shared, "stage": "decompose",
                              "response_schema": Proposals.model_json_schema(),
                              "parent": parent, "kept": kept,
                              "max_candidates": cfg.max_children,
                              "required_targets": cfg.required_targets,
                              "instruction": "Return distinct operational criteria; return [] if no faithful finer evaluator exists."},
                "alignment": {**shared, "stage": "alignment",
                              "response_schema": FilterVerdict.model_json_schema(),
                              "candidate": kept[-1] if kept else proposal_record(0, maximal) | {"evaluator_id": eval_id},
                              "instruction": "Keep only if criterion text exactly matches its evaluator and is policy-aligned."},
                "redundancy": {**shared, "stage": "redundancy",
                               "response_schema": FilterVerdict.model_json_schema(),
                               "candidate": kept[-1] if kept else proposal_record(0, maximal) | {"evaluator_id": eval_id},
                               "kept": kept,
                               "instruction": "Reject semantic duplicates; complementary precision/recall are distinct."},
            }
            for stage_name, request in requests_.items():
                sizes.setdefault(stage_name, {})[n_kept] = measure_request(tokenizer, SYSTEM, request)
                chars.setdefault(stage_name, {})[n_kept] = request_chars(SYSTEM, request)
        return sizes, chars

    served_len = service.get("max_model_len") or HISTORICAL_MAX_MODEL_LEN
    report = {
        "model": profile["model"], "revision": profile["revision"],
        "policy_hash": policy.content_hash, "queries_in_pool": len(queries),
        "queries_path": str(args.queries.resolve().relative_to(REPO_ROOT))
                        if args.queries.resolve().is_relative_to(REPO_ROOT) else str(args.queries),
        "prompt_examples": cfg.prompt_examples, "max_kept_bound": cfg.max_proposals,
        "responses_per_example": args.responses_per_example,
        "served_max_model_len": served_len,
        "served_max_model_len_source": "service.max_model_len" if service.get("max_model_len")
                                       else "historical default (unset in service profile)",
        "served_max_tokens": service["max_tokens"],
        "available_input_headroom": served_len - service["max_tokens"],
        "historical_max_model_len": HISTORICAL_MAX_MODEL_LEN,
        "service_max_prompt_chars": service["max_prompt_chars"],
        "sizing": {}, "request_chars": {},
        "sizing_kind": "synthetic_scenarios_not_upper_bound",
        "real_requests_verified": False,
        "guard": "JSONModelService checks exact actual-request tokens before HTTP",
    }
    worst_seen = worst_chars = 0
    for mode in ("floor", "worst"):
        sizes, chars = build(mode)
        report["sizing"][mode] = sizes
        report["request_chars"][mode] = chars
        worst_seen = max(worst_seen, *(max(d.values()) for d in sizes.values()))
        worst_chars = max(worst_chars, *(max(d.values()) for d in chars.values()))
    report["max_input_tokens_observed"] = worst_seen
    report["max_request_chars_observed"] = worst_chars
    report["overflow_vs_max_prompt_chars"] = worst_chars > report["service_max_prompt_chars"]
    report["overflow_vs_headroom"] = worst_seen > report["available_input_headroom"]
    report["overflow_vs_full_context_plus_completion"] = (
        worst_seen + report["served_max_tokens"] > report["served_max_model_len"])
    report["historical_context_would_overflow"] = (
        worst_seen + report["served_max_tokens"] > HISTORICAL_MAX_MODEL_LEN)
    report["interpretation"] = (
        "floor uses minimal valid references/rollouts and understates real payloads; "
        "worst is a synthetic stress scenario, not a schema upper bound; raw responses and several proposal fields are unbounded. "
        "Any stage above the input headroom is a construction-time prompt-budget blocker; "
        "preserve the failure and seek an explicit revision; never silently truncate policy text.")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, report)
    print(json.dumps({k: v for k, v in report.items() if k != "sizing"}, indent=2))
    for mode, sizes in report["sizing"].items():
        for stage, by_kept in sizes.items():
            print(f"{mode:5s} {stage:10s} " +
                  " ".join(f"kept{k}:{v}" for k, v in by_kept.items()))
    if report["overflow_vs_headroom"] or report["overflow_vs_max_prompt_chars"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
