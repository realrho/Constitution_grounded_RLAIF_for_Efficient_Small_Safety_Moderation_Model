# Manuscripts

한국어와 영어 두 버전만 관리한다.

- [`ko/manuscript.pdf`](ko/manuscript.pdf) / [`ko/main.tex`](ko/main.tex)
- [`en/manuscript.pdf`](en/manuscript.pdf) / [`en/main.tex`](en/main.tex)

한국어 초록·서론·관련 연구·문제 정의·연구 질문은 최종 연구계획서의 문구를 보존하고 조판만 정리했다. 영어판은 같은 내용을 번역했다. 원문 예시의 `category(TBU)`와 설명용 정책 ID는 보존하며 실제 JSON 계약과의 차이를 방법 절에서 설명한다. 원문에 남아 있는 표현도 임의 교정하지 않았다.

방법 절은 현재 구현과 정책 수집 근거를 기술한다. `dataset.tex`에는 영문 56,000개 입력의 출처·선정·분리·이용 조건·한계를 기록한다. `corpus_counts.tex`의 출처별 수량은 데이터 보고서에서 생성하며 실제 모델 실행 수량은 0이다. 최종 5,000개는 사람 검토 전 후보로, 정답 완료를 주장하지 않는다. 미측정 결과·실험 기반 논의·결론은 `TBD`, 서버·데이터·검토 등 실험 전 확정 값은 `TBU`이다. 두 언어는 공통 참고문헌을 사용한다.

양 언어의 `policy.tex`에는 Constitution v2의 41개 조항·13개 위해 범주, TikTok 전체 핵심 본문과 YouTube 선택 대조, Meta 팀 목록의 검증 한계를 반영했다. 10개에서 13개 범주로의 확장은 원 계획서 이후의 프로토콜 변경으로 명시하며, 기존 RRD·reference·골든셋 판정을 새 해시에 맞춰 구성할 필요를 설명한다.

```bash
python scripts/build_paper.py
```

XeLaTeX, BibTeX, kotex와 한국어 폰트가 필요하다. Linux에서는 Noto Serif CJK KR, Windows에서는 Malgun Gothic을 사용한다. 중간 파일은 Git에 포함하지 않는다. 최종 계획서 원본은 [`references/research_proposal.pdf`](../references/research_proposal.pdf)에 보존한다.
