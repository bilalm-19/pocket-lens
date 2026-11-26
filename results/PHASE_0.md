# Phase 0: environment and tooling gate

Date: 2026-11-26. Machine: Windows 11 + WSL2 Ubuntu 24.04, RTX 5060 Laptop (8 GB, sm_120), driver 610.47.

## Versions
| Component | Version |
|-----------|---------|
| Python / uv | 3.12.3 / 0.13.10 |
| PyTorch | 2.11.0+cu128 (torchvision 0.26.0+cu128) |
| CUDA toolkit (WSL) | 12.8.93 (`/usr/local/cuda-12.8`) |
| Unsloth / transformers / peft / trl | 2026.11.12 / 5.17.0 / 0.22.0 / 1.15.0 |
| bitsandbytes / accelerate | 0.50.2 / 1.16.0 |
| llama.cpp | commit `07ba74b`, built with CUDA, arch 120 |
| Base model | Qwen/Qwen3.5-4B (Apache 2.0, 4.33 B params, 8.7 GiB bf16) |

## Gate (a): QLoRA training works
Unsloth loads Qwen3.5-4B in 4-bit (3.54 GiB), LoRA r=16 (21.2 M trainable, 0.47%). 10 SFT steps on 40 toy examples:
loss 1.86 -> 0.20, peak VRAM 3.88 GiB, ~0.3-0.4 s/step after a ~70 s first-step compile. Note: `causal_conv1d` runs a
slower PyTorch fallback (no optimized kernel installed); xformers unusable with this torch build (PyTorch attention used).

## Gate (b): adapter loads and applies in llama.cpp
Base converted to GGUF (f16, then Q8_0 4.28 GiB and Q4_K_M 2.61 GiB); adapter converted to GGUF LoRA (41 MB).
`llama-server --lora ... --lora-init-without-apply`, adapter switched per request via the `lora` field:
- scale 0 (base): normal verbose answer with markdown and explanation
- scale 1 (adapter): exactly the terse trained format (`print(sum(range(1, 24)))`)
So per-request adapter selection works, which is the core of the architecture. (The adapter was trained on 4-bit weights
and applied on Q8_0 weights with no visible problem on this toy case; check again on real tasks.)

## Speed (llama-bench, all layers on GPU, single run, GPU also drives Windows display)
| Quant | Size | Prompt (pp512) | Generation (tg128) |
|-------|------|----------------|--------------------|
| Q8_0 | 4.28 GiB | 4055 tok/s | 64.6 tok/s |
| Q4_K_M | 2.61 GiB | 3845 tok/s | 87.1 tok/s |
Server, Q8_0, one request each: adapter off 64.2 tok/s, adapter on 55.3 tok/s (single sample; the adapter may cost ~14%,
to be measured properly in the eval). Server VRAM not measured yet.

## Decisions
- Qwen3.5-4B passes the tooling gate and stays the base (non-thinking). Serving quant (Q4_K_M vs Q8_0) is decided by the
  eval and latency numbers: Q4_K_M is ~35% faster; Q8_0 is more faithful.

## Not done / next
- `.wslconfig` RAM bump skipped: not needed so far (11 GB was enough).
- Next: task 002, the eval harness.
