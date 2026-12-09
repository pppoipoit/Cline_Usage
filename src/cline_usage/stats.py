"""รวมยอด (aggregate) — ไม่มี I/O."""

from __future__ import annotations

import datetime as dt

from .records import norm


def _bucket() -> dict:
    return {"requests": 0, "prompt": 0.0, "fresh": 0.0, "cached": 0.0,
            "completion": 0.0, "total": 0.0, "usd": 0.0}


def aggregate(rows, since: dt.datetime | None = None):
    """คืน (totals, per_model, fees, times).

    * ``per_model`` คีย์เป็น (model, provider) — โมเดลเดียวกันต่าง provider แยกแถว
    * แถวค่าบริการอื่น (ไม่มีโมเดล/ไม่มี token) ไม่นับเป็น request แต่นับรวมใน ``totals['usd']``
    """
    totals = _bucket()
    fees = {"count": 0, "usd": 0.0}
    per_model: dict[tuple, dict] = {}
    times: list[dt.datetime] = []
    for row in rows:
        n = norm(row)
        if since and (n["t"] is None or n["t"] < since):
            continue
        if n["t"]:
            times.append(n["t"])
        totals["usd"] += n["usd"]
        if n["fee"]:
            fees["count"] += 1
            fees["usd"] += n["usd"]
            continue
        bucket = per_model.setdefault((n["model"] or "unknown", n["provider"] or "?"), _bucket())
        for target in (totals, bucket):
            target["requests"] += 1
            target["prompt"] += n["prompt"]
            target["fresh"] += n["fresh"]
            target["cached"] += n["cached"]
            target["completion"] += n["completion"]
            target["total"] += n["total"]
        bucket["usd"] += n["usd"]
    times.sort()
    return totals, per_model, fees, times


def usd_str(value: float) -> str:
    return f"${value:,.4f}" if abs(value) < 1 else f"${value:,.2f}"
