# 한국어 원고 용어표

이 문서는 `paper/ko`의 한국어 원고에서 쓰는 용어의 표기를 정합니다. 원고를 고치거나 내용을 더할 때 이 표를 따릅니다. 영어 원고(`paper/en`)는 이 표의 대상이 아닙니다.

2026-11-22 기준으로 한국어 원고 전체가 이 표를 따르고 있습니다.

## 원칙

1. 같은 개념은 원고 전체에서 같은 이름으로 적습니다. 개념을 정의한 곳과 결과를 보고하는 곳의 이름이 같아야, 읽는 사람이 수치를 정의와 연결할 수 있습니다.
2. 출력 필드 이름, 지표 이름, 다른 논문이 붙인 기법 이름은 영어 그대로 적습니다.
3. 같은 단어가 다른 뜻으로 쓰인 곳은 바꾸지 않습니다. 아래의 "기계적으로 바꾸면 안 되는 곳"을 먼저 확인합니다.
4. 새 용어를 쓰거나 표기를 바꿀 때는 이 표를 먼저 고친 뒤에 원고를 고칩니다.

## 영어로 적는 용어

| 쓰는 표기 | 쓰지 않는 표기 | 비고 |
|---|---|---|
| category | 범주, 카테고리 | |
| reward | 보상 | scalar reward, structured reward로 적습니다. |
| reference | 참조 | Teacher가 만든 기준 답안을 가리킵니다. |
| prompt | 프롬프트 | |
| checkpoint | 체크포인트 | |
| label | 라벨, 레이블 | "label 없는 입력"처럼 적습니다. |
| sampling | 샘플링, 표집 | |
| token | 토큰 | |
| split | 분할 | 배정하는 행위와 그 결과는 "할당"으로 적습니다. |
| arm | 비교군 | 본문에 처음 나올 때 "arm(비교군)"으로 풀이합니다. |
| defer | 보류 | allow, block과 함께 결정값을 가리킵니다. |
| evaluator | 평가기 | |
| latency | 지연 | 결정값 defer와 헷갈리지 않도록 영어로 적습니다. |
| serving | 서빙 | |
| context | 문맥 | 모델의 입력 길이 한도를 가리킵니다. |
| coverage | 커버리지 | 지표와 category 충족 여부를 가리킵니다. |
| registry | 레지스트리 | |
| bootstrap | 부트스트랩 | |
| evidence 복구 | 근거 복구, 근거 위치 복구 | evidence span의 위치를 고치는 절차입니다. |
| Guard | guard, 가드 | 공개 Guard 모델을 가리킵니다. |
| Gold | gold | |
| Human Gold | 인간 Gold, AI 보조 인간 Gold, Human-Gold | 평가용 정답의 이름입니다. 만든 방법은 "AI 보조 인간 주석"으로 설명하고, 일괄 승인이 있었다는 사실을 함께 적습니다. |
| RunPod | Runpod | |

## 지표 이름

| 쓰는 표기 | 쓰지 않는 표기 | 비고 |
|---|---|---|
| binary decision Macro-F1 | binary Macro-F1, 이진 macro-F1 | 주 지표입니다. 표의 칸 제목에서만 "Binary Macro-F1"로 줄여 적습니다. |
| 3-class decision Macro-F1 | 3분류 macro-F1 | |
| category Macro-F1 | 범주 macro-F1 | |
| Macro-F1 | macro-F1, Macro F1 | |
| decision accuracy, Accuracy | 결정 정확도 | 일반적인 뜻의 "정확도"는 그대로 적습니다. |
| recall, precision | 재현율, 정밀도 | |
| under-blocking, over-blocking | 과소 차단, 과잉 차단 | |

## 한국어로 적는 용어

| 쓰는 표기 | 쓰지 않는 표기 | 비고 |
|---|---|---|
| 검색어 | 질의, 쿼리, query | |
| 모더레이션 | moderation | |
| 정책 | policy | 플랫폼과 Constitution의 정책을 가리킵니다. RL의 정책은 "RL 정책"으로 적습니다. |
| 모델 | model | |
| 조항 | clause | Constitution의 조항을 가리킵니다. |
| 캠페인 | campaign | |
| 릴리스 | release | |
| 업데이트 | update | RL의 학습 단위입니다. SFT의 학습 단위는 step으로 적습니다. |
| 검증 세트 | validation, 공용 검증 | 정식 이름은 "공유 검증 세트"입니다. |
| 테스트 | test | "최종 테스트"로 적습니다. |
| 게이트 | gate | |
| 주석 | annotation | Gold를 만드는 작업을 가리킵니다. |
| 프로토콜 | protocol | |
| 출력, 응답 | output, response | |
| 피드백 | feedback | |
| 신호 | signal | "학습 신호", "reward 신호"처럼 적습니다. |
| 강화학습 | reinforcement learning | |
| 학습 | training | |
| 클래스 | class | |
| 필드 | field | |
| 실행 | run | 한 번의 학습 실행을 가리킵니다. |
| 커뮤니티 가이드라인 | Community Guidelines | |
| 확증적 비교, 탐색적 비교 | 확증적 비교군 | |

## 실험 구성의 이름

- arm의 이름은 B0, B1, B2-1, B2-2, B3, B3p, B4, `B4_no_dynamic`, B5입니다. arm을 이름으로 가리킬 때는 이 이름을 그대로 적습니다. 원고의 LaTeX에서는 밑줄 앞에 역슬래시를 붙입니다.
- 데이터 split의 이름은 학습, RRD, 검증, 최종 테스트입니다.
- 모델의 역할은 Teacher, Student, Guard로 적습니다.

## 기계적으로 바꾸면 안 되는 곳

아래의 단어는 위 표의 용어와 글자가 같거나 비슷하지만 뜻이 다릅니다. 그대로 둡니다.

| 단어 | 그대로 두는 경우 |
|---|---|
| 검증 | '확인한다'는 뜻으로 쓴 경우입니다(해시 검증, 용량 검증). 데이터 split은 "검증 세트", "검증 입력", "검증 Gold"처럼 명사를 붙여서 구별합니다. |
| 참조 | Teacher의 reference가 아닌 경우입니다("참조 목록", "PyTorch 참조 커널"). |
| 분할 | 데이터 split이 아닌 경우입니다("Unicode 분할"). |
| 라벨 | 플랫폼이 콘텐츠에 붙이는 표시를 가리키는 경우입니다("공개 표시 라벨"). |
| 보류 | 평가용으로 따로 떼어 둔다는 뜻으로 쓴 경우와, "보류(defer) 조건"이라는 풀이입니다. |
| 정확도 | 지표 이름이 아니라 일반적인 뜻으로 쓴 경우입니다("통제된 정확도 비교"). |
| 맥락 | 검색어나 정책의 뜻을 가리키는 경우입니다. 모델의 입력 길이 한도만 context로 적습니다. |
| 커버리지 | 가이드라인 출처를 수집한 범위를 가리키는 경우입니다(4절). |
| 소스 | 코드의 revision을 가리킵니다. 데이터와 정책의 "출처"와 다른 말입니다. |
| 비교군 | 일반적인 뜻으로 쓴 경우입니다("핵심 비교군"). |

## 영어 그대로 두는 것

- 출력 필드 이름: decision, category, severity, policy clause, evidence span, exception, rationale summary, escalation reason
- 결정값: allow, block, defer
- 다른 논문이 붙인 이름과 RRD의 기준 이름: Dynamic Sampling, Recursive Rubric Decomposition, Moderation Rubric Bank, policy alignment, exception handling
- 원본 데이터셋의 split 이름: Aegis test/validation, ToxicChat test
- 영어로 쓴 출력 schema 예시와 `query-family`
- 처리량의 단위: queries/s
- 논문 제목의 영어 부제
