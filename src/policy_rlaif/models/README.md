# Models

역할별 출력 계약이 다르므로 Student, Teacher, 공개 Guard를 분리한다. 가중치는 외부 실험 서버에서 다운로드하며 Git에 저장하지 않는다.

- `student/qwen.py`: pinned Hugging Face 모델, LoRA/QLoRA, B2 adapter 로딩.
- `teacher/`: 고정 기준집을 반영한 reference prompt와 2-pass adjudication.
- `service.py`: 외부 JSON 모델 서버, bounded retry, request cache, token audit.
- `guards/`: Qwen3Guard·Llama Guard의 native 응답 파싱.

Qwen3.8-27B는 공식 config의 `Qwen3_5ForConditionalGeneration` architecture를 사용한다. Generic Hugging Face loader가 config를 읽게 하며 모델 이름으로 클래스명을 추정하지 않는다. 실제 가중치 로딩·양자화·GPU 호환성은 외부 서버에서 검증한다.

공개 Guard의 native category는 별도로 보존한다. Qwen의 controversial은 unmappable이며 연구의 defer와 동일시하지 않는다. 모델별 설정과 공식 model card 링크는 [`configs/models`](../../../configs/models)에 있다.
