# RRD 구현 입력·출력 계약

현재 폴더는 구현 준비 자료이며 실제 RRD bank를 포함하지 않는다.

## Construction 모듈 (신규 Python 구현 예정)

`src/policy_rlaif/rrd/construction.py`에 모델 호출을 주입받는 bounded builder를 구현한다.
`propose`는 seed와 construction 응답으로 후보 기준을, `decompose`는 parent ID와 child 기준을,
`filter_alignment`와 `filter_redundancy`는 keep/drop 및 이유를 반환한다.
LLM 실패·invalid JSON은 재시도 횟수를 제한하고 비용을 기록한다. 실패를 빈 성공 목록으로 숨기지 않는다.
모델과 prompt는 고정하고 정렬·seed·호출 순서를 저장한다. 결정론을 모델에 보장한다고 주장하지 않는다.

후보 기록의 필수 키: candidate_id, parent_id(null 가능), depth, criterion, clause_ids,
observable_fields, positive_case, negative_case, proposed_evaluator, rationale.
필터 기록: candidate_id, stage, keep, reason, evidence_family_ids, model_revision,
prompt_hash, input_tokens, output_tokens, latency_ms, error.
누락 usage는 0이 아니라 null로 남긴다. construction family 외 사례는 입력 단계에서 거부한다.

## Weighting 모듈 (신규 Python 구현 예정)

`src/policy_rlaif/rrd/weighting.py`: 입력은 N×K 점수, 행 sample ID, 열 rubric ID와 고정 수치 설정.
출력은 covariance, 고유값 진단, raw weights, final weights, 버전·데이터 hash다.
NaN/Inf, 범위 밖 score, N 부족, constant/duplicate 열, singularity, 음수 weights, 합 0에 대해 명시적으로
성공 또는 오류 규약을 정한다. 함부로 열을 삭제하지 말고 삭제 목록을 bank 순서와 일치시킨다.

`Σ^(-1/2)1` 원식과 regularization/음수 처리 변형을 구분한다. 음수 절댓값이나 clipping을 원 RRD의
동일 재현으로 명명하지 않는다. method label과 ablation이 필요하다. 지금은 구현을 선택하지 않았다.

## Export와 tests (신규 구현 예정)

`src/policy_rlaif/rrd/export.py::export_bank`가 기존 `RubricBank`와 `FrozenRubricProvider.validate`를
통과하는 JSON을 생성하도록 한다. 생성 파일에 Python import 문자열을 넣고 실행하지 않는다.
`tests/test_rrd_construction.py`, `tests/test_rrd_weighting.py`에 예산 종료, ID·lineage, 누수,
filter 이유 보존, 수치 실패, evaluator 불일치를 검증한다. 테스트의 합성 score를 실제 RRD 결과로
저장하지 않는다.

완성 산출물 경로 제안:
`artifacts/rrd/<version>/{rubric_bank.json,construction_manifest.json,candidate_log.jsonl,filter_log.jsonl,score_matrix.json,covariance.json,weights.json}`.
실데이터·응답·로그의 공개 범위는 데이터 담당자가 확인한다. 논문에는 결과 bank와 설정·집계·해시를
공개할 수 있고, 민감한 원 질의는 그대로 공개하지 않는다.

## 승인/연결 순서

정책 승인 버전 → construction 완료 → evaluator 연결 → bank freeze → Teacher reference 생성 →
B2/B3/B4 학습. 학습 직전 `scripts/validate_policy_bundle.py --require-approved`를 실행한다.
현재 정책의 검수 대기는 스키마 오류가 아니다. 사람이 수행하지 않은 승인을 true로 바꾸어 해결하지 않는다.
