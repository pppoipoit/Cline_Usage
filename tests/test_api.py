import pytest
from conftest import KEY

from cline_usage import api, config, records, store
from cline_usage.errors import ClineError


def test_load_key_from_env(monkeypatch):
    monkeypatch.setenv("CLINE_API_KEY", KEY)
    assert api.load_key() == KEY


def test_load_key_from_file(tmp_path):
    (config.data_dir() / config.KEY_FILENAME).write_text(KEY + "\n", encoding="utf-8")
    assert api.load_key() == KEY


def test_missing_key_message_tells_where_to_put_it():
    with pytest.raises(ClineError) as exc:
        api.load_key()
    assert config.KEY_FILENAME in str(exc.value)


def test_truncated_key_is_rejected(monkeypatch):
    monkeypatch.setenv("CLINE_API_KEY", "sk_cea…b5bb")
    with pytest.raises(ClineError, match="ตัดทอน"):
        api.load_key()


def test_full_sync_reads_every_page(mock_api):
    me, rows, added = api.sync(KEY, [], full=True)
    assert (added, len(rows)) == (250, 250)
    assert me["email"] == "me@example.com"
    assert mock_api.hits["usages"] == 3          # 100 + 100 + 50


def test_incremental_sync_fetches_only_new_rows(mock_api):
    cache = [records.csv_row(i) for i in mock_api.items[10:]]   # cache ไม่มี 10 แถวใหม่สุด
    _, rows, added = api.sync(KEY, cache)
    assert added == 10 and len(rows) == 250
    assert mock_api.hits["usages"] == 1          # เจอแถวที่รู้จักในหน้าแรก → หยุดเลย
    stamps = [records.parse_dt(r["createdAt"]) for r in rows]
    assert stamps == sorted(stamps, reverse=True)


def test_sync_when_up_to_date_adds_nothing(mock_api):
    cache = [records.csv_row(i) for i in mock_api.items]
    _, rows, added = api.sync(KEY, cache)
    assert added == 0 and len(rows) == 250 and mock_api.hits["usages"] == 1


def test_sync_does_not_duplicate_rows_after_csv_roundtrip(mock_api, tmp_path):
    _, rows, _ = api.sync(KEY, [], full=True)
    store.save_csv(rows, tmp_path / "c.csv")
    _, rows2, added = api.sync(KEY, store.load_cache(tmp_path / "c.csv"))
    assert added == 0 and len(rows2) == 250


def test_wrong_key_gives_readable_error(mock_api):
    with pytest.raises(ClineError, match="ปฏิเสธคีย์"):
        api.sync("sk-" + "y" * 40, [])


# ───────── CA bundle (Windows 7 / root store เก่า) ─────────

def test_no_ca_bundle_means_default_context():
    assert api.ssl_context() is None


def test_missing_ca_bundle_file_is_reported(monkeypatch, tmp_path):
    monkeypatch.setenv("CLINE_CA_BUNDLE", str(tmp_path / "nope.pem"))
    with pytest.raises(ClineError, match="CA bundle"):
        api.ssl_context()


def test_garbage_ca_bundle_is_reported(monkeypatch, tmp_path):
    bad = tmp_path / "bad.pem"
    bad.write_text("this is not a certificate", encoding="utf-8")
    monkeypatch.setenv("CLINE_CA_BUNDLE", str(bad))
    with pytest.raises(ClineError, match="CA bundle"):
        api.ssl_context()


def _self_signed_https_server(tmp_path):
    """เซิร์ฟเวอร์ HTTPS จำลองบน localhost ด้วยใบรับรองที่ลงชื่อเอง (ต้องมีคำสั่ง openssl)."""
    import json as _json
    import ssl
    import subprocess
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    cert, keyfile = tmp_path / "cert.pem", tmp_path / "key.pem"
    subprocess.run(
        ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost",
         "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1", "-keyout", str(keyfile), "-out", str(cert)],
        check=True, capture_output=True)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):  # noqa: N802
            body = _json.dumps({"ok": True}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(str(cert), str(keyfile))
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, cert


def test_untrusted_certificate_gives_actionable_error_and_ca_bundle_fixes_it(monkeypatch, tmp_path):
    import shutil

    if not shutil.which("openssl"):
        pytest.skip("ไม่มีคำสั่ง openssl ในเครื่องนี้")
    httpd, cert = _self_signed_https_server(tmp_path)
    url = f"https://localhost:{httpd.server_address[1]}/x"
    try:
        with pytest.raises(ClineError) as exc:
            api.api_get(url, KEY)
        assert "CLINE_CA_BUNDLE" in str(exc.value) and "CERTIFICATE_VERIFY_FAILED" in str(exc.value)

        monkeypatch.setenv("CLINE_CA_BUNDLE", str(cert))   # เชื่อใบรับรองนี้ → ผ่าน
        assert api.api_get(url, KEY) == {"ok": True}
    finally:
        httpd.shutdown()
        httpd.server_close()
