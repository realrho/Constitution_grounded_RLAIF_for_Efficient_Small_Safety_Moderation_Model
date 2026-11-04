# Revised-bank preparation: authorized correction and resumption

The owner authorized fixing implementation errors and continuing bounded preparation,
then explicitly increased the cumulative cap from $40 to $60. See
[authorization](authorization.json). The prior failed preflight and raw measurements
remain in the [previous attempt](../rrd-v8-development-20261104/README.md).

The budget checker now reads the explicit service profile and preserves local
Student limits. Seven synthetic-token CLI regressions pass. The historical proposed
patch was not applied wholesale: only budget-check commands receive the new option;
inference CLI syntax is unchanged.

GPU resumption results are pending at this source commit. No inference, reference
completion, learning, resume or scientific success is established by this correction.
The 49,000-reference release, campaign and final test remain excluded.
