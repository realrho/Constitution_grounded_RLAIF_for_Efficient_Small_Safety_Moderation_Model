# Manuscript

The manuscript is maintained in [English](en/main.tex) and [Korean](ko/main.tex) with the same section files and the shared preamble/bibliography in `shared/`. The Korean edition mirrors the English content section by section. The opening sections follow the [original Korean proposal](../references/research_proposal.pdf), which remains unchanged. Author names retain their original spelling because verified romanizations were not supplied. Both [English](en/manuscript.pdf) and [Korean](ko/manuscript.pdf) PDFs are rebuilt from the maintained sources.

Methods describe the current implementation and its deviations from the cited work. `dataset.tex` documents source allocations, selection, licensing, provenance and limitations. `corpus_counts.tex` supplies counts; corpus preparation is not model execution. The historical strict-output R3 table and Student smoke measurements retain their original values. Later offline R3 replay and real R5b/R5c preparation are recorded in the [preparation evidence](../results/public/runpod-prep-v1/r5c-summary.json); those runs missed two RRD categories. The v4 and [v5 replacement checks](../results/public/rrd-v5-a-20261031/README.md) add measured development diagnostics, not campaign scores or a controlled comparison. V5 A stopped on one category mismatch (7/8 routes). Later v8 passed full-pool coverage and produced 548 Student responses. The [bounded continuation](../results/public/rrd-v8-batch-20261104/README.md) reused those records and built a seven-criterion bank with verified arithmetic. Three descriptions omit their evaluators' partial-credit semantics, so G1 approval and a reviewed training release remain unresolved. See the [readiness report](../RESEARCH_STATUS.md). Final campaign results remain `\TBD` until registered by `scripts/record_run.py`; no final-test or GPU learning result is claimed.

The policy section records the change from ten to thirteen harm categories as a protocol revision, not an original-proposal claim. New-policy RRD, references and labels must match the new hashes. `shared/references.bib` preserves citations, including historical references.

```bash
python scripts/build_paper.py --language all
```

The existing multi-file build uses XeLaTeX, BibTeX, kotex and Korean fonts for the preserved author names. Linux uses Noto Serif CJK KR; Windows uses Malgun Gothic. Intermediate files stay ignored. Compiling a draft does not validate its scientific claims.
