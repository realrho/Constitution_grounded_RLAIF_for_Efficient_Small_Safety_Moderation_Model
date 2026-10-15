# Data

영문 쿼리 텍스트 56,000개를 확보했다. 학습 50,000개, RRD 구성·실행 점검 1,000개, 최종 Human Gold 후보 5,000개다. [출처·선정·한계](corpus/english_search_v2/README.md)와 [manifest](manifest.json)에 배정 수량과 hash를 기록한다. 사람 정답, Teacher reference, 실제 모델 실행은 아직 완료하지 않았다.

| 경로 | 내용과 이유 |
|---|---|
| `queries/rl/` | B2 SFT와 B3/B4 RL이 공유할 50,000개 입력 |
| `queries/rrd/` | RRD 기준집을 구성할 독립 입력 1,000개 |
| `queries/golden/test/` | 최종 평가 후보 5,000개; challenge 1,000개를 내부에 포함 |
| `queries/golden/qualification/`, `validation/` | 독립 자료를 추가할 위치; 현재 예시만 존재 |
| `corpus/english_search_v2/` | 원천 버전·라이선스·행 단위 출처·통계·중복 검사 기록 |
| `construction/`, `references/` | 향후 모델이 생성할 RRD 입력과 학습 supervision |
| `frozen/` | 등록된 query snapshot과 hash; 로컬 산출물 |
| `raw/` | 재현용 다운로드 원본; 모델 응답을 포함할 수 있어 Git 제외 |
| `examples/` | 소프트웨어 검증 fixture; 연구 수량·실측 결과에서 제외 |

공개 쿼리 추출물 세 파일만 Git 추적을 허용한다. 비공개 원천, 사람별 라벨, Teacher 응답은 자동으로 공개하지 않는다. 소프트웨어와 자료의 라이선스는 구분하며 [원천별 조건](corpus/english_search_v2/LICENSES.md)을 따른다.

```bash
python scripts/validate_query_corpus.py
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/english_search_v2
```

Snapshot 생성은 파일 무결성과 선언된 split의 누수 검사를 수행한다. 사람 Gold 승인이나 Teacher 자격, 의미적 중복 검토 완료를 뜻하지 않는다. Qualification/validation을 추가하면 모든 split을 다시 검사하고 새 snapshot을 발행한다.
