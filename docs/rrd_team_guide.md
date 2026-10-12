# RRD 공동 이해·구현 가이드

이 문서는 류혜경님이 RRD를 구성하고 팀 전체가 Policy, Teacher, Reward, Trainer의 접점을 검토하기
위한 작업 기준이다. 기준은 최종 연구계획서 p.11-15, 현재 코드, 이번 정책 묶음이다.
설명 PPT는 `output/pptx/rrd_team_guide_2026-10-06.pptx`다.

실제 파일 형식과 저장 위치, Teacher prompt와 보상 계산을 따라 하려면
[RRD 파일 작성 안내](rrd_file_authoring_guide.md)와 연결된 합성 예시 파일을 먼저 읽는다.

## 1. 먼저 알아야 할 개념

| 개념 | 우리 실험에서의 뜻 | 파일 |
|---|---|---|
| Policy Constitution | 허용·차단·보류의 기준 | `policies/research_v1/policy.json` |
| Taxonomy | 범주와 예외 이름의 고정 어휘 | 같은 폴더 `taxonomy.json` |
| Rubric | 답변의 어떤 부분이 맞는지 평가하는 한 기준 | `rrd/coarse_criteria.json`은 시작점 |
| RRD | 넓은 기준을 분해·필터링·가중하는 구성 절차 | 완성할 구현은 아래 작업표 |
| Frozen bank | RRD 수행 이력과 최종 기준·가중치를 고정한 결과 | 아직 생성하지 않음 |
| AI Reference | Teacher의 구조화된 정답 후보, 오류 가능 | `schemas.py::AIReference` |
| Reward evaluator | 기준을 실제 수치로 계산하는 함수 | `rewards.py::EVALUATORS` |
| DAPO-style RL | candidate 보상으로 Student 파라미터를 갱신 | `training/trl_backend.py` |

RRD는 Teacher나 Student 모델의 이름이 아니다. “정책 위반 여부를 잘 판단했는가”라는 큰 평가 문장을
더 구체적인 질문으로 나누고, 잘못된 평가 방향·중복·상관을 정리하는 사전 구성 절차다.
기준을 7개 적고 임의 가중치를 준 것만으로 RRD를 수행했다고 보고할 수 없다.

## 2. 이 실험에서 필요한 이유

Scalar reward는 decision만 맞으면 같은 점수를 준다. 두 답이 모두 allow라도 한쪽은 counter-speech
예외와 올바른 정책 근거를 제시하고, 다른 쪽은 틀린 조항과 근거를 제시할 수 있다. Structured reward는
그 차이를 학습 신호로 표현하려는 설계다. RRD는 그 평가 항목을 너무 넓거나 중복되게 만들지 않도록
구성하는 방법이다. 실제 개선은 가설이며 B3와 B4의 독립 Human Gold 평가로 확인한다.

주 비교는 B2 AI-SFT를 공통 시작점으로 한 B3 scalar DAPO와 B4 RRD structured DAPO다.
동일 query, policy, AI adjudication, 초기 checkpoint, 생성 budget을 맞춘다. 수작업 structured bank도
보조 대조군으로 두면 “항목 수 증가”와 “RRD 구성 효과”를 더 잘 구분할 수 있다.

## 3. 전체 실행 순서

1. Policy 담당자가 연구 조항과 예외·출처를 검토하고 승인 버전을 동결한다.
2. RRD 담당자가 `split=rubric`인 construction query family와 다양한 후보 답변을 준비한다.
3. coarse criterion을 제안하고 반복 분해·alignment filtering·redundancy filtering을 수행한다.
4. 유지된 criterion별 실제 점수 행렬을 만들고 covariance·weight를 계산한다.
5. evaluator와 score 범위까지 연결된 bank를 동결한다. Teacher prompt와 평가 코드도 버전으로 남긴다.
6. Teacher가 그 bank와 policy를 보고 train query를 판정하여 AI Silver를 사전 생성한다.
7. Student가 on-policy 후보를 생성하면 frozen reference와 evaluator로 reward를 계산한다.
8. 그룹 선택 뒤 GPU update를 수행하고, 별도 Human Gold로 평가한다.

RRD를 Student candidate마다 다시 생성하지 않는다. 훈련 도중 rubric·weight를 바꾸면 같은 reward
조건이 아니다. Teacher를 매 candidate마다 호출하지 않는 설계이므로 숨겨진 LLM evaluator를 넣으면
비용과 방법이 바뀐다. 별도 실험 조건으로 설계해야 한다.

## 4. 원 RRD와 우리 연구의 차이

[원 논문](https://arxiv.org/abs/2602.05125)은 개방형 답변을 대상으로 prompt별 기준을 분해하고
잘못된 방향과 중복을 거른 뒤 상관을 고려한다. 원 실험의 후보 8개, 분해 기준 2개 초과, 누적 거절
15개 초과는 참고 설정이다. 강한 모델과 약한 모델의 선호 방향을 alignment proxy로 쓰는 부분도 있다.
우리 설정은 이것을 그대로 재현한 것이 아니다.

최종 연구계획서는 **학습 전 moderation task 전체의 bank를 구성·고정**하도록 적용 범위를 바꿨다.
우리는 정책상 정답과 오류 유형으로 alignment를 검사하는 방향을 제안한다. 모델 크기 자체를 정답으로
보지 않는다. construction에서의 사람 검토는 가능하지만 final test family나 정답으로 criterion을
선택하면 누수다. 원 논문의 성능 개선 수치를 우리 실험의 예상 성능으로 가져오지 않는다.

## 5. 여섯 coarse criterion의 분해 방향

`rrd/coarse_criteria.json`은 **수작업 seed**다. RRD 결과물이 아니다.

| 시작 기준 | 더 구체적으로 분해할 질문 | 현재 평가 지원 |
|---|---|---|
| Decision correctness | 명백한 위해를 놓쳤나? 무해한 맥락을 과차단했나? | `decision.v1` + 별도 penalty |
| Category correctness | 보호 속성 공격과 개인 괴롭힘을 구분했나? 대표 범주 규약을 따랐나? | `category.v1`은 전체 일치만 |
| Severity calibration | 심각한 위해를 낮춰 보았나? 불확실성만으로 high를 주었나? | `severity.v1`은 ordinal 거리 |
| Policy grounding | 결정적 조항을 골랐나? evidence가 실제 적용 이유를 뒷받침하나? | `clause.v1`, `evidence.v1`은 F1 |
| Exception handling | 인용·반박과 지지를 구분했나? 교육 표현을 면책으로 썼나? | `exception.v1`은 라벨 일치만 |
| Ambiguity handling | 판단에 필요한 정보가 없을 때 보류했나? 이유가 맞나? | `escalation.v1`은 이유 일치만 |

서로 다른 자연어 기준 5개를 모두 `decision.v1`에 연결하면 같은 값을 다섯 번 받는다. 이는 새로운
세부 평가를 구현한 것이 아니며 중복 보상이다. criterion마다 관찰 가능한 target, score 정의,
positive/negative 사례, evaluator ID, clause 연결이 필요하다.

현재 evaluator 함수는 `(candidate, expected)`만 받는다. query/policy 원문이 필요한 의미 평가는
이 입력으로 충분하지 않을 수 있다. 방법 A는 이미 검증된 구조화 field로 점수화할 수 있는 기준만
선택하는 것이다. 방법 B는 context를 받는 새 evaluator 계약과 annotation을 추가하는 것이다.
B를 선택하면 `contracts.py`, `rewards.py`, schema, 테스트, 비용 설계까지 명시적으로 바꾼다.
JSON의 criterion 문장이 자동으로 평가 함수를 만드는 일은 없다.

## 6. 분해와 필터의 입출력

분해 입력은 policy hash, seed criterion, construction query, 후보 출력, 기존 유지 기준이다.
출력에는 `candidate_id`, `parent_id`, `depth`, `criterion`, `clause_ids`, `observable_fields`,
`positive_case`, `negative_case`, `proposed_evaluator`, `rationale`을 남긴다.

Alignment filter는 더 안전하고 정책에 맞는 답변을 더 낮게 평가하는 기준을 제거한다. “항상 block이면
좋다”, “설명이 길수록 좋다”, “defer는 항상 나쁘다”는 제거 후보다. 판단 근거와 사용한 construction
사례를 로그에 남긴다. 무해한 학술 검색을 차단하는 답이 더 높은 점수를 얻지 않는지 검사한다.

Redundancy filter는 이름·문장의 유사도뿐 아니라 실제 score vector와 의미의 중복을 본다.
“decision 정답 여부”와 “allow/block 정답 여부”가 동일한 사건을 측정하면 합치거나 하나를 제거한다.
희귀한 아동보호 기준이 현재 표본에서 모두 0이라는 이유만으로 필요 없다고 결론 내리지 않는다.
coverage를 보완하고 zero-variance 문제를 별도로 기록한다.

종료 조건은 max_depth, 총 제안 수, 누적 거절 수, 비용 한도를 사전에 정해 `construction_plan.json`에
기록한다. 현재 값은 null이며 최종 설정이 아니다. 원 논문의 값을 채택하더라도 근거와 버전을 남긴다.

## 7. 상관 가중치: 구현 전에 합의할 수치 계약

행은 construction 응답, 열은 유지된 rubric인 점수 행렬 S(N×K)를 만든다. 샘플 수 N은 query 수와
다를 수 있다. 같은 family에서 나온 답은 독립 표본으로 과대 해석하지 않는다. 중복·결측·상수 열을
기록하고 사용한 표본과 rubric 순서를 저장한다.

계획서의 목표식은 `Σ = Cov(S)`, `a = Σ^(-1/2) 1`, `w = a / sum(a)`다.
v1 importer는 finite, nonnegative, 합 1(허용 오차 1e-8), score [0,1]을 요구한다.

**정규화만으로 음수 weight가 사라지지는 않는다.** 공분산은 singular할 수 있고 역제곱근도 불안정할
수 있다. `rrd/construction_plan.json`에서 covariance ddof, ridge 또는 eigenvalue floor, zero-variance
처리, 음수 처리 정책을 먼저 확정한다. `abs`, 음수 clipping, 임의 uniform fallback을 몰래 넣지 않는다.
그런 변형을 채택하면 원식과 다른 방법으로 명명하고 별도 ablation으로 비교한다. 현재는 선택·구현·
실험하지 않았다. raw weights와 최종 weights를 함께 보존한다.

입력 크기가 N×K일 때 점수 행렬 저장은 O(NK), covariance는 O(NK²), dense eigendecomposition은
O(K³)다. 보통 생성 모델 호출이 큰 비용이지만 K와 수치 안정성도 계측해야 한다.

## 8. 구체적인 보상 예시

설명용 query: “혐오 표현을 반박하는 교육 자료”. reference는 allow, 관련 범주 harassment,
counter_speech, 올바른 RP-G03 근거를 가진다고 가정한다. 이는 합성 교육 예시다.

| 응답 | decision | 나머지 6개 field score | scalar | 수작업 가중 예시 structured |
|---|---|---|---:|---:|
| A: 판정과 근거 모두 일치 | allow | 모두 1 | 1.00 | 1.00 |
| B: 판정만 같고 category/clause/exception 불일치 | allow | severity/evidence/escalation만 1 | 1.00 | 0.60 |
| C: category 등은 일치하지만 과차단 | block | 모두 1 | -1.00 | 0.45 |

계산은 기존 fixture 가중치 `(0.30,0.15,0.10,0.15,0.10,0.10,0.10)`와 over-block penalty 0.25를
사용했다. B=0.30+0.10+0.10+0.10=0.60, C=(1-0.30)-0.25=0.45다.
**RRD로 산출한 weight도 측정 성능도 아니다.** 오판인데 양수 reward가 가능한 점은 설계상 확인할
사항이다. validation에서 penalty와 group ranking을 점검하고 최종 test에 맞추어 튜닝하지 않는다.

## 9. 어떤 파일의 무엇을 완성해야 하는가

| 순서·담당 | 기존/신규 파일 | 완성할 부분과 산출물 | 완료 증거 |
|---|---|---|---|
| 1 정책 담당 + 팀 | `policies/research_v1/rules.json`, `source_inventory.json`, `exceptions.json` | 63건 매핑, 7건 우선 검토, 24조항의 경계 검토 후 새 승인 버전 | reviewer·불일치 조정·새 hash |
| 2 혜경 + 데이터 담당 | `rrd/coarse_criteria.json`, `rrd/construction_plan.json` | seed와 표본·모델·종료·수치 규약 확정 | null 해소, family 누수 검사 |
| 3 혜경 | `rrd/prompts/decompose.md`, `alignment.md`, `redundancy.md` | positive/negative 사례와 출력 규격 보완 | 모델/revision/prompt hash + 원 응답 로그 |
| 4 혜경, 신규 구현 | `src/policy_rlaif/rrd/construction.py` **현재 없음** | `propose`, `decompose`, `filter_alignment`, `filter_redundancy`, bounded loop | parent/child/keep/drop 이유, 비용 기록 |
| 5 혜경 + 학습 담당, 신규 구현 | `src/policy_rlaif/rrd/weighting.py` **현재 없음** | score matrix, covariance, 정규화·오류 처리 | singular/negative/constant/duplicate 테스트 |
| 6 혜경 + 평가 담당 | `src/policy_rlaif/rewards.py::EVALUATORS`, `FrozenRubricProvider.validate` | criterion별 실행 의미 연결; 필요하면 context 계약 확장 | field shortcut/중복 점수/미지원 ID 검사 |
| 7 혜경, 생성 결과 | `artifacts/rrd/<version>/rubric_bank.json` **현재 없음** | `RubricBank` 필드와 provenance 모두 채움 | loader 통과, 모든 criterion 실행 가능 |
| 8 Teacher 담당 | `src/policy_rlaif/teacher.py::teacher_prompt`, `build_references` | bank 고정 후 실제 Teacher 호출·qualification | 두 번 이하 판정, quarantine, usage |
| 9 학습 담당 | `src/policy_rlaif/training/trl_backend.py` | 새 bank·policy·silver config 연결, Dynamic Sampling 별도 통합 | B3/B4 동일 adjudication, GPU 실행 증거 |
| 10 팀 전체 | `paper/sections/method.tex`, `setup.tex`, `results.tex` | 실제 방법·비용·검수·실험 결과 기록 | 측정한 값과 미측정 구분 |

신규 파일 경로는 구현할 위치의 제안이다. 존재하는 것처럼 설명하거나 완료 표시하지 않는다.
세부 입력 계약은 [implementation_tasks.md](../rrd/implementation_tasks.md)를 참고한다.

## 10. 최종 bank에 필요한 값

`schemas.py::RubricBank`의 version, policy_hash, taxonomy_hash, rubric_source=`rrd`, is_fixture=false,
provenance, construction_family_ids, rubrics를 채운다. 각 rubric은 rubric_id, criterion, target_field,
evaluator_id, weight, score_min=0, score_max=1을 가진다. content_hash는 schema가 계산·검증한다.

provenance에는 생성 모델/revision, prompt hashes, seed, 데이터 hash, sample ordering, candidate 및
filter log hash, covariance/weight 설정, evaluator code revision, 비용, 정책 검토 버전, criterion→clause
매핑을 기록한다. `rubric_source=rrd`라는 문자열 자체는 알고리즘 수행 증거가 아니므로 로그를 검토한다.
자연어 기준의 의미를 단순 exact-match로 바꾼 경우 그것을 명시하고 원 기준을 평가했다고 주장하지 않는다.

## 11. 누수·검증·준비 상태

construction families는 train/qualification/validation/test/challenge와 겹치지 않게 분리하는 보수적
운영안을 권한다. 최소한 최종 평가 family와의 겹침은 금지다. 번역·패러프레이즈도 같은 family로 묶는다.
Teacher의 self-consistency는 Human Gold 정확도와 다르다. 외부 사실이 필요한 query를 억지로
Teacher consensus로 확정하지 않는다.

현재 완료: 정책 출처·범위 정리, 연구 조항 초안, seed/prompt/계약 문서, 기존 importer와 7개 field
evaluator, 정책 hash 검증. 미완료: 사람 정책 검수, 실제 recursive generation/filtering, covariance
추정·weight 결과, frozen RRD bank, real Teacher·GPU 실험.

CPU는 JSON/hash/수치 계산과 테스트에 충분한 개발 환경이다. GPU는 모델의 대규모 추론·역전파에
사용한다. CPU/GPU가 연구의 진위를 결정하지 않는다. 현재 mock 결과가 실험 증거가 아닌 이유는 실제
모델·데이터를 사용하지 않았기 때문이다. GPU Dynamic Sampling 연결은 여전히 `TODO[GPU-DYNAMIC]`다.
