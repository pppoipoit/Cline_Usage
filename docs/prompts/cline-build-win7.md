# งาน: บิลด์ Cline Usage เป็น .exe ด้วย Python 3.8 (ให้รันบน Windows 7 SP1 ได้)

## บริบท
โปรเจกต์ **Cline Usage v2.2.0** (Dashboard/CLI ดู usage ของ Cline) — Python stdlib ล้วน, src-layout อยู่ในโฟลเดอร์ปัจจุบัน
(มี `pyproject.toml`, `src/cline_usage/`, `scripts/build_exe.py`, `scripts/build.cmd`, `packaging/cline-usage.spec`)
อ่าน `README.md`, `docs/development.md` และ `docs/windows7-build.md` ก่อนเริ่ม

โค้ดถูกตรวจแล้วว่าใช้กับ Python 3.8 ได้ (pytest 61 เทสต์ผ่านบน CPython 3.8.20 บน Linux, `vermin` ระบุ min 3.7)
แต่ **ยังไม่เคยบิลด์/รันบน Windows จริง และไม่เคยรันบน Windows 7** — นั่นคืองานนี้

## เป้าหมาย
ได้ `ClineUsage.exe` (GUI ไม่มี console) และ `ClineUsage-cli.exe` ที่บิลด์ด้วย **Python 3.8.x ตัวจริง**
และถ้ามีเครื่อง Windows 7 SP1 ให้ทดสอบรันผ่านบนเครื่องนั้นด้วย

## กฎเหล็ก
1. **ห้ามเปิด/อ่าน/พิมพ์/คัดลอก/commit** ไฟล์ `cline_api_key.txt` หรือค่า env `CLINE_API_KEY` ห้ามส่งคีย์ไปที่ใด
   และ **ห้ามเรียก API จริงของ Cline** (ทดสอบแบบ offline/mock เท่านั้น เว้นแต่ฉันสั่งเอง)
2. ห้ามใช้ Python ใหม่กว่า 3.8.x และห้ามเพิ่ม dependency ฝั่ง runtime (โปรเจกต์ stdlib ล้วนโดยตั้งใจ)
3. ห้ามแก้โค้ดแอปถ้าไม่จำเป็น ถ้าต้องแก้: อธิบายเหตุผล, แก้น้อยที่สุด, เพิ่มเทสต์กัน regression, แล้วรันเทสต์ทั้งชุดซ้ำ
4. ทำงานใน venv ใหม่เสมอ ไม่แตะ Python ของระบบ และห้ามติดตั้งโปรแกรมนอกรายการนี้โดยไม่ถามฉันก่อน
5. ถ้าติดปัญหาเดิมเกิน 2 ครั้ง ให้หยุดแล้วรายงานข้อความ error เต็มๆ แทนการลองมั่ว
6. ห้ามลบหรือข้ามเทสต์เพื่อให้ผ่าน

## ขั้นตอน

### 0) ตรวจสภาพแวดล้อม
```bat
ver
py -0p
python --version
```
บันทึกเวอร์ชัน Windows, Python ที่มี และ OS เป็น 32 หรือ 64-bit

### 1) ติดตั้ง Python 3.8.10 (ถ้ายังไม่มี 3.8.x)
ดาวน์โหลดจาก <https://www.python.org/downloads/release/python-3810/>
- "Windows installer (32-bit)" ← **แนะนำถ้าไม่แน่ใจ** (exe 32-bit รันได้ทั้ง Windows 32/64-bit)
- "Windows installer (64-bit)" ← ถ้ารู้แน่ว่าเครื่องปลายทางเป็น 64-bit

ติ๊ก "Add Python 3.8 to PATH" · 3.8.10 เป็นรุ่นสุดท้ายที่มีตัวติดตั้งบน python.org และรันบน Windows 7 SP1 ได้
บิลด์บน Windows 10/11 แล้วเอา exe ไปรันบน Win7 ได้ (exe มี Python 3.8 ฝังอยู่ในตัว)

ถ้าบิลด์/ทดสอบบน **Windows 7 โดยตรง**: ต้องลง Windows Update ของ SP1 ให้ครบก่อน โดยเฉพาะ
KB2999226 (Universal C Runtime), KB2533623 และ KB3063858 ไม่งั้นจะขึ้น error DLL หาย

### 2) สร้าง venv และติดตั้งเครื่องมือ
```bat
py -3.8 -m venv .venv38
.venv38\Scripts\activate
python -m pip install --upgrade pip
python -m pip install pytest pyinstaller vermin
python -c "import sys,struct;print(sys.version);print(struct.calcsize('P')*8,'bit')"
python -m PyInstaller --version
```
ให้ pip เลือกรุ่นที่เข้ากับ 3.8 เอง (อย่าบังคับรุ่นใหม่) และบันทึกเวอร์ชัน pyinstaller ที่ได้
ถ้าไม่มี `py` launcher ให้ใช้พาธเต็ม เช่น `C:\Python38-32\python.exe -m venv .venv38`

### 3) ตรวจว่าโค้ดเข้ากับ 3.8
```bat
python -m pytest
vermin --no-tips --violations --target=3.8- src scripts packaging
```
คาดหวัง: เทสต์ผ่านทั้งหมด (61 เทสต์ · เทสต์ที่ต้องใช้คำสั่ง `openssl` จะถูก skip บน Windows ได้ ไม่ใช่ปัญหา)
และ vermin แสดง "Minimum required versions" ไม่เกิน 3.8

### 4) บิลด์
```bat
scripts\build.cmd --require-python 3.8
```
`--require-python 3.8` จะล้มทันทีถ้า Python ที่ใช้ไม่ใช่ 3.8 (กันพลาดไปใช้ Python ตัวอื่น) ·
`build.cmd` เลือก venv ที่เปิดอยู่ก่อนเสมอ · ผลลัพธ์: `dist\ClineUsage.exe`, `dist\ClineUsage-cli.exe`, `dist\SHA256SUMS.txt`
ดูบรรทัดแรกของเอาต์พุตว่าเป็น `Python 3.8.x` จริง

### 5) ทดสอบ exe (ไม่ใช้คีย์ ไม่ยิง API)
```bat
set CLINE_USAGE_HOME=%TEMP%\cline-usage-test
dist\ClineUsage-cli.exe --version
dist\ClineUsage-cli.exe cli --offline
echo exit code = %ERRORLEVEL%
dist\ClineUsage-cli.exe gui --no-browser --no-sync --no-auto-exit --port 8899
```
- `--version` ต้องพิมพ์ `cline-usage 2.2.0`
- `cli --offline` ต้องขึ้น `[ERROR] ไม่มีข้อมูลใน ...` และ exit code = 1 (ถูกต้องแล้ว เพราะยังไม่มีข้อมูล)
- คำสั่ง `gui` ต้องพิมพ์ `Cline Usage Dashboard พร้อมแล้ว → http://127.0.0.1:8899`

แล้วเปิดหน้าต่างอื่นตรวจ (ใช้ python เพราะ PowerShell 2.0 บน Win7 ไม่มี `Invoke-WebRequest`):
```bat
python -c "import urllib.request,json;print(json.loads(urllib.request.urlopen('http://127.0.0.1:8899/api/status').read()))"
python -c "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8899/assets/logo.png').read()[:4])"
```
คาดหวัง `'app': 'cline-usage'`, `'version': '2.2.0'` และ `b'\x89PNG'` (แปลว่าไฟล์เว็บถูกแพ็กเข้า exe จริง) แล้วกด Ctrl+C ปิด
ทดสอบ `dist\ClineUsage.exe` (ดับเบิลคลิก) เฉพาะเมื่อมีคนอยู่หน้าเครื่อง — ไม่งั้นข้าม และเขียนในรายงานว่าข้าม

### 6) ถ้าเจอปัญหา
| อาการ | ทำอย่างไร |
|---|---|
| exe บน Win7 ขึ้น error `api-ms-win-crt-*.dll` หรือ `VCRUNTIME` หาย | ติดตั้ง KB2999226 (UCRT) และ Windows Update ที่เหลือ |
| exe บน Win7 ขึ้น "entry point ... could not be located" หรือเปิดไม่ขึ้นเลย ทั้งที่ลง update ครบ | บิลด์ใหม่ด้วย PyInstaller 5.13.2: `rmdir /s /q build dist` → `set PYINSTALLER_SPEC=pyinstaller==5.13.2` → `scripts\build.cmd --require-python 3.8 --skip-tests` (PyInstaller 6.x รองรับ Win8+ อย่างเป็นทางการ แม้อาจใช้บน Win7 ได้) |
| (ตอนใช้งานจริง) `CERTIFICATE_VERIFY_FAILED` | ดาวน์โหลด <https://curl.se/ca/cacert.pem> แล้วตั้ง `set CLINE_CA_BUNDLE=C:\path\cacert.pem` — **ห้ามปิดการตรวจใบรับรอง** |
| Antivirus ลบ/บล็อก exe | ห้ามปิด AV ทั้งระบบ ให้ยกเว้นเฉพาะโฟลเดอร์ `dist` แล้วรายงาน |
| pytest ล้มเฉพาะบน Windows | รายงานชื่อเทสต์ + traceback เต็ม ห้ามลบเทสต์ |
| `--require-python` แจ้งว่าไม่ใช่ 3.8 | เปิด venv ผิด — `.venv38\Scripts\activate` แล้วลองใหม่ |

### 7) ส่งมอบ
สร้างโฟลเดอร์ `release-win7\` ใส่ exe ทั้งสอง + `SHA256SUMS.txt` + `BUILD-REPORT.txt` (เนื้อหา = รายงานด้านล่าง)

## รายงาน (วางเป็นข้อความสุดท้ายในแชต ใช้หัวข้อตามนี้ ตอบเป็นภาษาไทย)
1. **สภาพแวดล้อม**: Windows (`ver`), Python (เวอร์ชัน/บิต), pyinstaller (เวอร์ชัน)
2. **ผลเทสต์**: pytest (passed / skipped / failed) · vermin (min version)
3. **ผลบิลด์**: ไฟล์, ขนาด, SHA-256
4. **ผลทดสอบ exe**: แต่ละคำสั่งในขั้น 5 ผ่าน/ไม่ผ่าน + เอาต์พุตจริง (ตัดข้อมูลส่วนตัวออก)
5. **ผลบน Windows 7 จริง**: ถ้าไม่มีเครื่อง ให้เขียนชัดๆ ว่า "ยังไม่ได้ทดสอบบน Windows 7 จริง"
6. **สิ่งที่แก้ในโค้ด** (ถ้ามี) พร้อมเหตุผล และสิ่งผิดปกติที่พบ
7. **สิ่งที่ฉันต้องทำต่อ**
