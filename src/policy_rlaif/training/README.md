# Training

SFT와 RL은 같은 reference를 사용하고, 보상은 모델 실행과 분리한다.

- `runtime.py`: 외부 단일 GPU의 LoRA/QLoRA SFT, 실제 rollout·보상 이후 group selection, 저장·재개.
- `dapo.py`: population-standardized advantage와 asymmetric clipped token loss.
- `groups.py`: 작은 fixture의 group 진단.
- `trl_backend.py`: 이전 TRL 0.25.1 비교 어댑터. 새 Qwen 실험은 `train-external`을 사용한다.

현재 외부 런타임은 beta=0, batch당 한 번 update, 단일 process/device를 지원한다. Dynamic Sampling은 실제 reward 이후에 적용하고, 일부 uniform slot은 reward 전에 정한다. Truncated completion은 loss에서 제외한다. Cap 내에 완전한 batch가 없으면 실패하고 모든 시도를 로그에 남긴다.

`outputs/<run_id>`에는 설정 lock, 모든 후보 출력과 reward, group 채택 여부, 학습 loss·gradient norm·GPU peak memory, checkpoint와 optimizer/RNG를 저장한다. B3/B4는 동일 B2 adapter를 지정한다. 같은 설정·입력·라이브러리에서만 재개하며, 외부 GPU 재개 검증은 실행 전 수행한다.

보상 계산은 기준 수 K와 출력 길이에 비례한다. 모델 forward/backward와 생성 길이가 실제 실행의 주요 병목이다. 단일 장치에 model과 optimizer 상태가 들어갈 GPU를 사용한다.

재개는 같은 실행의 마지막 완전한 checkpoint만 허용한다. `sessions.jsonl`로 재개 세션을 구분하며 실패한 rollout 비용도 로그에 남긴다. Step wall time은 checkpoint 저장을 포함하며 CUDA kernel execution time과 다르다. Zero-advantage 비율은 전체 시도와 채택 그룹을 각각 기록하고, nonzero-advantage token 비율은 실제 gradient norm과 구분한다.
