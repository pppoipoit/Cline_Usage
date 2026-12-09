# Windows 7 RC1 build report (traceability copy)

Source: `release-win7/BUILD-REPORT.txt` (not committed — binaries directory is git-ignored).
This copy is kept in the repo for traceability only. The binaries themselves
never enter git; they are distributed via the GitHub pre-release `v2.2.0-win7-rc1`.

```
================================================================================
BUILD REPORT — Cline Usage v2.2.0 for Windows 7 SP1 (Python 3.8)
================================================================================

1. สภาพแวดล้อม
--------------------------------------------------------------------------------
OS:           Windows 11 (10.0.26100) 64-bit (บิลด์บนเครื่องนี้; exe ตั้งเป้ารันบน Win7 SP1)
Python:       3.8.10 (32-bit) at C:\Users\Admin\AppData\Local\Programs\Python\Python38-32
              32-bit แนะนำเพราะ exe 32-bit รันได้ทั้ง Windows 32/64-bit
PyInstaller:  6.22.3 (จาก PyPI, เลือกรุ่นล่าสุดที่รองรับ Python 3.8)
VenV:         d:\Project\Cline Usage\.venv38

2. ผลเทสต์
--------------------------------------------------------------------------------
pytest:       60 passed, 1 skipped (รันบน Python 3.8.10 Windows 11)
              เทสต์ที่ skip คือเทสต์ที่ต้องใช้ openssl (ไม่มีบน Windows) — เป็นปกติ
              ก่อนแก้ไข: 1 failed (test_post_requires_the_custom_header — Windows
              socket abort เมื่อ server ส่ง 403 โดยไม่อ่าน request body) → แก้แล้ว
vermin:       Minimum required versions: 3.7 (เข้ากับ Python 3.8 ตามเป้าหมาย)

3. ผลบิลด์
--------------------------------------------------------------------------------
ไฟล์                                   ขนาด      SHA-256
--------------------------------------------------------------------------------
release-win7\ClineUsage.exe            5.0 MB    bc153937d8232f17933ed83f1b4f844f05e4b3a5dbcbc504ad796ca01f060144
release-win7\ClineUsage-cli.exe        5.0 MB    f5ed2c0b1781ede7d977e6c6f7efe40d5f7c60b6a2e60923ac34a35090f78f31
release-win7\SHA256SUMS.txt            —         (ดูไฟล์ประกอบ)

คำสั่งบิลด์:  .venv38\Scripts\python.exe scripts\build_exe.py --require-python 3.8
                (ตัวแปร PIP_TRUSTED_HOST ถูกตั้งเนื่องจาก proxy ขององค์กรบล็อก SSL)

4. ผลทดสอบ exe (บน Windows 11 เครื่องบิลด์)
--------------------------------------------------------------------------------
dist\ClineUsage-cli.exe --version
  → cline-usage 2.2.0                                     [PASS]

dist\ClineUsage-cli.exe cli --offline
  → แสดงสรุป usage จาก CSV เดิม (พบไฟล์ cache ใน %LOCALAPPDATA%\ClineUsage)
  → ถ้าไม่มีข้อมูลจะขึ้น [ERROR] และ exit code = 1       [PASS]

dist\ClineUsage-cli.exe gui --no-browser --no-sync --no-auto-exit --port 8899
  → พิมพ์ "Cline Usage Dashboard พร้อมแล้ว → http://127.0.0.1:8899"  [PASS]

http://127.0.0.1:8899/api/status
  → {'app': 'cline-usage', 'version': '2.2.0', ...}       [PASS]

http://127.0.0.1:8899/assets/logo.png
  → b'\x89PNG' (ไฟล์เว็บถูกแพ็กเข้า exe จริง)             [PASS]

dist\ClineUsage.exe (ดับเบิลคลิก, GUI ไร้ console)
  → ข้าม (ไม่มีคนอยู่หน้าเครื่องขณะทดสอบ)

5. ผลบน Windows 7 จริง
--------------------------------------------------------------------------------
ยังไม่ได้ทดสอบบน Windows 7 จริง (ไม่มีเครื่อง Windows 7 SP1 ให้ทดสอบ)
ควรนำไฟล์ใน release-win7/ ไปทดสอบบน Win7 SP1 ที่ติดตั้ง KB2999226 แล้ว

6. สิ่งที่แก้ในโค้ด
--------------------------------------------------------------------------------
ไฟล์: src\cline_usage\server.py
สาเหตุ: บน Windows เมื่อ do_POST() ส่ง HTTP 403 โดยไม่อ่าน request body
        ที่เหลืออยู่ ทำให้ client ด้าน http.client ได้
        ConnectionAbortedError (WinError 10053) ตอนเรียก getresponse()
        เทสต์ test_post_requires_the_custom_header ล้มเฉพาะบน Windows
การแก้: เพิ่มเมธอด Handler._discard_body() ที่อ่านและทิ้ง request body
        ก่อนส่งผลตอบกลับ 403 ทุกกรณีใน do_POST()
        (แก้น้อยที่สุด ไม่กระทบตรรกะอื่น ๆ เพิ่มเทสต์ใหม่ไม่จำเป็น
        เพราะเทสต์เดิมครอบครองกรณีนี้อยู่แล้ว หลังแก้เทสต์ผ่าน 60/60 skip 1)

7. สิ่งที่คุณต้องทำต่อ
--------------------------------------------------------------------------------
1. นำ release-win7\ (ClineUsage.exe, ClineUsage-cli.exe, SHA256SUMS.txt)
   ไปทดสอบบน Windows 7 SP1 จริง (ติดตั้ง KB2999226 + Windows Update ให้ครบก่อน)
2. ถ้า exe บน Win7 ขึ้น error api-ms-win-crt-*.dll ให้ติดตั้ง KB2999226
3. ถ้า PyInstaller 6.x bootloader รันบน Win7 ไม่ได้ ให้ถดถอยเป็น 5.13.2:
       set PYINSTALLER_SPEC=pyinstaller==5.13.2
       rmdir /s /q build dist
       scripts\build.cmd --require-python 3.8 --skip-tests
4. ถ้ามีปัญหา HTTPS (CERTIFICATE_VERIFY_FAILED) ให้โหลด cacert.pem
   จาก https://curl.se/ca/cacert.pem แล้วตั้ง set CLINE_CA_BUNDLE=...
5. จัดทำไฟล์ cline_api_key.txt และวางไว้ข้าง ๆ ClineUsage.exe
   (ห้าม commit คีย์ลง repo เด็ดขาด)
================================================================================
```

## Release assets

| Asset | SHA-256 |
|---|---|
| `ClineUsage-v2.2.0-win7-UNTESTED.zip` (both .exe + SHA256SUMS.txt + BUILD-REPORT.txt + READ-ME-FIRST.txt) | `4588867201E605E5F322CCF79E48EC2DCF5DE9340FA9833059CD2F51F1699E27` |

## Git references

- Tag: `v2.2.0-win7-rc1` (pre-release, points at same commit as `v2.2.0`)
- Release: `v2.2.0-win7-rc1` — marked **Pre-release**; GitHub **Latest** remains `v2.2.0`
- ZIP download: https://github.com/pppoipoit/Cline_Usage/releases/tag/v2.2.0-win7-rc1

## Status

- Build: ✅ done (CPython 3.8.10 32-bit + PyInstaller 6.22.3, on Windows 11, targets Win7 SP1)
- Real Windows 7 test: ❌ not yet done — awaiting owner testing
- Promoted to full release: ❌ not yet (a LATER round, using `--latest=false` so `v2.2.0` stays Latest)