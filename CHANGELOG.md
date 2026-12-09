# Changelog

รูปแบบตาม [Keep a Changelog](https://keepachangelog.com/) และใช้ [SemVer](https://semver.org/)

## [2.2.0] — 2026-11-25

### เพิ่ม
- **รองรับ Python 3.8** (เพื่อบิลด์ `.exe` ที่รันบน Windows 7) — `requires-python = ">=3.8"`, ทดสอบบน CPython 3.8.20 จริง
- พรอมต์สำหรับ Cline ไปบิลด์ด้วย Python 3.8: [docs/prompts/cline-build-win7.md](docs/prompts/cline-build-win7.md) + คู่มือ [docs/windows7-build.md](docs/windows7-build.md) + [ADR 0006](docs/adr/0006-python-38-and-windows-7.md)
- env `CLINE_CA_BUNDLE` ชี้ไฟล์ใบรับรองราก `.pem` (แก้ `CERTIFICATE_VERIFY_FAILED` บน Windows 7) + ข้อความแก้ปัญหาภาษาไทยเมื่อเจอข้อผิดพลาดนี้ (ไม่มีตัวเลือกปิดการตรวจใบรับรอง)
- `build_exe.py --require-python 3.8` ล้มทันทีถ้าบิลด์ผิดเวอร์ชัน · `build.cmd` รองรับ `CLINE_PYTHON` และ `PYINSTALLER_SPEC` (ตัวสำรอง `pyinstaller==5.13.2`)
- เทสต์ใหม่ 7 ข้อ (รวม 61): เปิดโปรแกรมจริง (`test_startup.py`), CA bundle, HTTPS ใบรับรองลงชื่อเอง
- CI: ทดสอบบน Python 3.8 และตรวจ `vermin --target=3.8-`

### แก้
- โปรแกรมเปิดไม่ขึ้นบน Python 3.8: `argparse.BooleanOptionalAction` มีแค่ 3.9+ → ใช้คู่แฟล็ก `--auto-exit` / `--no-auto-exit` (เทสต์เดิมไม่เคยเรียก `build_parser()` จึงไม่เห็นบั๊กนี้)
- ข้อความ "พร้อมแล้ว" ค้างในบัฟเฟอร์เมื่อ stdout เป็นท่อ/ไฟล์ในแบบ `.exe` → พิมพ์แบบ `flush=True`
- `build.cmd` เคยเลือก Python ของ AutoClaw ก่อน venv ที่เปิดอยู่เสมอ → เลือก venv ก่อน

## [2.1.0] — 2026-11-23

### เพิ่ม
- จัดโครงสร้างโปรเจกต์แบบ `src/` layout แยกโมดูลตามหน้าที่ (`config`, `records`, `api`, `store`, `stats`, `cli`, `server`)
- ชุดทดสอบ `pytest` 54 เทสต์ (ปัจจุบัน 61) + `ruff` + GitHub Actions (CI)
- เอกสารครบชุดใน `docs/` (คู่มือผู้ใช้, สถาปัตยกรรม, API, data model, ความปลอดภัย, ADR 5 ฉบับ)
- บิลด์เป็นไฟล์ **`ClineUsage.exe`** (ไม่มีหน้าต่าง console) และ **`ClineUsage-cli.exe`** ด้วย PyInstaller
- ไอคอน Cline ใหม่ทั้งในไฟล์ `.exe`, โลโก้ในหน้า Dashboard และ favicon (แทนไอคอน ⚡ สีฟ้า/ม่วงเดิม)
- แบบ `.exe` ปิดตัวเองเมื่อปิดแท็บ (heartbeat + `sendBeacon`), ปุ่ม ⏻ ปิดโปรแกรม, กันเปิดซ้อน (เปิดอันเดิมให้แทน)
- log ไฟล์ `cline-usage.log` (หมุนไฟล์อัตโนมัติ), กล่องข้อความ Windows เมื่อเกิดข้อผิดพลาดร้ายแรงในแบบไม่มี console
- tooltip อธิบายคอลัมน์ provider ว่าคือ "ผู้ให้บริการปลายทางที่ Cline ส่งต่อไป"

### เปลี่ยน
- แบบ `.exe` เก็บ cache/log ที่ `%LOCALAPPDATA%\ClineUsage` (ไม่เขียนลงโฟลเดอร์ที่ซิงก์ด้วย Drive); ไฟล์ API key ยังวางข้าง `.exe` ได้เหมือนเดิม
- `run-usage.cmd` / `watch-usage.cmd` / `_find-python.cmd` ถูกแทนที่ด้วย `ClineUsage.exe` และ `scripts/build.cmd`

### แก้
- CLI พังบนคอนโซล Windows ที่ไม่ใช่ UTF-8 (cp1252/cp874) ตอนพิมพ์ภาษาไทย → บังคับ UTF-8 ที่จุดเข้าหลัก + เทสต์ป้องกัน
- แถว CSV ที่ถูกตัดท้ายไฟล์แต่เวลาครบ ถูกอ่านเป็นแถว "ผี" → ตรวจว่าคอลัมน์ท้ายสุดมีอยู่จริง

## [2.0.0] — 2026-11-20

### แก้ (บั๊กของสคริปต์เดิม)
- **ค่าใช้จ่ายแสดงผิดหน่วย**: `costUsd` จาก API เป็นหน่วย 1e-8 USD ไม่ใช่ดอลลาร์ — เดิมแสดง 5,080,151,718.00 ที่ถูกต้องคือ ≈ $50.80 (ดู [ADR 0001](docs/adr/0001-cost-unit.md))
- `creditsUsed` มีค่าเฉพาะวันที่ 21 มิ.ย. แล้วเป็น 0 ตลอด → คำนวณ credits จากค่าใช้จ่ายแทน
- `--days N` นับเกิน 1 วัน (7 วัน = 8 วันปฏิทิน)
- Python ≤ 3.10: อ่านเวลาที่เศษวินาที 4–5 หลักไม่ได้ (~10% ของข้อมูล) ทำให้แถวหายจาก `--today/--days`
- โมเดลชื่อเดียวกันต่าง provider ถูกรวมเป็นแถวเดียว และป้าย provider ผิด
- แถวค่าบริการอื่น (ไม่มีโมเดล/ไม่มี token) ถูกนับเป็น request
- `cachedTokens` มากกว่า `promptTokens` (1 แถวในข้อมูลจริง) → ตัดให้ไม่เกิน
- `--watch` ดึงทุกหน้าใหม่ทุกรอบ (~175 หน้า) และตัวเลข "เพิ่มขึ้น" ติดลบข้ามเที่ยงคืน

### เพิ่ม
- Dashboard ในเบราว์เซอร์ (`cline_usage_gui.py`): การ์ดสรุป, กราฟ, ตารางตามโมเดล, request แพงสุด, สรุปรายวัน, งบรายเดือน, โหมดมืด, ส่งออก CSV
- sync เฉพาะข้อมูลใหม่ (incremental) แทนการดึงทั้งหมดทุกครั้ง

## [1.x] — ก่อนหน้า
สคริปต์เดี่ยว `cline_usage.py` / `cline_usage_total.py` + `run-usage.cmd`
