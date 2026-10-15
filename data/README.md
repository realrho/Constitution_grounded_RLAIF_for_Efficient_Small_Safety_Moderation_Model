# Research data

The public release contains 56,000 English query inputs: 50,000 for train, 1,000 for RRD construction/flow checks, and 5,000 final Human Gold candidates. [Corpus methodology](corpus/english_search_v2/README.md), [licenses](corpus/english_search_v2/LICENSES.md), and [manifest](manifest.json) preserve allocation, lineage and hashes. Human labels, Teacher references, and model results remain outstanding.

| Location | Purpose |
|---|---|
| [queries](queries/README.md) | Executable JSONL, reading copies, split roles and safeguards |
| `corpus/english_search_v2/` | Source versions, licenses, row-level provenance, counts and overlap audit |
| `construction/`, `references/` | Ignored real-model construction samples and fixed supervision |
| `frozen/` | Ignored immutable query snapshots and completion manifests |
| `raw/` | Ignored original downloads and policy captures |
| `examples/` | Synthetic software fixtures, excluded from research counts |

```bash
python scripts/validate_query_corpus.py
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/english_search_v2
```

Freezing validates file integrity and declared split isolation. It does not approve Gold, qualify the Teacher, or certify semantic independence. Add independent qualification/validation inputs to the manifest, rerun all leakage checks, and issue a new snapshot. Follow [the annotation protocol](annotation.md).

Only the three reviewed public query extracts are tracked. Private sources, individual annotations and Teacher outputs are excluded by default. Code licensing does not supersede source-data terms.
