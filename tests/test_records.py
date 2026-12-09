import pytest

from cline_usage import records


@pytest.mark.parametrize("text", [
    "2026-09-28T13:14:52.6662Z", "2026-09-28T13:14:52.78776Z", "2026-09-28T13:14:52Z",
    "2026-09-28T13:14:52.5Z", "2026-09-28T13:14:52.123456Z", "2026-09-28T13:14:52.123456789Z",
])
def test_parse_dt_accepts_any_fraction_length(text):
    parsed = records.parse_dt(text)
    assert parsed is not None and parsed.tzinfo is not None


def test_parse_dt_pads_fraction_correctly():
    assert records.parse_dt("2026-01-01T00:00:00.5Z").microsecond == 500000
    assert records.parse_dt("2026-01-01T00:00:00.6662Z").microsecond == 666200


@pytest.mark.parametrize("bad", [None, "", "not a date"])
def test_parse_dt_returns_none_on_garbage(bad):
    assert records.parse_dt(bad) is None


def test_norm_converts_cost_to_usd():
    row = {"createdAt": "2026-01-01T00:00:00Z", "model": "m", "provider": "p", "promptTokens": 100,
           "completionTokens": 10, "totalTokens": 110, "cachedTokens": 40, "costUsd": 250_000_000}
    n = records.norm(row)
    assert n["usd"] == pytest.approx(2.5)          # 250,000,000 / 1e8
    assert (n["fresh"], n["cached"]) == (60, 40)
    assert n["fee"] is False


def test_norm_clamps_cached_to_prompt():
    n = records.norm({"promptTokens": 100, "cachedTokens": 500, "completionTokens": 0, "totalTokens": 100, "model": "m"})
    assert n["cached"] == 100 and n["fresh"] == 0


def test_norm_marks_non_token_fee_rows():
    n = records.norm({"createdAt": "2026-01-01T00:00:00Z", "model": "", "totalTokens": 0, "costUsd": 700_000})
    assert n["fee"] is True and n["usd"] == pytest.approx(0.007)


def test_divisor_is_configurable(monkeypatch):
    monkeypatch.setenv("CLINE_COST_DIVISOR", "1000000")
    assert records.norm({"model": "m", "totalTokens": 1, "costUsd": 1_000_000})["usd"] == pytest.approx(1.0)


def test_row_key_is_equal_for_api_and_csv_forms():
    from_api = records.csv_row({"createdAt": "t", "aiModelName": "m", "totalTokens": 96043, "costUsd": 1040204})
    from_csv = records.csv_row({"createdAt": "t", "model": "m", "totalTokens": "96043", "costUsd": "1040204.0"})
    assert records.row_key(from_api) == records.row_key(from_csv)
