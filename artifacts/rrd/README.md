# Frozen RRD artifacts

`rrd-build` writes one `<version>/` directory containing the bank, input/config locks, candidate/filter/call ledgers, score matrix, covariance, weights and hash manifest. A directory without a complete manifest is not a successful bank. No real-model bank has been produced.

Construction logs may contain queries and remain ignored. Publish only complete real `rrd-build` artifacts under [releases](releases/README.md); manual/fixture banks are not empirical RRD results. See [architecture](../../src/policy_rlaif/README.md) for weighting and failure semantics.
