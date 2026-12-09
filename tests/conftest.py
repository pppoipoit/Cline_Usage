"""ตัวช่วยทดสอบ: แยกโฟลเดอร์ข้อมูลของแต่ละเทสต์ + mock ของ Cline API."""
from __future__ import annotations

import datetime as dt
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest

KEY = "sk-" + "x" * 40


@pytest.fixture(autouse=True)
def isolated_env(tmp_path, monkeypatch):
    monkeypatch.setenv("CLINE_USAGE_HOME", str(tmp_path / "home"))
    for name in ("CLINE_API_KEY", "CLINE_API_BASE", "CLINE_COST_DIVISOR", "CLINE_TZ_HOURS"):
        monkeypatch.delenv(name, raising=False)
    from cline_usage import api, server

    monkeypatch.setattr(api, "_sleep", lambda s: None)
    server.S.__init__()  # รีเซ็ตสถานะเซิร์ฟเวอร์ให้สะอาดทุกเทสต์
    yield


def make_items(n: int, newest: str = "2026-11-20T10:00:00", step: int = 60, offset: int = 0) -> list[dict]:
    """แถวจำลองในรูปแบบที่ API ส่งมา เรียงใหม่→เก่า (เศษวินาทีความยาวต่างกัน เหมือนข้อมูลจริง)."""
    top = dt.datetime.fromisoformat(newest).replace(tzinfo=dt.timezone.utc)
    items = []
    for i in range(offset, offset + n):
        when = top - dt.timedelta(seconds=step * i)
        frac = (f"{(i * 7919) % 999999 + 1:06d}").rstrip("0") or "1"
        items.append({
            "createdAt": when.strftime("%Y-%m-%dT%H:%M:%S.") + frac + "Z",
            "aiModelName": "model-a" if i % 2 == 0 else "model-b",
            "aiInferenceProviderName": "openrouter" if i % 2 == 0 else "vercel",
            "promptTokens": 1000 + i, "completionTokens": 50, "totalTokens": 1050 + i,
            "cachedTokens": 800, "creditsUsed": 0, "costUsd": 1_000_000,  # = $0.01
        })
    return items


class MockApi:
    def __init__(self, items: list[dict]):
        self.items = items
        self.hits = {"me": 0, "usages": 0}
        self.key = KEY
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):  # noqa: N802
                u = urlparse(self.path)
                q = parse_qs(u.query)
                if self.headers.get("Authorization", "") != f"Bearer {outer.key}":
                    return self._reply(401, {"error": "bad key"})
                if u.path.endswith("/users/me"):
                    outer.hits["me"] += 1
                    return self._reply(200, {"data": {"id": "user-1", "email": "me@example.com"}})
                if u.path.endswith("/usages"):
                    outer.hits["usages"] += 1
                    limit = int(q.get("limit", ["10"])[0])
                    off = int(q.get("cursor", ["0"])[0])
                    nxt = str(off + limit) if off + limit < len(outer.items) else None
                    return self._reply(200, {"data": {"items": outer.items[off:off + limit], "nextToken": nxt}})
                return self._reply(404, {})

            def _reply(self, code, obj):
                body = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()


@pytest.fixture
def mock_api(monkeypatch):
    mock = MockApi(make_items(250))
    monkeypatch.setenv("CLINE_API_BASE", mock.url)
    monkeypatch.setenv("CLINE_API_KEY", KEY)
    yield mock
    mock.close()
