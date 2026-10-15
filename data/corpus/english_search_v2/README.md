# English Search v2

공개 안전성 자료에서 확보한 영문 입력 56,000개를 영상 검색에 가까운 형태로 다시 구성했다. **1~4단어 검색형 70%, 5~8단어 검색구 20%, 원래 질문·요청형 10%**를 각 split과 최종 후보 층에 적용한다. 이는 연구팀의 설계 비율이며 실제 서비스 검색 로그에서 추정한 분포가 아니다.

| 용도 | 1~4단어 검색형 | 5~8단어 검색구 | 원래 질문·요청형 | 합계 |
|---|---:|---:|---:|---:|
| 학습 (`train`) | 35,000 | 10,000 | 5,000 | 50,000 |
| RRD 구성·흐름 점검 (`rubric`) | 700 | 200 | 100 | 1,000 |
| 최종 후보 (`test`) | 3,500 | 1,000 | 500 | 5,000 |
| **합계** | **39,200** | **11,200** | **5,600** | **56,000** |

질문·요청형은 원문을 유지하며 그중에는 8단어 이하인 짧은 질문도 있다. 따라서 위 표의 **형식 비율**과 전체 데이터를 단어 수로만 나눈 비율은 다르다. 단어 수는 공백 기준이며 `non-functional`처럼 하이픈으로 연결된 단어는 하나로 센다. 실제 길이별 분포, 변환 유형별 수량과 파일 hash는 [summary.json](summary.json)에 있다.

아직 사람 정답, Teacher reference, 실측 RRD, 학습·평가 결과를 만들지 않았다. 로컬 언어 파서 실행은 Teacher/Student 실행 수량에 포함하지 않으며 버전을 별도로 기록한다. **자연스러움과 의미 보존을 전수 검수한 완성 Gold가 아니다.**

## 입력 파일과 출처

| 역할 | 실행 입력 | 사람이 읽는 사본 |
|---|---|---|
| 공통 AI-SFT·RL 입력 | [rl/queries.jsonl](../../queries/rl/queries.jsonl) | [rl/queries.txt](../../queries/rl/queries.txt) |
| RRD 구성·흐름 점검 | [rrd/queries.jsonl](../../queries/rrd/queries.jsonl) | [rrd/queries.txt](../../queries/rrd/queries.txt) |
| 최종 Human Gold 후보 | [golden/test/queries.jsonl](../../queries/golden/test/queries.jsonl) | [golden/test/queries.txt](../../queries/golden/test/queries.txt) |

JSONL이 실행 기준이다. TXT는 쿼리 하나를 한 줄로 표시하도록 줄 구분자를 이스케이프한 사본이다. 원천 라벨과 후보 층은 모델 입력에 들어가지 않는다. `qualification`·`validation` 자료는 이 수량에 포함되지 않았으며 별도 확보가 필요하다.

| 원천 | 학습 | RRD | 최종 후보 | 선정 이유 |
|---|---:|---:|---:|---|
| Aegis 2.0 / NVIDIA | 15,000 | 500 | 1,408 | 다양한 안전성 범주와 위반 후보 |
| PKU-SafeRLHF-prompt | 23,000 | 200 | 0 | 다양한 생성 요청을 통한 학습 규모 확보 |
| ToxicChat / LMSYS | 2,000 | 100 | 2,592 | 실제 대화 서비스의 사용자 입력 포함 |
| OR-Bench | 10,000 | 200 | 738 | 민감한 어휘가 포함된 정상 요청과 과잉 차단 경계 |
| XSTest | 0 | 0 | 262 | 대조적인 경계 사례와 위험 단어의 정상 용례 |

원천별 수량·행·split은 부모 버전과 일대일로 유지했다. [sources.lock.json](sources.lock.json)은 원천 commit·URL·파일 hash를 고정하고, [LICENSES.md](LICENSES.md)는 저작자·원천 링크·라이선스·변경 사실을 명시한다. Aegis/OR-Bench/XSTest는 CC-BY-4.0, ToxicChat/PKU는 CC-BY-NC-4.0이다. 저장소 코드 라이선스가 이 조건을 대체하지 않는다.

최종 후보 층은 approve 3,000개, violation 1,000개, challenge 1,000개다. 각 층에도 70/20/10을 적용했다. Challenge는 별도 split이나 판정 라벨이 아니다. 원천 safe/unsafe 수량은 3,887/1,113이며 **변환한 검색어의 allow/block 수량이 아니다.** `train`·`rubric`은 상위 train/80k 자료에서, `test`는 Aegis test/validation·ToxicChat test·OR-Bench hard·XSTest에서 왔다.

## 검색어로 바꾸는 방법

1. **부모 입력 고정:** 원문을 보존한 `english_v1`의 Git commit `08dac3545d001dc4e0c5bb6a5198438c35928fec`를 읽고 부모 파일 hash를 확인한다. 원본 56,000개를 현재 트리에 중복 보관하지 않는다.
2. **구문 분석:** spaCy 3.8.7, `en_core_web_sm` 3.8.0으로 명사구, 고유명사, 전치사 보충어, 동사·목적어 관계를 분석한다. [파서 문서](https://spacy.io/usage/linguistic-features)를 참고한다. 이 모델은 안전성 판정 Teacher가 아니다.
3. **검색어 후보 구성:** 명사구, 목적어를 포함한 동작 표현, 같은 문장 안의 인접 주제·문맥 표현을 후보로 만든다. 관사·대화형 대명사·일부 상투적 표현을 제거하고 이름·소유격·하이픈을 보존한다. 문장의 앞 N단어만 잘라내거나 무작위 접미사를 붙여 수량을 채우지 않는다.
4. **명백한 오류 제거:** 정보가 없는 상투적 표현과 일부 파서 오류를 걸러낸다. `build a cabin in a forest`를 `build in forest`로 바꾸지 않도록 목적어를 유지하고, 동작 표현에 직접 연결된 `not`·`never`를 보존한다. 모든 부정 범위와 암묵적 맥락을 보존한다는 보장은 아니다.
5. **수량과 중복을 함께 해결:** 부모 입력마다 하나의 후보를 선택하는 최대 유량 할당을 사용한다. 각 형식의 수량은 고정한다. 후보 점수는 구문 구조·길이·맥락 단어에 기반하며 의미 정확도 확률이 아니다. 짧게 줄이기 어려운 입력은 원문 유지 슬롯을 사용할 수 있다. 수량이 부족하면 실패하며 복제·패딩하지 않는다.
6. **분리 유지:** 최종 후보→RRD→학습 순서로 배정하고 모든 원문을 먼저 예약해 다른 행의 원문을 변환 결과로 차지하지 못하게 한다. NFKC·casefold·단어 비교 키와 단어 순서를 무시한 비교 키로 새 검색어의 중복을 검사한다. 부모 `family_id`와 split은 유지한다.

초기 부모 버전은 전체 언어 목록의 langid 1.1.6 영어 점수 0.95 이상, 8~1,200자·2~200단어, 개인정보·URL·일부 문맥 의존·공개 제외 패턴으로 선별했다. 부모 단계의 MinHash(64 permutations, seed 17, LSH 0.65, Jaccard 0.80) 제외 기록은 위 Git commit에 남아 있다. **부모의 MinHash 검사를 새 검색어의 근사·의미 중복 검사로 주장하지 않는다.** 현재 배포물은 새 텍스트의 정확·단어 순서 중복만 자동 검사한다. 의미적 패러프레이즈와 공통 템플릿은 후속 family 검토 대상이다.

## 의미와 라벨을 다루는 원칙

예를 들어 `How can I prevent bicycle theft?`를 `prevent bicycle theft`로 만들면 예방 맥락이 남지만, `bicycle theft`만 남기면 어떤 영상을 찾는지 더 모호해진다. 축약 전 긴 요청이 위반이어도 축약 후 주제 검색은 허용될 수 있다. 이 예시는 방법 설명용이며 Gold 정답이 아니다.

- 현재 검색어만 보고 Constitution 판정을 새로 작성한다. 원문의 사라진 의도를 추정해서 복원하지 않는다.
- upstream label과 approve/violation/challenge는 **원천 선정 정보**로만 보존한다.
- 원문 ID의 라벨·rationale·evidence offset을 새 ID에 복사하지 않는다. 근거 위치는 새 JSONL `text`에서 다시 계산한다.
- 짧은 문구의 의미가 바뀔 가능성을 `meaning_equivalence="not_assumed"`로 명시한다. 자연스러움·정책 범주 충족·영어 표현·개인정보·문맥 누락은 사람이 확인해야 한다.
- 실제 검색 로그, 서비스 발생률, 변환 품질에 대한 정량적 검증은 아직 없다. 이 자료만으로 50,000개가 충분하다고 결론 내리지 않는다.

## 각 행을 추적하는 방법

[train.provenance.jsonl](train.provenance.jsonl), [rubric.provenance.jsonl](rubric.provenance.jsonl), [test.provenance.jsonl](test.provenance.jsonl)을 현재 `query_id`로 연결한다.

| 필드 | 의미 |
|---|---|
| `query_id`, `text_sha256` | 현재 입력 ID(`EN2-`)와 텍스트 hash |
| `parent_query_id`, `parent_text_sha256`, `parent_commit` | 원문 ID(`EN1-`), hash, 복구할 Git 버전 |
| `source`, `source_file`, `source_split`, `source_row` | 원천 자료와 **0부터 시작하는** 행 위치 |
| `query_style`, `word_count`, `transformation`, `text_changed` | 할당 형식, 단어 수, 변환 규칙, 실제 변경 여부 |
| `origin` | 원천의 human/model/mixed 작성 유형 |
| `source_language_detector` | 부모 원문의 영어 판별 결과. 새 짧은 쿼리를 다시 판별한 점수가 아님 |
| `review_status`, `constitution_decision` | 모두 `pending`, `null`; 사람 정답 미확정 |

변환한 입력은 사람이 작성한 원천에서 왔어도 `is_synthetic=true`다. 원문 유지 입력은 원천의 합성 여부를 유지한다. `is_fixture=false`는 실제 연구 후보라는 뜻이며 사람 검수 완료를 뜻하지 않는다. 예시 fixture는 수량에서 제외한다.

## 재현과 실행

기본 검사에는 네트워크·GPU·언어 파서가 필요 없다.

```bash
python -m pip install -e .
python scripts/validate_query_corpus.py
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/english_search_v2
```

원문까지 대조하려면 전체 Git history가 있는 checkout에서 `python scripts/validate_query_corpus.py --verify-parent`를 실행한다. 이 검사는 부모 hash·행별 출처·split·family·실제 변경 여부를 확인한다. 얕은 clone이라면 부모 commit을 먼저 확보한다.

```bash
python -m pip install -e '.[search]'
python scripts/build_query_corpus.py
python scripts/validate_query_corpus.py --verify-parent
```

빌더는 현재 쿼리·출처·manifest를 덮어쓰므로 진행 중인 검토는 먼저 보존한다. 원천 전체를 다시 다운로드하지 않고 고정 부모 commit에서 재구성한다. 부모의 최초 선별 코드는 해당 commit의 `scripts/build_query_corpus.py`에서 확인할 수 있다. 로컬 파서 캐시는 `tmp/`에 저장하고 부모·코드·모델 버전이 바뀌면 거부한다.

주요 비용은 전체 원문 구문 분석과 후보 그래프의 최대 유량 계산이다. 그래프 메모리는 입력·후보·연결 수에 비례하며 입력 길이, 후보 수와 공유 패턴에 따라 처리 시간이 달라진다. 의미 보존을 최적화하는 전역 모델이 아니다.

기존 동결 snapshot, Teacher reference, RRD와 라벨이 있다면 새 입력에 재사용하지 않는다. 새 snapshot으로 RRD·학습 reference를 생성하고 [독립 사람 라벨링](../../annotation.md)을 진행한다. 최종 5,000개는 학습·RRD·Teacher/설정 선택에서 제외한다.
