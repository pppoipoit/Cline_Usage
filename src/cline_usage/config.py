"""ค่าคงที่, ตัวแปรสภาพแวดล้อม และตำแหน่งไฟล์ทั้งหมดของโปรแกรม.

ตำแหน่งไฟล์ (สำคัญ — ดู docs/architecture.md ข้อ "ไฟล์อยู่ที่ไหน"):

* **API key**  หาตามลำดับ: env ``CLINE_API_KEY`` → ``$CLINE_USAGE_HOME`` →
  โฟลเดอร์ของโปรแกรม (ข้างไฟล์ .exe / รากโปรเจกต์) → โฟลเดอร์ข้อมูล
* **ข้อมูล cache / log / summary**  อยู่ใน *โฟลเดอร์ข้อมูล* (data dir):
  - ``$CLINE_USAGE_HOME`` ถ้าตั้งไว้
  - แบบ .exe  → ``%LOCALAPPDATA%\\ClineUsage``  (ไม่เขียนลงโฟลเดอร์ Drive/ที่ซิงก์)
  - แบบรันจากซอร์ส → ``<โปรเจกต์>/data``
"""

from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

APP_NAME = "Cline Usage"
APP_SLUG = "ClineUsage"

KEY_FILENAME = "cline_api_key.txt"
CSV_FILENAME = "cline_usage_rows.csv"
SUMMARY_FILENAME = "cline_usage_summary.json"
LOG_FILENAME = "cline-usage.log"

DEFAULT_API_BASE = "https://api.cline.bot/api/v1"
PAGE_LIMIT = 100          # จำนวนแถวต่อหน้าที่ขอจาก API
MAX_PAGES = 5000          # เพดานกันวนไม่รู้จบ = 500,000 แถว (เกินแล้วจะเตือน)
CREDITS_PER_USD = 1_000_000
DEFAULT_COST_DIVISOR = 100_000_000   # costUsd (ดิบ) ÷ ค่านี้ = USD  (docs/adr/0001)


def api_base() -> str:
    return os.environ.get("CLINE_API_BASE", DEFAULT_API_BASE).rstrip("/")


def cost_divisor() -> float:
    """ตัวหารแปลง costUsd ดิบเป็น USD (ปรับได้ด้วย env CLINE_COST_DIVISOR)."""
    try:
        value = float(os.environ.get("CLINE_COST_DIVISOR", DEFAULT_COST_DIVISOR))
    except ValueError:
        return float(DEFAULT_COST_DIVISOR)
    return value if value > 0 else float(DEFAULT_COST_DIVISOR)


def local_tz() -> dt.tzinfo:
    """เขตเวลาที่ใช้จัดกลุ่ม 'วันนี้' ใน CLI (env CLINE_TZ_HOURS เช่น 7; ไม่ตั้ง = ตามเครื่อง)."""
    hours = os.environ.get("CLINE_TZ_HOURS")
    if hours:
        try:
            return dt.timezone(dt.timedelta(hours=float(hours)))
        except ValueError:
            pass
    return dt.datetime.now().astimezone().tzinfo or dt.timezone.utc


def ca_bundle() -> str | None:
    """ไฟล์ใบรับรองรากแบบ PEM สำหรับตรวจ HTTPS (env CLINE_CA_BUNDLE) — ไว้แก้ Windows 7 ที่ root store เก่า."""
    path = os.environ.get("CLINE_CA_BUNDLE", "").strip()
    return path or None


def is_frozen() -> bool:
    """True เมื่อรันเป็นไฟล์ .exe ที่แพ็กด้วย PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def app_dir() -> Path:
    """โฟลเดอร์ของโปรแกรม: ข้างไฟล์ .exe หรือรากของโปรเจกต์ (ที่มี pyproject.toml)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    root = Path(__file__).resolve().parents[2]
    return root if (root / "pyproject.toml").exists() else Path.cwd()


def _user_data_dir() -> Path:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / APP_SLUG
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "cline-usage"


def data_dir() -> Path:
    """โฟลเดอร์เก็บ cache/log/summary (สร้างให้ถ้ายังไม่มี)."""
    override = os.environ.get("CLINE_USAGE_HOME")
    if override:
        path = Path(override).expanduser()
    elif is_frozen():
        path = _user_data_dir()
    else:
        path = app_dir() / "data"
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        path = _user_data_dir()
        path.mkdir(parents=True, exist_ok=True)
    return path


def key_candidates() -> list[Path]:
    """ที่ที่จะไปหาไฟล์ API key ตามลำดับความสำคัญ (ตัดตัวซ้ำ)."""
    paths: list[Path] = []
    override = os.environ.get("CLINE_USAGE_HOME")
    if override:
        paths.append(Path(override).expanduser() / KEY_FILENAME)
    paths.append(app_dir() / KEY_FILENAME)
    paths.append(data_dir() / KEY_FILENAME)
    seen: set[Path] = set()
    unique = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique


def primary_key_path() -> Path:
    """ที่แนะนำให้ผู้ใช้วางไฟล์คีย์ (ใช้ในข้อความแจ้งเตือน)."""
    return key_candidates()[0]


def csv_path() -> Path:
    return data_dir() / CSV_FILENAME


def summary_path() -> Path:
    return data_dir() / SUMMARY_FILENAME


def log_path() -> Path:
    return data_dir() / LOG_FILENAME
