# Tests

정책 계약, RRD 구성·가중치·누수·재개, reference 보상, native Guard 파싱, 평가 분모와 모델 서비스 오류를 검증한다. 합성 fixture를 실제 실험 데이터로 오인하지 않도록 provenance도 검사한다.

기본 실행: `python -m unittest discover -s tests -v`. CI는 CPU PyTorch와 고정된 Transformers/PEFT를 추가 설치해 DAPO gradient 및 작은 random-weight Qwen3.5 모델의 LoRA backward까지 실행한다. GPU 커널, 실제 4B/27B 가중치와 성능 검증은 포함하지 않는다.
