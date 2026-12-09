# คู่มือนักพัฒนา

## ตั้งค่าเครื่อง

```powershell
# Windows (PowerShell) — ถ้าไม่มี python ใน PATH ใช้ Python ที่มากับ AutoClaw:
#   & "$env:ProgramFiles\AutoClaw\resources\python\python.exe" -m venv .venv
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

```bash
# Linux/macOS
python3 -m venv .venv && source .venv/bin/activate && pip install -e ".[dev]"
```

ต้องใช้ Python **≥ 3.8** (เพื่อบิลด์ให้รันบน Windows 7 — ดู [windows7-build.md](windows7-build.md)) · ตอนรันจริง **ไม่มี dependency** (stdlib ล้วน) — `dev` มี `pytest`, `ruff`, `pillow`, `vermin` · `build` มี `pyinstaller`

## คำสั่งที่ใช้บ่อย

| ทำอะไร | คำสั่ง |
|---|---|
| รัน Dashboard จากซอร์ส | `python -m cline_usage` |
| รันโหมดข้อความ | `python -m cline_usage cli --days 7` |
| ทดสอบทั้งชุด | `python -m pytest` |
| lint | `ruff check src tests scripts` |
| ตรวจว่าไม่ใช้ของใหม่กว่า Python 3.8 | `vermin --no-tips --violations --target=3.8- src scripts packaging` |
| สร้างไอคอนใหม่จาก `assets/Cline.ico` | `python scripts/make_icon.py` (`--plain` = พื้นโปร่งใสตามต้นฉบับ) |
| บิลด์ `.exe` | `scripts\build.cmd` หรือ `python scripts/build_exe.py` (Windows) |
| บิลด์ด้วยไอคอนอื่น | `python scripts/build_exe.py --icon assets/Cline.ico` |
| บิลด์สำหรับ Windows 7 | `scripts\build.cmd --require-python 3.8` (ใน venv ของ Python 3.8) |

โฟลเดอร์ข้อมูลตอนพัฒนา = `./data` (อยู่ใน `.gitignore`) — วางไฟล์คีย์ไว้รากโปรเจกต์ หรือใช้ `CLINE_API_KEY`

## แผนที่เทสต์

| ไฟล์ | ตรวจอะไร |
|---|---|
| `test_records.py` | อ่านเวลาทุกความยาวเศษวินาที, แปลงหน่วยเงิน, ตัด cached, แถวค่าบริการ, `row_key` เท่ากันระหว่างรูปแบบ API/CSV |
| `test_stats.py` | จัดกลุ่ม (model, provider), แถวค่าบริการนับเงินแต่ไม่นับ request, ตัวกรองเวลา |
| `test_store.py` | อ่าน/เขียน CSV, ข้ามแถวท้ายไฟล์ที่ถูกตัด, เรียงตามเวลาไม่ใช่ตามสตริง |
| `test_api.py` | โหลดคีย์ (env/ไฟล์/ถูกตัด), sync เต็ม/เฉพาะของใหม่/ไม่มีของใหม่, ไม่ซ้ำหลังไปกลับ CSV, คีย์ผิด, **CA bundle + HTTPS ใบรับรองลงชื่อเอง** (ข้ามถ้าไม่มี `openssl`) — ใช้ **mock API** ใน `conftest.py` |
| `test_startup.py` | **เปิดโปรแกรมจริงเป็นโปรเซส** (`python -m cline_usage`), ตัวเลือกบรรทัดคำสั่ง (ใช้ได้บน 3.8), ข้อความ "พร้อมแล้ว" ต้องไม่ค้างบัฟเฟอร์ |
| `test_cli.py` | ขอบเขต `--days`, รายงาน, ภาษาไทยบนคอนโซล cp1252 (กัน regression) |
| `test_server.py` | endpoint ทั้งหมด, ไฟล์ไอคอน, guard (Host/Origin/header), ไม่มีคีย์รั่ว, ping/bye/quit, watchdog, กันเปิดซ้อน |
| `test_config.py` | ตำแหน่งไฟล์, ตัวหารที่ผิด, เขตเวลา |

ทุกเทสต์แยกโฟลเดอร์ข้อมูลและล้าง env ผ่าน fixture `isolated_env` (autouse) — จึงไม่แตะข้อมูลจริงของคุณ

## บิลด์ `.exe`

```mermaid
flowchart LR
    A[scripts/build.cmd] --> B[หา Python<br/>AutoClaw → PATH]
    B --> C[pip install pyinstaller pytest]
    C --> D[scripts/build_exe.py]
    D --> E[pytest]
    E --> F[เขียน build/version_info.txt]
    F --> G[PyInstaller + packaging/cline-usage.spec]
    G --> H[dist/ClineUsage.exe<br/>dist/ClineUsage-cli.exe<br/>dist/SHA256SUMS.txt]
```

ข้อควรรู้: PyInstaller **ไม่ข้ามแพลตฟอร์ม** ต้องบิลด์บน Windows · กฎของไฟล์ `.cmd`: ใช้ตัวอักษร ASCII ล้วนเท่านั้น (cmd อ่านไฟล์ตาม code page ปัจจุบัน) และบรรทัดจบแบบ CRLF

### ไฟล์ที่ปล่อยในรอบ 2.2.0 บิลด์อย่างไร

เนื่องจากผู้เขียนไม่มีเครื่อง Windows ให้ใช้ ไฟล์ `.exe` ของรอบนี้บิลด์โดยรัน **CPython 3.12 สำหรับ Windows (python-build-standalone) + PyInstaller 6.22.3 ภายใต้ Wine 11.20** บนลินุกซ์ แล้วรัน smoke test ภายใต้ Wine เหมือนกัน — ผลลัพธ์เป็นไบนารี Windows x64 จริง แต่ **ยังไม่เคยรันบน Windows จริง** และเพราะใช้ Python 3.12 จึง **ใช้บน Windows 7 ไม่ได้** (ต้องบิลด์ด้วย 3.8 — ดู [windows7-build.md](windows7-build.md)) ดูหัวข้อถัดไป

## ข้อจำกัดที่ยังไม่ได้ทดสอบ

| รายการ | สถานะ |
|---|---|
| รัน `.exe` บน **Windows จริง** (หน้าต่างไม่มี console, เปิดเบราว์เซอร์เริ่มต้น, SmartScreen) | ✅ ผู้ดูแลโปรเจกต์ทดสอบบน Windows 10 จริงแล้ว (2026-12-09); ผลทดสอบภายใต้ Wine เก็บไว้เป็นประวัติอ้างอิง |
| บิลด์/รันบน **Windows 7** ด้วย Python 3.8 | มีไบนารีบิลด์แล้วใน `release-win7/` (CPython 3.8.10 32-bit + PyInstaller 6.22.3, บิลด์บน Windows 11, เป้าหมาย Win7 SP1) แต่ **ยังไม่ได้รันบน Windows 7 จริง** — เผยแพร่เป็น pre-release `v2.2.0-win7-rc1` รอทดสอบบนเครื่อง Windows 7 จริง |
| ยิง **API จริงของ Cline** (รูปแบบ response, ขนาด `limit`, ลำดับใหม่→เก่า) | ❌ ทดสอบกับ mock ที่เลียนแบบจากสคริปต์เดิมและข้อมูลที่ดึงไว้ |
| ยอดเงินเทียบกับหน้า dashboard ของ Cline (ตัวหาร 1e8) | ❌ ยังไม่ได้เทียบ — ดู [ADR 0001](adr/0001-cost-unit.md) |
| GitHub Actions workflow (`.github/workflows/ci.yml`) | ❌ ไม่เคยรันจริง |
| บิลด์/รันบน **Windows 7** ด้วย Python 3.8 | ❌ ดู [windows7-build.md](windows7-build.md) — มีพรอมต์ให้ Cline ไปทำ |
| การทำงานเมื่อไม่มีอินเทอร์เน็ต (Chart.js/ฟอนต์จาก CDN) | ⚠️ มีข้อความ fallback แต่ไม่ได้ทดสอบหน้าจอจริง |
| ผู้ใช้หลายคนบนเครื่องเดียวกัน / หลายจอ / DST | ❌ |

## ข้อกำหนดการเขียนโค้ด

- **ห้ามใช้ของใหม่กว่า Python 3.8** (เช่น `argparse.BooleanOptionalAction`, `str.removeprefix`, `dict | dict`, `match`) — ตรวจด้วย `vermin` และรันเทสต์บน 3.8
- **stdlib เท่านั้นตอนรัน** — ถ้าจะเพิ่ม dependency ให้ตัดสินใจและบันทึกเป็น ADR
- โมดูล `records`/`stats` ต้องไม่มี I/O (เพื่อทดสอบง่าย)
- ข้อความที่แสดงผู้ใช้เป็นภาษาไทย; ชื่อฟังก์ชัน/ตัวแปรเป็นอังกฤษ; คอมเมนต์อธิบาย "ทำไม" เป็นภาษาไทยได้
- ข้อผิดพลาดที่ผู้ใช้ควรเห็น → `raise ClineError("…")` (อธิบายวิธีแก้ในข้อความ)
- ทุกบั๊กที่แก้ต้องมีเทสต์กัน regression (ตัวอย่าง: `test_thai_output_survives_a_legacy_console_encoding` — ทดสอบแล้วว่าล้มจริงเมื่อถอดตัวแก้ออก)
- ค่าตัวเลขทั้งหมดในหน้าเว็บคำนวณใน JS จากข้อมูลดิบ — ถ้าเพิ่มตัวเลขใหม่ ให้เพิ่มคอลัมน์ใน payload (`server.build_payload`) แล้วอัปเดต [api-reference.md](api-reference.md)

## ปล่อยเวอร์ชันใหม่

1. อัปเดต `__version__` ใน `src/cline_usage/__init__.py` (แหล่งเดียวของเวอร์ชัน — pyproject และ version info ของ exe อ่านจากที่นี่)
2. เพิ่มหัวข้อใน `CHANGELOG.md`
3. `ruff check` + `pytest` (ทั้ง 3.8 และเวอร์ชันใหม่) + `vermin --target=3.8-` ต้องผ่าน
4. `scripts\build.cmd` → ตรวจ `dist/` และลองดับเบิลคลิก `ClineUsage.exe`
5. แนบ `SHA256SUMS.txt` ไปกับไฟล์ที่แจกจ่าย
6. (ถ้ามี git) `git tag v2.x.y && git push --tags` → CI บิลด์ `.exe` ให้เป็น artifact

## แนวทางต่อยอด (ยังไม่ได้ทำ)

ไอคอนถาดระบบ (tray) แทนการปิดตัวเองเมื่อปิดแท็บ · แจ้งเตือนเมื่อใช้เกินงบ · จัดกลุ่มเป็น "session" · ประเมินว่า cache ประหยัดไปกี่ดอลลาร์ · ฝัง Chart.js ไว้ในแพ็กเกจเพื่อใช้ออฟไลน์ได้เต็มรูปแบบ · เซ็นชื่อดิจิทัลให้ `.exe`
