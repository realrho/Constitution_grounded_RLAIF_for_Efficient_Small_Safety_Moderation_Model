# Public research results

Publish aggregate metrics and figures derived from validated registry records under `<release>/`. Raw model outputs and training logs remain in private run storage. Gold releases follow the data/golden release conventions. The [Runpod validation development release](runpod-validation-v1/summary.json) records a real fixed-Teacher validation run, unlabeled inference smoke checks and a blocked RRD pilot. It is not a trained-Student or final-test result.

Include arm, seeds, sample sizes, denominators including errors/deferrals, model revision, Constitution/RRD/Gold/protocol hashes, compute costs and measurement environment. Use `scripts/aggregate_results.py --registry` and `scripts/compare_arms.py` on [registered results](../README.md) under the same frozen protocol and Gold. Missing/unavailable values remain null, never zero.

Seed means and sample SD describe variability; they do not establish statistical significance or query-family paired confidence intervals. Comparison methods are frozen in `configs/protocol.json`.

The release's [diagnostic script](runpod-validation-v1/diagnose_predictions.py) summarizes contract errors from retained private predictions and unchanged validation queries; it does not repair answers. Frozen-protocol aggregation applies to later campaigns, not this development check.

The subsequent [Runpod preparation report](runpod-prep-v1/summary.json) records offline R3 evidence recovery and the R5b Teacher stage. R5b retained 64 valid references but covered only seven required categories; Student preparation and bank construction were not run. Its [replay script](runpod-prep-v1/reparse_r3.py) preserves the original attempt schedule and writes to a new path. The [replayed validation score](runpod-prep-v1/r3-reparse-score.json) is development evidence from historical raw outputs: token and latency fields retain historical inference costs, not new GPU work. [Artifact hashes](runpod-prep-v1/artifact_hashes.json) bind retained private logs, raw responses and analysis outputs. No trained-Student or final-test results are reported.

The approved [R5c follow-up](runpod-prep-v1/r5c-summary.json) adds 64 valid references, retaining all originals, but combined coverage remains 12/14. Its [selection manifest](runpod-prep-v1/r5c-selection.json) keeps upstream hints separate from query inputs and reviewed answers. [Private-artifact hashes](runpod-prep-v1/r5c-artifact-hashes.json) bind the second run. No bank, weights or pretrained training results were produced.

The [operations observation](runpod-prep-v1/operations.json) separately records the later user-approved shutdown, retained volume and paused budget guard. Historical execution summaries are not rewritten to imply that the Pod had already stopped at their report times.

The [v4 replacement check](rrd-v4-a-20261030/README.md) stopped at 5/8 routes.
After a preserved [operator setup failure](rrd-v5-setup-20261031/README.md) was
resolved, the approved [v5 replacement check](rrd-v5-a-20261031/README.md) stopped
at 7/8 routes: the public-domain allow case returned the wrong category. B was not
run. Both checks retain raw/recovered validity separately, do not assess full-pool
coverage and are not a controlled accuracy comparison. Their fixed gate diagnostics
are development checks, not independently reviewed Gold or campaign records.
