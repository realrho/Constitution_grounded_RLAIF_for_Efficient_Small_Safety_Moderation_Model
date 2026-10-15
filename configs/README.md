# 실험 설정

모델 신원, RRD 구성 조건, 실험군을 분리한다. 실행 전에 설정을 복사해 확정하고 실행 중에는 변경하지 않는다. 실제 GPU 실행은 외부 서버에서 수행한다.

## 실험 전에 채울 항목

| 위치 | TBU 항목 |
|---|---|
| `environment.json` | 외부 서버·작업 경로·GPU, 데이터 경로, Teacher qualification, 정책 검토 |
| `models/teacher_service.json` | Teacher 서버의 `/v1` base URL |
| `models/student_service.json` | 구성용 Student 서버의 `/v1` base URL |
| `models/student_b2.json` | B3/B4가 공통으로 시작할 B2 adapter 경로 |

모델 ID와 immutable revision은 이미 지정했다. Teacher는 자격 검증 후 확정한다. 서버는 그 revision의 가중치를 로드해야 하며, 응답의 model 이름 검사만으로 실제 가중치가 증명되는 것은 아니다. 서비스 토큰은 `MODEL_API_KEY` 환경 변수로 제공한다. URL이나 JSON에 비밀값을 저장하지 않는다. 원격 HTTP는 SSH tunnel의 localhost로 연결하거나 HTTPS를 사용한다.

`python scripts/preflight.py --require-ready`로 누락 설정을 확인한다. SFT 전에는 `--stage sft`, B3/B4 전에는 `--stage rl`을 추가한다. 환경 파일은 실행 전 점검 목록이며 SSH 접속을 자동 수행하지 않는다. 정책의 `training_approved=false`는 사람 검토가 남았다는 뜻이다. 실제 검토 기록과 승인 버전을 발행한 뒤 학습한다.

## 연구 기록

[protocol.json](protocol.json)에 표본 규모·seed·예산·checkpoint 선택·통계 계획을, [teacher_qualification.json](teacher_qualification.json)에 Teacher 합격 기준을 실행 전에 확정한다. 두 파일은 연구 기록이며 학습 런타임의 ExperimentConfig를 대체하지 않는다. [data/manifest.json](../data/manifest.json)에 등록된 train 50,000·rubric 1,000·test 5,000개를 `prepare_queries.py`로 동결한다. Challenge는 test 내부 층이다. 별도 qualification·validation은 아직 미수집이며 실험 전에 추가하고 새 snapshot을 만든다. 실제 서버 검증은 [GPU smoke test](gpu_smoke.md)를 따른다.

CLI에서는 `--constitution`을 사용한다. 기존 `--policy` 별칭과 JSON의 `policy_hash`는 산출물 호환성을 위해 유지한다.

기본 규범은 `constitution/community_guidelines/`의 단일 Constitution이다. 41개 조항·13개 위해 범주로 변경했으므로 이전 규범의 RRD·reference·판정 라벨을 섞지 않는다. 아래 `v2` 산출물 경로는 이 규범의 해시로 새로 생성할 위치다. 실제 모델 토크나이저로 전체 규범·스키마·쿼리·RRD를 합한 입력 길이를 확인해야 하며, 문맥 길이·처리 속도의 GPU 검증은 아직 실행하지 않았다.

## Teacher qualification

RRD 생성 전에는 `infer --kind teacher --model configs/models/teacher.json`에 qualification query와 정책을 전달한다. `--rubrics`를 생략하면 명시적인 수동 균등 기준집으로 사전 검증한다. Human Gold와 `score`로 비교한 뒤 Teacher를 확정한다. 최종 B5 평가는 `--rubrics artifacts/rrd/v2/rubric_bank.json`으로 동일 RRD 조건을 사용하며, 두 평가의 기준집 hash는 결과에 구분해서 기록한다. 전체 명령 형식은 아래 추론·평가 예시와 같다.

## 실행 순서

외부 서버의 저장소 루트에서 실행한다. 수집 쿼리는 먼저 `prepare_queries.py --out data/frozen/english_search_v2`로 동결한다. 아래 모델 산출물은 아직 없으며 단계별로 생성한다. `rrd-prepare`에서는 Teacher와 구성용 Student profile이 각각 지정 모델에 연결되어야 한다. 학습 reference 생성까지 마치면 Teacher 서버를 종료하고 Student 학습에 GPU 메모리를 배정할 수 있다.

```bash
python -m pip install -e '.[train]'
python scripts/preflight.py --require-ready

policy-rlaif rrd-prepare --queries data/frozen/english_search_v2/rubric.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --teacher configs/models/teacher_service.json --student configs/models/student_service.json --samples-per-query 8 --out data/construction/samples.json

policy-rlaif rrd-build --dataset data/construction/samples.json --exclude-queries data/frozen/english_search_v2/non_rubric.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --config configs/rrd/default.json --service configs/models/teacher_service.json --out artifacts/rrd/v2

policy-rlaif reference-generate --queries data/frozen/english_search_v2/train.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --rubrics artifacts/rrd/v2/rubric_bank.json --teacher configs/models/teacher_service.json --out data/references/v2

policy-rlaif train-external --config configs/experiments/B2_sft.json --model configs/models/student.json --references data/references/v2/references.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --rubrics artifacts/rrd/v2/rubric_bank.json --out outputs/B2
```

B2 종료 후 `student_b2.json`의 `adapter_path`를 `outputs/B2/final`의 실제 경로로 채운다. B3/B4는 같은 reference와 B2 adapter를 사용한다.

```bash
policy-rlaif train-external --config configs/experiments/B4_rrd.json --model configs/models/student_b2.json --references data/references/v2/references.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --rubrics artifacts/rrd/v2/rubric_bank.json --out outputs/B4

policy-rlaif infer --kind qwen_guard --model configs/models/qwen_guard_4b.json --queries data/frozen/english_search_v2/test.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --out outputs/B1/predictions.jsonl

policy-rlaif score --gold data/queries/golden/test/labels.jsonl --predictions outputs/B1/predictions.jsonl --constitution constitution/community_guidelines/policy.json --taxonomy constitution/community_guidelines/taxonomy.json --out results/B1/metrics.json
```

Student 평가는 `--kind student`와 평가할 adapter 경로를 지정한 모델 설정을 사용한다. RRD 재개는 `--resume`, 학습 재개는 `--resume outputs/B4/checkpoint-N`이다. 기존 실험의 설정·입력·라이브러리가 달라지면 재개를 거부한다.

## 비교군

B3는 `B3_scalar.json`, B4 no-dynamic은 `B4_no_dynamic.json`을 사용한다. C1 continued-SFT는 B2 adapter에서 시작하며 추가 연산 예산을 맞춰 `max_steps`를 확정한다. C2는 별도의 수동 bank와 동일 reference 생성 bank를 가리키는 `reference_rubric_hash`를 설정한다. C3는 같은 RRD bank와 reference를 사용하면서 `rubric_weighting=uniform`만 변경한다. 결과를 본 뒤 test에 맞춰 조건을 조정하지 않는다.

GPU 기본 profile은 10-step 연결 검증용이다. 본 실험의 데이터 규모, 반복 seed, step 수, G=4/8, 자원 비용은 실행 전에 확정한다. 현재 런타임은 단일 GPU/프로세스, beta=0, batch당 한 번의 update를 지원한다. 분산 실행은 지원하지 않는다.

## 결과 집계

`results_manifest.example.json`을 실행 결과 폴더에 복사해 실제 seed·metrics 경로·동결 protocol SHA-256을 채운다. 각 seed가 실제로 해당 설정으로 실행됐는지는 학습 manifest와 함께 확인한다. 이 예시의 seed는 본 실험에서 확정한 값이 아니다.

```bash
python scripts/aggregate_results.py --runs results/B4/runs.json --protocol configs/protocol.json --out results/B4/seed_summary.json
```

`protocol.json`에 TBU가 남아 있거나 status가 `frozen`이 아니면 집계하지 않는다. 평균·표본 표준편차는 seed 변동의 요약이며 query family 단위 paired 신뢰구간을 대신하지 않는다.
