# Policy-grounded RLAIF for Efficient Small-Model Safety Moderation

소셜 미디어 검색어의 안전성을 플랫폼 정책에 맞게 판단하는 소형 모델을 연구한다. **같은 Teacher reference를 사용할 때 강화학습이 AI-SFT보다 추가적인 성능과 비용 효율을 제공하는지** 검증한다.

[연구 준비 현황](RESEARCH_STATUS.md) · [Community guidelines와 CSV](constitution/community_guidelines/README.md) · [실험 검색어 관리](data/queries/README.md) · [실행 설정](configs/README.md)

판정 규범은 **constitution**, 학습되는 Student의 출력 분포는 **RL policy**로 구분한다.

현재 [Constitution](constitution/community_guidelines/constitution_en.md)은 공통 규약 10개와 주제별 규칙 31개로 구성한다. TikTok 전체 핵심 본문과 YouTube 공식 정책을 대조했고, Meta/Instagram 팀 자료는 배경 출처로 구분했다. 기존 10개 위해 범주에 개인정보·사이버 보안 악용·지식재산권을 추가했다. [작성 방법과 Design rationale의 역할](constitution/community_guidelines/README.md), [주제별 대응표](constitution/community_guidelines/tables/coverage.csv)를 제공한다. 저장소에는 현재 규범 하나만 두며, 사람 승인과 새 기준 RRD·정답 구성은 남아 있다.

## 연구 흐름

```mermaid
flowchart LR
    P[Constitution / Community Guidelines] --> R[RRD construction]
    R --> B[Frozen rubric bank]
    P --> T[Teacher reference]
    B --> T
    T --> S[AI-SFT]
    S --> A[Scalar RLAIF-DAPO]
    S --> C[RRD RLAIF-DAPO]
    B --> C
    A --> E[Independent Human Gold evaluation]
    C --> E
```

RRD는 학습 전에 평가 기준을 생성·분해·필터링하고, 상관관계를 고려한 가중치를 계산한다. Teacher는 고정된 정책과 기준집으로 reference를 생성한다. Student 학습 중에는 reference와 출력의 일치를 채점하며 Teacher를 매번 다시 호출하지 않는다.

## 비교 실험

| 실험군 | 구성 | 확인할 효과 |
|---|---|---|
| B0 | Qwen3.5-4B, 추가 정렬 전 | 출발 성능 |
| B1 | Qwen3Guard-Gen 4B/8B, Llama Guard 4 12B | 공개 Guard와 비교 |
| B2 | AI-SFT | AI reference 학습 효과 |
| B3 | RLAIF-DAPO + scalar reward | SFT 이후 RL의 추가 효과 |
| B4 | RLAIF-DAPO + RRD reward | 세분화된 정책 보상 효과 |
| B5 | 자격 검증 후 확정할 Teacher; 현재 후보 Qwen3.8-27B | reference 품질과 Student 비교 |

B3/B4는 동일 B2 checkpoint에서 시작한다. Continued-SFT, 수동 structured reward, 균등/RRD 가중치, Dynamic Sampling off/on을 대조한다. 모델 ID와 revision은 [모델 설정](configs/models)에 고정한다.

기대 가설은 RL의 추가 성능 향상, RRD의 정책 근거·예외 처리 개선, Dynamic Sampling의 유효 학습 신호 증가다. **모델 성능과 GPU 효율은 아직 측정하지 않았으며 결과는 TBD다.** Macro-F1, under/over-block, policy/evidence agreement, defer, latency와 모든 폐기 rollout을 포함한 비용으로 평가한다.

## 데이터

영문 입력 **56,000개**를 공개 자료에서 선별했다. 학습 50,000개, RRD 구성·실행 흐름 점검 1,000개, 최종 평가 후보 5,000개는 서로 겹치지 않게 관리한다. Challenge 1,000개는 최종 평가 5,000개 안에 포함된다. 현재 English Search v2는 **1~4단어 검색형 70% · 5~8단어 검색구 20% · 원래 질문·요청형 10%**로 구성한다. 짧게 바뀐 쿼리는 별도 판정이 필요하며 원천 라벨을 정답으로 이어받지 않는다. [출처별 수량·선정 방법·재현 절차](data/corpus/english_search_v2/README.md)와 [이용 조건](data/corpus/english_search_v2/LICENSES.md)을 제공한다.

골든셋의 approve/위반 구분은 원천 라벨에 따른 **후보 층**이다. 우리 Constitution에 따른 사람 정답은 아직 없으며, 독립 검토 후 확정한다. 입력은 대화형 요청·질문 중심으로 실제 소셜미디어 검색 로그의 대표 표본은 아니다. Teacher 자격 검증·checkpoint 선택용 데이터는 별도로 확보해야 한다.

## 실행

Python 3.11 이상에서 기본 코드와 테스트를 설치한다.

```bash
python -m pip install -e .
python -m unittest discover -s tests -v
policy-rlaif --help
```

실험은 외부 GPU 서버에서 수행한다. [실험 설정과 단계별 명령](configs/README.md)에 따라 `TBU`를 채운다. 현재 구현은 단일 GPU의 LoRA/QLoRA SFT 및 DAPO adaptation을 지원하며, 실제 GPU 실행 검증은 실험 전에 수행한다. 정책은 사람 검토 대기 상태다.

```bash
python scripts/preflight.py --require-ready
```

## 저장소

| 경로 | 내용 |
|---|---|
| `constitution/community_guidelines/` | 영문 규범·출처·변환 방법·검토 기록·표와 CSV |
| `src/policy_rlaif/constitution/` | 정책 로딩과 문맥 구성 |
| `src/policy_rlaif/rrd/` | RRD 생성·검증·가중치 |
| `src/policy_rlaif/models/` | Student·Teacher·Guard 연결 |
| `src/policy_rlaif/rewards/` | reference 기반 평가와 보상 |
| `src/policy_rlaif/training/` | SFT·DAPO·sampling·checkpoint |
| `src/policy_rlaif/evaluation/` | 추론·Human Gold 성능 평가 |
| `configs/` | 모델·RRD·비교군·protocol·Teacher 자격 기준·외부 환경 |
| `data/queries/rl/` | SFT/RL 공통 학습 검색어 |
| `data/queries/rrd/` | RRD 구성 전용 검색어 |
| `data/queries/golden/` | 최종 평가 후보 5,000개(approve 3,000·위반 1,000·challenge 1,000), 별도 자격·validation 준비 |
| `data/` | 수집 manifest·라벨링 절차·동결 snapshot·Teacher reference |
| `artifacts/rrd/` | 고정된 기준집과 구성 근거 |
| `outputs/` | 모델 출력·checkpoint·실행 로그 |
| `results/` | 실험별 성능·표·그래프 |
| `results/public/`, `artifacts/rrd/releases/` | 검토한 실측 결과·기준집의 공개 위치 |
| `paper/` | 한국어·영어 논문 |
| `references/` | 최종 연구계획서 원본·가이드라인 수집 기록 |

## 논문과 근거

[한국어 논문](paper/ko/manuscript.pdf) · [English manuscript](paper/en/manuscript.pdf) · [원 연구계획서](references/research_proposal.pdf)

한국어 초반 본문은 계획서 문구를 보존하고 영어판은 이를 번역했다. 방법은 현재 구현을 기술하며, 결과와 실험 기반 결론은 TBD다. [정책 수집·변환 근거](constitution/community_guidelines/README.md)와 [RRD 구현 범위](src/policy_rlaif/rrd/README.md)를 함께 제공한다.

기반 방법: [Constitutional AI](https://arxiv.org/abs/2212.08073), [RLAIF](https://proceedings.mlr.press/v235/lee24t.html), [RRD](https://arxiv.org/abs/2602.05125), [DAPO](https://arxiv.org/abs/2503.14476). 본 저장소의 고정 reference 보상과 단일 GPU 학습은 연구 목적에 맞춘 명시적 변형이다.
