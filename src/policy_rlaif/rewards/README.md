# Rewards

고정 Teacher reference와 Student 출력을 비교한다. Scalar는 decision 일치 표, structured는 실행 가능한 기준의 가중 합과 under/over-block·불필요한 defer penalty를 사용한다. 잘못된 JSON·근거 offset은 -1이다.

외부 모델을 매번 호출하지 않도록 구성했다. Reference 일치는 정책의 독립적인 의미 정답을 보장하지 않는다. Field별 정의와 label·precision·recall 세부 평가는 RRD catalog에 있다. `rubric_weighting=uniform`은 같은 bank에서 가중치 효과만 비교한다.
