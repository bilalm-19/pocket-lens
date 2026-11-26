"""Streaming client for any OpenAI-compatible /chat/completions endpoint, with latency measurement.

Timing is wall clock on the client: request sent -> first content token (TTFT) -> last token (total). If the endpoint
(e.g. the router service) sends an `X-Router-Ms` header, it is recorded so router overhead can be broken out.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass

import httpx


@dataclass
class Completion:
    text: str = ""
    ttft: float | None = None
    total: float = 0.0
    completion_tokens: int | None = None
    prompt_tokens: int | None = None
    router_ms: float | None = None
    finish_reason: str | None = None
    error: str | None = None
    server_tok_s: float | None = None

    @property
    def gen_tok_s(self) -> float | None:
        """Generation speed seen by the client: tokens after the first, over the time after the first."""
        if self.completion_tokens and self.ttft is not None and self.total > self.ttft and self.completion_tokens > 1:
            return (self.completion_tokens - 1) / (self.total - self.ttft)
        return None


def chat(
    endpoint: str,
    model: str,
    messages: list[dict],
    *,
    temperature: float = 0.0,
    seed: int = 0,
    max_tokens: int = 1024,
    extra_body: dict | None = None,
    headers: dict | None = None,
    timeout: float = 300.0,
) -> Completion:
    body = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "seed": seed,
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    body.update(extra_body or {})
    url = endpoint.rstrip("/") + "/chat/completions"
    out = Completion()
    chunks = 0
    t0 = time.perf_counter()
    try:
        with httpx.Client(timeout=timeout) as client:
            with client.stream("POST", url, json=body, headers=headers) as r:
                if r.status_code != 200:
                    out.error = f"HTTP {r.status_code}: {r.read().decode(errors='replace')[:300]}"
                    out.total = time.perf_counter() - t0
                    return out
                rm = r.headers.get("x-router-ms")
                if rm:
                    out.router_ms = float(rm)
                parts: list[str] = []
                for line in r.iter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line[5:].strip()
                    if payload == "[DONE]":
                        break
                    obj = json.loads(payload)
                    if obj.get("usage"):
                        out.completion_tokens = obj["usage"].get("completion_tokens")
                        out.prompt_tokens = obj["usage"].get("prompt_tokens")
                    if obj.get("timings"):
                        out.server_tok_s = obj["timings"].get("predicted_per_second")
                    for ch in obj.get("choices", []):
                        piece = (ch.get("delta") or {}).get("content")
                        if piece:
                            if out.ttft is None:
                                out.ttft = time.perf_counter() - t0
                            parts.append(piece)
                            chunks += 1
                        if ch.get("finish_reason"):
                            out.finish_reason = ch["finish_reason"]
                out.text = "".join(parts)
    except (httpx.HTTPError, json.JSONDecodeError) as e:
        out.error = f"{type(e).__name__}: {e}"
    out.total = time.perf_counter() - t0
    if out.completion_tokens is None and chunks:
        out.completion_tokens = chunks  # approximation: one chunk ~ one token
    return out
