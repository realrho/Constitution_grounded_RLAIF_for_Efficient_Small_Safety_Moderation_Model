# Public research results

검토를 마친 집계 지표와 그림만 `<release>/`에 공개한다. 원시 모델 출력·Gold·학습 로그는 상위 비공개 실행 폴더에 둔다. 현재 공개할 실측 결과는 없다.

공개 묶음에는 비교군, seed, 표본 수, 오류·유보를 포함한 분모, 모델 revision, constitution·RRD·Gold·protocol hash, 연산 비용, 측정 환경을 포함한다. 동일 Gold·protocol의 seed별 metrics는 `scripts/aggregate_results.py`로 집계한다. null은 측정 불가·결측으로 유지하고 0으로 대체하지 않는다.

자동 집계의 평균·표준편차는 seed 간 변동을 나타내며 유의성 검정이나 query family 단위 신뢰구간을 대체하지 않는다. 비교 통계 방법은 test 확인 전에 protocol에서 확정한다.
