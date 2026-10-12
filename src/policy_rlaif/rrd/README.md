# RRD

정책에 근거한 영문 평가 기준을 생성·분해·정제하고, 학습 전에 고정된 기준집으로 저장한다. 생성과 학습을 분리해 같은 기준과 Teacher reference를 모든 비교군에서 재사용한다.

| 파일 | 역할 |
|---|---|
| `construction.py` | 구성 데이터 검증, 모델 제안·분해, 정책·중복·변별력 필터, 저장·재개 |
| `catalog.py` | 자연어 기준이 연결될 수 있는 실행 가능한 평가 함수 |
| `weighting.py` | 공분산, ridge, 고유값, raw/final 가중치 계산 |

입력은 `ConstructionDataset` JSON이다. 각 샘플에 `rubric` split query, Teacher reference, Student response 2개 이상이 필요하다. 실제 데이터는 `policy-rlaif rrd-prepare`로 생성한다. `rrd-build --exclude-queries`에는 나머지 split 전체를 전달한다. 새 split이 추가되면 누수 검사도 다시 수행한다.

설정은 [`configs/rrd/default.json`](../../../configs/rrd/default.json)을 사용한다. 현재 기본값은 pilot의 시작 조건이며 경험적으로 최적화한 값이 아니다. 기준집을 구성한 뒤 설정을 바꾸면 새 버전으로 생성한다.

생성 모델은 카탈로그의 평가기만 선택할 수 있다. Field agreement는 reference와의 일치이며 독립적인 의미 정답이 아니다. Label별 이진 일치는 양쪽 모두 해당 label이 없는 경우도 1이다. Precision/recall의 빈 분모는 1이다. 이 정의를 자연어 필터와 기준집에 함께 전달한다. Rationale의 의미는 채점하지 않는다.

원 논문과 달리 query별 자유 형식 LLM 채점 대신 task 전체의 고정 reference-agreement bank를 만든다. 유효한 부모 기준을 유지하면서 변별력 있는 자식을 추가하고 동일 점수 열을 제거한다. 공분산에는 `ddof=1`, 기본 `ridge=1e-6`을 적용한다. 음수 가중치는 clipping·절댓값·균등값으로 대체하지 않고 실패한다. 다른 계산법을 사용하려면 사전에 별도 방법과 대조 실험으로 정의한다.

완료한 디렉터리에는 `rubric_bank.json`, 입력·설정 lock, 후보·필터·모델 호출 로그, 점수 행렬, 공분산, 가중치, 파일 hash manifest가 생성된다. 호출 수·깊이·후보 수·거절 수를 제한하며, API 재시도는 서비스 설정의 별도 상한을 따른다. 같은 입력으로 `--resume`하면 요청 cache를 재사용한다. 서버 seed는 모델의 완전한 결정론을 보장하지 않는다.

계산량은 N개 후보 응답, K개 기준에서 점수 저장 O(NK), 공분산 O(NK²), 고유값 분해 O(K³)이다. 실제 시간·비용은 모델 호출이 지배할 수 있다. 모델 API 사용량이 누락되면 0으로 추정하지 않고 null로 남긴다.

근거: [Shen et al., 2026](https://arxiv.org/abs/2602.05125). 전체 실행 순서는 [`configs/README.md`](../../../configs/README.md)에 있다.
