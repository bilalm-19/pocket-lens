"""Launch and talk to llama-server (one base model, adapters loaded but switched per request)."""
from __future__ import annotations

import os
import pathlib
import signal
import subprocess
import time

import httpx

from .config import ServeConfig


class LlamaServer:
    def __init__(self, cfg: ServeConfig, log_path: str = ".local/llama-server.log"):
        self.cfg, self.log_path = cfg, log_path
        self.proc: subprocess.Popen | None = None

    def start(self) -> None:
        env = os.environ.copy()
        if self.cfg.path_prefix:
            env["PATH"] = self.cfg.path_prefix + os.pathsep + env.get("PATH", "")
        pathlib.Path(self.log_path).parent.mkdir(parents=True, exist_ok=True)
        log = open(self.log_path, "ab")
        self.proc = subprocess.Popen(self.cfg.launch_command(), stdout=log, stderr=subprocess.STDOUT, env=env,
                                     start_new_session=True)

    def wait_ready(self, timeout: float = 240.0) -> None:
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.proc and self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited with code {self.proc.returncode}; see {self.log_path}")
            try:
                if httpx.get(self.cfg.llama_url + "/health", timeout=2).status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(1)
        raise TimeoutError(f"llama-server not ready after {timeout:.0f}s; see {self.log_path}")

    def stop(self) -> None:
        if not self.proc or self.proc.poll() is not None:
            return
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
            self.proc.wait(timeout=20)
        except (subprocess.TimeoutExpired, ProcessLookupError):
            try:
                os.killpg(self.proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    def restart(self, cfg: ServeConfig) -> None:
        self.stop()
        self.cfg = cfg
        self.start()
        self.wait_ready()

    def healthy(self) -> bool:
        try:
            return httpx.get(self.cfg.llama_url + "/health", timeout=2).status_code == 200
        except httpx.HTTPError:
            return False


def adapter_ids(llama_url: str, adapters) -> dict[str, int]:
    """Map adapter name -> the id llama-server gave it (ids follow the order of the --lora list)."""
    r = httpx.get(llama_url + "/lora-adapters", timeout=5)
    r.raise_for_status()
    by_file = {os.path.basename(a["path"]): a["id"] for a in r.json()}
    return {a.name: by_file[os.path.basename(a.gguf)] for a in adapters if os.path.basename(a.gguf) in by_file}
