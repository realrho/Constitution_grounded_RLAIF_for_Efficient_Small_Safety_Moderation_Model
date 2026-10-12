# Policies

모델 입력은 `research_v1/constitution_en.md`, 실행용 정책은 `policy.json`과 `taxonomy.json`이다. 정책은 source inventory, crosswalk, 예외 기록, 번역 대조와 hash manifest를 함께 관리해 출처와 변환 결정을 추적한다.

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
