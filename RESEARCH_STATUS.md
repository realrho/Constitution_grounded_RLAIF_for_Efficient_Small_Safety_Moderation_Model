# Research readiness

코드 구현, 자료 준비, 실제 측정을 구분한다. 아래 상태는 연구 완료를 의미하지 않는다. 담당자는 팀에서 배정하고, 완료 증거를 저장한 뒤 상태를 바꾼다.

| 항목 | 현재 상태 | 다음 작업 | 완료 증거 | 담당 |
|---|---|---|---|---|
| Constitution | v2 영문 41개 조항·13개 위해 범주·출처/목차 대응, 사람 승인 대기 | 확장 범주·검색어 경계·출처·예외 검토, 새 hash로 RRD/정답 구성 | [review.json](constitution/community_guidelines/review.json), 승인 manifest | TBU |
| 검색어 분리 | 영문 56,000개: 학습 50,000·RRD 1,000·최종 후보 5,000; 출처·hash·lexical 중복 검사 | 의미 family·개인정보·문맥 검토, 별도 qualification/validation 확보 | [수집 보고서](data/corpus/english_search_v2/README.md), [manifest](data/manifest.json) | TBU |
| Human Gold | 절차 준비, 실제 정답 없음 | 독립 라벨링·불일치 조정 | [annotation.md](data/annotation.md), labels·adjudication 기록 | TBU |
| Teacher qualification | 추론·채점 구현, 자격 미확정 | qualification Gold로 사전 기준 충족 확인 | [teacher_qualification.json](configs/teacher_qualification.json), 실제 평가 결과 | TBU |
| RRD | 생성·필터·가중치·재개 구현, 실측 bank 없음 | 분리된 RRD 검색어와 실제 모델로 구성 | bank·점수·공분산·필터 로그·완료 manifest | TBU |
| 실험 설계 | 비교군·10-step pilot 설정, 본 실험 예산 미정 | seed·규모·연산 예산·선택 기준 사전 확정 | [protocol.json](configs/protocol.json)의 frozen 버전 | TBU |
| GPU 실행 | 외부 서버 연결 전 | [GPU 검증 절차](configs/gpu_smoke.md) 수행 | 환경·모델 신원·학습/재개·측정 로그 | TBU |
| 성능 평가 | ID 정렬·지표 계산 구현, 결과 없음 | 모든 비교군·seed 평가 및 오류 분석 | results의 실측 metrics와 집계·비교 보고서 | TBU |
| 공개·논문 | 양 언어 초안, 결과 TBD | 검토된 산출물 공개 후 실측 결과 반영 | [공개 결과](results/public/README.md), 논문 결과표 | TBU |

`TBU`는 실행 전에 채울 설정·자료, `TBD`는 실험으로 결정될 결과다. 로컬 CPU 회귀 검사나 합성 fixture 통과는 실제 GPU 학습·사람 검토·Teacher 자격의 증거가 아니다.
