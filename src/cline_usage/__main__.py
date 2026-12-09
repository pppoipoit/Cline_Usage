"""จุดเริ่มต้น: ``python -m cline_usage`` (GUI) หรือ ``python -m cline_usage cli --today``."""

from __future__ import annotations

import os
import sys

from . import __version__


def prepare_streams() -> None:
    """คอนโซล Windows มักเป็น cp1252/cp874 พิมพ์ภาษาไทยไม่ได้ → บังคับ UTF-8 ทั้งโปรแกรม
    และรองรับ .exe แบบไม่มี console (sys.stdout เป็น None)."""
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[union-attr]
        except Exception:  # noqa: BLE001
            pass


def main(argv=None) -> int:
    prepare_streams()
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in ("-V", "--version"):
        print(f"cline-usage {__version__}")
        return 0
    if args and args[0] == "cli":
        from . import cli
        return cli.main(args[1:])
    if args and args[0] == "gui":
        args = args[1:]
    from . import server
    return server.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
