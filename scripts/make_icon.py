#!/usr/bin/env python3
"""สร้างไอคอนทั้งหมดจาก assets/Cline.ico (ไฟล์ต้นฉบับ ไม่ถูกแก้).

ผลลัพธ์:
  assets/app.ico                       ไอคอนของ .exe (หลายขนาด)
  src/cline_usage/web/favicon.ico      favicon ของหน้าเว็บ
  src/cline_usage/web/logo.png         โลโก้มุมซ้ายบนของ Dashboard (พื้นโปร่งใส)

ไอคอน Cline ต้นฉบับเป็น "หุ่นยนต์สีดำบนพื้นโปร่งใส" ซึ่งจะมองไม่เห็นบนทาสก์บาร์/แท็บโหมดมืด
จึงวางบนแผ่นสี่เหลี่ยมมุมมนสีขาวโดยค่าเริ่มต้น ถ้าอยากได้พื้นโปร่งใสตามต้นฉบับ ใส่ --plain

ต้องใช้ Pillow:  pip install pillow
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "assets" / "Cline.ico"
SIZES = [16, 24, 32, 48, 64, 128, 256]


def load_glyph() -> Image.Image:
    img = Image.open(SRC)
    img.size = max(img.info.get("sizes", {(256, 256)}))
    glyph = img.convert("RGBA")
    return glyph.crop(glyph.getbbox())  # ตัดขอบโปร่งใสออก เหลือเฉพาะตัวหุ่น


def tile(glyph: Image.Image, size: int, plain: bool) -> Image.Image:
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if not plain:
        radius = round(size * 0.22)
        ImageDraw.Draw(canvas).rounded_rectangle((0, 0, size - 1, size - 1), radius, fill=(255, 255, 255, 255))
    inner = size * (0.78 if plain else 0.64)
    scale = inner / max(glyph.size)
    g = glyph.resize((max(1, round(glyph.width * scale)), max(1, round(glyph.height * scale))), Image.LANCZOS)
    canvas.alpha_composite(g, ((size - g.width) // 2, (size - g.height) // 2))
    return canvas


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plain", action="store_true", help="พื้นโปร่งใสตามต้นฉบับ (ไม่มีแผ่นสีขาว)")
    args = ap.parse_args()
    glyph = load_glyph()

    base = tile(glyph, 256, args.plain)
    base.save(ROOT / "assets" / "app.ico", format="ICO", sizes=[(s, s) for s in SIZES])
    fav = tile(glyph, 64, args.plain)
    fav.save(ROOT / "src" / "cline_usage" / "web" / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    logo = glyph.resize((round(glyph.width * 128 / max(glyph.size)), round(glyph.height * 128 / max(glyph.size))), Image.LANCZOS)
    logo.save(ROOT / "src" / "cline_usage" / "web" / "logo.png")
    print("ok:", "plain (transparent)" if args.plain else "white tile")


if __name__ == "__main__":
    main()
