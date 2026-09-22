# 연구 아키텍처

기준은 `연구 계획서/연구계획서(최종).pdf` 32쪽이며 p. 11–20의 설계를 실행 가능한 계약으로 구체화했다.
연구 질문은 AI-SFT 대비 RL의 추가 효과·비용, reward granularity, Dynamic Sampling 효율이다.
성능 향상은 가설이다. CPU 통합 결과를 연구 결과로 해석하지 않는다.

## 학습 흐름

```mermaid
flowchart TD
  P[정책 원문과 canonical taxonomy] --> L[Constitution loader / versioned snapshot]
  L --> R[성지원 PolicyRetriever: 외부 구현 대기]
  L --> X[류혜경 RRD construction: 외부 구현 대기]
  X --> I[검증된 importer / Frozen Rubric Bank]
  Q[family로 분리한 train query] --> R
  R --> C[versioned policy context]
  C --> T[Teacher adjudication: 현재 mock; 실제 client 대기]
  I --> T
  T --> V[검증 / 필요 시 최대 한 번 second pass]
  V --> H[불일치 또는 무효: hard cases]
  V --> S[동일 AI Silver snapshot]
  S --> B2[AI-SFT → B2 checkpoint]
  S --> B3[현재 Student rollout + scalar → B3 checkpoint]
  S --> B4[현재 Student rollout + external RRD reward → B4 checkpoint]
  B2 -. 동일 warm start 제안 .-> B3
  B2 -. 동일 warm start 제안 .-> B4
  I --> B4
  B2 --> E[고정 Human Gold / Challenge 평가: 실제 측정 대기]
  B3 --> E
  B4 --> E
  E --> A[metrics + run manifest → 검증 → 논문 표/그림]
```

B2/B3/B4는 별개 checkpoint다. Teacher는 offline reference 생성 후 종료한다. RL 중 online
Teacher scoring은 없지만 Student rollout은 현재 학습 중 policy를 사용하는 on-policy 절차다.
학습 전체를 offline RL이라고 부르지 않는다. rubric·정책·taxonomy·silver hash를 실험 시작 전에 고정한다.

## 추론 흐름

```mermaid
flowchart LR
  Q[검색 query] --> S[호출 서비스]
  S --> R[고정 snapshot의 PolicyRetriever]
  R --> C[동일 template의 policy context]
  C --> M[선택한 하나의 Student checkpoint]
  Q --> M
  M --> D{decision}
  D -->|allow / block| O[서비스 정책에 따른 결과]
  D -->|defer| U[escalation reason 반환]
  U -. future work .-> W[Web context resolver]
```

호출 서비스가 정책 검색과 context 공급을 책임진다. 모델 내부에 검색기가 내장되었다고 가정하지
않는다. resolver는 core 기능이 아니며 자동 웹 검색도 실행하지 않는다. 현재 저장소는 추론 서비스가
아닌 연구 기반이며 실제 서비스 연결은 별도 검증이 필요하다.

## 구현과 파일

| 파일/경계 | 역할 | 상태 |
|---|---|---|
| `schemas.py`, `schemas/*.json` | strict artifact schema, offset와 hash 검증 | 구현 |
| `contracts.py`, `policy.py` | 외부 검색기 port, loader, renderer | 구현; retrieval은 fixture |
| `rewards.py` | frozen bank importer, registry, scalar/structured 점수 | 구현; 수작업 fixture는 RRD가 아님 |
| `teacher.py` | 최대 2회 생성, 확장 context, disagreement 격리 | mock 검증; 실제 모델 client 필요 |
| `student.py` | reward corner case용 synthetic candidate | mock 전용 |
| `training/groups.py` | generation 뒤 선별, cap/mix, 모든 시도 집계 | CPU 검증 |
| `training/trl_backend.py` | SFTTrainer/GRPOTrainer 호출과 checkpoint | GPU 검증 대기; dynamic mode 차단 |
| `evaluation.py` | decision/category 분리, defer·invalid 포함 | CPU 검증 |
| `pipeline.py` | prepare/reference/rollout/evaluate 재개와 변조 감지 | mock 통합 검증 |
| `paper_artifacts.py` | 독립 label·측정·hash 확인 후 LaTeX/SVG | fixture 유입 거부 검증 |

모델 라이브러리는 실제 학습 함수 안에서만 import한다. CPU 의존성은 Pydantic이며 테스트는
표준 `unittest`를 사용한다. YAML은 선택 의존성이다. Python 모듈별 분리로 충분하므로 빈 디렉터리나
범용 plugin 시스템은 추가하지 않았다.

## 재개·실패 규칙

각 stage는 파일을 원자적으로 쓰고 manifest에 등록한다. 완료한 reference stage는 hash 검증 후
재사용한다. 준비된 run의 config를 수정하면 실패한다. 날짜/시간은 provenance이며 논리적 재현성
비교에서 제외한다. 같은 입력·seed의 query 선택, mock candidate, reward, group 결과, 평가 값은 같다.
stage 중단으로 manifest에 등록되지 않은 파일이 생기면 새 run 디렉터리를 사용한다. 대형 데이터의
query 단위 journal/resume은 아직 제공하지 않는다.

본 프로토타입은 작은 데이터에 대한 전체 JSONL 메모리 로드를 사용한다. 50K–300K 확장 전에는
streaming/chunked reference 저장과 indexed lookup이 필요하다. 이는 알고리즘 성능과 별개 운영 작업이다.
