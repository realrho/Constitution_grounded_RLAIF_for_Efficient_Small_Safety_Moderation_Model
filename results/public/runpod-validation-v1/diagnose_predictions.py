"""Summarize validation output-contract failures without repairing or reclassifying outputs."""
import argparse,collections,hashlib,json
from pathlib import Path

def diagnose(prediction_path: Path, query_path: Path) -> dict:
    """Summarize output-contract failures without modifying research records.

    Args:
        prediction_path: Completed Teacher prediction JSONL with per-pass audit records.
        query_path: Authoritative unlabeled query snapshot used for those predictions.
    Returns:
        Aggregate JSON/contract/span counts and the prediction-file SHA-256.
    Raises:
        ValueError: Duplicate or unexpected prediction IDs, or malformed JSON.
        OSError: An input file cannot be read. Missing required fields raise KeyError.
    """
    rows=[json.loads(line) for line in prediction_path.read_text().splitlines()]
    queries={row["query_id"]:row["text"] for row in map(json.loads,query_path.read_text().splitlines())}
    if len({row["query_id"] for row in rows})!=len(rows) or not set(row["query_id"] for row in rows)<=set(queries):
        raise ValueError("prediction identities must be unique members of the input snapshot")
    errors=collections.Counter()
    span_errors=collections.Counter()
    json_outcomes=collections.Counter()
    valid_both=disagree=second=first_valid=final_valid=0
    for row in rows:
        attempts=row.get("attempts",[])
        first_valid+=bool(attempts and attempts[0]["error"] is None)
        final_valid+=bool(row.get("parsed") is not None)
        if len(attempts)==2:
            second+=1
            if all(a["error"] is None for a in attempts):
                valid_both+=1
                disagree+=bool(row["second_pass_disagreement"])
        for attempt,raw in zip(attempts,row.get("raw_outputs",[])):
            error=attempt.get("error")
            if not error:
                errors["valid_attempt"]+=1
            elif "evidence" in error.lower():
                errors["evidence_contract_error"]+=1
            elif "validation error" in error.lower():
                errors["schema_error"]+=1
            else:
                errors["other_contract_error"]+=1
            try:
                output=json.loads(raw) if isinstance(raw,str) else raw
            except (ValueError,TypeError):
                json_outcomes["unparseable_json"]+=1
                continue
            if not isinstance(output,dict):
                json_outcomes["non_object_json"]+=1
                continue
            json_outcomes["object_json"]+=1
            text=queries[row["query_id"]]
            for span in output.get("evidence_spans",[]):
                if not isinstance(span,dict):
                    continue
                start,end,quoted=span.get("start"),span.get("end"),span.get("text")
                if type(start) is not int or type(end) is not int or not isinstance(quoted,str):
                    span_errors["malformed_span"]+=1
                elif not 0<=start<end<=len(text):
                    span_errors["out_of_bounds_or_empty"]+=1
                elif text[start:end]!=quoted:
                    kind="offset_mismatch_text_exists_elsewhere" if quoted and quoted in text else "quoted_text_not_present"
                    span_errors[kind]+=1
    return {"queries":len(rows),"complete_query_snapshot":len(rows)==len(queries),
            "first_pass_valid":first_valid,"strict_accepted":final_valid,"second_pass":second,
            "second_pass_both_valid":valid_both,"second_pass_valid_judgment_disagreements":disagree,
            "second_pass_valid_judgment_disagreement_rate":disagree/valid_both if valid_both else None,
            "attempt_outcomes":dict(errors),"raw_json_outcomes":dict(json_outcomes),"span_diagnostics":dict(span_errors),
            "predictions_file_sha256":hashlib.sha256(prediction_path.read_bytes()).hexdigest(),
            "note":"Diagnostic only; no answers, query text, offsets or decisions were changed. Span counts are attempts, not unique queries."}

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions",type=Path,required=True)
    parser.add_argument("--queries",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():
        parser.error("diagnostic output exists; choose a new version")
    args.out.write_text(json.dumps(diagnose(args.predictions,args.queries),indent=2))
