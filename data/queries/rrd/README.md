# RRD construction queries

영문 입력 1,000개를 `split="rubric"`으로 확보했다. [queries.txt](queries.txt)는 읽기용, [queries.jsonl](queries.jsonl)은 실행 입력이다. 학습·최종 평가와 겹치지 않으며 RRD 기준 구성과 실행 흐름 점검에 사용한다. 실제 Teacher/Student 출력, 공분산·가중치와 bank는 아직 생성하지 않았다.

구성 출력은 `data/construction/`, 동결 bank는 `artifacts/rrd/`에 둔다. 이 입력으로 RRD를 조정했다면 조정 이력을 기록한다. Teacher 자격 검증이나 최종 성능 평가 자료로 다시 사용하지 않는다. [출처와 수량](../../corpus/english_search_v2/README.md)을 참고한다. `queries.example.jsonl`은 수량에서 제외한 fixture다.
