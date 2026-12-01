# RRD input lineage and decisions

Use the [released bank](../artifacts/rrd/releases/rrd-v8-description-v1/README.md)
for the bank used to generate the final campaign references. Do not rerun historical pilots to prepare training.
These directories preserve source inputs, known lineage, review packets and
hash-bound scope decisions; they are not Gold answers or independent quality evidence.

| Version | Research change / outcome | Packet |
|---|---|---|
| v2 | Preserved imported proposal; parent-lineage overlap with training is rejected | `rrd-candidate-v2/` |
| v3 | Replaced overlapping parent; family derivation and lexical isolation checked | [Packet](rrd-candidate-v3/review_packet.md) |
| v4 | Three IP wording changes; A 5/8 | [Packet](rrd-candidate-v4/review_packet.md) |
| v5 | Revised IP cases; A 7/8 | [Packet](rrd-candidate-v5/review_packet.md) |
| v6 | Shared prompt clarification; A passed, B 13/14 | [Packet](rrd-candidate-v6/review_packet.md) |
| v7 | Two civic inputs; A blocked by exception predicate | [Packet](rrd-candidate-v7/review_packet.md) |
| v8 | Exact per-route exception contract; 10/10 routes, 14/14 categories | [Packet](rrd-candidate-v8/review_packet.md) |

The v2 source archive SHA-256 is
`adcbfe1946aa1e0885e8eaa5b3ee4ba0da68f6f4227525614d41af19d15d1605`.
Its original 4/4 target summary is inaccurate: the eight replacements comprise
six IP and two shocking-content routes. Original metadata is not silently
rewritten. The v2 `ip-block-piracy-movies` parent overlaps train query
`EN2-616745d41bc44877fc04`; the materializer rejects it despite different IDs.
The v3 packet documents the replacement and original-family bindings in detail.

`rrd-audit-v1/` and `rrd-audit-v2/` retain regex proposals and synthetic sizing
reports. Neither regex agreement nor synthetic sizes prove semantics or worst-case
capacity. Actual requests receive a token-limit check before HTTP.

```bash
python scripts/build_rrd_pilot_inputs.py --candidate-dir drafts/rrd-candidate-v8 --check-only
```

Check-only writes no model inputs. Materialization requires the version's own
approval, protocol link and exact hashes; approval does not promote the canonical
corpus or authorize a training campaign. Preserve packet bytes and separate
continuation decisions. Private review workbooks belong in ignored `drafts/local/`.
Measured outcomes are indexed under [results](../results/public/README.md).
