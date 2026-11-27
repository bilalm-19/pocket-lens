"""Serving configuration: which adapters exist, how llama-server is launched, how the gateway behaves.

Everything that changes when you add, remove or swap an adapter lives in `configs/serve/adapters.yaml`.
What the router looks for lives in `configs/serve/router.yaml` (see routing.py).
"""
from __future__ import annotations

import os
import pathlib
import re
from dataclasses import dataclass, field

import yaml

RESERVED = {"auto", "base"}  # "auto" = let the router pick; "base" = no adapter
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def expand(p) -> str:
    return str(pathlib.Path(os.path.expanduser(str(p))))


@dataclass
class Adapter:
    name: str
    gguf: str
    description: str = ""
    enabled: bool = True


@dataclass
class ServeConfig:
    server: str
    model: str
    llama_host: str = "127.0.0.1"
    llama_port: int = 8099
    ctx: int = 8192
    parallel: int = 1
    ngl: int = 99
    extra_args: list = field(default_factory=list)
    path_prefix: str = ""  # prepended to PATH when launching llama-server (e.g. the CUDA bin dir)
    gateway_host: str = "127.0.0.1"
    gateway_port: int = 8080
    request_defaults: dict = field(default_factory=dict)  # merged under every request body (client values win)
    default_system: str = ""  # used when a request has no system message
    log_file: str = ".local/serve_requests.jsonl"
    ui_store: str = ".local/ui_store.json"  # saved chats and bookmarks (private, gitignored)
    adapters: list[Adapter] = field(default_factory=list)

    @property
    def active(self) -> list[Adapter]:
        return [a for a in self.adapters if a.enabled]

    @property
    def llama_url(self) -> str:
        return f"http://{self.llama_host}:{self.llama_port}"

    def missing_files(self) -> list[str]:
        paths = [self.server, self.model] + [a.gguf for a in self.active]
        return [p for p in paths if not pathlib.Path(p).exists()]

    def launch_command(self) -> list[str]:
        cmd = [
            self.server, "-m", self.model, "-ngl", str(self.ngl), "-c", str(self.ctx),
            "--parallel", str(self.parallel), "--host", self.llama_host, "--port", str(self.llama_port),
            *[str(x) for x in self.extra_args],
        ]
        if self.active:
            cmd += ["--lora", ",".join(a.gguf for a in self.active), "--lora-init-without-apply"]
        return cmd


def load_serve(path) -> ServeConfig:
    raw = yaml.safe_load(pathlib.Path(path).read_text()) or {}
    ll, gw = raw.get("llama") or {}, raw.get("gateway") or {}
    adapters, seen = [], set()
    for item in raw.get("adapters") or []:
        name = str(item.get("name", ""))
        if not NAME_RE.match(name) or name in RESERVED:
            raise ValueError(f"adapter name {name!r}: use lowercase letters/digits/-/_, and not {sorted(RESERVED)}")
        if name in seen:
            raise ValueError(f"duplicate adapter name {name!r}")
        if not item.get("gguf"):
            raise ValueError(f"adapter {name!r}: gguf path is required")
        seen.add(name)
        adapters.append(Adapter(name, expand(item["gguf"]), item.get("description", ""), bool(item.get("enabled", True))))
    for key in ("server", "model"):
        if not ll.get(key):
            raise ValueError(f"llama.{key} is required")
    return ServeConfig(
        server=expand(ll["server"]), model=expand(ll["model"]),
        llama_host=ll.get("host", "127.0.0.1"), llama_port=int(ll.get("port", 8099)),
        ctx=int(ll.get("ctx", 8192)), parallel=int(ll.get("parallel", 1)), ngl=int(ll.get("ngl", 99)),
        extra_args=list(ll.get("extra_args") or []), path_prefix=str(ll.get("path_prefix") or ""),
        gateway_host=gw.get("host", "127.0.0.1"), gateway_port=int(gw.get("port", 8080)),
        request_defaults=dict(raw.get("request_defaults") or {}),
        default_system=str(raw.get("default_system") or ""),
        log_file=str(raw.get("log_file") or ".local/serve_requests.jsonl"),
        ui_store=str(raw.get("ui_store") or ".local/ui_store.json"),
        adapters=adapters,
    )
