# Evaluation

`runner.py`는 외부 GPU 추론과 query ID 기준 Gold 정렬을 담당한다. Gold JSONL은 `query`, `output`, `policy_hash`, `label_source`, `annotator_ids`를 갖는다. `human_gold`는 독립 주석을 뜻하며 Teacher reference를 이름만 바꾸어 사용하지 않는다.

Invalid·defer·unmappable을 전체 분모에 남긴다. Guard는 decision 수준부터 비교하고 검토되지 않은 category mapping은 생성하지 않는다. 결과에는 입력·모델·정책 hash를 기록한다. 성능은 `results/<run_id>`에 저장한다.

`statistics.py`는 동일 모델 revision·constitution·RRD·Gold·split의 실측 seed 결과만 집계한다. 누락 지표를 0으로 치환하지 않으며 seed 하나의 표준편차는 null이다. 가족 단위 paired 비교·신뢰구간은 본 실험 protocol에서 방법을 확정한 뒤 별도로 수행한다.
