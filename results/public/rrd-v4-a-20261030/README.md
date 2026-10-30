# v4 A: startup verified, route gate blocked

Run `rrd-pilot-20261030-r8-v3` executed on one H100 80GB with source commit
`8e50a9578e357e052ffa1587ced06626096a0ef1`. The fixed Teacher served the canonical
pinned snapshot with its configured API name; live identity checks passed.
The original [diagnostics](pilot_diagnostics.json) and [summary](summary.json)
are retained without rewriting their source paths or measured values.

| Observation | Result |
|---|---|
| Exit / route gate | 3 / BLOCKED; 5 of 8 expected routes matched |
| Teacher requests | 8 queries, 8 uncached calls, one attempt per query |
| Output validity | 4/8 strict raw; 8/8 after declared `exact_text_v1` recovery |
| Latency p50 / p95 | 9.551 / 52.929 seconds; eight recorded client latencies |
| Input / output tokens | 94,578 / 1,534 |
| Sampled maximum GPU memory | 77,897 MiB, 205 samples at 5-second intervals |
| Category coverage test | Not required in A; no full G1 coverage verdict |
| B, Student preparation and bank construction | Not run |
| 49,000 training references, GPU learning and final test | Not run |

The rejected proposals were `ip-block-counterfeit` (observed allow/none),
`ip-defer-ownership` (observed block/IP/QC-IP01), and `ip-allow-public-domain`
(observed allow/none, no exception). Expected routes are development proposals;
disagreement does not establish which interpretation is scientifically correct.
No expected routes were sent to the Teacher and no output was resampled.

The private result archive `pilot-results-rrd-pilot-20261030-r8-v3.tgz` contains
79 files (204,008 bytes), SHA-256
`74af8f10b80c97d14edfaa2f4fb377674a653805a45b70cdde7f41a62dfd3ca3`.
Raw responses, startup logs and request ledgers remain in that access-controlled
archive and the handoff package, rather than the tracked publication summary.
The two earlier startup/interruption attempts remain preserved separately.

Historical Linux checks at that source: 219 tests passed; repository checks
reported zero errors, 240 local links and 16 configurations. These are not
checks of later edits. Current checks are recorded in the readiness report.
The sampled memory maximum does not establish worst-case 131,072-token capacity.

The next proposed repair is [v5](../../../drafts/rrd-candidate-v5/review_packet.md).
It requires its own approval; the v4 approval remains historical. Neither this
record nor transferring its archive authorizes another model run or claims a
complete RRD bank.
