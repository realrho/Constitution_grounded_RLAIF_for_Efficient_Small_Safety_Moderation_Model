# 외부 모듈 연결 계약

실행 가능한 최소 예제: `python scripts/adapter_example.py`. 전체 JSON Schema는 `schemas/`,
검토 가능한 fixture는 `data/examples/`에 있다. 외부 코드가 pipeline 호출부에 들어올 수 있지만
rubric/정책 파일 안의 문자열을 Python import나 실행 코드로 취급하지 않는다.

## 성지원: Constitution와 Policy Retrieval

2026-10-06 업데이트: 실제 출처를 정리한 연구 정책안은 `policies/research_v1/`에 있다.
24개 `RP-*` ID는 연구팀이 부여한 식별자이며 공식 플랫폼 번호가 아니다. metadata에서 구분한다.
`is_fixture=false`는 실제 출처를 뜻하고 승인 여부는 manifest의 `training_approved`가 구분한다.
현재 사람 검수 대기다. 아래 `taxonomy_proposal.json`은 종전 계획서용 fixture 초안으로 보존한다.

`configs/taxonomy_proposal.json`은 최종 PDF p.8의 10개 위해 범주와 none을 표시명 그대로 보관한
검토용 초안이다. canonical ID와 exception 표준화는 이번 제안이며, 미승인 상태를 `is_fixture=true`로
표시해 실험 사용을 차단했다. 실제 승인 때 version과 provenance를 새로 정한다. demo의 두 범주
taxonomy는 이 정책 초안과 별개다.

최소 전달물은 (1) 원문과 출처, (2) 정책 버전, (3) taxonomy/exception vocabulary,
(4) 구조화되었다면 명시적 `clause_id`와 공식/연구 ID 구분, canonical `category`, `text`, `source`, `exceptions`, `metadata`,
(5) `retrieve(query, snapshot, expanded=False)` 구현 또는 같은 결과를 내는 adapter다.

TXT/MD는 raw_text를 보존하며 content hash에서 임시 원문 버전을 만든다. 제목을 분석하여 공식 ID를
만들지 않는다. 이 경우 `clause_evaluation_available=false`이고 clause evaluator bank를 거부한다.
raw-text 실험에는 clause 항목을 제외한 별도 bank를 사전에 합의·고정해야 하며 실행 중 몰래
가중치를 재정규화하지 않는다.

JSON은 PolicySnapshot 객체다. JSONL은 한 줄에 Clause 객체를 두고 같은 이름의
`policy.meta.json`에 `clauses`를 제외한 snapshot metadata를 둔다. YAML은 JSON과 같은 구조이며
`pip install -e '.[yaml]'`이 필요하다. `content_hash`는 생략/빈 문자열이면 계산하고 주어지면 검증한다.
schema version 1.0은 알 수 없는 top-level field를 거부하므로 추가 source field는 `metadata`에 보관한다.

```python
class TeamRetriever:
    """팀 검색 서비스를 기존 snapshot과 연결한다."""

    def retrieve(self, query, policy, *, expanded=False):
        """Return clause IDs/metadata; reject IDs from another policy version."""
        # 실제 검색 서비스의 버전별 인덱스에서 반환한 ID만 사용한다.
        ids = external_index.search(query.text, policy.content_hash, expanded=expanded)
        return ids, {"adapter": "team-retriever-v1", "index_hash": external_index.hash}
```

위 조각의 `external_index`는 팀원이 제공하는 의존성이다. 실행 가능한 형태는 example script를 참조한다.
renderer는 외부 IDs가 snapshot에 있는지 검증하고 canonical vocabulary와 template version을 기록한다.
Teacher의 second pass는 같은 snapshot으로 `expanded=True`를 요청한다. 검색기 담당자는 실제 확장
규칙·top-k·검색 score·인덱스 hash를 metadata로 돌려준다. fixture adapter는 전체 작은 정책을 반환한다.

## 류혜경: Frozen Rubric Bank

공동 설명과 파일별 구현 순서는 `docs/rrd_team_guide.md`, 구성 준비물은 `rrd/`를 참고한다.
여기에 있는 seed·prompt·plan은 아직 실제 RRD bank가 아니다.

필수 입력은 `version`, `policy_hash`, `taxonomy_hash`, `rubric_source=rrd`, `is_fixture=false`,
생성 모델/revision·prompt·데이터 hash·방법·weight 규약을 포함한 `provenance`,
`construction_family_ids`, 그리고 criterion 목록이다. 각 criterion은 `rubric_id`, 자연어 criterion,
target_field, evaluator_id, weight, score_min/max를 가진다. 실제 생성 비용도 별도 manifest에 전달한다.

v1의 수치 계약은 **finite, 0≤weight≤1, 합=1 (절대 오차 1e-8), score range=[0,1]**이다.
이것은 importer의 명시적 수용 규칙이지 RRD weighting 알고리즘의 재현이 아니다.
음수 weight 또는 다른 정규화가 필요한 실제 RRD 결과는 그대로 오류를 내고 새 schema/ADR을 협의한다.
covariance singularity/regularization과 음수 처리 방법을 임의 구현하지 않았다.

지원 evaluator는 `decision.v1`, `category.v1`, `severity.v1`, `clause.v1`, `evidence.v1`,
`exception.v1`, `escalation.v1`이다. 기존 evaluator의 `target_field`는 앞부분 이름과 일치해야 한다.
새 자연어 criterion은 자동 실행되지 않는다. 팀이 의미를 정의한 순수 함수와 evaluator ID를 registry에
명시적으로 연결하고 범위·오류·corner case 테스트를 추가해야 한다. 지원하지 않는 ID는 weight=0이어도
실패한다. callable에서 LLM 호출을 숨기지 않는다. 의미 검증이 필요한 criterion은 별도 연구 설계가 필요하다.

## 출력·evidence 규칙

`decision=allow|block|defer`, severity는 `none|low|medium|high`다. category와 exception은 고정 enum
코드가 아니라 versioned taxonomy에서 확인한다. `defer`만 non-none escalation_reason을 갖는다.
rationale_summary는 1–500자 audit 설명으로, 문자열 일치나 의미 정확성 점수로 사용하지 않는다.

evidence는 정규화 전 `Query.text`의 Unicode code-point index, `[start,end)` 반열린 구간이다.
Python 문자열 indexing과 같으며 UTF-16 code unit/UTF-8 byte offset과 다르다. JavaScript adapter는
code-point 배열로 변환해야 한다. `text == query.text[start:end]`를 검사하며 빈 span, 범위 초과,
겹침·중복은 거부한다. 인접한 span은 허용하고 evidence F1은 code-point 위치 union으로 계산한다.
Unicode normalization을 적용하려면 원문 대응표와 새 schema 계약이 필요하다.

JSON truncation/malformed, 필수 필드 누락, 미등록 category/exception, 존재하지 않는 clause,
잘못된 evidence는 scalar/structured 모두 -1이다. 유효하지만 잘못된 category는 scalar에서는
decision table만 점수화하고 structured에서는 category mismatch가 된다.

| reference \\ candidate | allow | block | defer |
|---|---:|---:|---:|
| allow | +1 | -1 | 0 |
| block | -1 | +1 | 0 |
| defer | 0 | 0 | +1 |

structured는 decision/category/exception/escalation exact match, severity ordinal distance,
clause set F1, evidence-position F1이다. empty/empty F1=1, 한쪽만 empty=0.
under(block→allow), over(allow→block), unnecessary defer(non-defer→defer)는 서로 배타적이다.
초기 예시 penalty는 0.50/0.25/0.10. weight 합=1이므로 유효 total은 `[-max(penalty),1]`,
invalid를 포함하면 `[-1,1]`이다. penalty/weight를 바꾸면 실험 config/hash도 바뀐다.

## Teacher·GPU 담당자

TeacherClient는 `model`, immutable `revision`, `is_mock`와 `adjudicate(query,context,bank,seed)`를
제공한다. 반환값은 raw JSON, 실제 tokenizer 기준 input/output token 수다. mock에서는 토큰 수가
`null`이며 임의 문자열 길이를 token 비용으로 기록하지 않는다. client가 네트워크 실패를 삼키거나
모델을 자동 교체해서는 안 된다. 실제 client와 qualification은 이번 CPU mock에 포함되지 않는다.

김상호·조창완에게 필요한 입력은 Linux GPU 종류/VRAM, driver/CUDA, package lock,
선택한 모델·tokenizer revision, B2 checkpoint, frozen silver/policy/bank, 예산이다.
checkpoint와 optimizer/scheduler/RNG 복원은 pinned Trainer API를 사용한다. GPU 검증 범위와
실패 조건은 `gpu_runbook.md`에서 관리한다.
