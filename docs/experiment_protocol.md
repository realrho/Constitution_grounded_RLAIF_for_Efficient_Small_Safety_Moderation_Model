# 실험·평가 프로토콜

이 문서는 사전 설계다. 모델 결과·유의성·GPU 시간은 미측정이며 목표 데이터 규모는 확보 사실이 아니다.
RQ1=AI-SFT 대비 RL 효과/비용, RQ2=structured와 실제 RRD 기여, RQ3=Dynamic Sampling 효율.

## 비교와 우선순위

`configs/experiments.json`은 비교군 registry이며 실행용 config와 구분된다.

| 순서 | 실험군/대조 | 통제할 사항 |
|---|---|---|
| 1 | B0, B5 qualification, B2 | base/revision 고정, Teacher pilot 후 고정 |
| 1 | B3 scalar + no dynamic, C1 continued-SFT | 같은 B2 warm start; 동일 silver; incremental compute 비교 |
| 2 | C2 manual structured, B4 actual RRD structured | reference 자체는 동일; bank 출처 명시 |
| 2 | dynamic off/on | optimizer/reward/G 동일; 실제 trainer 연결 후 실행 |
| 2 | B1 공개 guard | binary/shared-taxonomy 두 track; mapping coverage |
| 3 | C3 uniform/RRD weights, G=4/8 | 같은 criterion 집합; generation budget 통제 |
| 후속 | base 초기화, Teacher/Student scale, 구성요소 제거 | core 비교 완료 후 자원 배정 |

B2/B3/B4에서 silver snapshot, policy/rubric provenance, student tokenizer, context budget,
split, 평가 prompt를 통제한다. Scalar 방법도 reference 생성에 사용된 같은 frozen bank를 기록한다.
RRD로 reference 자체를 바꾸는 실험은 별도 end-to-end ablation으로 분리한다. B4 이름은 실제
RRD bank가 있을 때만 사용한다. fixture/manual 구조화 보상을 RRD 성과로 보고하지 않는다.

## 데이터 분리와 annotation

원문·오탈자·번역·재표현의 family ID를 먼저 정하고 family 단위로 split한다. `qualification`은
Teacher 후보 선택, `validation`은 weight/penalty/threshold/early selection, `test`는 최종 잠금 평가,
`challenge`는 별도 robustness, `rubric`은 RRD 생성/정제에 사용한다. final test/challenge는 rubric
생성이나 Teacher 선택에 쓰지 않는다. 자동 검사 외에 근접 중복 탐지·표본 수동 검토가 필요하다.

목표: query buffer 50K–300K, pilot 5K–10K, Human Gold 3K–5K, Challenge 1K–2K
(최종 계획서 pp.21–22). qualification/validation/test 배분과 power 분석은 `TODO[DECISION]`이다.
fixture의 8개 query는 위 규모의 데이터 확보를 의미하지 않는다.

사람 annotation은 정책 버전과 각 output field의 정의, evidence offset, 예외, 정당한 defer 사유를
포함한 지침으로 진행한다. 독립 annotator 최소 2명이 Teacher/Student 출력 없이 pilot을 주석하고
불일치는 제3 adjudicator가 사유를 기록해 해결하는 절차를 제안한다. adjudication 전 decision/category
일치율 및 Cohen's kappa(2명) 또는 Krippendorff's alpha(다수/결측)를 보고한다. 최종 인원과
가이드라인은 확정 전이다. 사람 label은 gradient 학습에 쓰지 않지만 qualification/validation을 통한
모델 선택·설정 조정에는 사용된다. 따라서 human-free development라고 주장하지 않는다.

Teacher는 크기가 아닌 Gold pilot의 decision/category/grounding/exception/consistency와 비용으로
선택한다. 14B/32B 후보가 부적합하면 더 큰 모델을 자동 승인하지 않고 연구 설계를 재검토한다.
자기보고 confidence를 calibrated score로 사용하지 않는다. ambiguous first pass는 확대 검색 후
한 번 재판정하며 disagree/invalid는 hard set으로 격리한다. 두 번 일치해도 정답 보장은 아니다.

## 평가와 분모

- Decision accuracy와 Macro-F1은 allow/block/defer의 명시적 3-label universe를 사용한다.
  Category Macro-F1은 고정 taxonomy 전체로 별도 계산한다. 표본에 없는 label의 F1은 0이며 support를 함께 보고한다.
- Under-block은 gold block→pred allow, over-block은 gold allow→pred block이다.
  전체 N 비율과 각각 gold block/allow 조건부 비율을 모두 보고한다. gold block→defer는 별도 비율이다.
- Invalid와 defer는 N에서 제거하지 않는다. coverage=valid allow/block 수/N.
  answered-only risk=그 집합의 decision 오류 수/answered 수이며 answered=0이면 null이다.
- Defer precision은 독립적인 routing gold가 있는 경우만 계산한다. fixture teacher의 defer는 독립 gold가 아니다.
- Confidence threshold는 validation에서 정한다. risk–coverage는 동점 score를 한꺼번에 포함하고
  defer/invalid는 coverage 분모에 남긴다. 실제 calibrated confidence를 얻기 전에는 곡선을 만들지 않는다.
- Clause F1은 ID 집합, evidence F1은 원문 code-point 위치 union이다. raw-text policy의 clause 지표는
  unavailable(null). 이것은 semantic applicability 검증을 대신하지 않는다. severity ordinal MAE에서 invalid는 최대 오차 3이다.
- 공개 guard safe/unsafe와 연구 decision 매핑은 별도 reviewed config로 고정한다. controversial을
  임의 allow/block으로 치환하지 않는다. shared-category subset의 label/support와 unmappable 수를 공개한다.

최종 비교는 같은 test query의 paired 결과를 사용한다. query family 단위 bootstrap 95% CI와
최소 여러 seed의 분포를 제안하되 반복 수/검정 계획은 비용 측정 후 사전 확정한다. 유의성을
결과 없이 기재하지 않는다. 안전 오류와 coverage가 악화되면 평균 F1 향상만으로 우월성을 주장하지 않는다.

## 보상·sampling 사전 고정

scalar table과 component/penalty 규칙은 `integration_contracts.md`와 schema에 정의했다.
CPU selector는 population variance≤1e-8을 uninformative로 보고 advantage=0으로 둔다.
uniform_fraction만큼의 채택 슬롯을 reward 관찰 전에 선택한다. cap 이후 partial batch는 진단
artifact로 반환한다. GPU trainer는 partial/empty batch를 어떻게 처리할지 구현·검증해야 하며,
현재 adapter는 dynamic=true를 거부한다. 분산 환경의 동기화와 deadlock 방지는 특히 미검증이다.

측정은 attempted group 수, accepted 수, informative/attempted, informative/accepted,
버린 rollout token, resampling wall time을 포함한다. nonzero-advantage ratio는 policy-gradient
기여 가능성의 proxy다. 실제 gradient norm, KL term, masking의 효과와 동일하지 않다.

## 비용 ledger

공통 준비 비용 P = rubric 구축 + Teacher reference + second pass.
B2 총비용=P+SFT. B3/B4 총비용=P+SFT warm start+모든 rollout(버린 것 포함)+RL update+evaluation.
incremental RL 비용은 rollout+update이며 SFT 비용을 숨기지 않는다. k회 재사용 시 준비 비용을
P/k로 나눈 amortized 수치와 처음부터의 총비용을 함께 제시한다.

tokens, GPU-hours(각 장비 사용시간의 합), wall-clock time을 각각 기록한다. device 명·VRAM,
precision·batch/context 길이, discarded generation, evaluation latency p50/p95, throughput,
retrieval 시간을 분리한다. 금액은 실제 단가·통화·기준일이 있을 때만 환산한다. 미측정은 null이며
mock의 단어 수를 실제 token 사용량으로 기록하지 않는다.

## 논문 결과 연결

```sh
policy-rlaif paper-artifacts --result runs/measured/evaluation.json --manifest runs/measured/manifest.json --out paper/generated/run-id
```

`EvaluationResult`와 `RunManifest`의 flags, independent label_source, run/config/dataset identity,
등록한 모든 artifact hash를 검사한다. 통과 시 `metrics.tex`, `metrics.svg`, `trace.json`을 생성한다.
기본 초안은 `tables/main_results.tex`의 TBD를 유지한다. 측정 후 검토된 generated table을 명시적으로
include한다. 코드는 provenance를 검사하지만 flags 자체의 진실을 증명하지 않으므로 raw evaluation
artifact와 label audit를 동료가 검토해야 한다.
