"""อ่าน/เขียนไฟล์ cache (CSV) และ summary (JSON)."""

from __future__ import annotations

import csv
import json
import os
import tempfile
from pathlib import Path

from . import config
from .records import CSV_FIELDS, csv_row, parse_dt


def load_cache(path: Path | str | None = None) -> list[dict]:
    path = Path(path) if path else config.csv_path()
    rows: list[dict] = []
    if not path.exists():
        return rows
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for raw in csv.DictReader(fh):
            created = raw.get("createdAt") or ""
            # ข้ามแถวที่ถูกตัดท้ายไฟล์: เวลาไม่ครบ หรือคอลัมน์ท้ายสุด (costUsd) หายไปเลย
            if created.count(":") >= 2 and raw.get("costUsd") is not None:
                rows.append(csv_row(raw))
    return rows


def save_csv(rows: list[dict], path: Path | str | None = None) -> None:
    """เขียนแบบ atomic (ไฟล์ชั่วคราว → os.replace) กันไฟล์พังถ้าถูกขัดจังหวะ."""
    path = Path(path) if path else config.csv_path()
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(CSV_FIELDS)
            for row in rows:
                writer.writerow([row.get(k, "") for k in CSV_FIELDS])
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def sort_rows(rows: list[dict]) -> list[dict]:
    """เรียงใหม่→เก่า ตามเวลาที่อ่านแล้ว (ไม่เรียงตามสตริง เพราะเศษวินาทีความยาวไม่เท่ากัน)."""

    def key(row):
        parsed = parse_dt(row.get("createdAt"))
        return parsed.timestamp() if parsed else 0.0

    return sorted(rows, key=key, reverse=True)


def load_me_cache() -> dict:
    try:
        with open(config.summary_path(), encoding="utf-8") as fh:
            return json.load(fh).get("user") or {}
    except (OSError, ValueError):
        return {}


def write_summary(me: dict, rows: list[dict], path: Path | str | None = None) -> None:
    from .stats import aggregate  # import ในฟังก์ชัน กัน circular

    path = Path(path) if path else config.summary_path()
    totals, per_model, fees, times = aggregate(rows)
    models = [{"model": m, "provider": p, **b} for (m, p), b in per_model.items()]
    payload = {
        "user": me,
        "totals": totals,
        "fees": fees,
        "per_model": models,
        "first": times[0].isoformat() if times else None,
        "last": times[-1].isoformat() if times else None,
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
