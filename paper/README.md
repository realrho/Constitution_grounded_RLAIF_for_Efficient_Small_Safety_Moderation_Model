# Manuscript

[English](en/main.tex) and [Korean](ko/main.tex) sources share the bibliography and
preamble under `shared/`. [English PDF](en/manuscript.pdf) and
[Korean PDF](ko/manuscript.pdf) report the same measured development evidence;
final campaign cells remain `\TBD` until supported by registered results.

The [research status](../RESEARCH_STATUS.md) indexes current RRD, validation and
learning/resume measurements. These bounded checks establish neither useful
learning nor final-test performance. Dataset allocations, annotation limitations,
source-paper deviations, citations and the original [proposal](../references/research_proposal.pdf)
remain research evidence. The Korean edition and original author names are intentional.

Korean terminology is fixed in the [glossary](ko/GLOSSARY.md). Follow it when editing
the Korean sources, so that each concept keeps one name from its definition to the results.

```bash
python scripts/build_paper.py --language all
```

The build uses XeLaTeX, BibTeX, kotex and Korean fonts (Noto Serif CJK KR on Linux,
Malgun Gothic on Windows). Intermediate files remain ignored. Use
`scripts/plot_results.py` only with registered measurements; missing values stay
missing. Compilation checks typesetting, not scientific claims.
