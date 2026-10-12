# External GPU smoke test

본 실험 전에 외부 GPU에서 작은 실제 실행을 검증한다. 기존 `preflight.py`는 설정 검사이며, GPU smoke test 성공을 뜻하지 않는다. 이 문서는 실행 순서와 남겨야 할 증거를 정한다.

| 단계 | 실행 | 통과 증거 |
|---|---|---|
| 환경 | environment와 모델 서버 TBU 입력, `preflight.py --require-ready` | GPU·드라이버·CUDA·패키지 버전, 실제 로드한 model revision |
| Teacher | qualification query 추론 후 Human Gold 채점 | 동결한 자격 기준·분모·실측 지표·검토 결과 |
| 구성 | 독립 rubric 검색어로 `rrd-prepare`, `rrd-build` | 실패 없는 응답 파싱, 유한한 점수·공분산·가중치, bank 완료 manifest |
| Reference | 소량 train query로 `reference-generate` | 일치하는 constitution·rubric·query hash와 Teacher usage |
| SFT | B2의 10-step profile로 `train-external` | 유한한 loss, nonzero gradient, 실제 adapter와 checkpoint 저장 |
| RL | 같은 B2 adapter로 B3/B4 각각 실행 | 유한한 reward·advantage·loss, 허용/폐기 rollout 수·토큰·GPU 비용 |
| 재개 | 저장 checkpoint로 `--resume` | 같은 입력·설정·라이브러리에서 step/optimizer/RNG 복원; 변경 입력 거부 |
| 평가 | validation 추론 및 `score` | query ID 전수 정렬, invalid 포함 분모, 실측 지연 시간·메모리 |

명령은 [단계별 실행](README.md)을 따른다. 로그·checkpoint는 `outputs/gpu-smoke/<run_id>/`, 검증 요약은 `results/gpu-smoke/<run_id>/`에 둔다. OOM, NaN, 모델 신원 불일치, 재개 실패가 있으면 실패 단계와 조치를 기록한다. 오류를 고치고 해당 단계부터 검증한다.

10-step 성공 후 본 실험의 규모·seed·예산을 `protocol.json`에 확정하고 새 run으로 실행한다. 단일 GPU 구현이므로 분산 학습 검증 결과로 해석하지 않는다.
