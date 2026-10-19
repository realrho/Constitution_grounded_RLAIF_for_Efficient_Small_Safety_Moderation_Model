# Public research results

Publish reviewed aggregate metrics and figures under `<release>/`. Raw model outputs and training logs remain in private run storage. Reviewed Gold releases follow the data/golden release conventions. The [Runpod validation development release](runpod-validation-v1/summary.json) records a real fixed-Teacher validation run, unlabeled inference smoke checks and a blocked RRD pilot. It is not a trained-Student or final-test result.

Include arm, seeds, sample sizes, denominators including errors/deferrals, model revision, Constitution/RRD/Gold/protocol hashes, compute costs and measurement environment. Use `scripts/aggregate_results.py` only for comparable seeds under the same frozen protocol and Gold. Missing/unavailable values remain null, never zero.

Seed means and sample SD describe variability; they do not establish statistical significance or query-family paired confidence intervals. Freeze comparison methods before examining test results.

The release's [diagnostic script](runpod-validation-v1/diagnose_predictions.py) summarizes contract errors from retained private predictions and unchanged validation queries; it does not repair answers. Frozen-protocol aggregation applies to later campaigns, not this development check.
