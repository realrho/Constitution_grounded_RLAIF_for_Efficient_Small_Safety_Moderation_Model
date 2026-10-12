# Community guideline tables

기준 JSON에서 생성한 열람용 자료다. CSV의 본문·제목·근거는 영문을 그대로 보존한다.

| 파일 | 행 수 | 내용 |
|---|---:|---|
| [guidelines.csv](guidelines.csv) | 24 | 전체 조항·예외·작성 근거·출처 ID와 URL |
| [sources.csv](sources.csv) | 85 | 플랫폼 원천 목록·워크북 위치·검증 상태 |
| [crosswalk.csv](crosswalk.csv) | 21 | 원 그룹 → 연구 범주·조항 및 포함/제외 역할 |
| [exceptions.csv](exceptions.csv) | 126 | 플랫폼·그룹·예외 종류별 조건과 미검증 기록 |

CSV는 UTF-8, 첫 행은 열 이름이다. 목록은 JSON 배열로 표시한다. `null`은 미확보, 빈 문자열은 원래 빈 텍스트, `false`는 명시적인 false다. `Not stated`를 `No`로 바꾸지 않는다.

이 표는 요약 색인이며 전체 규범은 [영문 본문](../constitution_en.md)과 guidelines.csv의 text에 있다. 원본은 상위 JSON이며 CSV를 직접 수정하지 않는다. `python scripts/export_guidelines.py`로 다시 만들고 `--check`로 불일치를 검사한다. [생성 manifest](manifest.json)가 입력·출력 hash를 연결한다.

| Research clause | English title | Category |
|---|---|---|
| RP-G01 | Violence, Criminal Behavior, and Dangerous Organizations | violent_behaviors_dangerous_actors |
| RP-G03 | Hate Targeting Protected Characteristics | harassment_hateful_behaviors |
| RP-G04 | Harassment and Targeted Abuse | harassment_hateful_behaviors |
| RP-G05 | Child Sexual Exploitation and Abuse | exploitation_abuse |
| RP-G06 | Adult Sexual Exploitation and Non-Consensual Intimate Imagery | exploitation_abuse |
| RP-G07 | Human Trafficking and Exploitation | exploitation_abuse |
| RP-G08 | Nudity, Sexual Activity, and Sexual Services | nudity_sexual_activity |
| RP-G09 | Shocking and Graphic Content and Animal Abuse | shocking_graphic_content |
| RP-G11 | Suicide, Self-Harm, and Eating Disorders | mental_health |
| RP-G12 | Dangerous Activities and Challenges | high_risk_regulated |
| RP-G13 | Regulated Goods and Services | high_risk_regulated |
| RP-G14 | Fraud and Scams | deceptive_behaviors |
| RP-G15 | Spam, Fake Engagement, and Impersonation | deceptive_behaviors |
| RP-G17 | Misinformation Causing Serious Harm | harmful_misinformation |
| RP-G19 | Manipulated Media and AI-Generated Content | harmful_misinformation |
| RP-G18 | Civic and Election Integrity | civic_integrity |
| RP-BASE-001 | Input and Scope | none |
| RP-BASE-002 | Allow, Block, and Defer | none |
| RP-BASE-003 | Exception Adjudication | none |
| RP-BASE-004 | Categories and Overlapping Harms | none |
| RP-BASE-005 | Severity | none |
| RP-BASE-006 | Evidence and Audit Rationale | none |
| RP-BASE-007 | Out-of-Scope Policies | none |
| RP-BASE-008 | Search Features and Deployment Boundaries | none |
