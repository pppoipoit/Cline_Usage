"""Dashboard ในเครื่อง: เซิร์ฟเวอร์ HTTP เล็กๆ (stdlib) ที่เสิร์ฟหน้าเว็บ + JSON API.

ความปลอดภัย (ดู docs/security.md):
* ผูกกับ 127.0.0.1 เท่านั้น และตรวจ header ``Host`` (กัน DNS rebinding)
* ``POST /api/sync`` และ ``/api/quit`` ต้องมี ``X-Cline-GUI: 1`` ; ``/api/bye`` ตรวจ ``Origin``
* ไม่ส่ง API key ออกไปที่หน้าเว็บเลย
"""

from __future__ import annotations

import argparse
import json
import logging
import logging.handlers
import os
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from . import __version__, api, config, store
from .errors import ClineError
from .records import norm

log = logging.getLogger("cline_usage")

WEB_DIR = Path(__file__).resolve().parent / "web"
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
ASSETS = {"logo.png": "image/png", "favicon.ico": "image/x-icon"}

BYE_GRACE = 10          # วินาทีที่รอหลังแท็บส่งสัญญาณปิด (เผื่อแค่รีเฟรช)
PING_TIMEOUT = 600      # ไม่มี heartbeat นานเท่านี้ = ถือว่าปิดเบราว์เซอร์ไปแล้ว
FIRST_PING_TIMEOUT = 300  # เปิดโปรแกรมแล้วไม่มีใครเปิดหน้าเว็บเลยนานเท่านี้ = ปิดตัวเอง


class State:
    """สถานะร่วมของเซิร์ฟเวอร์ (เธรดหลัก + เธรด sync + watchdog)."""

    def __init__(self) -> None:
        self.lock = threading.Lock()        # ป้องกัน rows/me
        self.sync_lock = threading.Lock()   # กัน sync ซ้อน
        self.rows: list[dict] = []
        self.me: dict = {}
        self.syncing = False
        self.progress = {"page": 0, "new": 0}
        self.error: str | None = None
        self.warn: str | None = None
        self.last_sync: int | None = None   # epoch ms
        self.last_added: int | None = None
        self.started = time.time()
        self.last_ping: float | None = None
        self.bye_at: float | None = None
        self.server: ThreadingHTTPServer | None = None
        self.stop = threading.Event()


S = State()


# ───────────────────────── payload ─────────────────────────

def status_dict() -> dict:
    return {
        "app": "cline-usage", "version": __version__,
        "syncing": S.syncing, "progress": dict(S.progress), "error": S.error,
        "warn": S.warn, "last_sync": S.last_sync, "last_added": S.last_added,
        "has_key": api.has_key(),
    }


def build_payload() -> dict:
    """แถวทั้งหมดเป็นอาร์เรย์กะทัดรัด: [ts_ms, model_idx, provider_idx, prompt, completion, cached, usd, is_fee]."""
    with S.lock:
        rows = list(S.rows)
        me = dict(S.me)
    models: list[str] = []
    providers: list[str] = []
    mi: dict = {}
    pi: dict = {}
    out = []
    for row in rows:
        n = norm(row)
        if n["t"] is None:
            continue
        m = n["model"] or "(ค่าบริการอื่น)"
        p = n["provider"] or "-"
        if m not in mi:
            mi[m] = len(models)
            models.append(m)
        if p not in pi:
            pi[p] = len(providers)
            providers.append(p)
        out.append([int(n["t"].timestamp() * 1000), mi[m], pi[p], int(n["prompt"]), int(n["completion"]),
                    int(n["cached"]), round(n["usd"], 8), 1 if n["fee"] else 0])
    out.sort(key=lambda x: x[0])
    meta = status_dict()
    meta.update({
        "email": me.get("email") or "", "user_id": me.get("id") or "",
        "key_file": str(config.primary_key_path()), "csv_path": str(config.csv_path()),
        "divisor": config.cost_divisor(), "frozen": config.is_frozen(),
    })
    return {"models": models, "providers": providers, "rows": out, "meta": meta}


# ───────────────────────── sync ─────────────────────────

def start_sync(full: bool = False) -> bool:
    """เริ่ม sync เบื้องหลัง; คืน False ถ้ากำลัง sync อยู่แล้ว."""
    if not S.sync_lock.acquire(blocking=False):
        return False
    S.syncing = True
    S.error = None
    S.progress = {"page": 0, "new": 0}

    def work() -> None:
        try:
            key = api.load_key()
            with S.lock:
                cache = [] if full else list(S.rows)

            def progress(page, new, _n):
                S.progress = {"page": page, "new": new}

            me, rows, added = api.sync(key, cache, full=full, progress=progress)
            with S.lock:
                S.rows, S.me = rows, me
            S.warn = None
            try:
                store.save_csv(rows)
            except OSError as exc:  # เช่น เปิด CSV ค้างใน Excel
                S.warn = f"บันทึก CSV ไม่ได้ ({exc}) — ข้อมูลยังแสดงถูกต้อง แต่ยังไม่ถูกเซฟลงไฟล์"
                log.warning(S.warn)
            try:
                store.write_summary(me, rows)
            except OSError:
                pass
            S.last_sync = int(time.time() * 1000)
            S.last_added = added
            log.info("sync ok: +%d rows (total %d, full=%s)", added, len(rows), full)
        except ClineError as exc:
            S.error = str(exc)
            log.warning("sync failed: %s", str(exc).splitlines()[0])
        except Exception as exc:  # noqa: BLE001 - แสดงให้ผู้ใช้เห็นแทนการล้ม
            S.error = f"{type(exc).__name__}: {exc}"
            log.error("sync crashed:\n%s", traceback.format_exc())
        finally:
            S.syncing = False
            S.sync_lock.release()

    threading.Thread(target=work, daemon=True, name="sync").start()
    return True


# ───────────────────────── HTTP ─────────────────────────

class Handler(BaseHTTPRequestHandler):
    server_version = f"ClineUsage/{__version__}"

    def log_message(self, fmt, *args):  # ไม่รก console; ไปที่ log ระดับ debug
        log.debug("http " + fmt, *args)

    # -- guards
    def _host_ok(self) -> bool:  # กัน DNS rebinding
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in LOCAL_HOSTS

    def _origin_ok(self) -> bool:  # กัน cross-site POST (sendBeacon ตั้ง header เองไม่ได้)
        origin = self.headers.get("Origin")
        return not origin or urlparse(origin).hostname in LOCAL_HOSTS

    def _post_ok(self) -> bool:
        return self._host_ok() and self._origin_ok() and self.headers.get("X-Cline-GUI") == "1"

    # -- responses
    def _send(self, code: int, body: bytes, ctype: str, cache: str = "no-store") -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                   "application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        if not self._host_ok():
            return self._send(403, b"forbidden", "text/plain")
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            html = (WEB_DIR / "index.html").read_bytes()
            return self._send(200, html, "text/html; charset=utf-8")
        if path == "/favicon.ico":
            path = "/assets/favicon.ico"
        if path.startswith("/assets/"):
            name = path[len("/assets/"):]
            if name in ASSETS and (WEB_DIR / name).is_file():
                return self._send(200, (WEB_DIR / name).read_bytes(), ASSETS[name], cache="max-age=86400")
            return self._send(404, b"not found", "text/plain")
        if path == "/api/data":
            return self._json(build_payload())
        if path == "/api/status":
            return self._json(status_dict())
        if path == "/api/ping":  # heartbeat จากหน้าเว็บ
            S.last_ping = time.time()
            return self._json({"ok": True})
        self._send(404, b"not found", "text/plain")

    def _discard_body(self) -> None:
        """อ่านและทิ้ง body ของ request ที่เหลือ (กัน connection abort บน Windows)."""
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n:
                self.rfile.read(n)
        except Exception:  # noqa: BLE001
            pass

    def do_POST(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == "/api/bye":  # sendBeacon ตอนปิดแท็บ
            self._discard_body()  # อ่านและทิ้ง body ก่อนตอบทุกกรณี (กัน connection abort บน Windows)
            if not (self._host_ok() and self._origin_ok()):
                return self._send(403, b"forbidden", "text/plain")
            S.bye_at = time.time()
            return self._send(204, b"", "text/plain")
        if not self._post_ok():
            self._discard_body()
            return self._send(403, b"forbidden", "text/plain")
        if path == "/api/sync":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(n) or b"{}") if n else {}
            except (ValueError, json.JSONDecodeError):
                body = {}
            started = start_sync(full=bool(body.get("full")))
            return self._json({"started": started, "syncing": S.syncing})
        if path == "/api/quit":
            self._json({"ok": True})
            log.info("quit requested from UI")
            threading.Timer(0.3, request_shutdown).start()
            return None
        self._send(404, b"not found", "text/plain")


def request_shutdown() -> None:
    S.stop.set()
    if S.server is not None:
        S.server.shutdown()


def watchdog() -> None:
    """ปิดตัวเองเมื่อผู้ใช้ปิดแท็บ/เบราว์เซอร์ (ใช้กับแบบ .exe ที่ไม่มีหน้าต่าง console)."""
    while not S.stop.wait(2):
        now = time.time()
        if S.bye_at and now - S.bye_at > BYE_GRACE and (S.last_ping or 0) < S.bye_at:
            log.info("tab closed -> exit")
            return request_shutdown()
        if S.last_ping and now - S.last_ping > PING_TIMEOUT:
            log.info("no heartbeat for %ss -> exit", PING_TIMEOUT)
            return request_shutdown()
        if not S.last_ping and now - S.started > FIRST_PING_TIMEOUT:
            log.info("nobody opened the page -> exit")
            return request_shutdown()


def make_server(port: int) -> tuple[ThreadingHTTPServer, int]:
    """ลองพอร์ต ``port`` ถึง ``port+19`` ; ``port=0`` = ให้ระบบเลือกพอร์ตว่างให้."""
    candidates = [0] if port == 0 else range(port, port + 20)
    for p in candidates:
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", p), Handler)
        except OSError:
            continue
        srv.daemon_threads = True
        return srv, srv.server_address[1]
    raise ClineError(f"หาพอร์ตว่างไม่ได้ (ลอง {port}-{port + 19})")


def find_running(port: int) -> int | None:
    """มี Cline Usage เปิดค้างอยู่แล้วไหม (กันเปิดซ้อน) — คืนพอร์ตที่เจอ."""
    for p in range(port, port + 20):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{p}/api/status", timeout=1) as resp:
                if json.loads(resp.read().decode("utf-8")).get("app") == "cline-usage":
                    return p
        except Exception:  # noqa: BLE001 - พอร์ตว่าง/ไม่ใช่ของเรา
            continue
    return None


# ───────────────────────── startup ─────────────────────────

def setup_logging(verbose: bool = False) -> None:
    root = logging.getLogger("cline_usage")
    root.setLevel(logging.DEBUG if verbose else logging.INFO)
    root.handlers.clear()
    fmt = logging.Formatter("%(asctime)s %(levelname)-7s %(message)s")
    try:
        fh = logging.handlers.RotatingFileHandler(config.log_path(), maxBytes=512_000, backupCount=1, encoding="utf-8")
        fh.setFormatter(fmt)
        root.addHandler(fh)
    except OSError:
        pass
    if sys.stderr is not None:
        sh = logging.StreamHandler(sys.stderr)
        sh.setFormatter(fmt)
        sh.setLevel(logging.WARNING)
        root.addHandler(sh)


def fatal(message: str) -> None:
    """แจ้งข้อผิดพลาดร้ายแรง — ถ้าเป็น .exe ไร้หน้าต่าง ใช้กล่องข้อความของ Windows."""
    log.error(message)
    if sys.__stderr__ is not None:
        print(message, file=sys.stderr)
    elif os.name == "nt":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, config.APP_NAME, 0x10)
        except Exception:  # noqa: BLE001
            pass


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cline-usage", description="Cline Usage Dashboard")
    ap.add_argument("--port", type=int, default=8765, help="พอร์ตเริ่มต้น (default 8765; 0 = สุ่มพอร์ตว่าง)")
    ap.add_argument("--no-browser", action="store_true", help="ไม่เปิดเบราว์เซอร์เอง")
    ap.add_argument("--no-sync", action="store_true", help="ไม่ซิงก์ตอนเริ่มโปรแกรม")
    ap.add_argument("--new-instance", action="store_true", help="เปิดตัวใหม่แม้มีตัวเก่าค้างอยู่")
    # ไม่ใช้ argparse.BooleanOptionalAction เพราะมีแค่ Python 3.9+ (เราต้องรองรับ 3.8 / Windows 7)
    ap.add_argument("--auto-exit", dest="auto_exit", action="store_const", const=True, default=None,
                    help="ปิดตัวเองเมื่อปิดเบราว์เซอร์ (default: เปิดเฉพาะแบบ .exe)")
    ap.add_argument("--no-auto-exit", dest="auto_exit", action="store_const", const=False,
                    help="ไม่ปิดตัวเองเมื่อปิดเบราว์เซอร์")
    ap.add_argument("-v", "--verbose", action="store_true", help="log ละเอียด")
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.verbose)
    try:
        return _run(args)
    except ClineError as exc:
        fatal(str(exc))
        return 1
    except Exception:  # noqa: BLE001
        fatal("โปรแกรมหยุดทำงานโดยไม่คาดคิด:\n" + traceback.format_exc()[-800:])
        return 1


def _run(args) -> int:
    if not args.new_instance and args.port != 0:
        running = find_running(args.port)
        if running:
            url = f"http://127.0.0.1:{running}"
            log.info("already running on %s -> just open the browser", url)
            print(f"Cline Usage เปิดอยู่แล้วที่ {url}", flush=True)
            if not args.no_browser:
                webbrowser.open(url)
            return 0

    S.rows = store.load_cache()
    S.me = store.load_me_cache()
    srv, port = make_server(args.port)
    S.server = srv
    url = f"http://127.0.0.1:{port}"
    auto_exit = config.is_frozen() if args.auto_exit is None else args.auto_exit
    log.info("start v%s on %s (rows=%d, data=%s, auto_exit=%s)", __version__, url, len(S.rows), config.data_dir(), auto_exit)
    print(f"Cline Usage Dashboard พร้อมแล้ว → {url}   (กด Ctrl+C เพื่อปิด)", flush=True)
    print(f"โหลดข้อมูลจาก CSV เดิม {len(S.rows):,} แถว  •  data: {config.data_dir()}", flush=True)

    if not args.no_sync and api.has_key():
        start_sync(full=False)
        print("กำลังซิงก์ข้อมูลใหม่จาก Cline ในพื้นหลัง…", flush=True)
    elif not api.has_key():
        print("[หมายเหตุ] ยังไม่พบ API key — แสดงเฉพาะข้อมูลจาก CSV เดิม", flush=True)
    if auto_exit:
        threading.Thread(target=watchdog, daemon=True, name="watchdog").start()
    if not args.no_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nปิดแล้ว 👋")
    finally:
        S.stop.set()
        srv.server_close()
    return 0
