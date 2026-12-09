"""ขั้นตอนเปิดโปรแกรมจริง — เคยเป็นช่องว่างของเทสต์ (BooleanOptionalAction พังบน Python 3.8 โดยเทสต์เดิมไม่เห็น)."""
import json
import os
import queue
import re
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

import pytest

from cline_usage import __version__, server
from cline_usage.__main__ import main


def test_parser_flags_work_on_python_38():
    parser = server.build_parser()
    assert parser.parse_args([]).auto_exit is None
    assert parser.parse_args(["--auto-exit"]).auto_exit is True
    assert parser.parse_args(["--no-auto-exit"]).auto_exit is False
    args = parser.parse_args(["--port", "9000", "--no-browser", "--no-sync", "--new-instance"])
    assert (args.port, args.no_browser, args.no_sync, args.new_instance) == (9000, True, True, True)


def test_version_flag(capsys):
    assert main(["--version"]) == 0
    assert __version__ in capsys.readouterr().out


def test_real_startup_serves_requests():
    """รัน `python -m cline_usage` เป็นโปรเซสจริง แล้วเรียก /api/status."""
    root = Path(__file__).resolve().parents[1]
    env = {**os.environ, "PYTHONPATH": str(root / "src"), "PYTHONUTF8": "1"}
    env.pop("PYTHONUNBUFFERED", None)  # ท่อ (pipe) ปกติบัฟเฟอร์แบบบล็อก — ข้อความ "พร้อมแล้ว" ต้องถูก flush เอง
    proc = subprocess.Popen(
        [sys.executable, "-m", "cline_usage", "--no-browser", "--no-sync", "--port", "0"],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
    )
    try:
        lines: queue.Queue[str] = queue.Queue()
        threading.Thread(target=lambda: lines.put(proc.stdout.readline()), daemon=True).start()
        try:
            first_line = lines.get(timeout=30)
        except queue.Empty:
            pytest.fail("โปรแกรมไม่พิมพ์ข้อความ 'พร้อมแล้ว' ภายใน 30 วินาที (stdout ค้างในบัฟเฟอร์?)")
        match = re.search(r"http://127\.0\.0\.1:\d+", first_line)
        assert match, f"โปรแกรมไม่เริ่มทำงาน: {first_line!r}"
        with urllib.request.urlopen(match.group(0) + "/api/status", timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        assert data["app"] == "cline-usage" and data["version"] == __version__
    finally:
        proc.terminate()
        proc.wait(timeout=10)
