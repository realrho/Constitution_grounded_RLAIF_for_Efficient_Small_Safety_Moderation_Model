# Repository utilities

규범 생성·검증, 데이터 준비, 실험 환경 점검과 두 언어 논문 빌드를 둔다. 실제 실험 단계는 `policy-rlaif` CLI와 `configs/README.md`에서 실행한다. 유틸리티는 모델 학습·결과 측정을 대신하지 않는다.

| 스크립트 | 목적 |
|---|---|
| `build_query_constitution.py` | 현재 영문 규범·실행 JSON·CSV를 같은 편집 원본에서 생성 |
| `validate_policy_bundle.py` | 현재 규범 검증; `--require-approved`로 조항별 사람 승인까지 확인 |
| `collect_tiktok_guidelines.py` | 공식 영문 핵심 페이지와 연결 참고 수집; 원문은 Git에서 제외되는 `data/raw/`에 저장 |
| `export_guidelines.py` | 기준 JSON에서 CSV·열람 표 생성; `--check`는 내용·해시 불일치 검사 |
| `download_query_sources.py` | 공개 원천의 고정 버전과 파일 hash 확보; 원본 전체는 Git 제외 |
| `build_query_corpus.py` | 영문 판별·공개 제외·중복 검사 후 학습 50,000 / RRD 1,000 / 최종 후보 5,000 배정 |
| `validate_query_corpus.py` | 수량·출처·정확 중복·후보 상태를 오프라인 검사 |
| `prepare_queries.py` | 등록된 split의 원천·누수 확인 후 query snapshot 동결 |
| `aggregate_results.py` | 같은 protocol·Gold·모델의 서로 다른 seed 실측 결과 집계 |
| `preflight.py` | 외부 서버·모델·승인 상태의 미입력 항목 확인 |
| `build_paper.py` | 한국어·영어 논문 PDF 생성과 인용·글자 누락 검사 |
| `create_fixtures.py` | 코드 점검용 합성 표본 재생성; 실제 연구 규범·정답·RRD와 구분 |
