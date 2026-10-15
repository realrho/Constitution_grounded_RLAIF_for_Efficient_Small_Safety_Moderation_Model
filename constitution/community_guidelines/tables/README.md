# Constitution reading tables

규칙 JSON에서 자동 생성한다. CSV의 영문 문장과 조건을 생략하지 않는다. 배열은 JSON 표기이며 null은 미확보다. 예시는 사람 정답이 아니다.

| 파일 | 행 수 |
|---|---:|
| [guidelines.csv](guidelines.csv) | 41 |
| [sources.csv](sources.csv) | 49 |
| [coverage.csv](coverage.csv) | 37 |
| [examples.csv](examples.csv) | 87 |

규범 원본은 [rules.json](../rules.json), 읽기 문서는 [constitution_en.md](../constitution_en.md)다. CSV를 직접 편집하지 않는다. `python scripts/export_guidelines.py --check`로 기준 JSON과 비교한다.
