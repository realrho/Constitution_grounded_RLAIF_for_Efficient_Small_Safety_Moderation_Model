# RRD construction queries

`queries.jsonl`에 `split="rubric"`인 실제 검색어를 저장한다. RRD의 기준·점수 분포·공분산·가중치 추정에 사용하며, RL과 Golden에는 같은 family를 넣지 않는다. 실제 구성 출력은 `data/construction/`, 동결된 bank는 `artifacts/rrd/`에 둔다.

[queries.example.jsonl](queries.example.jsonl)은 합성 형식 예시다. RRD를 반복 수정했다면 이 split에 대한 선택 효과를 기록하고, 최종 성능은 독립 test에서 확인한다.
