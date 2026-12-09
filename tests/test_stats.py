import datetime as dt

import pytest

from cline_usage import stats


def row(ts, model, provider, prompt=1000, comp=100, cached=800, cost=100_000_000):
    return {"createdAt": ts, "model": model, "provider": provider, "promptTokens": prompt,
            "completionTokens": comp, "totalTokens": prompt + comp, "cachedTokens": cached, "costUsd": cost}


ROWS = [
    row("2026-11-20T01:00:00Z", "glm", "openrouter"),
    row("2026-11-20T02:00:00Z", "glm", "vercel"),            # ชื่อเดียวกันแต่คนละ provider
    row("2026-11-19T02:00:00Z", "glm", "vercel"),
    {"createdAt": "2026-11-20T03:00:00Z", "model": "", "provider": "", "totalTokens": 0, "costUsd": 700_000},  # ค่าบริการอื่น
]


def test_per_model_is_keyed_by_model_and_provider():
    _, per_model, _, _ = stats.aggregate(ROWS)
    assert set(per_model) == {("glm", "openrouter"), ("glm", "vercel")}
    assert per_model[("glm", "vercel")]["requests"] == 2


def test_fee_rows_cost_money_but_are_not_requests():
    totals, _, fees, _ = stats.aggregate(ROWS)
    assert totals["requests"] == 3 and fees["count"] == 1
    assert totals["usd"] == pytest.approx(3.007)       # 3 × $1.00 + $0.007


def test_fresh_and_cached_split():
    totals, _, _, _ = stats.aggregate(ROWS)
    assert totals["cached"] == 2400 and totals["fresh"] == 600
    assert totals["total"] == 3300


def test_since_filter():
    since = dt.datetime(2026, 11, 20, tzinfo=dt.timezone.utc)
    totals, _, fees, _ = stats.aggregate(ROWS, since)
    assert totals["requests"] == 2 and fees["count"] == 1


def test_usd_str():
    assert stats.usd_str(0.0123456) == "$0.0123"
    assert stats.usd_str(52.3015) == "$52.30"
