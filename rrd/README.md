# RRD 구성 준비물

공동 설명은 [팀 가이드](../docs/rrd_team_guide.md), 파일별 개발 계약은
[implementation_tasks.md](implementation_tasks.md)를 읽는다.

구체적인 JSON 작성법, Teacher 입력문, 점수·가중치·학습 파라미터의 차이는
[RRD 파일 작성과 Teacher 및 RL 연결 안내](../docs/rrd_file_authoring_guide.md)를 읽는다.
[manual_walkthrough_v1](examples/manual_walkthrough_v1/README.md)은 현재 loader로 검증할 수 있는
수작업 합성 예시이며, 실제 RRD 결과 bank가 아니다.

- `coarse_criteria.json`: 6개 수작업 seed. 최종 RRD bank가 아니다.
- `construction_plan.json`: 정책 hash와 결정할 설정. null은 미결정이며 실행 기본값이 아니다.
- `prompts/`: 분해·alignment·redundancy prompt 초안.
- [36장 PPT](../output/pptx/rrd_team_guide_2026-10-06.pptx): 개념, 예시, 계약, 역할, 완료 순서.
- `docs/rrd_slides.json`: PPT의 슬라이드 문구·표·발표자 노트 원본.
- `scripts/build_rrd_deck.mjs`: 편집 가능한 PPT 생성 및 검증 스크립트.

PPT 재생성은 Codex bundled Node와 `@oai/artifact-tool` 환경에서 한다. private build 폴더에 스크립트를
복사하고 `node_modules`를 runtime 패키지 위치에 junction/symlink로 연결한다.
`WORKSPACE_DIR`, `SKILL_DIR`(Presentations skill), `RUNTIME_PYTHON`, `RUNTIME_NODE_MODULES`를 설정한다.
`FINAL_PPTX`는 workspace 내부의 **새 파일명**으로 지정한다. 기존 파일을 덮어쓰지 않는다.
실행 후 `tmp/rrd_deck/validation.json`과 모든 slide PNG를 확인한다. 일반 실험 실행에는 이 도구가 필요 없다.

실제 RRD 알고리즘 구현·모델 호출·점수 행렬·weight·bank는 앞으로 완성할 작업이다.
`rubric_source=rrd`를 임의로 붙인 더미 bank를 제공하지 않는다.
