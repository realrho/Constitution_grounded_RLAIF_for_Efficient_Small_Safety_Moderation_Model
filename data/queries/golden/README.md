# Human Golden candidates

[test](test/README.md)에 최종 평가 후보 5,000개를 두었다. Approve 후보 3,000개, 위반 후보 1,000개, challenge 사례 1,000개이며 같은 test 파일에 포함한다. 유형별 표시는 [test.provenance.jsonl](../../corpus/english_search_v2/test.provenance.jsonl)에 있다.

**현재 사람 정답은 0개다.** 원천 라벨로 후보를 선정했으며 우리 Constitution으로 승인한 정답이 아니다. [annotation.md](../../annotation.md)에 따라 모델 출력과 원천 라벨을 보기 전에 독립 판정한다. `labels.jsonl`은 검토가 실제로 완료된 뒤 생성한다.

[qualification](qualification/README.md)과 [validation](validation/README.md)은 미확보다. 이들 선택 작업에 최종 5,000개 또는 RRD 구성용 1,000개를 재사용하지 않는다.
