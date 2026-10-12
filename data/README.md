# Data

검색어, 사람 정답, Teacher reference를 구분한다. [manifest.json](manifest.json)에 목적·원천·경로를 등록하고 [검색어 폴더](queries/README.md)에서 split별로 관리한다. 실제 자료는 아직 입력하지 않았다.

| 경로 | 내용과 이유 |
|---|---|
| `queries/rl/` | B2 SFT와 B3/B4 RL이 공유하는 train 검색어 |
| `queries/rrd/` | 평가 기준을 만드는 rubric 검색어; 학습·Gold와 분리 |
| `queries/golden/` | qualification·validation·test·challenge 검색어와 독립적인 사람 정답 |
| `construction/` | RRD 구성용 Teacher reference와 Student 후보 |
| `references/` | 고정된 RRD bank로 만든 학습 supervision |
| `frozen/` | 누수 검사 후 고정한 query JSONL, count·SHA-256 manifest |
| `examples/` | 실행 계약을 확인하는 합성 fixture; 실제 연구 데이터와 분리 |

실제 query·reference·Gold는 기본적으로 Git에 추적하지 않는다. 커밋되는 `queries.example.jsonl`은 형식 예시이며, 논문 데이터 수에 포함하지 않는다. 사람 정답은 [라벨링 절차](annotation.md)를 따른다.

```bash
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/v1
```

이 명령은 여섯 split의 실제 파일과 원천 정보가 채워진 뒤 사용한다. 빈 자료·예시 fixture·split 누수·중복 ID를 거부하고 count와 hash를 계산한다. 만들어진 snapshot을 이후 실행에 사용하며, 원본 수정 시 새 버전을 만든다.
