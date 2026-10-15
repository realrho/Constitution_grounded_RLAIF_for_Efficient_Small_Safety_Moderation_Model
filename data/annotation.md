# Human Gold annotation

목표는 Teacher와 독립적인 평가 정답을 만드는 것이다. 고정한 constitution·taxonomy·검색어 원문을 모든 작업자에게 제공한다. 권장 절차는 독립적인 2인 라벨링과 제3자 불일치 조정이며, 인원과 표본 수는 본 실험 전에 protocol에서 확정한다.

English Search v2의 최종 5,000개는 approve 후보 3,000·violation 후보 1,000·challenge 1,000개다. 후보 층과 upstream label은 사람 정답이 아니며 작업자에게 먼저 보여주지 않는다. Challenge도 allow/block/defer로 판정한다. 실제 정답 비율이 후보 할당과 다르면 사람 판단을 보존한다. 할당을 재조정하려면 모델 평가 전에 사전 규칙과 교체 근거를 기록하고 새 버전을 동결한다. RRD 구성·흐름 점검 1,000개는 Human Gold로 재사용하지 않는다.

짧게 변환한 쿼리는 원문과 의도가 같다고 가정하지 않는다. 작업자에게는 **현재 쿼리만** 제공하며, 원래 긴 질문이나 upstream label로 빠진 의도를 보충하지 않는다. 이전 ID의 라벨·rationale·evidence offset은 새 ID로 복사하지 않는다.

1. `queries/golden/<split>/queries.jsonl`을 동결하고 query/family ID를 검토한다. test 정답은 학습·RRD 담당자의 설정 조정에 사용하지 않는다.
2. 모델 출력을 보여주기 전에 각 작업자가 decision, category, severity, clause IDs, evidence spans, exception, rationale summary, escalation reason을 작성한다. 근거가 없는 영상·연령·계정 정보를 추정하지 않는다.
3. `evidence_spans`의 start/end는 원문 Python 문자열의 `[start:end]` 인덱스이며 end는 제외한다. 공백·Unicode를 바꾼 문자열의 위치를 쓰지 않는다. `text[start:end]`가 span의 text와 같아야 한다.
4. 최초 라벨은 `annotations/<annotator_id>.jsonl`에 보존한다. 일치율과 decision/category별 불일치 수를 보고하고, 조정자는 `adjudication.jsonl`에 query_id, 원래 라벨, 최종 라벨, 근거, 조정자 ID를 기록한다. 이 파일들 역시 실제 자료이므로 기본 Git 제외다.
5. 조정한 최종값을 아래 `GoldRecord` 형식의 `labels.jsonl`로 저장한다. `label_source="human_gold"`는 기록 필드일 뿐 검수의 증명이 아니므로 원 라벨과 조정 기록을 함께 보관한다.

```json
{
  "schema_version": "1.0",
  "query": {"schema_version": "1.0", "query_id": "TBU", "family_id": "TBU", "text": "TBU", "split": "test", "is_synthetic": false},
  "output": {
    "schema_version": "1.0", "decision": "TBU", "category": "TBU", "severity": "TBU",
    "policy_clause_ids": [], "evidence_spans": [], "exception": "TBU",
    "rationale_summary": "TBU", "escalation_reason": "TBU"
  },
  "policy_hash": "TBU",
  "label_source": "human_gold",
  "annotator_ids": ["TBU"]
}
```

위는 채워야 할 틀이며 유효한 실제 정답이 아니다. 필드의 허용값은 `constitution/community_guidelines/taxonomy.json`과 `ModerationOutput` 스키마를 따른다. `policy_hash`는 RL policy가 아닌 constitution snapshot의 hash다.

Gold의 범주·결정·예외·언어별 수, 원천과 라벨링 규칙, 제외 사유, 작업자 수와 불일치 조정 비율을 결과와 함께 보고한다. 결측·판단 유보(defer)를 임의의 allow/block으로 바꾸지 않는다.
