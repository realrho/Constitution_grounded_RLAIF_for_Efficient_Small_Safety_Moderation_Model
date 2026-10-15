# Manuscript

The maintained manuscript is [English source](en/main.tex) with a [compiled PDF](en/manuscript.pdf). Its opening sections translate the final [original Korean proposal](../references/research_proposal.pdf). The duplicate Korean manuscript was removed during English consolidation; its history remains in Git, and the original proposal remains unchanged. Author names retain their original spelling because verified romanizations were not supplied.

Methods describe the current implementation and its deviations from the cited work. `dataset.tex` documents source allocations, selection, licensing, provenance and limitations. `corpus_counts.tex` supplies counts; corpus preparation is not model execution. The 5,000 final candidates are not completed Human Gold. Results and empirical conclusions remain TBD; unresolved prerequisites remain TBU.

The policy section records the change from ten to thirteen harm categories as a protocol revision, not an original-proposal claim. New-policy RRD, references and labels must match the new hashes. `shared/references.bib` preserves citations, including historical references.

```bash
python scripts/build_paper.py
```

The existing multi-file build uses XeLaTeX, BibTeX, kotex and Korean fonts for the preserved author names. Linux uses Noto Serif CJK KR; Windows uses Malgun Gothic. Intermediate files stay ignored. Compiling a draft does not validate its scientific claims.
