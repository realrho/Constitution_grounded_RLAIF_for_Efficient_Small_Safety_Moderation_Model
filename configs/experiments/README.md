# Experiment arms

각 JSON은 하나의 실행 가능한 학습 조건이다. `registry.json`은 학습 명령의 입력이 아니라 전체 비교 설계다. 모든 profile의 10 steps는 연결 검증의 시작값이며 본 실험 예산은 사전 확정한다.

B3/B4/C1/C2/C3는 같은 B2 adapter와 reference를 공유한다. C2의 `reference_rubric_hash=TBU`는 reference 생성에 사용한 RRD bank hash로 채우고 수동 평가 bank를 별도로 지정한다. C3는 RRD 평가 기준을 유지하면서 가중치만 균등하게 바꾼다. C1은 추가 compute budget을 B3와 맞추어 실행 전에 steps를 정한다.
