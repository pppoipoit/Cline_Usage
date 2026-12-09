# Windows 7 และ Python 3.8

โปรเจกต์ตั้งใจให้รองรับ **Python 3.8** เพื่อให้บิลด์เป็น `.exe` ที่รันบน Windows 7 SP1 ได้ — เพราะ Python 3.8 เป็นรุ่นสุดท้ายที่ python.org รองรับ Windows 7 (3.9 ขึ้นไปไม่รองรับ) เหตุผลและทางเลือกอยู่ใน [ADR 0006](adr/0006-python-38-and-windows-7.md)

> ⚠️ Windows 7 หมดการสนับสนุนด้านความปลอดภัยตั้งแต่ปี 2020 — ใช้กับเครื่องที่คุณควบคุมเองเท่านั้น และตระหนักว่า API key ของ Cline อยู่บนเครื่องที่ไม่มีแพตช์ความปลอดภัยแล้ว

## สถานะการตรวจสอบ

| เรื่อง | สถานะ |
|---|---|
| โค้ดรันบน CPython **3.8.20** จริง — pytest 61 เทสต์ผ่าน | ✅ (Linux) |
| `vermin` วิเคราะห์ว่าโค้ดต้องการ Python ≥ **3.7** | ✅ |
| บิลด์ด้วย Python 3.8 + PyInstaller 6.22.3 ด้วย spec เดียวกัน แล้วรันได้ (เปิดเซิร์ฟเวอร์, ไฟล์เว็บถูกแพ็ก) | ✅ (ไบนารี Linux — พิสูจน์ spec/โค้ดบน 3.8 ไม่ใช่ตัว Windows) |
| ตรรกะ HTTPS ผ่าน `CLINE_CA_BUNDLE` (ทดสอบด้วยเซิร์ฟเวอร์ HTTPS ใบรับรองลงชื่อเอง) | ✅ |
| บิลด์ด้วย Python 3.8 **บน Windows** และรัน `.exe` บน **Windows 7 จริง** | ❌ ยังไม่ได้ทำ — ใช้พรอมต์ใน [prompts/cline-build-win7.md](prompts/cline-build-win7.md) |
| PyInstaller 6.x bootloader บน Windows 7 | ❓ เอกสารของ PyInstaller ระบุว่าน่าจะใช้ได้บน Windows 7 ขึ้นไป แต่รองรับอย่างเป็นทางการเฉพาะ Windows 8+ — มีทางสำรอง 5.13.2 |
| หน้า Dashboard บน Chrome 109 / Firefox ESR 115 (รุ่นสุดท้ายที่ลงบน Win7 ได้ ตามที่ทราบ) | ❓ สแกนแล้วไม่พบฟีเจอร์ที่ใหม่กว่านั้น (`?.`, `??`, `:has()`, `inset`, `aspect-ratio` ฯลฯ) แต่ไม่ได้เปิดดูจริง |

## สิ่งที่ต้องมีบนเครื่อง Windows 7

1. **Service Pack 1** + Windows Update ให้ครบ โดยเฉพาะ **KB2999226** (Universal C Runtime), KB2533623, KB3063858 — ถ้าขาด `.exe` จะขึ้น error DLL หาย (`api-ms-win-crt-*.dll`)
2. **เบราว์เซอร์** ที่ยังลงบน Win7 ได้ (Chrome 109 หรือ Firefox ESR 115) — ใช้เปิด Dashboard
3. **ใบรับรองราก (root certificates)** ที่ยังใช้ได้: Python ใช้ OpenSSL ของตัวเอง (TLS 1.2/1.3 ไม่พึ่ง Schannel ของ Windows) แต่ตรวจใบรับรองกับ root store ของ Windows ซึ่งบน Win7 อาจไม่มีรากที่ Cline ใช้ → ดูหัวข้อถัดไป

## ถ้า HTTPS ขึ้น `CERTIFICATE_VERIFY_FAILED`

โปรแกรมจะแสดงข้อความภาษาไทยพร้อมวิธีแก้ ซึ่งคือ:

```bat
rem 1) โหลดไฟล์ใบรับรองรากชุดล่าสุด (เช่น จากเครื่องอื่น แล้วคัดลอกมา)
rem    https://curl.se/ca/cacert.pem
rem 2) ตั้งค่า env ให้ชี้ไปที่ไฟล์นั้น
setx CLINE_CA_BUNDLE "C:\Tools\cacert.pem"
```

เปิดโปรแกรมใหม่หลังตั้งค่า · **ไม่มีตัวเลือกปิดการตรวจใบรับรอง** โดยตั้งใจ (ดู [security.md](security.md)) · ไฟล์ `cacert.pem` ควรมาจากแหล่งที่เชื่อถือได้ เพราะมันกำหนดว่าโปรแกรมจะเชื่อเซิร์ฟเวอร์ใดบ้าง

## วิธีบิลด์ (สรุป)

รายละเอียดทีละขั้นอยู่ในพรอมต์สำหรับ Cline: [prompts/cline-build-win7.md](prompts/cline-build-win7.md) — สรุปคือ

```bat
py -3.8 -m venv .venv38
.venv38\Scripts\activate
python -m pip install pytest pyinstaller vermin
python -m pytest
scripts\build.cmd --require-python 3.8
```

- ใช้ Python **3.8.10** จาก python.org (รุ่นสุดท้ายที่มีตัวติดตั้ง) — แนะนำแบบ **32-bit** ถ้าไม่แน่ใจว่าเครื่องปลายทางเป็น 32 หรือ 64-bit เพราะ exe 32-bit รันได้ทั้งคู่
- บิลด์บน Windows 10/11 ด้วย Python 3.8 แล้วนำ `.exe` ไปรันบน Win7 ได้ (Python 3.8 ฝังอยู่ใน exe)
- `build.cmd` เลือก **venv ที่เปิดอยู่ก่อน** (ลำดับ: `CLINE_PYTHON` → venv → Python ของ AutoClaw → `python` ใน PATH) และ `--require-python 3.8` จะล้มทันทีถ้าเวอร์ชันไม่ตรง
- ถ้า `.exe` ที่บิลด์ด้วย PyInstaller 6.x เปิดบน Win7 ไม่ได้ ให้ลอง 5.13.2:
  `set PYINSTALLER_SPEC=pyinstaller==5.13.2` แล้วบิลด์ใหม่ (ล้าง `build/` และ `dist/` ก่อน)

## ข้อจำกัด

- ไฟล์ `.exe` ในรอบ 2.2.0 ที่แนบมา (บิลด์ด้วย Python 3.12) **ใช้บน Windows 7 ไม่ได้** — Python 3.9+ ต้องการ Windows 8.1 ขึ้นไป ต้องบิลด์ใหม่ด้วย Python 3.8 ตามขั้นตอนข้างบน
- การรองรับ 3.8 ต้องรักษาไว้: อย่าใช้ `argparse.BooleanOptionalAction`, `str.removeprefix`, `dict | dict`, `match`, `zoneinfo` ฯลฯ — ตรวจด้วย `vermin --no-tips --violations --target=3.8- src scripts packaging` (อยู่ใน CI)

## สถานะไบลด์รอบนี้ (อัปเดต 2026-12-09)

| ขั้นตอน | สถานะ |
|---|---|
| บิลด์ `.exe` สำหรับ Windows 7 (CPython 3.8.10 32-bit + PyInstaller 6.22.3) | ✅ บิลด์แล้ว (บน Windows 11, ไฟล์อยู่ใน `release-win7/`) |
| ตรวจสอบ checksum ไฟล์ `.exe` | ✅ ตรงกับ `release-win7/SHA256SUMS.txt` |
| แพ็กเป็น ZIP (`ClineUsage-v2.2.0-win7-UNTESTED.zip`) พร้อมไฟล์อ่านก่อนและรายงานบิลด์ | ✅ แล้ว (SHA-256 ของ ZIP: `4588867201E605E5F322CCF79E48EC2DCF5DE9340FA9833059CD2F51F1699E27`) |
| คัดลอกรายงานบิลด์ไว้ใน repo (`docs/builds/win7-rc1-build-report.md`) | ✅ แล้ว (ไบนารีไม่ได้เก็บใน git) |
| เผยแพร่เป็น GitHub pre-release `v2.2.0-win7-rc1` | ✅ แล้ว (ประเภท Pre-release, ไม่กระทบ "Latest" = v2.2.0) |
| ทดสอบบน Windows 7 จริง | ⏳ รอการทดสอบบนเครื่อง Windows 7 SP1 จริง (เจ้าของโปรเจกต์) |
| เลื่อนเป็น release เต็มรูปแบบ | ⏳ หลังทดสอบบน Win7 จริงแล้ว (ใช้ `--latest=false` เพื่อคง "Latest" ไว้ที่ v2.2.0) |
