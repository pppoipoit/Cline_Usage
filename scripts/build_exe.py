#!/usr/bin/env python3
"""บิลด์ ClineUsage.exe และ ClineUsage-cli.exe ด้วย PyInstaller

    python scripts/build_exe.py                 # บิลด์ปกติ  → dist/
    python scripts/build_exe.py --icon my.ico   # ใช้ไอคอนอื่น (เช่น assets/Cline.ico ต้นฉบับ)
    python scripts/build_exe.py --skip-tests    # ข้าม pytest
    python scripts/build_exe.py --require-python 3.8   # ล้มทันทีถ้าไม่ได้บิลด์ด้วย Python 3.8 (สำหรับ Windows 7)

ต้องรันบน Windows (PyInstaller ไม่ข้ามแพลตฟอร์ม) และต้องมี pyinstaller:  pip install pyinstaller
"""
from __future__ import annotations

import argparse
import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cline_usage import __version__  # noqa: E402

VERSION_TEMPLATE = """# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers=({a}, {b}, {c}, 0), prodvers=({a}, {b}, {c}, 0), mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('FileDescription', 'Cline Usage Dashboard'),
      StringStruct('FileVersion', '{v}.0'),
      StringStruct('InternalName', 'ClineUsage'),
      StringStruct('ProductName', 'Cline Usage'),
      StringStruct('ProductVersion', '{v}.0')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def run(cmd: list[str]) -> None:
    print("$", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def _utf8_console() -> None:
    """คอนโซล Windows รุ่นเก่า (cp1252/cp874) พิมพ์ภาษาไทยไม่ได้ → บังคับ UTF-8 กัน UnicodeEncodeError."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass


def main() -> int:
    _utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--icon", help="ไฟล์ .ico ที่จะใช้กับ exe (default: assets/app.ico)")
    ap.add_argument("--skip-tests", action="store_true", help="ไม่รัน pytest ก่อนบิลด์")
    ap.add_argument("--require-python", metavar="X.Y",
                    help="ล้มถ้า Python ที่ใช้บิลด์ไม่ใช่รุ่นนี้ (เช่น 3.8 สำหรับ Windows 7)")
    args = ap.parse_args()

    if args.require_python:
        want = tuple(int(x) for x in args.require_python.split(".")[:2])
        if sys.version_info[:2] != want:
            print(f"ต้องบิลด์ด้วย Python {args.require_python}.x แต่ตอนนี้ใช้ {sys.version.split()[0]} "
                  f"({sys.executable})\nเปิด venv ของ {args.require_python} ก่อน หรือตั้ง env CLINE_PYTHON", file=sys.stderr)
            return 3

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("ยังไม่ได้ติดตั้ง PyInstaller →  python -m pip install pyinstaller", file=sys.stderr)
        return 2

    if not args.skip_tests:
        try:
            import pytest  # noqa: F401
        except ImportError:
            print("(ไม่มี pytest — ข้ามการทดสอบ; ติดตั้งด้วย pip install pytest ถ้าต้องการ)")
        else:
            run([sys.executable, "-m", "pytest"])

    import PyInstaller

    print(f"Python {sys.version.split()[0]} ({struct.calcsize('P') * 8}-bit) • PyInstaller {PyInstaller.__version__}"
          f" • Cline Usage {__version__}", flush=True)
    a, b, c = (__version__.split(".") + ["0", "0"])[:3]
    (ROOT / "build").mkdir(exist_ok=True)
    (ROOT / "build" / "version_info.txt").write_text(
        VERSION_TEMPLATE.format(a=a, b=b, c=c, v=__version__), encoding="utf-8")

    if args.icon:
        os.environ["CLINE_ICON"] = str(Path(args.icon).resolve())
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
         "--distpath", "dist", "--workpath", "build/pyinstaller", "packaging/cline-usage.spec"])

    lines = []
    for exe in sorted((ROOT / "dist").glob("*.exe")):
        digest = hashlib.sha256(exe.read_bytes()).hexdigest()
        lines.append(f"{digest}  {exe.name}")
        print(f"  {exe.name}  {exe.stat().st_size / 1e6:.1f} MB")
    (ROOT / "dist" / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("เสร็จแล้ว → dist/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
