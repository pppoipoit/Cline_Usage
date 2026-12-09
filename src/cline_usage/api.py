"""ไคลเอนต์ของ Cline API: อ่านคีย์, เรียก HTTP, ดึง usage แบบ incremental."""

from __future__ import annotations

import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

from . import config
from .errors import ClineError
from .records import csv_row, row_key
from .store import sort_rows

_sleep = time.sleep  # ให้เทสต์แทนที่ได้


def load_key() -> str:
    key = (os.environ.get("CLINE_API_KEY") or "").strip()
    if not key:
        for path in config.key_candidates():
            if path.is_file():
                key = path.read_text(encoding="utf-8-sig").strip()
                break
    if not key:
        raise ClineError(
            "ไม่พบ API key\n"
            f" - วางคีย์ในไฟล์: {config.primary_key_path()}\n"
            ' - หรือตั้ง env: $env:CLINE_API_KEY="sk-..."'
        )
    if "\u2026" in key or len(key) < 25:
        raise ClineError(
            f"คีย์ที่ได้ดูถูกตัดทอน (ยาว {len(key)} ตัวอักษร) เช่น 'sk_cea…b5bb'\n"
            " ต้องเป็นคีย์เต็มจากหน้า Account → API Keys (ขึ้นต้น sk- และยาวกว่านี้)"
        )
    return key


def has_key() -> bool:
    try:
        load_key()
    except ClineError:
        return False
    return True


def ssl_context() -> ssl.SSLContext | None:
    """None = ใช้ค่าเริ่มต้นของ Python (Windows: อ่าน root store ของระบบ).

    ตั้ง env CLINE_CA_BUNDLE=<ไฟล์ .pem> เมื่อเครื่องเก่า (เช่น Windows 7) ไม่มีใบรับรองรากที่ Cline ใช้
    แล้วขึ้น CERTIFICATE_VERIFY_FAILED
    """
    bundle = config.ca_bundle()
    if not bundle:
        return None
    if not os.path.isfile(bundle):
        raise ClineError(f"ไม่พบไฟล์ CA bundle ที่ตั้งไว้ใน CLINE_CA_BUNDLE: {bundle}")
    try:
        return ssl.create_default_context(cafile=bundle)
    except (ssl.SSLError, OSError) as exc:
        raise ClineError(f"อ่านไฟล์ CA bundle ไม่ได้ ({bundle}): {exc}") from None


def api_get(url: str, key: str, retries: int = 3):
    request = urllib.request.Request(
        url, headers={"Authorization": f"Bearer {key}", "Accept": "application/json"}
    )
    context = ssl_context()
    last: ClineError | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=60, context=context) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300]
            if exc.code in (401, 403):
                raise ClineError(f"API ปฏิเสธคีย์ (HTTP {exc.code}) — เช็คว่าวางคีย์เต็ม/ถูกตัว\n {body}") from None
            last = ClineError(f"HTTP {exc.code}\n {body}")
            if exc.code not in (429, 500, 502, 503, 504):
                raise last from None
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, ssl.SSLCertVerificationError):
                raise ClineError(
                    "ตรวจใบรับรอง HTTPS ไม่ผ่าน (CERTIFICATE_VERIFY_FAILED)\n"
                    " มักเกิดบน Windows รุ่นเก่า (เช่น Windows 7) ที่ root certificate ไม่ครบ\n"
                    " แก้: ดาวน์โหลด cacert.pem (https://curl.se/ca/cacert.pem) แล้วตั้ง env\n"
                    '   CLINE_CA_BUNDLE="C:\\path\\to\\cacert.pem"'
                ) from None
            last = ClineError(f"เชื่อมต่อ api.cline.bot ไม่ได้: {exc.reason}")
        except (TimeoutError, json.JSONDecodeError) as exc:
            last = ClineError(f"อ่านผลจาก API ไม่สำเร็จ: {exc}")
        _sleep(1.5 * (attempt + 1))
    raise last or ClineError("เรียก API ไม่สำเร็จ")


def unwrap(payload) -> dict:
    if isinstance(payload, dict) and isinstance(payload.get("data"), dict):
        return payload["data"]
    return payload if isinstance(payload, dict) else {}


def fetch_me(key: str) -> dict:
    me = unwrap(api_get(f"{config.api_base()}/users/me", key))
    if not (me.get("id") or me.get("userId")):
        raise ClineError(f"อ่าน user id จาก /users/me ไม่ได้: {me}")
    return me


def sync(key: str, cache: list[dict], full: bool = False, progress=None):
    """ดึงจาก API → (me, แถวทั้งหมดเรียงใหม่→เก่า, จำนวนแถวใหม่).

    โหมดปกติ: ดึงจากหน้าใหม่สุดลงไปเรื่อยๆ จนเจอแถวที่มีใน cache แล้วหยุด
    (API ส่งใหม่→เก่า) ; ``full=True`` ไม่ใช้ cache ดึงทุกหน้า.
    """
    me = fetch_me(key)
    uid = me.get("id") or me.get("userId")
    base = config.api_base()

    known = set() if full else {row_key(r) for r in cache}
    seen_new: set = set()
    new: list[dict] = []
    cursor, page, hit_known = None, 0, False
    while page < config.MAX_PAGES:
        page += 1
        params = {"limit": str(config.PAGE_LIMIT)}
        if cursor:
            params["cursor"] = cursor
        url = f"{base}/users/{urllib.parse.quote(str(uid))}/usages?" + urllib.parse.urlencode(params)
        data = unwrap(api_get(url, key))
        items = data.get("items") or []
        for item in items:
            row = csv_row(item)
            k = row_key(row)
            if k in known:
                hit_known = True
            elif k not in seen_new:
                seen_new.add(k)
                new.append(row)
        if progress:
            progress(page, len(new), len(items))
        cursor = data.get("nextToken") or data.get("nextCursor")
        if not items or not cursor or hit_known:
            break
        _sleep(0.2)
    else:
        print(f"[เตือน] ถึงเพดาน {config.MAX_PAGES} หน้าแล้ว ข้อมูลเก่ากว่านี้อาจไม่ครบ", flush=True)

    merged = new if full else new + cache
    return me, sort_rows(merged), len(new)
