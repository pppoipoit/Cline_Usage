from cline_usage import config


def test_data_dir_follows_override(tmp_path):
    assert config.data_dir() == tmp_path / "home"


def test_key_search_order_starts_with_override(tmp_path):
    cands = config.key_candidates()
    assert cands[0] == tmp_path / "home" / config.KEY_FILENAME
    assert len(cands) == len(set(cands))


def test_bad_divisor_falls_back(monkeypatch):
    monkeypatch.setenv("CLINE_COST_DIVISOR", "abc")
    assert config.cost_divisor() == config.DEFAULT_COST_DIVISOR
    monkeypatch.setenv("CLINE_COST_DIVISOR", "-5")
    assert config.cost_divisor() == config.DEFAULT_COST_DIVISOR


def test_timezone_override(monkeypatch):
    monkeypatch.setenv("CLINE_TZ_HOURS", "7")
    assert config.local_tz().utcoffset(None).total_seconds() == 7 * 3600
