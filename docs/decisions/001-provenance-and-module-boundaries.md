# ADR-001: 최종 PDF, 고정 artifact, 외부 모듈 경계

상태: 공통 기반에 적용. 2026-09-22.

최종 PDF가 오래된 main.tex보다 우선한다. schema와 rubric/provider 인터페이스는 공통 기반이고,
retrieval 및 RRD 생성 알고리즘은 팀원 소유로 남긴다. mock/fixture provenance를 모든 결과에
전파한다. data family와 policy/rubric/config hash를 고정하고 paper exporter에서 synthetic을 거부한다.

이 결정으로 외부 adapter를 좁은 경계에서 교체할 수 있다. 반면 자연어 rubric 의미는 importer가
자동 해석하지 않으며 evaluator 구현과 테스트를 요구한다. raw policy clause 평가도 자동 제공되지 않는다.
팀 문서는 한국어, 학술 초안은 영어 article로 유지한다. 저자/venue는 확정 전이다.
