# Verification

Install `.[search]` for the corpus extraction/assignment tests, then run `python -m unittest discover -s tests -v`. CI also installs CPU torch and the pinned Transformers/PEFT stack to run the actual DAPO tensor loss, a tiny random-weight Qwen model's LoRA backward pass, and production SFT/RL orchestration with test-only CPU models.

Tests cover contracts, approval/fixture gates, RRD weights/filtering/leakage/resume, service retries/cache identity, reward semantics, sampling caps, checkpoint tampering, optimizer/RNG restoration, native Guard parsing, evaluation denominators, dataset lineage and snapshots. Temporary unit-test records never establish research approval or measured results.

On restricted Windows hosts, point `TMP` and `TEMP` to a writable workspace directory. Set `OMP_NUM_THREADS=1` and `MKL_NUM_THREADS=1` for tiny-model CPU tests if thread oversubscription is costly. Optional tensor/model tests skip without their libraries; record skips explicitly.

These checks do not load the real 4B/27B weights or verify CUDA/NF4 kernels, production serving, model quality, or research claims. Use [the GPU runbook](../configs/gpu_smoke.md) for those checks.
