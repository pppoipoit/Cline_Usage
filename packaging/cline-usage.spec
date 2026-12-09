# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec — สร้าง 2 ไฟล์จาก Analysis เดียวกัน:
#   ClineUsage.exe      แบบหน้าต่าง (ไม่มี console) — ดับเบิลคลิกแล้วเปิด Dashboard
#   ClineUsage-cli.exe  แบบ console — ใช้ `cli --today`, ดู log ตอนดีบัก
# บิลด์ด้วย:  python scripts/build_exe.py   (หรือดับเบิลคลิก scripts/build.cmd)
import os
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent          # noqa: F821  (SPECPATH ถูกใส่โดย PyInstaller)
SRC = ROOT / "src"
ICON = os.environ.get("CLINE_ICON") or str(ROOT / "assets" / "app.ico")
VERSION = ROOT / "build" / "version_info.txt"

a = Analysis(                                    # noqa: F821
    [str(ROOT / "packaging" / "entry.py")],
    pathex=[str(SRC)],
    datas=[(str(SRC / "cline_usage" / "web"), "cline_usage/web")],   # index.html, logo.png, favicon.ico
    hiddenimports=[],
    excludes=["tkinter", "_tkinter", "unittest", "pydoc", "pydoc_data", "test", "distutils", "lib2to3",
              "turtle", "idlelib", "sqlite3", "curses", "pip", "setuptools", "wheel", "pkg_resources", "xmlrpc"],
    noarchive=False,
)
pyz = PYZ(a.pure)                                # noqa: F821


def make_exe(name, console):
    return EXE(                                  # noqa: F821
        pyz, a.scripts, a.binaries, a.datas, [],
        name=name,
        debug=False, strip=False, upx=False,     # ไม่ใช้ UPX: ลดโอกาสโดน antivirus เหมาจ่ายว่าเป็นมัลแวร์
        console=console,
        icon=ICON,
        version=str(VERSION) if VERSION.exists() else None,
    )


gui = make_exe("ClineUsage", console=False)
cli = make_exe("ClineUsage-cli", console=True)
