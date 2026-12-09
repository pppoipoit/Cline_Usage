import http.client
import json
import threading
import time
import urllib.request

import pytest
from conftest import KEY, make_items

from cline_usage import config, records, server
from cline_usage.server import S


@pytest.fixture
def live():
    srv, port = server.make_server(0)
    S.server = srv
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield port
    srv.shutdown()
    srv.server_close()


def get(port, path, host=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("GET", path, headers={"Host": host} if host else {})
    resp = conn.getresponse()
    return resp.status, resp.read(), resp.getheader("Content-Type")


def post(port, path, headers=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    conn.request("POST", path, body=b"{}", headers=headers or {})
    resp = conn.getresponse()
    return resp.status, resp.read()


def test_index_uses_the_cline_logo(live):
    status, body, ctype = get(live, "/")
    html = body.decode("utf-8")
    assert status == 200 and "text/html" in ctype
    assert "/assets/logo.png" in html and "/favicon.ico" in html
    assert "⚡</div>" not in html      # โลโก้ ⚡ เดิมถูกแทนที่แล้ว


def test_icon_assets_are_served(live):
    s1, png, _ = get(live, "/assets/logo.png")
    s2, ico, _ = get(live, "/favicon.ico")
    assert s1 == s2 == 200
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and ico[:4] == b"\x00\x00\x01\x00"
    assert get(live, "/assets/../server.py")[0] == 404


def test_status_identifies_the_app(live):
    status, body, _ = get(live, "/api/status")
    data = json.loads(body)
    assert status == 200 and data["app"] == "cline-usage" and "version" in data


def test_data_payload_shape_and_no_key_leak(live, monkeypatch):
    monkeypatch.setenv("CLINE_API_KEY", KEY)
    S.rows = [records.csv_row(i) for i in make_items(5)]
    status, body, _ = get(live, "/api/data")
    data = json.loads(body)
    assert status == 200 and len(data["rows"]) == 5 and len(data["rows"][0]) == 8
    assert data["rows"][0][6] == pytest.approx(0.01)
    assert KEY.encode() not in body and data["meta"]["has_key"] is True


def test_wrong_host_header_is_rejected(live):
    assert get(live, "/api/data", host="evil.example.com")[0] == 403


def test_post_requires_the_custom_header(live):
    assert post(live, "/api/sync")[0] == 403
    assert post(live, "/api/quit")[0] == 403
    assert post(live, "/api/sync", {"X-Cline-GUI": "1", "Origin": "https://evil.example"})[0] == 403


def test_sync_endpoint_reports_missing_key(live):
    status, body = post(live, "/api/sync", {"X-Cline-GUI": "1"})
    assert status == 200 and json.loads(body)["started"] is True
    for _ in range(50):
        if not S.syncing:
            break
        time.sleep(0.05)
    assert "API key" in (S.error or "")


def test_sync_endpoint_downloads_data(live, mock_api):
    post(live, "/api/sync", {"X-Cline-GUI": "1"})
    for _ in range(100):
        if not S.syncing:
            break
        time.sleep(0.05)
    assert S.error is None and len(S.rows) == 250 and S.last_added == 250
    assert config.csv_path().exists()


def test_ping_and_bye(live):
    get(live, "/api/ping")
    assert S.last_ping is not None
    assert post(live, "/api/bye")[0] == 204 and S.bye_at is not None


def test_quit_stops_the_server(live):
    assert post(live, "/api/quit", {"X-Cline-GUI": "1"})[0] == 200
    time.sleep(1.0)
    with pytest.raises(OSError):
        urllib.request.urlopen(f"http://127.0.0.1:{live}/api/status", timeout=1)


def test_find_running_detects_an_existing_instance(live):
    assert server.find_running(live) == live


def test_watchdog_exits_after_tab_closed(monkeypatch):
    class Dummy:
        stopped = False

        def shutdown(self):
            Dummy.stopped = True

    monkeypatch.setattr(server, "BYE_GRACE", 0)
    S.server = Dummy()
    S.bye_at = time.time() - 5
    thread = threading.Thread(target=server.watchdog, daemon=True)
    thread.start()
    thread.join(timeout=6)
    assert Dummy.stopped and S.stop.is_set()
