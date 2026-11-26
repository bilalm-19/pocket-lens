# 001: Environment setup

**Status:** in-progress
**Phase:** 0

## Goal
A working WSL2 environment where a small GGUF model runs on the GPU and reports tok/s.

## Context
Findings so far (2026-11-26): Windows 11, WSL2 Ubuntu 24.04, RTX 5060 Laptop 8 GB (~7.2 GB free of VRAM
with Windows apps open), driver 610.47 / CUDA 13.3, WSL RAM 11 GB (host 23.7 GB), Python 3.12.3,
gcc + cmake present, `uv` and `nvcc` missing. Repo cloned to `~/pocket-lens`.
RTX 5060 is Blackwell: needs recent PyTorch (CUDA 12.8+); verify Unsloth/bitsandbytes work, do not assume.

## Steps
- [ ] Install `uv` (user space)
- [ ] Python env + PyTorch (CUDA) + transformers/peft/trl; confirm `torch.cuda.is_available()` on the 5060
- [ ] Unsloth + bitsandbytes import and tiny QLoRA forward pass check
- [ ] CUDA toolkit in WSL, build llama.cpp with CUDA
- [ ] Smoke test: run a small GGUF, record tok/s and VRAM use
- [ ] Optionally raise WSL RAM to ~16 GB via `.wslconfig`

## Done when
- [ ] Smoke test tok/s recorded in `results/PHASE_0.md`
- [ ] Exact versions recorded (torch, CUDA, llama.cpp commit)

## Needs user approval
CUDA toolkit download (~3 GB), `.wslconfig` change, any model download > 2 GB.
