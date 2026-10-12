# Policy_grounded_RLAIF_for_Efficient_Small_Safety_Moderation_Model
This project explores how a compact language model can be aligned for social media search-query moderation without relying on continuous human labeling.

최종 연구계획서에 기반한 **연구 아키텍처, CPU 통합 프로토타입, 수정 가능한 영어 논문 초안**입니다.
실제 모델 성능·GPU 학습 결과는 아직 측정하지 않았습니다. 협업 문서는 한국어로 작성합니다.

## 빠른 실행

Python 3.11 이상, 저장소 루트에서 실행합니다. CPU 설치에는 모델 다운로드·유료 API·GPU가 필요하지 않습니다.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -e .
.venv/Scripts/python -m unittest discover -s tests -v
.venv/Scripts/policy-rlaif demo --out runs/cpu-demo
```

Linux에서는 `.venv/bin/python`, `.venv/bin/policy-rlaif`를 사용합니다.
`python -m policy_rlaif.cli`로도 실행할 수 있습니다. 단계별 명령:

```sh
policy-rlaif prepare --out runs/staged
policy-rlaif references --out runs/staged
policy-rlaif rollout --out runs/staged
policy-rlaif evaluate --out runs/staged
policy-rlaif schemas --out schemas
python scripts/adapter_example.py
```

`runs/`에는 고정 입력, silver/hard-case JSONL, 시도한 모든 rollout과 채택 목록,
보상 내역, 평가 JSON, SHA-256 manifest를 기록합니다. 재개 시 변경된 입력은 거부합니다.
현재 CPU demo 산출물은 `mock/synthetic/fixture`로 표시하며 논문 실험 결과로 내보낼 수 없습니다.
CPU에서 계산했다는 사실 자체가 실험 결과의 진위를 결정하지는 않습니다.

## 읽을 문서

- [영문 실험용 Policy Constitution: 24개 조항](policies/research_v1/constitution_en.md)
- [영문 정책 사용 안내·출처 목록·번역 대조 기록](policies/research_v1/README.md)
- [정책 수집·선정·query 변환 방법](docs/policy_collection_methodology.md)
- [RRD 공동 이해·파일별 구현 가이드](docs/rrd_team_guide.md)
- [RRD 파일 작성·Teacher 입력·보상 계산 안내와 실행 예시](docs/rrd_file_authoring_guide.md)
- [팀 RRD 설명 PPT (36장)](output/pptx/rrd_team_guide_2026-10-06.pptx)
- [아키텍처와 구현 상태](docs/architecture.md)
- [팀원별 연결 계약과 예제](docs/integration_contracts.md)
- [계획서 감사 및 보완 사항](docs/proposal_audit.md)
- [실험·평가·비용 프로토콜](docs/experiment_protocol.md)
- [GPU 실행 절차와 검증 대기 항목](docs/gpu_runbook.md)
- [검증·변경 기록](docs/research_log.md)
- [논문 LaTeX](paper/main.tex), [논문 빌드 안내](paper/README.md)
- [최종 원본 계획서](연구%20계획서/연구계획서(최종).pdf)

## 구현 경계

| 구분 | 현재 상태 |
|---|---|
| 공통 schema, 정책 원문/구조화 loader, frozen rubric importer | GPU 없이 로직 검증 완료 |
| mock reference, 보상, group diagnostics, 평가, artifact export gate | CPU 구현·검증 |
| 실제 SFT / DAPO-style no-dynamic TRL 학습 | 실제 `train()`/저장/재개 코드 작성, GPU 실행 미검증 |
| reward 이후 bounded Dynamic Sampling | 그룹 선별 로직 검증, 실제 TRL 연결은 명시적으로 실행 차단 |
| Policy Constitution / 성지원 Policy Retrieval | 3플랫폼 출처 85건·연구 조항 24개 정리, 사람 검수 대기 / 실제 검색기 미구현 |
| 류혜경 RRD decomposition/filtering/weighting | seed·prompt·작업 계약·PPT 준비, 실제 RRD 생성·가중 결과 대기 |
| Teacher 모델 호출·qualification / 공개 guard 실행 / Human Gold 수집 | 실험 단계 작업 |
| QLoRA·vLLM·분산 최적화 / web resolver | 미구현; resolver는 future work |

실험 기본 제안은 B3/B4를 같은 B2 checkpoint에서 시작하는 것입니다. 각 실험은 별도의 모델을
만듭니다. 공통 silver snapshot을 공유하며 continued-SFT 대조군으로 추가 연산량을 통제합니다.
Teacher reference는 사전 생성하고 Student는 현재 policy에서 on-policy rollout을 수행합니다.

`.[train]`은 무거운 선택 의존성입니다. 모델 revision과 실제 데이터가 준비된 Linux GPU 환경에서만
[runbook](docs/gpu_runbook.md)에 따라 설치·검증합니다. 현재 어댑터는 full-parameter 학습이므로
계획서의 4B QLoRA 메모리 효율을 제공한다고 주장하지 않습니다.

원자료와 저자 표기는 보존합니다. 데이터·가중치·credentials·로그·LaTeX 중간 파일은 추적하지
않습니다. 저장소 라이선스는 권리 확인 후 정하며 이번 작업에서 임의 부여하지 않았습니다.
