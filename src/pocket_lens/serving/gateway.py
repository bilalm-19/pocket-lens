"""Gateway: an OpenAI-compatible endpoint that picks the adapter per request and forwards to llama-server.

Adapter choice, in order: `X-Adapter` header, `pocket_lens.adapter` in the body, else "auto" (the router decides).
Values: "auto", "base", or any enabled adapter name. The chosen adapter is applied with per-request `lora` scales
(chosen = 1.0, all others = 0.0). Response headers: X-Adapter, X-Route, X-Router-Confidence, X-Router-Ms, X-Fell-Back.
Latency is measured from the moment the request arrives, so it includes the router.
"""
from __future__ import annotations

import collections
import copy
import json
import os
import pathlib
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx

from . import routing
from .config import ServeConfig, load_serve
from .llama import LlamaServer, adapter_ids

UI_FILE = pathlib.Path(__file__).parent / "ui" / "index.html"


class BadRequest(Exception):
    pass


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
DEFAULT_CATEGORIES = ["Prompts to reuse", "Good answers", "To revisit"]


class Store:
    """Saved chats and bookmarks in one JSON file (atomic writes). Private data: lives under .local/, never in git."""

    def __init__(self, path):
        self.path, self.lock = pathlib.Path(path), threading.Lock()

    def _load(self) -> dict:
        try:
            data = json.loads(self.path.read_text())
        except (OSError, json.JSONDecodeError):
            data = {}
        data.setdefault("chats", {})
        data.setdefault("bookmarks", [])
        data.setdefault("categories", list(DEFAULT_CATEGORIES))
        return data

    def _save(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data))
        os.replace(tmp, self.path)

    def overview(self) -> dict:
        with self.lock:
            d = self._load()
        chats = [{"id": c["id"], "title": c.get("title", ""), "updated": c.get("updated", 0), "count": len(c.get("messages", []))}
                 for c in d["chats"].values()]
        return {"chats": sorted(chats, key=lambda c: -c["updated"]), "bookmarks": d["bookmarks"], "categories": d["categories"]}

    def get_chat(self, cid: str) -> dict | None:
        with self.lock:
            return self._load()["chats"].get(cid)

    def put_chat(self, cid: str, chat: dict) -> None:
        if not ID_RE.match(cid) or not isinstance(chat.get("messages"), list):
            raise BadRequest("invalid chat")
        with self.lock:
            d = self._load()
            d["chats"][cid] = {**chat, "id": cid}
            self._save(d)

    def delete_chat(self, cid: str) -> bool:
        with self.lock:
            d = self._load()
            existed = d["chats"].pop(cid, None) is not None
            self._save(d)
        return existed

    def put_meta(self, bookmarks, categories) -> None:
        if not isinstance(bookmarks, list) or not isinstance(categories, list) or len(bookmarks) > 5000:
            raise BadRequest("invalid bookmarks")
        with self.lock:
            d = self._load()
            d["bookmarks"], d["categories"] = bookmarks, [str(c) for c in categories]
            self._save(d)


class Gateway:
    def __init__(self, serve_path, router_path, root=".", llama: LlamaServer | None = None):
        self.serve_path, self.router_path, self.root = pathlib.Path(serve_path), pathlib.Path(router_path), pathlib.Path(root)
        self.cfg: ServeConfig = load_serve(self.serve_path)
        self.llama = llama  # None = attached to an already-running llama-server
        self.recent: collections.deque = collections.deque(maxlen=200)
        self.log_lock = threading.Lock()
        self.router = self._build_router()
        self.ids: dict[str, int] = {}
        self.refresh_ids()
        store_path = pathlib.Path(self.cfg.ui_store)
        self.store = Store(store_path if store_path.is_absolute() else self.root / store_path)

    def slot_ctx(self) -> int:
        """Context window one chat can use (llama-server splits the total across parallel slots)."""
        try:
            r = httpx.get(self.cfg.llama_url + "/props", timeout=3).json()
            n = (r.get("default_generation_settings") or {}).get("n_ctx")
            if n:
                return int(n)
        except (httpx.HTTPError, ValueError):
            pass
        return self.cfg.ctx // max(1, self.cfg.parallel)

    def count_tokens(self, text: str) -> int:
        r = httpx.post(self.cfg.llama_url + "/tokenize", json={"content": text}, timeout=10)
        r.raise_for_status()
        return len(r.json().get("tokens", []))

    # ---- configuration ----
    def _build_router(self) -> routing.Router:
        rc = routing.load_router(self.router_path)
        bad = routing.problems(rc, {a.name for a in self.cfg.active})
        if bad:
            raise ValueError("router config: " + "; ".join(bad))
        return routing.Router.from_config(rc, self.root)

    def refresh_ids(self) -> None:
        try:
            self.ids = adapter_ids(self.cfg.llama_url, self.cfg.active)
        except (httpx.HTTPError, KeyError, ValueError):
            self.ids = {}

    def reload(self) -> dict:
        """Re-read both config files. Router changes apply at once; adapter changes need llama-server to restart."""
        new = load_serve(self.serve_path)
        needs_restart = new.launch_command() != self.cfg.launch_command()
        old_cfg, self.cfg = self.cfg, new
        try:
            router = self._build_router()
        except Exception:
            self.cfg = old_cfg
            raise
        self.router = router
        restarted = False
        if needs_restart and self.llama is not None:
            self.llama.restart(new)
            restarted = True
        if not needs_restart or restarted:
            self.refresh_ids()
        return {"router_reloaded": True, "adapters_changed": needs_restart, "llama_restarted": restarted,
                "needs_manual_restart": needs_restart and not restarted}

    def state(self) -> dict:
        rc = self.router.cfg
        loaded = set(self.ids)
        return {
            "adapters": [{"name": a.name, "description": a.description, "loaded": a.name in loaded} for a in self.cfg.active],
            "router": {"backend": rc.backend, "fallback": rc.fallback, "min_confidence": rc.min_confidence,
                       "window": rc.window, "routes": [{"name": r.name, "adapter": r.adapter} for r in rc.routes]},
            "llama": {"url": self.cfg.llama_url, "healthy": self.llama.healthy() if self.llama else _ping(self.cfg.llama_url),
                      "ctx": self.cfg.ctx, "parallel": self.cfg.parallel},
            "context": {"limit": self.slot_ctx(), "total": self.cfg.ctx, "parallel": self.cfg.parallel},
        }

    # ---- request handling ----
    def resolve(self, body: dict, headers) -> tuple[str, routing.Decision | None]:
        want = headers.get("X-Adapter") or (body.get("pocket_lens") or {}).get("adapter") or "auto"
        if want == "auto":
            d = self.router.route(routing.routing_text(body.get("messages", []), self.router.cfg.window))
            return d.adapter, d
        if want == "base" or want in self.ids:
            return want, None
        raise BadRequest(f"unknown adapter {want!r}; choose auto, base, or one of {sorted(self.ids)}")

    def upstream_body(self, body: dict, adapter: str) -> dict:
        up = {k: v for k, v in body.items() if k != "pocket_lens"}
        up = deep_merge(self.cfg.request_defaults, up)
        msgs = list(up.get("messages", []))
        if self.cfg.default_system and not any(m.get("role") == "system" for m in msgs):
            msgs.insert(0, {"role": "system", "content": self.cfg.default_system})
        up["messages"] = msgs
        if up.get("stream"):
            up.setdefault("stream_options", {"include_usage": True})
        up["lora"] = [{"id": i, "scale": 1.0 if n == adapter else 0.0} for n, i in self.ids.items()]
        return up

    def log(self, entry: dict) -> None:
        self.recent.append(entry)
        try:
            p = pathlib.Path(self.cfg.log_file)
            p = p if p.is_absolute() else self.root / p
            p.parent.mkdir(parents=True, exist_ok=True)
            with self.log_lock, open(p, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except OSError:
            pass


def _ping(url: str) -> bool:
    try:
        return httpx.get(url + "/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


def make_handler(gw: Gateway):
    class Handler(BaseHTTPRequestHandler):
        server_version = "pocket-lens-gateway"

        def log_message(self, *a):  # quiet; requests are logged to the jsonl file
            pass

        def _send(self, status: int, payload: bytes, ctype="application/json", extra: dict | None = None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(payload)))
            for k, v in (extra or {}).items():
                self.send_header(k, str(v))
            self.end_headers()
            self.wfile.write(payload)

        def _json(self, status: int, obj) -> None:
            self._send(status, json.dumps(obj).encode())

        def _read_json(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            try:
                return json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError as e:
                raise BadRequest(f"invalid JSON: {e}")

        def do_GET(self):
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self._send(200, UI_FILE.read_bytes(), "text/html; charset=utf-8")
            if path == "/api/state":
                return self._json(200, gw.state())
            if path == "/api/recent":
                return self._json(200, list(gw.recent))
            if path == "/api/store":
                return self._json(200, gw.store.overview())
            if path.startswith("/api/chat/"):
                chat = gw.store.get_chat(path.rsplit("/", 1)[1])
                return self._json(200, chat) if chat else self._json(404, {"error": "no such chat"})
            try:  # everything else (/health, /props, /v1/models, ...) goes straight to llama-server
                r = httpx.get(gw.cfg.llama_url + self.path, timeout=10)
                self._send(r.status_code, r.content, r.headers.get("content-type", "application/json"))
            except httpx.HTTPError as e:
                self._json(502, {"error": f"llama-server unreachable: {e}"})

        def do_POST(self):
            path = self.path.split("?")[0]
            try:
                if path == "/v1/chat/completions":
                    return self._chat(self._read_json())
                if path == "/api/route":
                    body = self._read_json()
                    text = body.get("text") or routing.routing_text(body.get("messages", []), gw.router.cfg.window)
                    return self._json(200, gw.router.route(text).to_dict())
                if path == "/api/reload":
                    return self._json(200, gw.reload())
                if path == "/api/tokenize":
                    return self._json(200, {"count": gw.count_tokens(str(self._read_json().get("text", "")))})
                self._json(404, {"error": "not found"})
            except BadRequest as e:
                self._json(400, {"error": str(e)})
            except Exception as e:  # config errors on reload etc.
                self._json(500, {"error": f"{type(e).__name__}: {e}"})

        def do_PUT(self):
            path = self.path.split("?")[0]
            try:
                if path.startswith("/api/chat/"):
                    gw.store.put_chat(path.rsplit("/", 1)[1], self._read_json())
                    return self._json(200, {"ok": True})
                if path == "/api/bookmarks":
                    body = self._read_json()
                    gw.store.put_meta(body.get("bookmarks"), body.get("categories"))
                    return self._json(200, {"ok": True})
                self._json(404, {"error": "not found"})
            except BadRequest as e:
                self._json(400, {"error": str(e)})

        def do_DELETE(self):
            path = self.path.split("?")[0]
            if path.startswith("/api/chat/"):
                return self._json(200, {"deleted": gw.store.delete_chat(path.rsplit("/", 1)[1])})
            self._json(404, {"error": "not found"})

        def _chat(self, body: dict) -> None:
            t0 = time.perf_counter()
            adapter, d = gw.resolve(body, self.headers)
            router_ms = d.ms if d else 0.0
            meta = {"X-Adapter": adapter, "X-Route": (d.route or "") if d else "", "X-Fell-Back": str(bool(d and d.fell_back)).lower(),
                    "X-Router-Confidence": round(d.confidence, 4) if d else "", "X-Router-Ms": round(router_ms, 3)}
            entry = {"ts": time.time(), "adapter": adapter, "mode": "auto" if d else "manual", "route": meta["X-Route"],
                     "confidence": meta["X-Router-Confidence"], "router_ms": meta["X-Router-Ms"], "fell_back": bool(d and d.fell_back)}
            up = gw.upstream_body(body, adapter)
            url = gw.cfg.llama_url + "/v1/chat/completions"
            try:
                with httpx.Client(timeout=None) as c:
                    if not up.get("stream"):
                        r = c.post(url, json=up)
                        entry["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                        try:
                            u = r.json().get("usage") or {}
                            entry.update(prompt_tokens=u.get("prompt_tokens"), completion_tokens=u.get("completion_tokens"))
                        except ValueError:
                            pass
                        gw.log(entry)
                        return self._send(r.status_code, r.content, r.headers.get("content-type", "application/json"), meta)
                    with c.stream("POST", url, json=up) as r:
                        if r.status_code != 200:
                            err = r.read()
                            entry["error"] = f"HTTP {r.status_code}"
                            gw.log(entry)
                            return self._send(r.status_code, err, r.headers.get("content-type", "application/json"), meta)
                        self.send_response(200)
                        self.send_header("Content-Type", "text/event-stream")
                        self.send_header("Cache-Control", "no-cache")
                        for k, v in meta.items():
                            self.send_header(k, str(v))
                        self.end_headers()
                        ttft = None
                        for line in r.iter_lines():
                            if line.startswith("data:") and line[5:].strip() != "[DONE]":
                                try:
                                    obj = json.loads(line[5:])
                                except json.JSONDecodeError:
                                    obj = {}
                                for ch in obj.get("choices", []):
                                    delta = ch.get("delta") or {}
                                    if ttft is None and (delta.get("content") or delta.get("reasoning_content")):
                                        ttft = (time.perf_counter() - t0) * 1000
                                if obj.get("usage"):
                                    entry.update(prompt_tokens=obj["usage"].get("prompt_tokens"),
                                                 completion_tokens=obj["usage"].get("completion_tokens"))
                                if obj.get("timings"):
                                    entry["tok_s"] = round(obj["timings"].get("predicted_per_second") or 0, 1) or None
                            self.wfile.write((line + "\n").encode())
                        entry["ttft_ms"] = round(ttft, 1) if ttft is not None else None
                entry["total_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                gw.log(entry)
            except (BrokenPipeError, ConnectionResetError):
                entry["error"] = "client disconnected"
                gw.log(entry)
            except httpx.HTTPError as e:
                entry["error"] = f"llama-server: {e}"
                gw.log(entry)
                try:
                    self._json(502, {"error": entry["error"]})
                except OSError:
                    pass

    return Handler


def serve(gw: Gateway) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer((gw.cfg.gateway_host, gw.cfg.gateway_port), make_handler(gw))
    srv.daemon_threads = True
    return srv
