# 논문 초안 운영

본문은 영어, 팀 협업 문서는 한국어다. 특정 venue가 정해지지 않아 article을 사용한다.
`main.tex`, `sections/`, `figures/architecture.tex`(TikZ), `tables/`, `references.bib`를 편집한다.
원래 연구계획서의 LaTeX/PDF는 별도 보존하며 이 제출용 초안의 build 입력으로 사용하지 않는다.

## 빌드

TeX Live 또는 MiKTeX의 pdfLaTeX + BibTeX가 필요하다. 저장소 루트에서:

```sh
python scripts/build_paper.py
```

PATH에 없는 Windows MiKTeX는 `--tex-bin "C:/Users/USER/AppData/Local/Programs/MiKTeX/miktex/bin/x64"`를
지정한다. 스크립트는 pdfLaTeX→BibTeX→pdfLaTeX×2를 실행하고 unresolved citation을 검사한다.
최종 PDF는 `output/pdf/policy_grounded_rlaif_draft.pdf`다. 중간 파일은 Git 제외한다.
CI도 동일 build를 수행하고 PDF를 artifact로 업로드하도록 구성했다.

## 주장·결과 관리

- `TODO[RESULT]`: 미측정 결과. 표는 TBD, 그래프는 텍스트 placeholder다.
- `TODO[DECISION]`: 확정할 protocol/model/author 항목.
- `TODO[CITATION]`: 새로 추가하되 아직 확인하지 못한 사실 인용. 현재 핵심 참고문헌은 1차 자료로 확인했다.

실제 결과는 `policy-rlaif paper-artifacts`로 검증해 내보낸 뒤 작성자가 의도적으로 include한다.
fixture 결과의 자동 논문 편입은 없다. 출처별 run ID, config/dataset/artifact hash를 유지한다.
논문 표의 GPU-hours는 training/evaluation 범위를 확정한 후 작성하고 서로 다른 비용을 한 값으로
섞지 않는다. 외부 RRD bank가 없으면 B4를 채우지 않는다.

Overleaf는 선택 사항이다. 필요하면 `paper/`의 .tex/.bib 파일과 figures/tables를 export해 올린다.
이번 작업에서는 별도 Overleaf 프로젝트나 동기화를 만들지 않았다. GitHub의 코드·config·paper
변경을 같은 PR에서 검토한다. 저자 영문명·소속·최종 순서는 팀이 확인하기 전 확정하지 않는다.
