# Experimental query inputs

영문 입력 56,000개를 세 역할에 배정했다. 원문은 `queries.jsonl`, 한 줄씩 읽는 사본은 `queries.txt`다. 원천 질문을 보존했으며 실제 소셜 미디어 검색 로그라고 주장하지 않는다.

| 폴더 | split | 수량 | 역할 |
|---|---|---:|---|
| [rl](rl/README.md) | `train` | 50,000 | AI-SFT와 RL의 공통 입력 |
| [rrd](rrd/README.md) | `rubric` | 1,000 | RRD 구성 및 실행 흐름 점검 |
| [golden/test](golden/test/README.md) | `test` | 5,000 | approve 후보 3,000 + 위반 후보 1,000 + challenge 사례 1,000 |
| [golden/qualification](golden/qualification/README.md) | `qualification` | 미확보 | Teacher 선정 전용 |
| [golden/validation](golden/validation/README.md) | `validation` | 미확보 | checkpoint·threshold 선택 전용 |

Challenge는 test 내부 유형이며 별도 split으로 배포하지 않는다. 출처, 원래 split, 원천 라벨, 생성 여부와 유형은 [corpus/english_v1](../corpus/english_v1/README.md)의 provenance에서 query ID로 연결한다. 원천 라벨은 우리 Constitution의 정답이 아니다. 사람 판정 `labels.jsonl`과 Teacher reference는 아직 없다.

`is_synthetic`은 원천 합성 여부를 보존한다. `is_fixture=false`는 연구용 입력임을 나타내며 사람 검토 완료를 뜻하지 않는다. 혼합·불명확한 출처는 보수적으로 `is_synthetic=true`로 두고 provenance에 정확한 상태를 남긴다. 기존 예시처럼 `is_fixture`가 없고 `is_synthetic=true`이면 실행 점검 fixture로 처리한다. `queries.example.jsonl`은 수량에서 제외한다.

번역·오탈자·재표현은 같은 family로 묶어 한 split에만 배정해야 한다. 현재 정확·어휘 유사 중복 제거를 수행했으며 의미적 family 검토는 남아 있다. Family 병합이나 문항 교체 시 버전과 hash를 새로 발행한다. 최종 5,000개는 학습·RRD·Teacher/설정 선택에서 제외한다.
