# RRD 파일 연결 예시

전체 설명은 [RRD 파일 작성과 Teacher 및 RL 연결 안내](../../../docs/rrd_file_authoring_guide.md)를 읽는다.
모든 모델용 criterion과 prompt는 영문이며, 이 예시는 사람이 작성한 합성 자료다.
실제 RRD 생성·필터·공분산 추정·Teacher 호출·GPU 학습을 수행한 결과가 아니다.

| 파일 | 역할 |
|---|---|
| [criterion_candidates.json](criterion_candidates.json) | 재귀 분해 단계의 부모·자식 기록 예시. 미구현 의미 evaluator 후보 포함 |
| [rubric_bank.json](rubric_bank.json) | 현재 importer로 읽을 수 있는 7항목 manual fixture bank |
| [query.json](query.json) | 쿼리 ID·family·rubric split·합성 여부 |
| [reference_output.json](reference_output.json) | 사람이 작성한 Teacher 기준 답변 형태의 예시 |
| [student_candidates.jsonl](student_candidates.jsonl) | 네 개의 합성 Student 출력. D는 의도적으로 잘못된 evidence 포함 |
| [reward_config.json](reward_config.json) | 예시의 수작업 가중치 bank와 함께 쓰는 penalty·mock 실행 설정 |
| [expected_scores.json](expected_scores.json) | 손으로 계산한 A=1.00, B=0.60, C=0.35, D=-1.00 |
| [teacher_reference_prompt.txt](teacher_reference_prompt.txt) | 기존 teacher_prompt 함수로 실제 렌더링한 입력문. 모델 호출은 하지 않음 |
| [teacher_student_review_prompt.txt](teacher_student_review_prompt.txt) | Teacher가 Student를 직접 리뷰하는 별도 방식의 미연결 템플릿 |
| [teacher_student_review_output.example.json](teacher_student_review_output.example.json) | 직접 리뷰 응답과 adapter 메타데이터의 예시. 실제 모델 응답이 아님 |

저장소 루트에서 실행한다.

```powershell
.venv/Scripts/python scripts/rrd_file_example.py
```

`runs/rrd-file-example/`에 Teacher 입력문, `is_mock=true`인 reference wrapper,
항목별 보상·penalty·CPU advantage를 저장한다. 모델 다운로드·API 호출·GPU update는 없다.
출력 폴더는 Git에서 제외되며, 원본 예시 파일들은 `rrd/examples/`에서 관리한다.

`rubric_source=manual`, `is_fixture=true`, `training_approved=false`를 그대로 유지한다.
이 파일들을 `artifacts/rrd/`로 옮기거나 이름만 `rrd`로 바꾸어 실제 실험 bank로 사용하지 않는다.
현재 정책·bank 해시를 고정했으므로 정책 변경 시 오류가 나면 새 예시 버전과 기준 답변을 함께 검토한다.
