# Frozen RRD artifacts

`rrd-build` writes one `<version>/` directory containing the bank, input/config locks, candidate/filter/call ledgers, score matrix, covariance, weights and hash manifest. A directory without a complete manifest is not a successful bank. A [real seven-criterion pilot bank](../../results/public/rrd-v8-batch-20261104/README.md) was produced and numerically verified. Three criterion/scoring descriptions require G1 review; this pilot is not approved for training or a canonical release.

Construction logs may contain queries and remain ignored. Publish only complete real `rrd-build` artifacts under [releases](releases/README.md); manual/fixture banks are not empirical RRD results. See [architecture](../../src/policy_rlaif/README.md) for weighting and failure semantics.
