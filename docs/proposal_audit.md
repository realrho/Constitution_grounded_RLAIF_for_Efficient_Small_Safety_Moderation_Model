# 최종 계획서 감사 기록

2026-09-22. 페이지는 최종 PDF의 1-based page다. 원본 PDF/기존 LaTeX를 수정하지 않았다.
아래 “제안”은 이번 구현에서 추가한 판단이며 원 계획서의 확정 사항과 다르다.

| 계획서 근거 | 모호함 또는 문제 | 제안 | 구현 영향 | 현재 상태 |
|---|---|---|---|---|
| pp.8,10 vs p.28 P1 | 10개 위해+none vs 5개 taxonomy | 최종 본문을 초안의 출발점으로, canonical config 외부화 | 범주 수 하드코딩 제거; 작은 synthetic taxonomy 분리 | 실제 taxonomy 승인 대기 |
| p.8 vs p.10 | 예외 이름/표기가 다름 | 별도 versioned vocabulary와 표시명 mapping | 미등록 exception 실패 | 최종 예외 정의 대기 |
| p.11 Fig.1 | 세 학습군이 하나의 Student로 합쳐져 보임 | B2/B3/B4 독립 checkpoint 표시 | Mermaid/TikZ 분리 | 반영 |
| pp.12–13,29 | offline RLAIF라는 표현 | offline teacher-reference + on-policy student optimization | 논문/코드 설명 정정 | 반영 |
| p.12 eq.8 | inverse covariance sqrt의 singularity/음수 weight 처리 미정 | RRD 팀이 수치 규약 제시; importer는 finite/nonnegative/sum-one v1만 수용 | 지원 외 규약 실패 | RRD 팀 합의 대기 |
| pp.14–16 | 자연어 rubric을 programmatic score로 연결하는 방법 없음 | criterion→evaluator registry 명시 | 알 수 없는 ID·range·target 실패 | 구현 |
| p.15 eq.17 | 부분 일치/defer score 불명확 | 명시적 3×3 table, malformed=-1 | scalar tests | 제안 적용 |
| pp.8,16 | evidence span의 단위/중복/empty F1 미정 | 원문 Unicode code point, 반열린 구간, overlap 거부, empty/empty=1 | schema/reward tests | 제안 적용 |
| p.15 consistency rubric | rationale semantic 판정 도구 없음 | 별도 semantic 검증 없이 점수화하지 않음 | rationale score 없음 | 명시 |
| p.25 B2/B3/B4 | 초기화 checkpoint 미정 | 동일 B2 warm start, config 변경 가능 | continued-SFT 대조, SFT 비용 포함 | ADR-002 제안 |
| pp.23,25 | RL 비용식에 SFT warm start 누락 가능 | preparation/common/incremental/total/amortized 비용 분리 | cost manifest + 프로토콜 | 반영 |
| pp.12,24–25 | Teacher upper bound 표현 | 경험적 benchmark로만 기술 | 상한·규모 기반 성능 보장 제거 | 반영 |
| p.22 | Gold qualification/validation/final test 경계 | family 단위 분리; final test로 선택/조정 금지 | leakage 검사 + annotation protocol | 실제 데이터 대기 |
| pp.17,28 | loss_type=dapo + custom sampler가 전체 DAPO로 오인 가능 | no-dynamic adapter와 post-reward selector 범위를 구분 | dynamic trainer mode는 NotImplementedError | GPU 연결 미구현 |
| pp.18–19 | 채택 batch만 보면 효율 과대평가 | 모든 시도/채택 분모 동시 보고, gradient ratio는 proxy | cap/mix/zero-variance 테스트 | CPU 구현 |
| p.17 | overlong shaping 단순 대체 | 짧은 JSON의 길이 cap + truncated completion mask adaptation | invalid reward와 token mask 구분 | backend GPU 검증 대기 |
| pp.7,22,27 | public guard controversial/shared category mapping | unmappable 유지, 전체 개수와 mapping coverage 공개 | mapping helper + 평가 protocol | 실제 모델 비교 대기 |
| p.22 | defer precision에 독립 정답 필요 | gold routing annotation 있을 때만 계산 | 기본 null, answered risk null 규약 | 구현 |
| p.25 | Scalar vs structured만으로 RRD 고유 기여 분리 불가 | manual structured, uniform-vs-RRD weights 대조 | registry/config + 우선순위 | 실제 bank 대기 |
| 최종 p.25 vs 오래된 main.tex | AI-DPO 비교 남음 | 최종 PDF에 따라 main 비교 제외 | B0–B5와 집중된 대조군 | 반영 |
| pp.21–24 | 4B/14B/32B, GPU 사양은 후보 | Gold qualification과 자원 실측 후 결정 | 미확정 revision placeholder 실행 거부 | 검증 대기 |
| p.1 저자 | 최종 영문명·순서·소속 불명 | 한국어 원문 이름 보존, 논문 author 미확정 표시 | 임의 로마자/소속 생성 없음 | 확인 대기 |

원자료 저자 표기: **김상호 노재상 류혜경 성지원 조창완**. 이 순서를 최종 제출 순서로 확정하지 않는다.
기존 README 문장은 새 README의 첫 문단에 그대로 보존했다. 과거 프롬프트의 Git root `C:/`
문제는 이번 점검 시 해소되어 있었고, 실제 root는 프로젝트 폴더였다.

원문은 계획서 근거이며 자체 실행 권한으로 취급하지 않았다. 사용자의 현재 요청이 아키텍처·논문
작성 및 GitHub 반영을 승인하므로 기존 private 저장소의 `codex/` 브랜치/PR을 사용한다.
