"""แปลง/ทำความสะอาดแถว usage: อ่านเวลา, แปลงหน่วย, แยก cache — ไม่มี I/O."""

from __future__ import annotations

import datetime as dt
import re

from . import config

# คอลัมน์ของไฟล์ CSV (รูปแบบมาตรฐานที่ใช้เก็บ cache)
CSV_FIELDS = [
    "createdAt", "model", "provider", "promptTokens", "completionTokens",
    "totalTokens", "cachedTokens", "creditsUsed", "costUsd",
]

_FRAC = re.compile(r"\.(\d+)")


def num(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def parse_dt(value) -> dt.datetime | None:
    """อ่าน ISO-8601 ได้ทุกความยาวของเศษวินาที (Python <= 3.10 รับแค่ 3 หรือ 6 หลัก)."""
    if not value:
        return None
    text = str(value).strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    text = _FRAC.sub(lambda m: "." + (m.group(1) + "000000")[:6], text, count=1)
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=dt.timezone.utc)


def _canon(value) -> str:
    if value is None or value == "":
        return ""
    try:
        number = float(value)
        return str(int(number)) if number == int(number) else repr(number)
    except (TypeError, ValueError):
        return str(value)


def csv_row(item: dict) -> dict:
    """แถวจาก API (aiModelName ...) หรือจาก CSV → รูปแบบ CSV มาตรฐาน (CSV_FIELDS)."""

    def pick(*names):
        for name in names:
            if name in item and item[name] is not None:
                return item[name]
        return ""

    return {
        "createdAt": pick("createdAt"),
        "model": pick("aiModelName", "model"),
        "provider": pick("aiInferenceProviderName", "provider"),
        "promptTokens": pick("promptTokens"),
        "completionTokens": pick("completionTokens"),
        "totalTokens": pick("totalTokens"),
        "cachedTokens": pick("cachedTokens"),
        "creditsUsed": pick("creditsUsed"),
        "costUsd": pick("costUsd"),
    }


def row_key(row: dict) -> tuple:
    """กุญแจระบุแถวซ้ำ (ใช้ตอน sync เฉพาะของใหม่) — ทนต่อชนิดข้อมูล str/int ที่ต่างกัน."""
    return (
        str(row.get("createdAt", "")),
        str(row.get("model", "")),
        _canon(row.get("totalTokens")),
        _canon(row.get("costUsd")),
    )


def norm(row: dict) -> dict:
    """แถว CSV มาตรฐาน → ค่าที่พร้อมใช้วิเคราะห์ (USD, แยก input ใหม่/cache)."""
    prompt = num(row.get("promptTokens"))
    completion = num(row.get("completionTokens"))
    total = num(row.get("totalTokens")) or (prompt + completion)
    cached = max(0.0, min(num(row.get("cachedTokens")), prompt))  # cached เกิน prompt ไม่ได้
    model = str(row.get("model") or "").strip()
    provider = str(row.get("provider") or "").strip()
    return {
        "createdAt": row.get("createdAt"),
        "t": parse_dt(row.get("createdAt")),
        "model": model,
        "provider": provider,
        "prompt": prompt,
        "completion": completion,
        "total": total,
        "cached": cached,
        "fresh": prompt - cached,
        "usd": num(row.get("costUsd")) / config.cost_divisor(),
        "fee": (not model) and total == 0,  # ค่าบริการที่ไม่ใช่โทเคน
    }
