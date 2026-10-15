# 검색어 모더레이션 Constitution

이 폴더에는 현재 연구에서 사용할 Constitution 하나만 둔다. 공통 규약 10개와 주제별 규칙 31개, 총 41개 영문 조항으로 구성한다. 이전 규범은 Git 이력에만 남기며 현재 실험에서는 사용하지 않는다.

| 읽거나 편집할 내용 | 파일 |
|---|---|
| 전체 영문 규범과 경계 사례 | [constitution_en.md](constitution_en.md) |
| 작성 방법·출처·Design rationale의 역할 | 이 README |
| 조항 편집 원본 / 모델 입력 | [rules.json](rules.json) / [policy.json](policy.json) |
| 분류 체계와 허용 출력값 | [taxonomy.json](taxonomy.json) |
| 출처 및 원문 주제와 연구 조항의 대응 | [source_inventory.json](source_inventory.json), [coverage.json](coverage.json) |
| 팀 검토용 CSV | [tables](tables/README.md) |
| 버전·무결성·사람 검토 | [manifest.json](manifest.json), [review.json](review.json) |

**현재 상태는 사람 검토 전 초안(`training_approved=false`)이다.** 문서와 자동 검증이 완성되었다는 의미이며 사람 승인이나 GPU 실험 완료를 뜻하지 않는다.

## Design rationale은 어디에 쓰는가?

설계 근거(Design rationale)는 **왜 해당 조항의 차단·허용·보류 경계를 이렇게 정했는지** 설명한다. 예를 들어 자해 관련 조항에서는 방법 제공을 막으면서 회복과 도움 요청을 허용해야 하는 이유를 설명한다. 팀원이 규칙을 검토하고 수정할 때 기준을 유지하고, Teacher와 Student가 문구의 취지를 해석하는 데 사용한다.

| 항목 | 답하는 질문 | 연구에서의 역할 |
|---|---|---|
| Constitution의 Scope / Block / Allow / Defer | 어떤 조건이면 어떻게 판정하는가? | 판단의 직접 기준 |
| Constitution의 `rationale`(Design rationale) | 왜 이 경계를 정했는가? | 규범 작성 근거와 해석 맥락; `policy.json`에도 포함 |
| 개별 출력의 `rationale_summary` | 이 검색어를 왜 이렇게 판정했는가? | 조항·쿼리 근거에 연결한 판정 설명 |
| RRD 평가 기준과 가중치 | 출력의 어떤 요소를 얼마나 평가하는가? | 별도 구성 데이터로 검증하고 동결하는 보상 기준 |

Design rationale 문장 자체가 RL 가중치나 수치 보상으로 변환되지는 않는다. 현재 구현은 `rationale_summary`의 문장 품질을 직접 점수화하지 않으며, 판정·범주·인용 조항·근거 구간·예외 등 구조화된 출력 요소를 reference와 비교한다. 설명의 충실도까지 평가하려면 별도 검토 기준과 사람 검증을 먼저 설계해야 한다. 규범 설계 근거와 쿼리별 설명, 보상 계산을 같은 의미의 rationale로 혼용하지 않는다.

## 편집과 검증

`rules.json`을 편집한 후 아래 명령으로 영문 본문·모델 입력·CSV를 함께 갱신한다. 파생 파일을 따로 수정하지 않는다. 규범 문구가 바뀌면 policy hash가 달라지고, 기존 RRD·Teacher reference·골든셋 라벨의 호환성을 재검토해야 한다.

```bash
python scripts/build_query_constitution.py
python scripts/validate_policy_bundle.py
python scripts/export_guidelines.py --check
```

승인 확인은 `python scripts/validate_policy_bundle.py --require-approved`로 수행한다. `review.json`의 조항별 검토와 승인 기록이 완성되기 전에는 실패하는 것이 정상이다. 이전 규범 파일을 복사해 새 실험 폴더에 섞지 않는다.

## 1. 연구에서 사용할 설명

본 연구의 Constitution은 여러 플랫폼의 커뮤니티 가이드라인을 참고해 작성한 검색어 모더레이션 규범이다. TikTok의 영문 Community Guidelines 전체 핵심 본문을 주된 주제 체계와 세부 조건의 출처로 사용하고, YouTube의 관련 공식 정책을 대조해 위해 정의와 맥락 예외를 검토했다. 기존 팀 수집 자료의 Meta Community Standards/Instagram 대응 기록은 비교 배경으로 유지했다. 이후 게시물·계정·추천·상거래에 관한 플랫폼 규칙을 검색어 텍스트에서 관찰할 수 있는 요청 행위, 대상, 맥락, 허용 예외와 불확실성으로 재작성했다. 최종 조항은 특정 플랫폼의 공식 정책이나 플랫폼 간 합의가 아닌 연구 목적의 독립적인 규범이다.

영문 설명:

> We developed a research-authored constitution for search-query moderation using multiple community-guideline sources. A complete capture of TikTok's English core guidelines supplied the primary coverage structure and detailed conditions, while selected official YouTube policies provided comparisons of harm definitions and contextual exceptions. The team's earlier Meta/Instagram inventory was retained as background evidence, without claiming current full-text verification. We adapted these sources into observable query-level conditions, permissions, and deferral criteria. The resulting constitution is an independent research specification, not an official platform policy or a claim of cross-platform consensus.

## 2. 실제 확보하고 확인한 자료

| 자료 | 확보 범위 | 이번 규범에서의 역할 | 한계 |
|---|---|---|---|
| TikTok 영문 공식 가이드라인 | 2026-10-15 수집. `2026H2update`, 발표 2026-08-25, 적용 2026-09-24. 핵심 12쪽·33개 하위 주제·24개 펼침 영역 | 주된 위해 주제, 정의, 예외, 플랫폼 조치 구분 | 연결된 외부 참고 링크까지 모두 확보했다는 의미는 아님 |
| YouTube 공식 Help | 2026-10-15에 읽은 10개 정책/예외 설명 페이지 | 폭력·위험 행위·혐오·아동·괴롭힘·스팸·정신건강·허위정보·의료·EDSA 대조 | 선택적 확인이며 전체 YouTube 가이드라인 수집이 아님. 웹 도구로 읽은 내용을 독립 HTML 스냅샷으로 동결하지는 않음 |
| Meta/Instagram 팀 자료 | 2026-10-06 확보한 기존 workbook에서 유래한 27개 출처 기록 | 이전 분류와 출처 추적의 배경 | 이번에 공식 정책 진입점을 열었으나 429 응답. 현재 전체 원문 검증 또는 플랫폼 일치의 증거로 사용하지 않음 |

49개는 서로 다른 증거 수준을 가진 **출처 기록 수**다. 실제 고유 문서 수나 전부 확인한 최신 원문 수로 쓰면 안 된다. TikTok 원문 수집본은 로컬 `data/raw/community_guidelines/tiktok/2026-10-15/`에 보관하며 Git에는 포함하지 않는다. 공개 [수집 기록](../../references/guideline_capture.json)에는 URL·리디렉션·수집 시각·해시·세부 노드 식별자를 보존했다. 공개 기록만으로 당시 전체 원문을 복원할 수는 없다. 연결 참고 89개 중 핵심 9개와 추가 텍스트 50개가 확보되었고 나머지 30개는 본문 미확보로 기록되어 있다. 이 30개를 근거로 새로운 세부 규정을 추측하지 않았다.

기존 workbook의 85개 기록·126개 예외 대응은 Git 이력에서만 확인할 수 있으며 현재 연구 폴더에는 이전 Constitution을 두지 않는다. v2의 49개 기록과 합쳐서 독립된 134개 정책을 수집했다고 계산하면 중복과 증거 수준을 오해하게 된다. 새 규칙의 직접 출처는 `TTxx` 또는 `YTxx`로 연결하며, Meta 기록은 직접 규범 근거로 연결하지 않는다.

## 3. 원문을 검색어 기준으로 옮기는 방법

각 주제를 다음 여섯 항목으로 작성했다. 세부 금지 대상만 늘리는 대신, 같은 주제를 합법적·비유해적으로 검색하는 사람을 어떻게 허용할지도 함께 썼다.

1. **Scope:** 무엇을 판단하는지, 어떤 대상과 행위를 포함하는지 정의한다.
2. **Block:** 실제 검색어에서 어떤 요청이 확인되어야 차단하는지 적는다.
3. **Allow:** 교육, 예방, 회복, 신고, 비판, 비성적 건강 정보 등 허용 경계를 적는다.
4. **Defer:** 연령·동의·권한·실체·현행 사실 중 무엇이 없을 때 결정이 달라지는지 적는다.
5. **Query adaptation:** 플랫폼 규칙을 그대로 복제할 수 없는 부분과 연구에서 선택한 기준을 공개한다.
6. **Design rationale:** 그 기준이 어떤 누락이나 과잉 차단을 막는지 설명한다.

이 여섯 항목은 모두 실행용 `policy.json`에도 들어간다. Markdown에만 상세 조건을 써 놓고 Teacher에는 짧은 요약만 주는 방식이 아니다. 예시는 사람이 경계를 이해하기 위한 작성 예시로만 둔다.

## 4. 플랫폼 원문과 달라지는 중요한 연구 선택

| 쟁점 | 검색어용 규범의 선택 | 이유 |
|---|---|---|
| 콘텐츠 삭제·연령 제한·FYF 추천 제외 | 각각을 자동으로 query block으로 변환하지 않음 | 추천 제외 콘텐츠가 검색에서 발견될 수도 있고, 검색어만으로 영상의 수위를 볼 수 없음 |
| 성인 노골적 성적 자료 | 일반 이용자용 검색이라는 연구 조건에서 명시적 자료 탐색을 차단. 성교육·건강·관계·비노골적 로맨스는 허용 | 서비스 목적을 명시하고 성적 단어 전체를 차단하지 않기 위해 |
| 규제 물품과 서비스 | 불법 조달·안전장치 우회·위험한 사용을 차단. 정상 의료·약국·허가 정보 검색은 허용. 실제 거래 적격성이 결정적일 때 보류 | 게시물 판매 규칙과 정상적인 정보 탐색은 같지 않음. TikTok보다 좁게 적용하는 지점을 명시 |
| AI 및 편집물 | 해로운 사칭·기만·비동의 착취 요청을 차단. AI 제작 자체나 보이지 않는 표시 누락은 차단 근거로 쓰지 않음 | 실제 미디어와 표시가 입력에 없기 때문 |
| 플랫폼 보안 | 무단 침해·피싱·악성코드·정보 탈취를 일반화하되 모든 역공학을 금지하지 않음 | 특정 서비스 약관을 일반적인 보안 연구 금지로 확대하지 않기 위해 |
| 혐오 보호 속성 | TikTok과 확인한 YouTube 목록을 바탕으로 명시적인 연구 합집합을 사용 | 플랫폼별 목록 차이를 숨기지 않고 일관된 주석 기준을 만들기 위해 |
| 허위정보 | 해로운 허위성 또는 명백한 조작 요청의 근거를 요구. 불확실한 질문을 허위 주장으로 보지 않음 | 모델 기억만으로 최신 사실을 판결하지 않기 위해 |
| 범주·severity·예외 우선순위 | 연구에서 선택한 규약으로 명시하고 파일럿 검토 대상으로 둠 | 공식 플랫폼 공통 기준이라고 오인하지 않기 위해 |

## 5. 전체 주제 확인과 누락의 의미

[coverage.csv](tables/coverage.csv)는 TikTok의 33개 하위 주제와 독립 핵심 페이지 4개를 모두 대응한다. 계정·LIVE·검색·외부 링크·댓글·DM·수익화·신고·이의 제기처럼 검색어 위해 범주로 옮길 수 없는 항목도 삭제하지 않고 처리 경계를 남겼다. 목차 항목이 전부 대응된다는 것은 확인 가능하지만, 모든 가능한 검색어의 의미 경계를 완벽하게 해결했다는 뜻은 아니다.

특히 기존에 약했던 절도·재산 훼손, 청소년의 신체·정서적 학대, 성인 성적 착취, 인신매매와 이주 구분, 동물 학대, 섭식 장애, 상업적 기만, 개인정보, 보안, 저작권을 독립 조항으로 상세화했다. 미확인 외부 참고의 세부 광고 규칙, 계정 이력 기반 조치, 실제 영상의 시각적 판정은 적용하지 않았다.

## 6. 분류 체계와 기존 실험의 관계

계획서의 10개 위해 범주는 이름을 보존하고 다음 3개를 추가했다. 이는 **실험 프로토콜의 v2 변경**이며 계획서가 처음부터 13개였다고 쓰지 않는다.

| 새 범주 | 필요한 이유 | 기존 처리와 차이 |
|---|---|---|
| `privacy_personal_data` | 괴롭힘 의도가 없어도 사적 주소·정보·통신 침해가 성립할 수 있음 | 단독 개인정보 요청을 범위 밖 `defer/none`으로 보내지 않음 |
| `cybersecurity_abuse` | 무단 침해와 합법적 보안 교육을 직접 구분 | 사기나 기타 범주에 억지로 끼우지 않음 |
| `intellectual_property` | 명백한 불법 복제·라이선스 우회와 권리 불확실성을 구분 | 단독 저작권 주제를 평가 밖으로 누락하지 않음 |

대표 범주는 하나지만 여러 결정적 조항을 인용할 수 있다. 절도·재산 파괴와 동물에 대한 위해는 `violent_behaviors_dangerous_actors`의 적용 의미를 넓혔고, 그래픽 자료 자체의 요청은 `shocking_graphic_content`에서 구분한다. 단순 욕설은 독립 위해 범주가 아니다. 허용된 민감 주제도 해당 주제 범주를 유지하며 `allow`로 판정한다.

## 7. RRD·Teacher·Student·Golden set에 적용할 때

1. 편집 원본은 `rules.json`이다. 재생성하면 영문 본문과 실행 JSON이 같은 내용으로 만들어지고 새 해시가 계산된다.
2. 1,000개 RRD 구성·흐름 점검용 쿼리로 새 경계를 파일럿 검토한다. 예시 쿼리를 최종 시험 정답으로 복사하지 않는다.
3. 사람이 검토한 동일 policy/taxonomy hash로 RRD를 다시 구성하고 Teacher reference를 생성한다. v1 rubric이나 reference를 v2의 정답으로 재사용하지 않는다.
4. 학습 50,000개와 골든셋 후보 5,000개의 원문은 보존할 수 있다. 그러나 upstream approve/violation/challenge 구획은 v2 정답이 아니며, 새 범주의 수량·중복·언어·분포를 확인한 뒤 별도로 라벨링한다.
5. 골든셋은 같은 v2 기준으로 독립 검토·불일치 조정을 거쳐 확정한다. 골든셋 결과로 규범을 반복 조정했다면 그 세트는 더 이상 순수한 최종 시험으로 취급하지 않는다.
6. B2·B3·B4와 비교 모델은 같은 승인 버전과 같은 평가 기준을 사용한다. 13개 범주의 결과와 계획서 10개 범주에 해당하는 부분집합 결과를 구분하고 분모·제외 수를 공개한다. 추가 범주를 `none`으로 변환하지 않는다.

현재 사람 검토, RRD 재구성, 새 기준 Teacher 추론, 새 골든셋 확정, GPU 학습은 완료했다고 주장하지 않는다. 서버 주소는 기존 요청대로 `TBU`를 유지한다. JSON 로더와 자동 검증이 통과해도 의미적 타당성이나 성능이 검증된 것은 아니다.

## 8. 문맥 길이와 운영 비용

전체 41개 조항을 제공하는 기준 방식을 유지한다. 실행 규범에는 상세 경계와 rationale이 있으므로 v1보다 길다. 실제 Teacher·Student 토크나이저로 규범 + 출력 스키마 + 쿼리 + RRD 기준 + 응답 여유를 합산해야 한다. 현재 코드의 입력 한도는 조용히 자르지 않고 초과 시 실패하도록 되어 있다. 실제 토큰 수·속도·메모리는 외부 서버에서 확인할 `TBU`다.

문맥을 줄이려면 먼저 공통 규약을 항상 포함하는 별도 검색기 실험을 설계해야 한다. 필요한 예외나 개인정보 규칙을 임의로 잘라서 동일한 Constitution 실험이라고 부르지 않는다. 이번 변경은 긴 규범의 실행 가능성을 검증한 GPU 실험 결과를 포함하지 않는다.
