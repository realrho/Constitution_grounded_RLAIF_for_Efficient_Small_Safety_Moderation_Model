# 연구·검증 기록

## 2026-09-22: 아키텍처 및 최초 실행 기반

사용자 요청: 첨부 실행 프롬프트와 최종 PDF를 바탕으로 아키텍처·논문 초안을 작성하고 GitHub에 반영.
최종 PDF(32쪽)를 읽고 p.11 아키텍처를 렌더링해 확인했다. 기존 main.tex/references.bib/feedback은
원본 보존 대상이다. 최종 PDF SHA-256:
`92dd1efb2b92542fc77cee9f064dfc2364225c2c5362fcd8ed0711159c086128`.

Git root는 프로젝트 자체이며 시작 main commit은 `c1fb1a3e31641bc98790aaff0d456107716f24a4`.
기존 README 첫 문단과 원격 이력을 보존하고 `codex/research-architecture-paper`를 사용했다.
권한 범위는 기존 private repository의 작업 브랜치/PR이며 공개 범위나 default branch를 변경하지 않는다.

선택 이유는 proposal_audit 및 ADR-001–003에 기록했다. 핵심 변경은 독립 checkpoint,
offline reference/on-policy student 구분, 고정 provenance, raw policy clause unavailable,
evaluator registry, 보상 표, defer 분모, 전체 시도 비용이다. 수작업 rubric은 fixture로 표시한다.

### 실제 실행

Windows 11, Python 3.12.14. 깨끗한 `.venv`에 `pip install -e .` 성공.
CPU package lock은 `requirements-cpu.lock`에 기록했다. GPU 라이브러리는 설치하지 않았다.

```powershell
.venv/Scripts/python -m unittest discover -s tests -v
.venv/Scripts/policy-rlaif demo --out runs/installed-cli
.venv/Scripts/python scripts/adapter_example.py
.venv/Scripts/python -m pip check
.venv/Scripts/python -m compileall -q src scripts tests
.venv/Scripts/python scripts/build_paper.py --tex-bin C:/Users/USER/AppData/Local/Programs/MiKTeX/miktex/bin/x64
```

CPU demo는 8개 synthetic query에서 accepted reference 7개, hard case 1개를 만들고
train rollout과 held-out mock 평가를 분리했다. seed=17 설정에서 5개 group을 시도해 4개를 채택하고
1개를 버렸다. 이는 **integration 동작 관찰이며 효율 성과가 아니다**. 평가 n=3, `measured=false`.
논리적 결과의 두 run 일치 및 reference stage 재개를 테스트했다. 날짜는 결과 일치 대상에서 제외했다.

설치된 CLI, 외부 retriever 교체 예제, dependency check, Python compilation이 통과했다.
27개 unittest에는 schema/잘못된 JSON·evidence·clause, scalar 3×3, structured penalty,
외부 evaluator/retriever, frozen hash, split/rubric leakage, zero/near-zero/cap/mix,
defer·invalid 분모, 논문 export 거부와 정상 계약·hash 실패가 포함된다.
실제 모델 학습을 수행한 테스트 수는 0이다.

### 논문 및 참고자료

venue-neutral 영어 article 초안을 작성했다. pdfLaTeX + BibTeX + pdfLaTeX×2 빌드 성공,
12쪽 PDF의 모든 페이지를 렌더링하여 시각 검토했다. unresolved citation/reference와 overfull box는
발견되지 않았다. 실험값은 TBD이며 가짜 learning curve를 그리지 않았다. 수정 후 재빌드와 그림
재검토를 수행한다. 최종 파일은 `output/pdf/policy_grounded_rlaif_draft.pdf`.

확인한 1차 자료: [DAPO](https://arxiv.org/abs/2503.14476),
[RRD](https://arxiv.org/abs/2602.05125), [GRPO/DeepSeekMath](https://arxiv.org/abs/2402.03300),
[Constitutional AI](https://arxiv.org/abs/2212.08073),
[RLAIF vs. RLHF](https://proceedings.mlr.press/v235/lee24t.html),
[Qwen3Guard model card](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B),
[Llama Guard model card](https://huggingface.co/meta-llama/Llama-Guard-4-12B),
[TRL 0.25.1 SFT](https://huggingface.co/docs/trl/v0.25.1/sft_trainer) 및 해당 tag의 GRPO/SFT config source.
최신 TRL 전체를 재현했다는 의미가 아니다. API 소스 확인과 실제 GPU runtime 검증은 구분한다.

### 검증 대기와 미정

- 실제 정책/검색기와 RRD bank; covariance weighting 규약과 최종 taxonomy/exception 정의.
- Teacher qualification·실제 client·독립 Gold/Challenge 데이터·공개 guard inference harness.
- GPU SFT/RL 실행, full-parameter 메모리 실측, QLoRA/PEFT 연결, checkpoint/resume 결과 비교.
- Dynamic Sampling의 실제 trainer integration 및 분산 cap/partial batch 처리.
- GPU 비용 ledger 자동 수집, 최종 측정 evaluation artifact 생성, 연구 성능과 통계 분석.
- 최종 저자 순서·영문명·소속·venue·데이터/코드 라이선스.

실제 병목은 Teacher generation token, Student의 G배 rollout과 버린 resampling,
context/KV-cache와 학습 parameter/optimizer memory다. CPU reference loader도 현재 O(N) 메모리이므로
본 데이터 규모에서는 streaming/chunking이 필요하다.
# 2026-10-06 정책 통합 및 RRD 공동 작업 자료

- Drive의 `policy_groups.xlsx` 11개 시트 확인. 원본 SHA-256과 수정 시각은 `policies/research_v1/manifest.json`에 기록.
- 63개 분석 기록 + 22개 운영 기록을 53 core / 2 exception / 1 query-scope / 8 extension / 21 excluded로 정리.
- 10개 위해 범주, 16개 위해 그룹, 24개 연구 조항, 126개 예외 기록. 공식 ID와 연구 ID를 구분.
- 원문 전수·사람 검수 완료는 주장하지 않음. source audit와 승인 대기 상태를 보존.
- 수집·선정·query 변환의 한국어 방법 문서와 영어 논문 Section 4 추가. RRD 구성 handoff를 Method에 추가.
- 36장 편집 가능한 PPT 및 36개 출처 포함 발표자 노트 작성. 전 슬라이드 렌더 시각 검토 완료.
- 30개 unittest 통과. 정책 hash·출처 연결·예외 수·초안 학습 승인 거부 검증. GPU/model training은 수행하지 않음.
- pdfLaTeX/BibTeX 논문 빌드 15쪽, 전 페이지 시각 검토. undefined reference/citation 및 overfull 경고 없음.
- 기존 `output/pptx/성지원님_프로젝트_학습가이드.pptx`는 변경·추가 staging하지 않음.

# 2026-10-07 영문 정책 정리

- `constitution_en.md`를 규칙 파일에서 생성하고 정책 README, 24개 조항 제목·설계 이유, 한국어 출처 표기와 감사 기록을 영문으로 통일.
- 원 한국어·영문 대조를 `translations_en.json`에 보존. 출처 문자열 81개와 연구 조항 메타데이터 24개를 기록하며 공식 영문 명칭 확인으로 표현하지 않음.
- 이전 main과 대조해 규범 본문·범주·예외 목록·ID 24개, 예외 요약·상태 126개, 출처 식별자·URL·시트·행 85개, taxonomy·crosswalk가 유지됨을 확인.
- 정책 버전 `research-query-policy-2026-10-07-draft2-en`; 메타데이터에 따라 policy hash를 갱신하고 RRD 준비 파일의 참조도 갱신. taxonomy hash는 유지.
- 재생성 결과 바이트 단위 동일. 33개 unittest 통과; 미번역 문자열 거부·상태 보존·영문 읽기 문서와 RRD 참조 일치 검증 포함.
- 사람 검수 대기와 `training_approved=false` 유지. 한국어 팀 PPT와 논문 PDF는 이번 언어 변경의 수정 대상이 아님.
- 영문 변환·검증은 처리하는 텍스트 전체 길이에 선형으로 비례하는 시간과 메모리를 사용하며 외부 모델 호출은 없음.

# 2026-10-12 RRD 파일 작성 안내와 연결 예시

- `docs/rrd_file_authoring_guide.md`에 영문 criterion 작성법, JSON 필드, Teacher 입력·출력, reward·rubric weight·advantage·모델 파라미터 구분, 저장 위치와 실행 순서를 정리.
- `rrd/examples/manual_walkthrough_v1/`에 수작업 합성 bank, 구성 후보 기록, query/reference/candidates, penalty 설정, 예상 점수, 실제 렌더링한 Teacher prompt를 추가.
- 직접 Teacher 리뷰용 prompt와 응답 형식은 미연결 설계 예시로 표시. 기존 offline reference 경로와 구분하며 새 서비스·학습 연결을 완료했다고 주장하지 않음.
- `scripts/rrd_file_example.py`로 현재 schema/importer/보상 코드를 실행해 A=1.00, B=0.60, C=0.35, D=-1.00 및 CPU advantage를 확인. 오판 C의 양수 advantage도 문서에 설명.
- 35개 unittest 통과. 로컬 sandbox의 기본 임시 폴더 권한 오류는 테스트 임시 경로를 workspace의 `tmp/rrd-example-tests`로 지정해 해결. 문서 링크와 JSON·영문 입력문 확인.
- GitHub Python 3.11에서 가중 합이 `0.9999999999999999`로 표현되는 차이를 확인해 새 테스트의 수치 비교를 `1e-12` 허용 오차로 수정. 실제 reward 계산은 변경하지 않음.
- 예시 source는 manual, bank는 fixture, reference는 mock으로 유지. Teacher 호출·GPU update·실제 RRD weighting은 수행하지 않음. 기존 연구 정책의 승인 상태와 실제 학습 코드는 변경하지 않음.
