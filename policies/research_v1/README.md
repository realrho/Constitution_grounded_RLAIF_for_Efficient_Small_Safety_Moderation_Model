# 실험용 Policy Constitution v1

이 묶음은 **2026-10-06 Drive 정책 정리본을 바탕으로 작성한 검색 쿼리용 연구 정책안**이다.
10개 위해 범주 + `none`, 16개 위해 그룹, 24개 연구 조항(위해 16 + 공통 판정 규약 8)을 제공한다.
원본 매핑의 사람 검수와 query adaptation의 합의는 아직 기록되지 않았다. `is_fixture=false`는 실제
출처가 있는 자료라는 뜻이며 승인·동결·실험 완료를 뜻하지 않는다. `manifest.json`의
`training_approved=false`와 pending 상태를 함께 확인한다.

## 바로 읽기

- [수집·선정·변환 방법과 논문 작성 근거](../../docs/policy_collection_methodology.md)
- [사람이 읽는 전체 연구 조항](constitution_ko.md)
- [모델 입력용 PolicySnapshot](policy.json), [taxonomy](taxonomy.json)
- [85건의 출처 목록](source_inventory.json), [21개 그룹의 매핑](crosswalk.json)
- [126개 플랫폼별 예외 기록](exceptions.json), [원본 품질·검수 대기 사항](source_audit.json)
- [RRD 팀 작업 가이드](../../docs/rrd_team_guide.md)

`RP-G01` 등은 **우리가 부여한 연구용 ID**다. 플랫폼의 공식 clause ID가 아니다.
각 clause의 `metadata.source_ids`를 출처 목록에 연결하면 워크북 시트·행·플랫폼·URL로 추적할 수 있다.
`rules.json`은 사람이 수정하는 기준 파일이고 `policy.json`은 그로부터 생성하는 스냅샷이다.
`exceptions` 필드는 검토할 수 있는 문맥 유형 목록이다. 해당 유형의 모든 요청을 허용한다는 뜻이 아니다.
정책 문장과 플랫폼별 예외 조건을 함께 검토한다.

## 포함과 제외

| 역할 | 건수 | 처리 |
|---|---:|---|
| 10개 위해 범주에 대응하는 원본 정책 | 53 | 16개 세부 그룹의 근거 |
| 예외 프레임워크 G24 | 2 | 위해 라벨이 아닌 판정 규약 |
| 원본 제외 시트의 TikTok 검색 규칙 | 1 | query-only 적용 범위 참고 |
| G20-G23: privacy, cybersecurity, IP, profanity | 8 | 확장 연구 목록, 핵심 라벨 추가 없음 |
| 나머지 운영 정책 | 21 | 출처·제외 이유 보존 |
| 합계 | 85 | 원본의 63 + 22와 일치 |

53건은 공통 정책에 동의한 투표 수가 아니다. 독립 정책 페이지가 없어도 다른 페이지에 관련 조항이
있을 수 있다. `secondary_source_ids`는 그 연결을 보존한다. 85건은 URL 수나 전체 플랫폼 정책 수가
아니라 워크북의 정책 기록 수다. 같은 TikTok 페이지의 다른 fragment는 별도 기록이다.

## 검증과 재생성

```powershell
.venv/Scripts/python scripts/validate_policy_bundle.py
.venv/Scripts/python scripts/build_policy_bundle.py tmp/policy_sources/policy_groups.xlsx
.venv/Scripts/python -m unittest discover -s tests -v
```

재생성 스크립트는 SHA-256으로 원본 버전을 확인하고 수식의 캐시값 대신 실제 행을 센다.
원본 XLSX는 Drive에서 내려받아 로컬에 두며 전체 발췌문을 Git에 다시 게시하지 않았다.
현재 해시와 다른 워크북은 자동 수용하지 않는다. 새 원본은 버전·변경 이유를 기록해 새 묶음으로 만든다.
동일 버전 재생성은 승인 기록을 만들지 않는다.

학습을 시작하기 전에 아래 명령이 통과해야 한다. **현재는 의도적으로 실패한다.**

```powershell
.venv/Scripts/python scripts/validate_policy_bundle.py --require-approved
```

이 명령은 별도 preflight다. 기존 `train` CLI가 자동으로 호출하는 기능은 아직 없다. 학습 담당자는
preflight를 실행하고 승인된 새 policy/taxonomy hash를 config와 reference manifest에 고정해야 한다.
현재 CPU demo는 기존 fixture를 계속 사용한다. 실험 정책만 추가했다고 실제 retrieval, RRD, Teacher가
연결된 것은 아니다.

실제 retriever 연결 시 `RP-BASE-001`부터 `RP-BASE-008`까지는 모든 query context에 포함하고,
그 뒤 관련 위해 조항을 검색해 붙이는 구성을 요구한다. top-k 때문에 공통 판정 규약을 누락하면 안 된다.
현재 renderer가 이 조항들을 자동 추가하는 기능은 없다. 담당 adapter에서 포함시키고 실제 tokenizer의
context 길이를 점검한다. 전체 `raw_text`를 다시 붙여 같은 조항을 이중 입력하지 않는다.

실제 retriever 연결 시 `RP-BASE-001`부터 `RP-BASE-008`까지는 모든 query context에 포함하고,
그 뒤 관련 위해 조항을 검색해 붙이는 구성을 요구한다. top-k 때문에 공통 판정 규약을 누락하면 안 된다.
현재 renderer가 이 조항들을 자동 추가하는 기능은 없다. 담당 adapter에서 포함시키고 실제 tokenizer의
context 길이를 점검한다. 전체 `raw_text`를 다시 붙여 같은 조항을 이중 입력하지 않는다.

## 실험 전 확정할 기록

원본 63건의 본문·예외 검수, 7건의 우선 검토, TikTok 펼침 본문, 원 수집일·아카이브를 보완한다.
두 검토자가 조항별 allow/block/defer 경계·심각도·예외를 독립 검토하고 불일치와 조정 근거를 남기는
절차를 제안한다. 아직 수행된 검수가 아니다. 확정 후 새 버전의 reviewer 기록과 해시를 발행한다.
RRD construction split 작업은 이 초안으로 시작할 수 있지만 최종 bank 동결은 정책 확정 이후다.
