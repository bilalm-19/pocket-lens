"""Serving layer tests: config validation, routing, and the gateway against a fake llama-server (no GPU needed)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest
import yaml

from pocket_lens.serving import gateway, routing
from pocket_lens.serving.config import load_serve

ADAPTERS = {
    "llama": {"server": "/bin/true", "model": "/tmp/m.gguf", "port": 0},
    "gateway": {"port": 0},
    "default_system": "You are a coding assistant.",
    "request_defaults": {"temperature": 0.0},
    "adapters": [
        {"name": "sql", "gguf": "/tmp/lens-sql.gguf"},
        {"name": "shell", "gguf": "/tmp/lens-shell.gguf"},
        {"name": "off", "gguf": "/tmp/off.gguf", "enabled": False},
    ],
}
ROUTER = {
    "backend": "keywords", "fallback": "base", "min_confidence": 0.6,
    "routes": [
        {"name": "sql", "adapter": "sql", "patterns": [r"\bselect\b", r"\btable\b", r"\bjoin\b"]},
        {"name": "shell", "adapter": "shell", "patterns": [r"\bbash\b", r"\bgrep\b", r"\bfind\b"]},
    ],
}


class FakeLlama(BaseHTTPRequestHandler):
    seen: list = []

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/health":
            body = b'{"status":"ok"}'
        elif self.path == "/props":
            body = b'{"default_generation_settings": {"n_ctx": 4096}}'
        elif self.path == "/lora-adapters":
            body = json.dumps([{"id": 0, "path": "/tmp/lens-sql.gguf", "scale": 0.0},
                               {"id": 1, "path": "/tmp/lens-shell.gguf", "scale": 0.0}]).encode()
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/tokenize":
            body = json.dumps({"tokens": list(range(len(req["content"].split())))}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
            return
        FakeLlama.seen.append(req)
        if req.get("stream"):
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
            for piece in ("he", "llo"):
                self.wfile.write(f'data: {json.dumps({"choices": [{"delta": {"content": piece}}]})}\n\n'.encode())
            self.wfile.write(f'data: {json.dumps({"choices": [], "usage": {"prompt_tokens": 5, "completion_tokens": 2}})}\n\n'.encode())
            self.wfile.write(b"data: [DONE]\n\n")
        else:
            body = json.dumps({"choices": [{"message": {"content": "hello"}}], "usage": {"prompt_tokens": 5, "completion_tokens": 2}}).encode()
            self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)


@pytest.fixture()
def stack(tmp_path):
    fake = ThreadingHTTPServer(("127.0.0.1", 0), FakeLlama)
    threading.Thread(target=fake.serve_forever, daemon=True).start()
    FakeLlama.seen = []
    cfg = dict(ADAPTERS, llama=dict(ADAPTERS["llama"], port=fake.server_address[1]), log_file=str(tmp_path / "log.jsonl"))
    (tmp_path / "adapters.yaml").write_text(yaml.safe_dump(cfg))
    (tmp_path / "router.yaml").write_text(yaml.safe_dump(ROUTER))
    gw = gateway.Gateway(tmp_path / "adapters.yaml", tmp_path / "router.yaml", root=tmp_path)
    srv = gateway.serve(gw)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield gw, f"http://127.0.0.1:{srv.server_address[1]}", tmp_path
    srv.shutdown(); fake.shutdown()


def post(url, text, **kw):
    return httpx.post(url + "/v1/chat/completions", json={"messages": [{"role": "user", "content": text}], **kw}, timeout=10)


def test_config_rejects_reserved_and_duplicate_names(tmp_path):
    for bad in ("base", "auto"):
        cfg = dict(ADAPTERS, adapters=[{"name": bad, "gguf": "/x"}])
        (tmp_path / "c.yaml").write_text(yaml.safe_dump(cfg))
        with pytest.raises(ValueError):
            load_serve(tmp_path / "c.yaml")
    cfg = dict(ADAPTERS, adapters=[{"name": "a", "gguf": "/x"}, {"name": "a", "gguf": "/y"}])
    (tmp_path / "c.yaml").write_text(yaml.safe_dump(cfg))
    with pytest.raises(ValueError):
        load_serve(tmp_path / "c.yaml")


def test_launch_command_loads_only_enabled_adapters(tmp_path):
    (tmp_path / "c.yaml").write_text(yaml.safe_dump(ADAPTERS))
    cmd = load_serve(tmp_path / "c.yaml").launch_command()
    assert "--lora-init-without-apply" in cmd
    assert cmd[cmd.index("--lora") + 1] == "/tmp/lens-sql.gguf,/tmp/lens-shell.gguf"


def test_router_problems_catch_unknown_adapter_and_fallback():
    rc = routing.RouterConfig(backend="keywords", fallback="ghost", routes=[routing.Route("a", "nope", patterns=["x"])])
    bad = routing.problems(rc, {"sql"})
    assert any("fallback" in b for b in bad) and any("nope" in b for b in bad)


def test_keywords_router_and_fallback():
    r = routing.Router.from_config(routing.config_from_dict(ROUTER))
    assert r.route("select * from a join b").adapter == "sql"
    d = r.route("tell me a joke")
    assert d.fell_back and d.adapter == "base"


def test_tfidf_router_learns_examples():
    rc = routing.RouterConfig(routes=[
        routing.Route("sql", "sql", examples=["select name from users", "join two tables on id", "group by customer count rows"]),
        routing.Route("shell", "shell", examples=["grep the log for errors", "bash loop over files", "find files modified today"]),
    ], min_confidence=0.0)
    r = routing.Router.from_config(rc)
    assert r.route("select total from orders group by customer").adapter == "sql"
    assert r.route("bash script to grep logs").adapter == "shell"


def test_gateway_auto_routes_and_sets_lora_scales(stack):
    gw, url, _ = stack
    r = post(url, "select * from t join u")
    assert r.status_code == 200
    assert r.headers["x-adapter"] == "sql" and float(r.headers["x-router-ms"]) >= 0
    sent = FakeLlama.seen[-1]
    assert sent["lora"] == [{"id": 0, "scale": 1.0}, {"id": 1, "scale": 0.0}]
    assert "pocket_lens" not in sent and sent["temperature"] == 0.0
    assert sent["messages"][0]["role"] == "system"


def test_gateway_manual_override_and_base(stack):
    _, url, _ = stack
    r = post(url, "select * from t", pocket_lens={"adapter": "shell"})
    assert r.headers["x-adapter"] == "shell" and FakeLlama.seen[-1]["lora"] == [{"id": 0, "scale": 0.0}, {"id": 1, "scale": 1.0}]
    r = httpx.post(url + "/v1/chat/completions", headers={"X-Adapter": "base"},
                   json={"messages": [{"role": "user", "content": "select"}]}, timeout=10)
    assert r.headers["x-adapter"] == "base" and all(l["scale"] == 0.0 for l in FakeLlama.seen[-1]["lora"])


def test_gateway_rejects_unknown_and_disabled_adapter(stack):
    _, url, _ = stack
    assert post(url, "hi", pocket_lens={"adapter": "ghost"}).status_code == 400
    assert post(url, "hi", pocket_lens={"adapter": "off"}).status_code == 400


def test_gateway_streams_and_logs_latency(stack):
    gw, url, tmp = stack
    body = {"messages": [{"role": "user", "content": "grep the file"}], "stream": True}
    text = ""
    with httpx.stream("POST", url + "/v1/chat/completions", json=body, timeout=10) as r:
        assert r.headers["x-adapter"] == "shell"
        for line in r.iter_lines():
            if line.startswith("data:") and "[DONE]" not in line:
                for ch in json.loads(line[5:]).get("choices", []):
                    text += ch["delta"]["content"]
    assert text == "hello"
    entry = [json.loads(l) for l in (tmp / "log.jsonl").read_text().splitlines()][-1]
    assert entry["adapter"] == "shell" and entry["completion_tokens"] == 2 and entry["ttft_ms"] is not None
    assert entry["total_ms"] >= entry["ttft_ms"]


def test_api_route_state_and_hot_reload(stack):
    gw, url, tmp = stack
    d = httpx.post(url + "/api/route", json={"text": "select a from t"}).json()
    assert d["adapter"] == "sql"
    st = httpx.get(url + "/api/state").json()
    assert [a["name"] for a in st["adapters"]] == ["sql", "shell"] and all(a["loaded"] for a in st["adapters"])
    # change what the router looks for without restarting
    new = dict(ROUTER, routes=[ROUTER["routes"][0], {"name": "shell", "adapter": "shell", "patterns": [r"\bjoke\b"]}])
    (tmp / "router.yaml").write_text(yaml.safe_dump(new))
    assert httpx.post(url + "/api/reload", json={}).json()["router_reloaded"]
    assert httpx.post(url + "/api/route", json={"text": "tell me a joke"}).json()["adapter"] == "shell"
    # a broken config is refused and the old router keeps working
    (tmp / "router.yaml").write_text(yaml.safe_dump(dict(ROUTER, fallback="ghost")))
    assert httpx.post(url + "/api/reload", json={}).status_code == 500
    assert httpx.post(url + "/api/route", json={"text": "tell me a joke"}).json()["adapter"] == "shell"


def test_context_limit_and_tokenize(stack):
    _, url, _ = stack
    assert httpx.get(url + "/api/state").json()["context"]["limit"] == 4096
    assert httpx.post(url + "/api/tokenize", json={"text": "one two three"}).json()["count"] == 3


def test_chat_store_roundtrip_and_delete_keeps_bookmarks(stack):
    _, url, tmp = stack
    chat = {"title": "hello", "updated": 5, "messages": [{"id": "m1", "role": "user", "content": "hi"}], "used": 12}
    assert httpx.put(url + "/api/chat/abc123", json=chat).status_code == 200
    ov = httpx.get(url + "/api/store").json()
    assert ov["chats"] == [{"id": "abc123", "title": "hello", "updated": 5, "count": 1}]
    assert ov["categories"]  # defaults are seeded
    assert httpx.get(url + "/api/chat/abc123").json()["messages"][0]["content"] == "hi"
    bm = {"id": "b1", "chatId": "abc123", "msgId": "m1", "role": "user", "text": "hi", "color": "red", "category": "To revisit"}
    assert httpx.put(url + "/api/bookmarks", json={"bookmarks": [bm], "categories": ["To revisit", "Mine"]}).status_code == 200
    assert httpx.delete(url + "/api/chat/abc123").json() == {"deleted": True}
    ov = httpx.get(url + "/api/store").json()
    assert ov["chats"] == [] and ov["bookmarks"] == [bm] and ov["categories"] == ["To revisit", "Mine"]
    assert httpx.get(url + "/api/chat/abc123").status_code == 404
    assert (tmp / ".local" / "ui_store.json").exists()


def test_store_rejects_bad_ids_and_payloads(stack):
    _, url, _ = stack
    assert httpx.put(url + "/api/chat/bad%20id", json={"messages": []}).status_code == 400
    assert httpx.put(url + "/api/chat/ok", json={"nomessages": 1}).status_code == 400
    assert httpx.put(url + "/api/bookmarks", json={"bookmarks": "x", "categories": []}).status_code == 400


def test_ui_is_served(stack):
    _, url, _ = stack
    r = httpx.get(url + "/")
    assert r.status_code == 200 and "pocket-lens" in r.text
