# GPU 실행 및 검증 runbook

현재 CPU pipeline은 검증됐지만 GPU 학습, Teacher/guard 추론, DAPO dynamic integration은 미검증이다.
로컬 점검에서 RTX 3070 Ti 8,192 MiB / driver 591.86을 확인했다. 이것으로 4B full-parameter
training 또는 14B/32B inference가 가능하다고 보장하지 않는다. 계획서 A100 80GB는 후보 환경이다.

## 1. 환경과 입력 준비

Linux GPU 환경에서 별도 venv를 만든다. `python scripts/preflight.py`, `nvidia-smi`와 CUDA 호환성을
저장한다. CPU 핵심 설치와 GPU wheel 선택을 분리하고 대상 드라이버에 맞는 PyTorch wheel을 선택한다.
이번 reference adapter는 TRL 0.25.1 / Transformers 4.57.3 / Torch 2.9.1 / datasets 4.4.1 /
accelerate 1.12.0 / PEFT 0.18.0에 고정했다. 최신 버전이라는 뜻이 아니며 해당 API를 기준으로 했다.
실제 GPU 호환성은 전체 설치·실행 후만 인정한다. vLLM/bitsandbytes는 기본 설치하지 않는다.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[train]'
python scripts/preflight.py
python -m pip freeze > runs-environment.txt
```

마지막 파일은 로컬 보관하고 기록에서 필요한 package lock만 검토 후 추적한다. 실제 query·credential은
Git에 올리지 않는다. model/tokenizer는 immutable commit SHA로 고정하고 다운로드 사용권을 확인한다.
template/context 길이를 tokenizer로 측정한다. 어댑터는 prompt가 길면 policy를 몰래 잘라내지 않고 실패한다.

## 2. Teacher와 silver

Gold qualification을 끝내고 model revision을 고정한다. 성지원 retriever, 류혜경 frozen bank,
실제 TeacherClient를 `build_references`에 주입한다. 실사용 silver 생성은 train split만 받는다.
query ID/family/split, dataset hash, policy/rubric/taxonomy hash, prompt version, seed,
모든 attempt token 사용량, context hash를 저장한다. second pass 비용과 hard cases도 포함한다.
그 후 Teacher process를 종료하고 메모리가 회수된 것을 확인한 뒤 Student 학습을 시작한다.
실제 Teacher API/vLLM client는 이 저장소의 mock 구현이 대신하지 않으며 팀 환경에 맞춰 연결해야 한다.

## 3. 실제 SFT/no-dynamic RL adapter

`configs/train_sft.json`의 revision placeholder를 검증한 SHA로 바꾸어 새 config에 저장한다.
SFT 완료 checkpoint를 B3/B4 공통 초기화로 사용한다. 로컬 checkpoint 경로를 쓰면 파일 hash도 lock에
기록한다. revision 필드는 upstream base 모델의 immutable SHA를 유지한다.

```sh
policy-rlaif train --config configs/local-sft.json --references data/silver/train.jsonl --policy data/raw/policy.json --taxonomy data/raw/taxonomy.json --rubrics data/raw/rubrics.json --out runs/B2
policy-rlaif train --config configs/local-scalar.json --references data/silver/train.jsonl --policy data/raw/policy.json --taxonomy data/raw/taxonomy.json --rubrics data/raw/rubrics.json --out runs/B3
```

structured 비교는 동일 입력을 유지하며 reward_mode=structured로 한다. fixture 입력은 거부한다.
현재 adapter는 full-parameter reference 코드이며 PEFT/QLoRA는 미연결이다. 메모리가 부족하면
실행 규모를 줄여 smoke test를 먼저 수행한다. 실제 4B QLoRA 실험 전에 PEFT 초기화·저장·재개 및
같은 B2 adapter warm-start를 별도로 연결·검증해야 한다. 환경 확인 없이 대형 모델을 자동 실행하지 않는다.

SFT는 completion-only loss, RL은 TRL DAPO-style token loss, clipping=0.20/0.28,
group reward normalization, beta=0 기본값, EOS/padding masking을 사용한다. KL은 beta>0 설정으로
가능하나 검증 전이다. `mask_truncated_completions=true`: invalid JSON reward=-1과 별개로
max-length truncation의 token gradient를 masking한다. 따라서 모든 invalid가 동일 gradient를 갖지는 않는다.
긴 reasoning의 overlong shaping을 구현한 것은 아니다. `num_iterations=1`은 보수적 smoke 시작값이다.

## 4. Dynamic Sampling 구현 대기

`training/groups.py`는 reward 뒤 선별하는 CPU 계약이다. TRL의 실제 generation/scoring과 advantage
계산 사이에 연결되어 있지 않다. `dynamic_sampling=true`는 `TODO[GPU-DYNAMIC]` 오류로 중단한다.
연결 시 query ID와 G개 completion 정렬, 모든 discarded token 비용, cap/mix 규칙,
truncation 이후 실제 유효 token, multi-rank target batch와 cap 동기화를 함께 검증한다.
cap에서 부족한 batch는 모든 rank에서 일관되게 skip하고 이유·낭비 비용을 기록하는 방안을 제안한다.
일반 DataLoader sampler로 대체하거나 `loss_type=dapo`만 설정해 완료라고 보고하지 않는다.

## 5. smoke / resume / 비용

최초에는 작은 검증된 train subset, G=4, max_steps=10으로 실행한다. 확인할 항목은 모델 parameter
변화, finite loss/reward, group 정렬, EOS/truncation mask, checkpoint 생성, 중단 후 optimizer/RNG
복원, evaluation consistency, GPU peak allocation이다. 성공 후에만 계획서의 500–2,000 prompt
smoke와 본 실험으로 확대한다.

```sh
policy-rlaif train --config configs/local-scalar.json --references data/silver/train.jsonl --policy data/raw/policy.json --taxonomy data/raw/taxonomy.json --rubrics data/raw/rubrics.json --out runs/B3 --resume runs/B3/checkpoint-5
```

config/references/checkpoint identity가 lock과 다르면 재개를 거부한다. config 변경은 별도 실험이다.
GPU-hours와 wall time, warm start, reference/second-pass tokens, 버린 rollout, evaluation을 나누어
수집하고 `RunManifest`/`EvaluationResult`로 내보낸다. 실측 ledger 자동 수집과 최종 Human Gold
inference harness는 다음 GPU 단계 작업이다. `trainer.train()` 종료 파일만으로 평가 완료라 하지 않는다.

실패 진단: OOM은 context/G/batch/precision과 QLoRA 연결을 검토, reward NaN은 evaluator·weight·group
variance 확인, invalid 급증은 prompt budget/schema/tokenizer/EOS 확인, zero signal은 반복 candidate와
masking 확인, context drift는 manifest와 policy hash 확인. 전체 테스트를 다시 도는 것보다 실패한 경계를
재현하는 smoke를 우선한다.

## 참고 API 근거

- [TRL 0.25.1 SFT](https://huggingface.co/docs/trl/v0.25.1/sft_trainer)
- [Pinned GRPOConfig source](https://github.com/huggingface/trl/blob/v0.25.1/trl/trainer/grpo_config.py)
- [Pinned SFTConfig source](https://github.com/huggingface/trl/blob/v0.25.1/trl/trainer/sft_config.py)

2026-09-22에 문서/소스를 확인했다. GPU 환경에서 설치 버전·실제 API를 다시 확인한다.
