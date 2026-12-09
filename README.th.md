# ⚡ Cline Usage

Dashboard ในเครื่องสำหรับดู **usage และค่าใช้จ่ายของ Cline** (ที่ใช้ใน VS Code) — รวมยอด tokens / ค่าใช้จ่าย แยกตามโมเดล วัน ชั่วโมง พร้อมกราฟ งบรายเดือน และส่งออก CSV

หน้า dashboard ของ Cline เองแสดงทีละ 10 แถวและไม่มีผลรวม โปรแกรมนี้ดึงข้อมูลผ่าน API แล้วรวมให้ เก็บ cache ไว้ในเครื่อง และ sync เฉพาะของใหม่

![Dashboard](docs/images/dashboard.png)

## เริ่มใช้งาน (แบบ .exe — แนะนำ)

1. วางไฟล์ API key ไว้ **ข้างๆ `ClineUsage.exe`** ชื่อ `cline_api_key.txt` (สร้างคีย์ที่ <https://app.cline.bot/dashboard/account> → API Keys; ต้องเป็นคีย์เต็ม ขึ้นต้น `sk-`)
2. ดับเบิลคลิก **`ClineUsage.exe`** → เบราว์เซอร์เปิดหน้า Dashboard เอง (`http://127.0.0.1:8765`)
3. ปิดแท็บเมื่อใช้เสร็จ → โปรแกรมปิดตัวเองใน ~10 วินาที (หรือกดปุ่ม ⏻ มุมขวาบน)

ดูสรุปแบบข้อความ: `ClineUsage-cli.exe cli --today` · รายละเอียดทั้งหมดอยู่ใน [คู่มือผู้ใช้](docs/user-guide.md)

## รันจากซอร์ส

```powershell
python -m pip install -e ".[dev]"      # ติดตั้งเครื่องมือพัฒนา (ตอนรันจริงไม่ต้องมี dependency เลย) · ต้องใช้ Python ≥ 3.8
python -m cline_usage                   # Dashboard
python -m cline_usage cli --days 7      # โหมดข้อความ
python -m pytest                        # ทดสอบ
python scripts/build_exe.py             # บิลด์ .exe (บน Windows)
```

## โครงสร้างโปรเจกต์

```text
cline-usage/
├─ src/cline_usage/        โค้ดโปรแกรม (stdlib ล้วน)
│  ├─ config.py            ค่าคงที่ env และตำแหน่งไฟล์
│  ├─ records.py           แปลง/ทำความสะอาดแถว (หน่วยเงิน, cache, เวลา)
│  ├─ api.py               ไคลเอนต์ Cline API + sync แบบ incremental
│  ├─ store.py             cache CSV / summary JSON
│  ├─ stats.py             รวมยอด
│  ├─ cli.py               โหมดข้อความ
│  ├─ server.py            Dashboard (HTTP เซิร์ฟเวอร์ในเครื่อง)
│  └─ web/                 หน้าเว็บ index.html + โลโก้/favicon
├─ tests/                  pytest (61 เทสต์)
├─ docs/                   เอกสาร (ดู docs/README.md) · prompts/ = พรอมต์สำหรับ Cline
├─ packaging/              PyInstaller spec + entry point
├─ scripts/                build_exe.py, build.cmd, make_icon.py
├─ assets/                 Cline.ico (ต้นฉบับ), app.ico (ไอคอน .exe)
├─ .github/workflows/      CI
├─ pyproject.toml · CHANGELOG.md · .gitignore · .editorconfig
```

## ตั้งค่า (ตัวแปรสภาพแวดล้อม)

| ตัวแปร | ความหมาย | ค่าเริ่มต้น |
|---|---|---|
| `CLINE_API_KEY` | API key (ชนะไฟล์ `cline_api_key.txt`) | — |
| `CLINE_USAGE_HOME` | โฟลเดอร์เก็บ cache/log (และค้นหาไฟล์คีย์) | `.exe`: `%LOCALAPPDATA%\\ClineUsage` · ซอร์ส: `./data` |
| `CLINE_COST_DIVISOR` | ตัวหารแปลง `costUsd` ดิบเป็น USD | `100000000` |
| `CLINE_CA_BUNDLE` | ไฟล์ใบรับรองราก `.pem` สำหรับ HTTPS (แก้ Windows 7 ที่ root store เก่า) | ใช้ของระบบ |
| `CLINE_TZ_HOURS` | เขตเวลาของโหมดข้อความ (เช่น `7`) | ตามเครื่อง |
| `CLINE_API_BASE` | ฐาน URL ของ API (ไว้ทดสอบ/mock) | `https://api.cline.bot/api/v1` |

## สถานะการทดสอบ

- ✅ `pytest` **ผ่านครบ 61 เทสต์ (61/61)** บน **CPython 3.8.10** ผ่าน `.venv38` — เดิมข้าม 1 เทสต์ที่ต้องการ `openssl`; นำ `openssl.exe` ของ Git for Windows มาอยู่ใน `PATH` เฉพาะเซสชันทดสอบเท่านั้น จึงผ่านครบ 61 เทสต์
- ✅ `ruff` สะอาด · `vermin`: โค้ดต้องการ Python ≥ 3.7 (เข้ากับเป้าหมาย Python 3.8)
- ✅ ทดสอบกับข้อมูลจริง 17,481 แถว: ยอดตรงกับการคำนวณอิสระด้วย pandas

- ✅ `.exe` release (สร้างด้วย Python 3.12) **ผู้ดูแลโปรเจกต์ทดสอบบน Windows 10 จริงแล้ว (2026-12-09)** ผลทดสอบเบื้องต้นภายใต้ Wine เก็บไว้เป็นประวัติการทดสอบ ไม่ได้ลบออก
- 🪟 **Windows 7:** มีไบนารีบิลด์สำหรับ Windows 7 แล้ว (CPython 3.8.10 32-bit + PyInstaller 6.22.3, บิลด์บน Windows 11, เป้าหมายรันบน Win7 SP1) อยู่ในโฟลเดอร์ `release-win7/` แต่ **ยังไม่ได้ทดสอบบน Windows 7 จริง** — เผยแพร่เป็น pre-release [**v2.2.0-win7-rc1**](https://github.com/pppoipoit/Cline_Usage/releases/tag/v2.2.0-win7-rc1) และจะเลื่อนเป็น release เต็มรูปแบบหลังจากทดสอบบนเครื่อง Windows 7 จริงแล้วเท่านั้น ดู [docs/windows7-build.md](docs/windows7-build.md) ไฟล์ `.exe` ใน release นี้ (สร้างด้วย Python 3.12) ใช้กับ Windows 10/11 เท่านั้น
- ⚠️ ยังทดสอบกับ **API จริงของ Cline แค่ mock เท่านั้น** — ยังไม่ยิง API จริง
- ⚠️ ตัวหารค่าใช้จ่าย (`costUsd ÷ 1e8 = USD`) **ยังไม่ได้เทียบกับหน้า dashboard ของ Cline จริง** — ดู [docs/adr/0001-cost-unit.md](docs/adr/0001-cost-unit.md)
- 🔧 GitHub Actions CI **เตรียมไฟล์ไว้แล้ว แต่ยังไม่เคยรันบน repo นี้** (รันครั้งแรกเมื่อ push v2.2.0)

## ลิขสิทธิ์

ไฟล์ `LICENSE`: MIT — `Copyright (c) 2026 pppoipoit x DRKMTTR Studio` · โลโก้ Cline เป็นของ Cline