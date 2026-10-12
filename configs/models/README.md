# Models

모델 ID와 immutable revision, 실행 방식만 저장한다. `student`는 B2 이전 base, `student_b2`는 공통 B2 adapter에서 시작하는 후속 학습 설정이다. `*_service`는 RRD 구성·reference 생성용 API 연결이며 `base_url=TBU`를 실험 전에 채운다. 로컬 Hugging Face 로더는 외부 CUDA 서버에서만 실행한다.

Student는 Qwen3.5-4B, Teacher 후보는 Qwen3.8-27B이다. 공개 Guard는 각 모델의 native prompt·출력 파서를 사용한다. 가중치·API key·학습 checkpoint는 이 폴더에 저장하지 않는다. Teacher qualification과 실제 GPU 호환성 검증은 TBU이다.
