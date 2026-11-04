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

The later [v6 A](rrd-v6-a-20261101/README.md) passed before
[v6 B](rrd-v6-b-20261101/README.md) stopped at 13/14 categories. The
[v7 A](rrd-v7-a-20261101/README.md) isolated an overbroad named-exception
predicate and remains BLOCKED under that original gate. The separately approved
[v8 A](rrd-v8-a-20261103/README.md) passed all ten exact-exception route checks
in a fresh GPU run. A's success is not full-pool coverage, a bank, a trained
Student, or a final evaluation; its raw strict validity remains 1/10.

[V8 B (2026-11-03)](rrd-v8-b-20261103/README.md) passed 14/14 categories and 10/10 routes, then failed at Student startup because nginx occupied port 8001. That run produced no Student output or bank; results were preserved and the Pod stopped.

The [authorized continuation](rrd-v8-continuation-20261103/README.md) implements and
locally verifies the port/readiness correction and exact reuse of all 138 Teacher
records. Runpod rejected the same Pod's restart for host GPU capacity. No new model
calls occurred, and no automatic retry or replacement Pod followed. G1 remains incomplete.

The later [India continuation](rrd-v8-india-20261104/README.md) completed 548 Student responses while reusing all 138 Teacher records. RRD exited 2 at call 15 on a missing required filter field; no bank or weights were produced. All 1451 archive members were verified before deleting the new India resources. Credential provisioning also needs correction before another run. No operator retry, learning, campaign or final-test work followed.

The [bounded v8 continuation](rrd-v8-batch-20261104/README.md) completed 52 RRD calls
and a seven-criterion pilot bank, preserving all Teacher/Student preparation.
Arithmetic and artifact identities passed; three descriptions still need G1
review against their graded evaluators. This is not a training-approved release.

The [approved description revision](rrd-v8-description-20261104/README.md) resolves
the three findings in a separate artifact. All 548 scores and weighted totals,
seven weights and original ledger hashes remain unchanged. G1 technical checks
pass; no new GPU/model calls or downstream experiments were performed.

The [subsequent revised-bank preparation](rrd-v8-development-resume-20261104/README.md)
completed 1,000 Teacher and 1,000 fixed-Student validation inputs, 32 train-only
silver references, and five real two-update learning/resume checks. The interrupted
Student run was recovered without resampling existing outputs; the full raw run
was exported and verified locally. These bounded development results are separate
from campaign records, independent final evaluation and destination-H100 acceptance.
