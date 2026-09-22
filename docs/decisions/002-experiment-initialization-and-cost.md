# ADR-002: 공통 B2 초기화와 추가 연산 통제

상태: 실험 설계 제안; 실제 모델 선택 전 확정 필요. 2026-09-22.

B3/B4를 동일 B2 checkpoint에서 시작하고 silver reference를 고정한다. B2 대비 개선을 연산량
증가와 구분하기 위해 continued-SFT를 core control에 포함한다. scalar/structured만으로 RRD
고유 기여를 주장하지 않고 manual structured 및 uniform-weight 대조를 둔다.

RL의 처음부터 총비용에 SFT warm start를 포함하며 marginal/amortized 비용은 따로 보고한다.
이 선택은 계획서의 명시적 확정 사항이 아니고 config로 base 초기화 ablation도 가능하다.
Teacher는 경험적 benchmark이며 수학적 upper bound가 아니다.
