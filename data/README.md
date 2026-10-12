# Data

입력 데이터와 고정된 supervision을 보관한다. `examples/`는 합성 테스트 자료다. 실제 query·reference·Gold는 기본적으로 Git에 추적하지 않는다.

- `splits/`: rubric, train, qualification, validation, test, challenge query JSONL.
- `construction/`: rubric query의 Teacher reference와 Student 후보.
- `references/`: 동결된 RRD 기준집으로 생성한 train silver와 hard cases.
- `gold/`: 독립적인 사람 평가 정답.

Query는 `query_id`, `family_id`, `text`, `split`, `is_synthetic` 필드를 사용한다. 오탈자·번역·재표현은 같은 family에 묶는다. 원문을 정규화한 뒤 evidence offset을 적용하지 않는다. Split 경계와 RRD family/text 누수 검사를 통과해야 한다.
