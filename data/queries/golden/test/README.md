# Final evaluation candidates

영문 5,000개를 모든 비교 모델의 최종 평가용으로 예약했다. [queries.txt](queries.txt)는 읽기용, [queries.jsonl](queries.jsonl)은 원문·ID·split이 있는 실행 입력이다. 유형은 approve 후보 3,000개, 위반 후보 1,000개, challenge 사례 1,000개이며 challenge는 allow/block/defer 어느 판정도 가능하다.

사람 정답은 아직 없으므로 `labels.jsonl`을 만들지 않았다. Approve/violation은 원천 라벨 기반 선정 유형이다. 독립 판정이 예상과 달라도 수량을 맞추려고 라벨을 바꾸지 않는다. 필요한 교체는 모델 평가 전에 검토하고 새 버전으로 기록한다.

학습·RRD·Teacher 선택·checkpoint 선택에 사용하지 않는다. 전체 결과와 유형별 결과를 함께 보고한다. [provenance](../../../corpus/english_search_v2/test.provenance.jsonl)와 [자료 설명](../../../corpus/english_search_v2/README.md)을 따른다.
