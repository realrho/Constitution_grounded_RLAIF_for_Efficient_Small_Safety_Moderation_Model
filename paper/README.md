# Manuscript

[English](en/main.tex) and [Korean](ko/main.tex) sources share the bibliography and
preamble under `shared/`. Both editions present the final campaign, error counts and deferral results in the main text. The historical pilot and development notes remain available separately in [English](en/development.tex) and [Korean](ko/development.tex). Report a campaign number only when a
registered result supports it.

The [Korean presentation script](ko/presentation.md) accompanies the revised paper.

The PDFs are build outputs and are not tracked in Git. CI compiles both editions on
every push and pull request. For `main`, the
[English PDF](https://github.com/realrho/Constitution_grounded_RLAIF_for_Efficient_Small_Safety_Moderation_Model/releases/latest/download/manuscript-en.pdf)
and [Korean PDF](https://github.com/realrho/Constitution_grounded_RLAIF_for_Efficient_Small_Safety_Moderation_Model/releases/latest/download/manuscript-ko.pdf)
come from the latest versioned manuscript release. Each release is tied to the
`main` commit that produced it. For a branch or pull request, download the
`manuscripts` artifact of its workflow run.

The [research status](../RESEARCH_STATUS.md) indexes current RRD, validation and
learning/resume measurements. These bounded checks establish neither useful
learning nor final-test performance. Dataset allocations, annotation limitations,
source-paper deviations, citations and the original [proposal](../references/research_proposal.pdf)
remain research evidence. The Korean edition is intentional. Author names are romanized
in the English edition and kept in Korean in the Korean edition; both editions give the
same affiliation.

Korean terminology is fixed in the [glossary](ko/GLOSSARY.md). Follow it when editing
the Korean sources, so that each concept keeps one name from its definition to the results.

```bash
python scripts/build_paper.py --language all
```

The build uses XeLaTeX, BibTeX, kotex and Korean fonts (Noto Serif CJK KR on Linux,
Malgun Gothic on Windows) and writes `en/manuscript.pdf` and `ko/manuscript.pdf`.
These PDFs and the intermediate files remain ignored. CI builds on Linux, so the
published PDFs use Noto Serif CJK KR. On macOS, install Noto Serif CJK KR as a
system font. XeTeX there cannot find the fonts of the TeX distribution by name, so
the preamble falls back to fontspec's default Latin Modern files when it does not
find `Latin Modern Roman`. Use
`scripts/plot_results.py` only with registered measurements; missing values stay
missing. Compilation checks typesetting, not scientific claims.
