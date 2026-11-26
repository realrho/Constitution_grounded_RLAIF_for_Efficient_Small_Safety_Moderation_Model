# Results

Every final metric is stored per arm, model and training seed by `scripts/record_run.py`; raw model outputs and checkpoints stay in ignored `outputs/`. The registry holds the 12 records of the final campaign (run `fast1`); the [campaign record](public/campaign-fast1-20261125/README.md) describes its scope, approval and execution. The historical [Runpod validation development release](public/README.md) is separate.

```text
results/
  selection/<arm>/seed-<seed>/selection_record.json          select_checkpoint.py (validation only)
  runs/<arm>/<org__model@revision12>/seed-<seed>|fixed/
    run_record.json                                          identities, inputs, training, selection, evaluations, costs
    metrics/validation.json, metrics/test.json               byte copies of policy-rlaif score outputs
    selection_record.json                                    byte copy (trained arms)
  index.jsonl                                                one row per record with sha256 and headline metrics
  summaries/<arm>-<split>.json                               aggregate_results.py --registry
  comparisons/final_test_comparisons-<guard profile>.json    compare_arms.py, one report per B1 guard model
```

`run_record.json` (`run-record-v1`) binds the model/revision, Student kind, constitution `policy_hash`, rubric hash, adapter content hash and training-lock hash; the protocol SHA-256; the materialized inputs (experiment, reference manifest, RRD bank, template); the training run (lock, libraries, end status, final step, metrics-log hash); the selected step and its validation metrics; and, per split, the score-file hash, Gold hash, predictions hash, denominators, scoring exclusions, label-source counts and headline metrics (binary and three-class decision macro-F1, accuracy, category macro-F1, invalid, coverage, under/over-block, answered-only risk, truncation). Costs come from the training metrics and test predictions (GPU hours, forward/backward/generated tokens).

`record_run.py` refuses an existing record, a score from a checkpoint other than the selected one, a validation score that was not used for selection, predictions that do not hash to the scored predictions, and inputs changed after materialization. Evaluation-only arms (B0, B1, B5) use `fixed/` and carry no adapter. `validate_results.py` re-hashes every record, metric copy and selection copy; `compare_arms.py` recomputes binary macro-F1 from the registered predictions before any comparison. Missing values stay null, never zero.
