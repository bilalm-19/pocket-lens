# 001: Environment setup

**Status:** done
**Phase:** 0

## Goal
A working WSL2 environment where a small GGUF model runs on the GPU and reports tok/s.

## Context
Findings so far (2026-11-26): Windows 11, WSL2 Ubuntu 24.04, RTX 5060 Laptop 8 GB (~7.2 GB free of VRAM
with Windows apps open), driver 610.47 / CUDA 13.3, WSL RAM 11 GB (host 23.7 GB), Python 3.12.3,
gcc + cmake present, `uv` and `nvcc` missing. Repo cloned to `~/pocket-lens`.
RTX 5060 is Blackwell: needs recent PyTorch (CUDA 12.8+); verify Unsloth/bitsandbytes work, do not assume.

## Steps
- [x] Install `uv` 0.13.10 (user space, `~/.local/bin`)
- [x] `.venv` (Python 3.12.3) + PyTorch 2.11.0+cu128; `torch.cuda.is_available()` True on the 5060 (sm_120), bf16 matmul works, 6.87/7.96 GiB VRAM free
- [x] transformers 5.17.0, peft 0.22.0, trl 1.15.0, accelerate 1.16.0, torchvision 0.26.0+cu128 (torch unchanged)
- [x] bitsandbytes 0.50.2: 4-bit (nf4) Linear forward+backward OK on the 5060; Unsloth 2026.11.12 imports. Warnings, non-blocking: xformers doesn't load with torch 2.11+cu128 (Unsloth falls back to PyTorch attention); torchao Hopper-only .so files fail to load.
- [x] Gate (a) PASSED: Qwen/Qwen3.5-4B (Apache 2.0, 8.7 GiB bf16, in HF cache) loads in 4-bit via Unsloth (3.54 GiB), LoRA r=16 (21.2M trainable params), 10 SFT steps: loss 1.86 -> 0.20, peak VRAM 3.88 GiB, adapter saved. First step ~70 s (compile), then ~0.3-0.4 s/step. `causal_conv1d` falls back to a slower PyTorch path (installing it needs nvcc/CUDA toolkit).
- [x] CUDA toolkit 12.8.93 in WSL (user ran the apt install), llama.cpp built with CUDA (commit 07ba74b)
- [x] Gate (b) PASSED: base -> GGUF (f16/Q8_0/Q4_K_M), adapter -> GGUF LoRA, `llama-server --lora`; per-request adapter on/off changes the output as trained
- [x] Smoke test: Q4_K_M 87.1 tok/s, Q8_0 64.6 tok/s generation (llama-bench); see `results/PHASE_0.md`
- [ ] `.wslconfig` RAM bump: skipped (not needed so far)

## Done when
- [ ] Smoke test tok/s recorded in `results/PHASE_0.md`
- [ ] Exact versions recorded (torch, CUDA, llama.cpp commit)

## Needs user approval
CUDA toolkit download (~3 GB), `.wslconfig` change, any model download > 2 GB.
