# ADR-003: DAPO-style adapter의 검증 범위

상태: 구현 제한으로 적용, GPU integration 후 개정. 2026-09-22.

TRL 0.25.1의 실제 SFTTrainer/GRPOTrainer를 호출한다. loss_type=dapo는 전체 DAPO 재현을
의미하지 않는다. token loss/clipping/normalization/masking/KL은 명시적 설정으로 전달한다.
reward-aware selector는 CPU 검증하지만 실제 trainer integration은 실패하도록 둔다.

미검증 private method override로 dynamic 기능을 조용히 가장하지 않는다. 정식 연결에는
generation→reward→bounded replacement→alignment→advantage→update의 통합 테스트가 필요하다.
원 DAPO overlong shaping은 짧은 JSON safeguard로 대체하는 adaptation이다. 연구 결과는 대기한다.
