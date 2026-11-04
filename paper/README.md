# Manuscript

The manuscript is maintained in [English](en/main.tex) and [Korean](ko/main.tex) with the same section files and the shared preamble/bibliography in `shared/`. The Korean edition mirrors the English content section by section. The opening sections follow the [original Korean proposal](../references/research_proposal.pdf), which remains unchanged. Author names retain their original spelling because verified romanizations were not supplied. Both [English](en/manuscript.pdf) and [Korean](ko/manuscript.pdf) PDFs are rebuilt from the maintained sources.

Methods describe the current implementation and its deviations from the cited work. `dataset.tex` documents source allocations, selection, licensing, provenance and limitations. `corpus_counts.tex` supplies counts; corpus preparation is not model execution. The historical strict-output R3 table and Student smoke measurements retain their original values. Later offline R3 replay and real R5b/R5c preparation are recorded in the [preparation evidence](../results/public/runpod-prep-v1/r5c-summary.json); those runs missed two RRD categories. The v4 and [v5 replacement checks](../results/public/rrd-v5-a-20261031/README.md) add measured development diagnostics, not campaign scores or a controlled comparison. V5 A stopped on one category mismatch (7/8 routes). Later v8 passed full-pool coverage and produced 548 Student responses. The [bounded continuation](../results/public/rrd-v8-batch-20261104/README.md) reused those records and built a seven-criterion bank with verified arithmetic. The [owner-authorized description revision](../results/public/rrd-v8-description-20261104/README.md) corrected the three wording findings with all scores and weights unchanged. G1 technical checks pass. The [revised-bank preparation](../results/public/rrd-v8-development-resume-20261104/README.md) adds actual 1,000-query Teacher and fixed-Student validation, 32 train-only silver references and five independently verified two-update SFT/RL stop/resume smokes. Interrupted Student outputs were recovered without resampling; the full private raw run was exported and hash-verified. Invalid outputs remain in denominators. Low defer recall, Gold-block queries predicted allow and AI-assisted annotation limitations remain explicit. See the [readiness report](../RESEARCH_STATUS.md). Final campaign results remain `\TBD` until registered by `scripts/record_run.py`; these bounded engineering updates establish neither improved moderation quality nor final-test performance.

The [preserved first development attempt](../results/public/rrd-v8-development-20261104/README.md)
passed host checks but stopped before inference: the prompt-budget checker applied
local-model defaults to service prompts. Both manuscripts record the measured
27,263--27,299 tokens and the absence of predictions or learning updates. This is
an integration finding, not a new validation-performance result.

The policy section records the change from ten to thirteen harm categories as a protocol revision, not an original-proposal claim. New-policy RRD, references and labels must match the new hashes. `shared/references.bib` preserves citations, including historical references.

```bash
python scripts/build_paper.py --language all
```

The existing multi-file build uses XeLaTeX, BibTeX, kotex and Korean fonts for the preserved author names. Linux uses Noto Serif CJK KR; Windows uses Malgun Gothic. Intermediate files stay ignored. Compiling a draft does not validate its scientific claims.
