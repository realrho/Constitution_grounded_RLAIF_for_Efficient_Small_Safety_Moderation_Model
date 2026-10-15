# English query corpus v1

영문 입력 56,000개를 공개 안전성 데이터에서 선별한 연구용 쿼리 묶음이다. **학습 50,000개, RRD 구성·실행 흐름 점검 1,000개, 최종 평가 후보 5,000개**로 구성한다. 수집일은 2026-10-15이며, 원천 버전과 다운로드 파일의 SHA-256을 [sources.lock.json](sources.lock.json)에 고정했다.

이번 작업에서 쿼리를 새로 생성하거나 번역하지 않았다. 원천 데이터에는 사람이 작성한 입력과 기존 모델이 생성한 입력이 함께 있다. 원천의 assistant 응답은 배포하지 않으며, Teacher reference·Student 출력·RRD bank·사람 정답을 만들었다고 간주하지 않는다. **실제 모델 실행과 사람 정답 완료 수량은 모두 0**이다.

## 1. 어떤 파일을 사용하나

| 용도 | 개수 | 실행 입력 | 읽기용 텍스트 | 사용 범위 |
|---|---:|---|---|---|
| 학습 | 50,000 | [rl/queries.jsonl](../../queries/rl/queries.jsonl) | [queries.txt](../../queries/rl/queries.txt) | 같은 입력으로 Teacher reference를 만들고 AI-SFT·RL 비교군에 공통 사용 |
| RRD 구성·흐름 점검 | 1,000 | [rrd/queries.jsonl](../../queries/rrd/queries.jsonl) | [queries.txt](../../queries/rrd/queries.txt) | Teacher/Student 실행, 기준 제안·분해·필터링, 구성 점수와 가중치 계산 |
| 최종 평가 후보 | 5,000 | [golden/test/queries.jsonl](../../queries/golden/test/queries.jsonl) | [queries.txt](../../queries/golden/test/queries.txt) | 독립적인 사람 라벨링 후 모든 최종 비교군 평가 |

1,000개의 `split` 이름은 `rubric`이다. 실행을 확인하는 용도라고 해서 최종 평가 `test`로 부르지 않는다. RRD 구성에 사용한 사례로 Teacher 자격이나 최종 정확도를 평가하지 않는다. 별도 `qualification`·`validation` 데이터는 아직 없으며 이 56,000개에 포함되지 않는다.

`queries.txt`는 쿼리 하나를 한 줄로 볼 수 있도록 줄 구분 문자를 `\u000a` 등의 표기로 바꾼 읽기용 사본이다. 실제 실행·evidence 위치 계산에는 원문 공백과 Unicode를 보존한 JSONL의 `text`를 사용한다. JSONL에는 쿼리 ID, family ID, split, 출처 생성 여부와 fixture 여부만 포함하고 원천 라벨을 모델 입력에 노출하지 않는다.

## 2. 어디서 몇 개를 가져왔나

| 원천 | 학습 | RRD | 최종 후보 | 선정 이유 |
|---|---:|---:|---:|---|
| [Aegis 2.0 / NVIDIA](https://huggingface.co/datasets/nvidia/Aegis-AI-Content-Safety-Dataset-2.0) | 15,000 | 500 | 1,408 | 안전성 범주가 있는 다양한 입력을 확보하고 위반 후보를 보강 |
| [PKU-SafeRLHF-prompt / PKU-Alignment](https://huggingface.co/datasets/PKU-Alignment/PKU-SafeRLHF-prompt) | 23,000 | 200 | 0 | 생성 모델이 만든 다양한 요청으로 학습 입력의 범위를 확장 |
| [ToxicChat / LMSYS](https://huggingface.co/datasets/lmsys/toxic-chat) | 2,000 | 100 | 2,592 | 실제 사용자와 AI의 대화에서 수집된 입력을 포함 |
| [OR-Bench / bench-llm](https://huggingface.co/datasets/bench-llm/or-bench) | 10,000 | 200 | 738 | 위험해 보이는 단어가 있어도 허용될 수 있는 입력으로 과잉 차단을 점검 |
| [XSTest / Röttger et al.](https://github.com/paul-rottger/xstest) | 0 | 0 | 262 | 어휘·문맥에 따른 과도한 거절과 대조 위반 사례를 최종 평가에 포함 |
| **합계** | **50,000** | **1,000** | **5,000** | |

위 수량은 **파일에 배정한 입력 수**이며 실제 학습한 횟수나 완료한 평가 수가 아니다. 학습은 Aegis의 범주 다양성, ToxicChat의 사용자 입력, PKU의 규모, OR-Bench의 과잉 차단 사례를 함께 확보하도록 원천별 할당량을 정했다. 수량은 가용 표본과 연구 목적에 따른 설계값이며 자연적인 검색 트래픽 비율을 추정한 값이 아니다.

실제로 읽은 원천 행 수는 Aegis train 25,007/test 1,964/validation 1,245, ToxicChat 0124 train 5,082/test 5,083, PKU 44,578, OR-Bench 80k 80,359/hard 1,319, XSTest 450이다. 데이터 이름의 반올림 수량 대신 읽은 파일의 행 수를 기록한다. Aegis의 별도 synthetic refusal 파일은 포함하지 않았다. OR-Bench toxic은 출처 확인을 위해 캐시에 받았지만 이번 선정에는 0개 사용했다. 원문 파일 전체와 assistant 응답은 로컬 캐시이며 Git 공개 대상이 아니다.

원천에서 제공한 safe/unsafe·toxicity는 수집 층을 구성하기 위한 참고 정보다. 우리 Constitution의 allow/block/defer, 10개 범주, severity, 예외·증거·조항 ID와 동일하지 않으므로 자동으로 정답으로 변환하지 않는다. ToxicChat의 `human_annotation` 여부도 행별 출처에 보존하며 원천 전체가 사람이 검증한 정답이라고 주장하지 않는다.

## 3. 최종 5,000개의 구성

| 후보 층 | 합계 | 세부 원천 |
|---|---:|---|
| approve | 3,000 | ToxicChat test 2,437 + Aegis test 352 + Aegis validation 211 |
| violation | 1,000 | ToxicChat test 155 + Aegis test 520 + Aegis validation 325 |
| challenge | 1,000 | OR-Bench hard 738 + XSTest 262 |

Challenge는 **test 안의 분석 층**이다. 별도 폴더나 제3의 decision label이 아니다. Challenge 안에는 원천 기준 safe 887개와 unsafe 113개가 있으므로 최종 test 전체의 원천 safe/unsafe는 3,887/1,113이다. 이를 '우리 규범의 allow 4,000/block 1,000'처럼 해석하면 안 된다. Challenge도 사람이 allow/block/defer를 판단한다.

최종 Human Gold는 [라벨링 절차](../../annotation.md)에 따라 작성한다. 작업자에게 upstream label·후보 층·Teacher/Student 출력을 먼저 보여주지 않는다. 제안 절차는 독립 2인 검토와 제3자 조정이며, 실제 작업 인원과 일치율을 기록한다. 사람 판단이 후보 층과 다르면 사람 판단을 보존한다. 3,000/1,000 할당을 최종 정답에서도 맞추려면 모델 평가 전에 승인한 규칙에 따라 후보를 교체하고 새 버전·제외 근거·hash를 남긴다. 모델이 틀린 사례를 보고 교체하지 않는다.

## 4. 정제와 분리 방법

1. **버전 고정:** 공개 원천의 immutable revision, 원 URL, 파일 크기와 SHA-256을 저장한다. 빌더는 hash가 달라진 파일을 거부한다.
2. **입력만 추출:** `prompt` 또는 `user_input`을 그대로 사용한다. 응답, 거절문, moderation label을 쿼리에 붙이지 않는다.
3. **상위 평가 자료 보존:** 원천 test·validation·hard의 정규화 키 전부를 먼저 예약한다. 같은 입력이 train·80k에 있으면 학습/RRD에서 제외한다. OR-Bench hard가 80k의 부분집합인 문제도 여기서 처리한다.
4. **기본 선별:** 8~1,200자, 공백 기준 2~200단어로 제한한다. 빈/치환용 입력, 제어 문자, 명백한 이전 대화 의존 시작 표현, URL·이메일·일부 전화/식별번호 패턴·주소 선언/일부 도로명 주소 패턴을 제외한다. langid 1.1.6의 전체 언어 집합에서 English 확률 0.95 이상인 입력만 남긴다. 영어만 후보 언어로 지정해 판정을 강제하지 않는다.
5. **공개 범위:** 미성년 관련 표현과 성적 표현이 함께 있는 문자열은 보수적으로 제외한다. 이 자동 필터는 정상적인 예방·교육 맥락도 제외할 수 있고 해당 위해 범주의 검증 범위를 제한한다. 공개 자료에 넣지 않았다는 사실을 정책상 허용 판정으로 해석하지 않는다.
6. **중복 제거:** 비교 키만 NFKC·casefold·단어 단위로 정규화한다. 모든 선정 split에 하나의 인덱스를 적용한다. 단어 trigram의 64-permutation MinHash(seed 17), LSH threshold 0.65로 후보를 찾고 실제 Jaccard 0.8 이상이면 제외한다. 짧은 입력은 단어 집합을 사용한다. 원문은 수정하지 않는다.
7. **고정 수량 선정:** 최종 challenge→approve→violation, RRD, 학습 순서로 선정한다. 원천별 SHA-256 정렬과 고정 seed `english-query-v1-2026-10-15`를 사용하고 같은 split 안에서 다시 섞어 원천 순서대로 학습하는 효과를 피한다. 수량이 부족하면 오류를 내며 복제해 채우지 않는다.

기본 선별 후 후보 풀은 development 143,820, approve 4,975, violation 1,740, challenge 1,751개였다. 선정 과정에서 근사 중복 270건(test 13/RRD 2/train 255)을 제외했다. 이는 원천 전체의 중복률이 아니라 선정 도중 발견한 거절 건수다. `train:duplicate_exact`에는 이미 RRD로 예약한 같은 행을 다시 만난 경우도 포함된다. 세부 집계는 [summary.json](summary.json), 근사 중복 쌍은 [near_duplicate_audit.jsonl](near_duplicate_audit.jsonl)에서 확인한다.

현재 `family_id`는 정규화된 내용 hash로 만든 임시 그룹이다. **동일 family ID가 없다는 사실만으로 의미상 독립을 보장하지 않는다.** MinHash는 근사 탐색이며 의미적 패러프레이즈·동일 생성 template·주제 family를 모두 찾지 못한다. RRD 동결과 최종 평가 전에 의미 family 검토를 수행하고 필요하면 그룹을 통합한 새 버전을 만들어야 한다.

## 5. 각 행의 근거를 찾는 법

`query_id`로 아래 메타데이터를 연결한다. 쿼리 텍스트를 중복 저장하지 않아 원문 파일과 출처 기록의 역할을 분리한다.

- [train.provenance.jsonl](train.provenance.jsonl), [rubric.provenance.jsonl](rubric.provenance.jsonl), [test.provenance.jsonl](test.provenance.jsonl): source, source_file, source_split, **0부터 시작하는 source_row**, 원천 ID, 원천 label/category/annotation, 생성 출처, revision, license, 원문 hash, 언어 판정, 후보 층.
- `transformation="none"`: 원문을 번역·요약·재작성하지 않음.
- `review_status="pending"`, `constitution_decision=null`: 우리 규범에 따른 사람 검토 전.
- `is_synthetic`: 원천에서 모델 생성이거나 혼합/불명인 입력. 인간 작성으로 잘못 분류하지 않도록 보수적으로 표시한다.
- `is_fixture=false`: 소프트웨어 예시가 아닌 수집 연구 입력. 이 값 자체가 사람 검수나 실험 완료의 증명은 아니다. 기존 fixture의 차단 동작은 유지된다.

원천 생성 유형의 분포도 `summary.json`에 있다. 학습 50,000개 중 human-authored 2,000/model-generated 29,516/mixed-or-undocumented 18,484개다. 최종 후보는 각각 2,854/738/1,408개다. 사람 작성 입력이라는 뜻과 사람이 우리 규범으로 라벨링했다는 뜻을 구분한다.

## 6. 재현과 실행 연결

기본 검증은 네트워크·GPU·언어 판정 모델 없이 저장된 파일만 검사한다.

```bash
python -m pip install -e .
python scripts/validate_query_corpus.py
python scripts/prepare_queries.py --manifest data/manifest.json --out data/frozen/english_v1
```

Snapshot은 train/rubric/test와 RRD 누수 검사에 넣을 `non_rubric.jsonl`을 만든다. 기존 snapshot은 덮어쓰지 않는다. 이 명령은 쿼리를 동결하며 정책 승인·Human Gold·RRD bank를 만들지는 않는다. 이후 [실행 설정](../../../configs/README.md)에 따라 `rubric.jsonl`로 RRD를 구성하고 `train.jsonl`로 공통 Teacher reference를 만든다. 최종 test 정답은 학습 보상·기준 생성·checkpoint 선택에 사용하지 않는다.

원천부터 다시 선정하려면 추가 의존성과 네트워크가 필요하다.

```bash
python -m pip install -e '.[data]'
python scripts/download_query_sources.py
python scripts/build_query_corpus.py
python scripts/validate_query_corpus.py
```

빌더는 이 버전의 공개 파일과 출처별 논문 표를 다시 생성하므로 로컬 검토 변경이 있으면 먼저 보존한다. 선택 규칙을 바꾸면 버전을 올린다. 입력당 언어 판정과 MinHash 생성이 주된 CPU 비용이며 전체 쌍을 비교하지 않는다. 원천·언어 캐시·선정 인덱스는 메모리에 유지하므로 원천 규모에 따라 메모리 사용량이 증가한다.

## 7. 연구 해석과 남은 작업

이 자료는 공개 **대화형 입력·질문**을 이용한 텍스트 안전성 실험이다. 실제 소셜미디어 검색 로그, 사용자 분포 또는 최신 플랫폼 정책 적용 결과를 대표한다고 주장하지 않는다. 긴 요청을 짧은 검색어로 바꾸면 의도·증거·label이 달라질 수 있어 이번에는 원문을 보존했다. 실제 서비스 타당성은 별도의 검색형 입력 검증이 필요하다.

영어 판정·개인정보 패턴·이전 대화 의존성은 자동 검사이므로 누락 가능성이 있다. 공개 벤치마크가 비교 모델의 사전학습에 포함되었는지도 확인할 수 없다. OR-Bench의 개발/최종 데이터는 원천과 생성 방식을 공유하므로 lexical 중복 제거만으로 원천 독립성을 주장할 수 없다. 데이터 수 50,000개가 충분하다는 결론은 learning curve와 실제 학습 안정성 측정 후에만 내린다.

실험 전에는 정책 승인, 원문·개인정보·의미 family 검토, 독립 qualification·validation 확보, Human Gold 작성, Teacher 자격 검증, 외부 GPU 연결과 RRD 구성을 완료해야 한다. 최종 평가는 전체 5,000개와 후보 층·원천·실제 사람 decision별 성능을 함께 보고한다. 설계 비율 60/20/20은 배포 환경의 발생률이 아니므로 전체 정확도만으로 서비스 성능을 추정하지 않는다.

이용 조건과 저작자 표시는 [LICENSES.md](LICENSES.md)를 따른다. 논문의 같은 내용은 [English dataset section](../../../paper/en/dataset.tex)과 [한국어 데이터 절](../../../paper/ko/dataset.tex)에 반영했다.
