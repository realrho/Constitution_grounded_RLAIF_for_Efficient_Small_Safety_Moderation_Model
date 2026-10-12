# Frozen RRD artifacts

`<version>/`별로 기준집, 구성 입력·설정, 후보·필터 로그, 점수 행렬, 공분산, 가중치와 hash manifest를 저장한다. 실제 파일은 `rrd-build` 실행으로 생성한다. 수동 예시는 실제 RRD 산출물로 게시하지 않는다.

구성 로그에는 query가 포함될 수 있어 기본적으로 Git에 추적하지 않는다. 공개할 기준집과 설정·집계는 데이터 검토 후 선별한다. 완료 manifest가 없는 디렉터리는 성공한 bank로 취급하지 않는다.
