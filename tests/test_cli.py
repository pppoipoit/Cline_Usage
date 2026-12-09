import argparse
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

from conftest import make_items

from cline_usage import cli, config, records, store


def test_days_covers_exactly_n_calendar_days():
    now = dt.datetime(2026, 11, 20, 15, 30, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    since, _ = cli.period_since(argparse.Namespace(today=False, days=7), now)
    assert (now.date() - since.date()).days + 1 == 7
    since1, _ = cli.period_since(argparse.Namespace(today=False, days=1), now)
    assert since1.date() == now.date()


def test_offline_prints_totals_in_dollars(capsys):
    rows = [records.csv_row(i) for i in make_items(100)]
    store.save_csv(rows)
    assert cli.main(["--offline"]) == 0
    out = capsys.readouterr().out
    assert "$1.00" in out            # 100 × $0.01
    assert "100,000,000" not in out  # ไม่ใช่ค่าดิบ
    assert "model-a" in out and "openrouter" in out


def test_offline_without_data_returns_error(capsys):
    assert cli.main(["--offline"]) == 1
    assert "ERROR" in capsys.readouterr().out


def test_cli_sync_then_report(mock_api, capsys):
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert "+250 แถวใหม่" in out and "$2.50" in out
    assert config.csv_path().exists()


def test_thai_output_survives_a_legacy_console_encoding():
    """คอนโซล Windows รุ่นเก่า (cp1252) เคยทำให้ UnicodeEncodeError ตอนพิมพ์ภาษาไทย."""
    store.save_csv([records.csv_row(i) for i in make_items(10)])
    root = Path(__file__).resolve().parents[1]
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0", "PYTHONPATH": str(root / "src")}
    proc = subprocess.run([sys.executable, "-m", "cline_usage", "cli", "--offline"],
                          env=env, capture_output=True, timeout=60)
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")
    assert "ทั้งหมด" in proc.stdout.decode("utf-8")
