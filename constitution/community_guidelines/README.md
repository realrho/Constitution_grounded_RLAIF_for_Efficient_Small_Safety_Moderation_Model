# Community guidelines

모델 입력은 `research_v1/constitution_en.md`, 실행용 정책은 `policy.json`과 `taxonomy.json`이다. 정책은 source inventory, crosswalk, 예외 기록, 번역 대조와 hash manifest를 함께 관리해 출처와 변환 결정을 추적한다.

이 폴더는 RL의 policy와 구분되는 **constitution**이다. [영문 규범 본문](research_v1/constitution_en.md), [조항 표와 CSV](research_v1/tables/README.md), [검토 기록](research_v1/review.json)을 열어볼 수 있다. `policy.json`과 `policy_hash`라는 직렬화 이름은 기존 reference·rubric의 호환성을 위해 유지한다. 경로 이동으로 규범 문구나 hash를 변경하지 않았다.

## 구성 방법과 이유

| 단계 | 실제 자료 또는 변환 | 연구에서 필요한 이유 | 확인할 파일 |
|---|---|---|---|
| 1. 원천 확보 | 팀이 Drive에 정리한 11-sheet workbook의 85개 기록 확보 | 수집 범위와 원천 버전을 추적 | [manifest](research_v1/manifest.json), [sources.csv](research_v1/tables/sources.csv) |
| 2. 역할 분리 | core harm, exception framework, query scope, extension, excluded operations 구분 | 계정·운영 규칙을 검색어 위해 범주로 섞지 않기 위해 | [source audit](research_v1/source_audit.json) |
| 3. 분류 대응 | 21개 원 그룹을 보존하고 그중 16개 위해 그룹을 계획서의 10개 범주에 대응 | 플랫폼마다 다른 제목을 공통 실험 레이블로 연결 | [crosswalk.csv](research_v1/tables/crosswalk.csv) |
| 4. 예외 보존 | 3개 플랫폼 × 21개 그룹 × 2개 예외 종류의 126개 기록 유지 | EDSA·맥락 예외를 일괄 허용하거나 누락을 금지로 오해하지 않기 위해 | [exceptions.csv](research_v1/tables/exceptions.csv) |
| 5. Query용 규범 작성 | 위해 16개 조항과 공통 판정 규약 8개를 연구자가 작성 | 콘텐츠·계정 정책을 관찰 가능한 검색어 텍스트 판단으로 제한 | [guidelines.csv](research_v1/tables/guidelines.csv)의 text·rationale_en |
| 6. 영문 정리 | 모델 입력과 출처 메타데이터를 영문으로 통일하고 원문 대응 보존 | Teacher·Student 입력 일관성과 번역 추적 | [translations](research_v1/translations_en.json) |
| 7. 동결·검토 | 기준 JSON과 본문 해시 고정, 사람 검토는 대기 | 규범 변경을 성능 차이와 혼동하지 않기 위해 | [review](research_v1/review.json), manifest |

범주 `none`은 10개 위해 범주 외의 sentinel이다. `RP-BASE-*` 공통 조항은 입력 범위·근거 인용·판단 유보 등의 연구 판정 규약으로, 플랫폼의 공식 조항 번호가 아니다. CSV의 source_ids를 sources.csv의 source_id에 연결하면 플랫폼 URL과 원 워크북 위치까지 추적할 수 있다. 출처 연결은 플랫폼 문구가 연구 조항과 동일하다는 뜻이 아니다.

## 수집 범위와 한계

팀이 제공한 `policy_groups.xlsx`의 11개 시트를 2026-10-06에 확보했다. 확보일은 각 플랫폼 원문의 수집일이 아니다. SHA-256은 `e9e03112c4c7f1c983b50ee3d23a466b80fc8f4b2c0c610cfe470fc85a2bcada`이다.

| 출처 | 기록 수 | 연구에서 이용한 특징 |
|---|---:|---|
| YouTube Help Community Guidelines | 22 | 위해별 규칙과 EDSA 예외 |
| Meta Community Standards → Instagram | 27 | 행위·위해 정의와 조건부 예외 |
| TikTok Safety Center 한국어 자료 | 36 | 위해·예외 및 검색 노출 규칙 |

목적 표집이며 세 플랫폼의 합의나 최신 정책 전수조사가 아니다. 85개 항목은 핵심 위해 53, 예외 프레임워크 2, 검색 범위 참고 1, 확장 8, 운영 제외 21개로 구분한다. 기존 Group ID와 주·보조 연결을 보존한다. 16개 위해 그룹을 계획서의 10개 범주에 대응시키고 위해 조항 16개와 공통 판정 규약 8개를 연구용 query policy로 작성했다. `RP-`는 연구 ID이다.

126개 예외 기록에서 Yes, Limited, General only, Not stated, No, N/A를 구별한다. 미수집을 금지·허용으로 바꾸지 않는다. Query 밖의 영상·연령·계정·현재 사실을 가정하지 않는다. Category와 allow/block/defer는 별개이며, 교육 등의 표면적인 단어만으로 유해 요청을 허용하지 않는다.

원 워크북의 그룹 대응은 AI 초안이며 63개 사람 검수 셀은 비어 있었다. 원 HTML, 전체 접근일과 수집 스크립트는 확보하지 못했다. 기존 정제 과정의 설명은 재실행 사실과 구별한다. 원문 검증·매핑·예외 검토와 query pilot 후 승인 버전을 발행해야 한다. 현재 `training_approved=false`이다.

정책 본문은 영문을 기본으로 하고 한국어 원제와 번역을 `translations_en.json`에 보존한다. 상세 수집 방법과 제외 근거는 양 언어 논문의 정책 구성 절에 있다.

```bash
python scripts/validate_policy_bundle.py
python scripts/validate_policy_bundle.py --require-approved
```

두 번째 명령은 승인 전에는 실패하는 것이 정상이다. 새로운 원본 워크북을 적용할 때는 `scripts/build_policy_bundle.py`의 snapshot 확인과 규범 본문·예외 회귀 검사를 거친다.

`review.json`의 각 조항에 원문·번역·범주 대응·예외·query 적용 판단, 검토자·일시·근거를 채운다. 승인 시 검토 파일도 manifest의 hash 목록에 포함하고 승인자와 `approved_frozen` 상태를 기록한다. 검토 파일의 빈칸을 채웠다는 사실만으로 자동 승인하지 않는다.

조항별 다섯 scope 필드는 확인 완료 시 `true`, 문제 발견 시 `false`, 미검토 시 `null`이다. 모두 확인된 조항만 `status="approved"`로 바꾸고 실제 검토자·시각·근거를 기록한다. 전체 승인 후 review의 status를 `approved`, training_approved를 `true`로 설정한다. manifest의 reviewers에는 해당 검토자를 등록한다. 검증기는 누락된 검토나 해시가 없는 승인 선언을 거부하지만, 검토가 실제로 이루어졌는지는 팀의 기록으로 증명해야 한다.

CSV는 기준 JSON에서 생성한 읽기 전용 파생 자료다. 변경 후 `python scripts/export_guidelines.py`, 검증 시 `python scripts/export_guidelines.py --check`를 사용한다. 원문 접근 기록의 공백이나 예외 상태를 CSV 생성 과정에서 보완·추정하지 않는다.
