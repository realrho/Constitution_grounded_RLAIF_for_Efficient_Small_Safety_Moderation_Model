# Experimental search queries

| 폴더 | Query의 `split` | 사용 목적 | 모델/기준 선택에 사용 |
|---|---|---|---|
| [rl](rl/README.md) | `train` | 공통 Teacher reference, B2 SFT, B3/B4 RL | 학습에만 사용 |
| [rrd](rrd/README.md) | `rubric` | RRD 제안·분해·필터·가중치 추정 | 기준집 구성에만 사용 |
| [golden/qualification](golden/qualification/README.md) | `qualification` | Teacher 자격 검증 | Teacher 확정에만 사용 |
| [golden/validation](golden/validation/README.md) | `validation` | checkpoint·threshold·설정 선택 | 사전 정의한 선택에 사용 |
| [golden/test](golden/test/README.md) | `test` | 최종 비교 실험 | 선택에 사용하지 않음 |
| [golden/challenge](golden/challenge/README.md) | `challenge` | 예외·모호함 등 별도 난도 분석 | 선택에 사용하지 않음 |

각 폴더의 `queries.example.jsonl`을 읽고 실제 자료를 `queries.jsonl`로 저장한다. 예시를 이름만 바꿔 실험에 넣지 않는다. Golden의 `queries.jsonl`은 입력, `labels.jsonl`은 사람이 만든 정답이며 Teacher의 reference와 다르다. `golden`은 폴더 이름이고 스키마의 split 값은 위 표를 따른다.

Query의 필수 필드는 `query_id`, `family_id`, `text`, `split`, `is_synthetic`이다. 실제 연구 자료는 원천·수집 방식·권한·담당을 manifest에 기록한다. `is_synthetic=true`인 공개 예시는 실행 검증용이며 연구 성능으로 집계하지 않는다. 모델 생성 자료를 수집할 때는 생성 모델·프롬프트·검수 여부를 원천 기록에 추가하고 기존 synthetic 평가 제외 규칙을 먼저 검토한다.

번역·오탈자·재표현은 같은 `family_id`를 사용하고 **family 전체를 하나의 split에 배정**한다. 정확한 텍스트 및 Unicode/공백/대소문자를 정리한 중복은 자동 검사한다. 의미가 같은 다른 언어 표현은 사람이 family를 연결해야 한다. 검사할 때만 정규화하고 `text` 자체는 변경하지 않으므로 evidence offset이 유지된다.

범주·allow/block/defer·예외·언어별 목표 수와 분포는 수집 전에 protocol에 확정한다. 사람이 정답을 확인한 뒤 test를 RL/RRD에 재사용하거나 모델 성능에 맞춰 test를 다시 고르지 않는다.
