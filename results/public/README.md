# Measured research evidence

Main campaign: [run `fast1`](campaign-fast1-20261125/README.md), 8 of the 18 planned
training runs under the amended protocol, with 12 registered result records.

Pre-campaign software check (November 5): [connected H100 setup](connected-setup-20261105.json), with no new GPU execution.

Pre-campaign preparation (November 4): [revised-bank validation and training/resume](rrd-v8-development-resume-20261104/README.md).
Use [research status](../../RESEARCH_STATUS.md) for the readiness verdict and the
[H100 guide](../../docs/h100_experiment_guide_ko.html) for execution. Earlier records
below describe their original conditions; their proposed next actions are historical.

| Measurement | Result | Record |
|---|---|---|
| Initial Teacher validation | Development inference and output-contract diagnostics | [Summary](runpod-validation-v1/summary.json) |
| R5b/R5c reference sampling | 128 valid combined, 12/14 categories; no Student/build | [R5b](runpod-prep-v1/summary.json), [R5c](runpod-prep-v1/r5c-summary.json) |
| v4 A | 5/8 routes; B not run | [Result](rrd-v4-a-20261030/README.md) |
| v5 A | 7/8 routes; B not run | [Result](rrd-v5-a-20261031/README.md) |
| v6 A/B | A passed; B 13/14 categories | [A](rrd-v6-a-20261101/README.md), [B](rrd-v6-b-20261101/README.md) |
| v7 A | 9/10 routes; original exception gate blocked | [Result](rrd-v7-a-20261101/README.md) |
| v8 A/B | 10/10 routes, 14/14 categories; initial Student startup failed | [A](rrd-v8-a-20261103/README.md), [B](rrd-v8-b-20261103/README.md) |
| Student continuation | 548 responses from 137 accepted references; RRD filter-field failure | [Result](rrd-v8-india-20261104/README.md) |
| Structured RRD | 45 calls; proposal-count failure; no final bank | [Result](rrd-v8-structured-20261104/README.md) |
| Bounded RRD build | 52 calls, seven criteria; description mismatch identified | [Result](rrd-v8-batch-20261104/README.md) |
| Description revision | Three descriptions corrected; 548 scores and seven weights unchanged | [Replay](rrd-v8-description-20261104/README.md) |
| First revised-bank preparation | Tokenizer checker/profile mismatch before inference | [Result](rrd-v8-development-20261104/README.md) |
| Completed preparation | 1,000 Teacher + 1,000 fixed-Student validation, 32 train-only references, five two-update stop/resume checks | [Result](rrd-v8-development-resume-20261104/README.md) |
| Main campaign (run `fast1`) | Eight training runs and four evaluation-only records; final-test scores on 5,000 queries; 4 of 12 confirmatory tests observed | [Record](campaign-fast1-20261125/README.md) |

Original setup, capacity and credential diagnostics remain in
[v5 setup](rrd-v5-setup-20261031/summary.json),
[transport continuation](rrd-v8-continuation-20261103/verification.json),
[response contract](rrd-v8-contract-20261104/summary.json),
[credential precheck](rrd-v8-secret-precheck-20261104/summary.json) and
[host cleanup](rrd-v8-host-cleanup-20261104/summary.json).
Their hashes and raw archive identities preserve reproducibility and cost accounting;
none is a final performance result. Raw answers and checkpoints remain private.

Campaign results use the [results registry](../README.md). Publish arm/seed/model,
policy/Gold/bank/protocol identities, sample sizes, error/deferral denominators and
measured costs. Missing values stay null. Seed summaries are not paired confidence
intervals; use the frozen family bootstrap and Holm procedure. The campaign records
of run `fast1` are registered there, and the
[campaign record](campaign-fast1-20261125/README.md) describes their approval and
execution. No preparation result substitutes for a campaign record.
