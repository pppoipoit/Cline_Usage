# สถาปัตยกรรม

## ภาพรวม

```mermaid
flowchart LR
    subgraph Cline["☁️ Cline"]
        API["/users/me<br/>/users/{id}/usages"]
    end
    subgraph App["Cline Usage (โปรเซสเดียว, stdlib)"]
        A[api.py<br/>sync แบบ incremental]
        R[records.py<br/>แปลงหน่วย/แยก cache]
        S[store.py<br/>CSV cache]
        T[stats.py<br/>aggregate]
        CLI[cli.py<br/>โหมดข้อความ]
        SRV[server.py<br/>HTTP 127.0.0.1]
    end
    WEB["🖥️ เบราว์เซอร์<br/>web/index.html + Chart.js"]
    API -- HTTPS + Bearer key --> A
    A --> R --> S
    S --> T --> CLI
    S --> SRV
    SRV <-- JSON + heartbeat --> WEB
```

หลักการสำคัญ: **API key อยู่ฝั่งเซิร์ฟเวอร์เท่านั้น** หน้าเว็บไม่เคยเห็นคีย์ และ **การคำนวณฝั่งแสดงผล (กรองช่วงเวลา/รวมยอด) ทำใน JavaScript** จากข้อมูลดิบที่ส่งเป็นอาร์เรย์กะทัดรัด เปลี่ยนตัวกรองแล้วเห็นผลทันทีโดยไม่ต้องเรียกเซิร์ฟเวอร์

## โมดูล

| โมดูล | หน้าที่ | พึ่งพา I/O |
|---|---|---|
| `config.py` | ค่าคงที่, อ่าน env, หาตำแหน่งไฟล์ (`data_dir`, `key_candidates`), `is_frozen()` | env, ระบบไฟล์ |
| `errors.py` | `ClineError` — ข้อความอ่านเข้าใจได้ แสดงผู้ใช้ตรงๆ | — |
| `records.py` | `parse_dt`, `csv_row`, `row_key`, `norm` (หน่วยเงิน, fresh/cached, ตรวจแถวค่าบริการ) | **ไม่มี** (ฟังก์ชันล้วน) |
| `stats.py` | `aggregate`, `usd_str` | **ไม่มี** |
| `store.py` | โหลด/เซฟ CSV (atomic), เรียงแถว, summary JSON | ไฟล์ |
| `api.py` | `load_key`, `api_get` (retry, `ssl_context` สำหรับ `CLINE_CA_BUNDLE`), `sync` | เครือข่าย |
| `cli.py` | argparse + พิมพ์รายงาน | stdout |
| `server.py` | `State`, `Handler`, `start_sync`, `watchdog`, `find_running`, logging | เครือข่ายในเครื่อง |
| `__main__.py` | ตัวส่งต่อ: `gui` (ค่าเริ่มต้น) / `cli`; ตั้ง UTF-8 ให้ stdout | — |
| `web/` | `index.html` (UI ไฟล์เดียว), `logo.png`, `favicon.ico` | — |

โมดูลที่ไม่มี I/O (`records`, `stats`) แยกไว้ตั้งใจ เพื่อทดสอบง่ายและใช้ซ้ำได้

## Sync แบบ incremental

```mermaid
sequenceDiagram
    participant U as ผู้ใช้/หน้าเว็บ
    participant S as server.start_sync (เธรดเบื้องหลัง)
    participant A as api.sync
    participant C as Cline API
    U->>S: POST /api/sync {full:false}
    S->>A: sync(key, cache)
    A->>C: GET /users/me
    loop ทีละหน้า (limit=100, ใหม่→เก่า)
        A->>C: GET /users/{id}/usages?cursor=…
        A->>A: แถวที่ row_key อยู่ใน cache? → hit_known
    end
    Note over A: หยุดหลังหน้าแรกที่เจอแถวที่รู้จัก<br/>(ที่เหลือเก่ากว่า = มีอยู่แล้ว)
    A-->>S: me, แถวรวม (เรียงใหม่→เก่า), จำนวนแถวใหม่
    S->>S: save_csv (atomic) + write_summary
    U->>S: GET /api/status (poll ทุก 0.8s)
    U->>S: GET /api/data
```

- `row_key` = `(createdAt, model, totalTokens, costUsd)` แบบ canonical (ทน `"96043"` vs `96043`)
- `full=True` ไม่ใช้ cache ดึงทุกหน้า · เพดาน `MAX_PAGES` = 5,000 หน้า (เกินแล้วเตือน)
- เหตุผลและความเสี่ยง: [ADR 0003](adr/0003-incremental-sync.md)

## เธรดและสถานะร่วม (`server.State`)

| เธรด | ทำอะไร | ล็อก |
|---|---|---|
| หลัก (`serve_forever`) | รับ HTTP (`ThreadingHTTPServer`, เธรดละคำขอ) | — |
| `sync` | เรียก API + เขียนไฟล์ | `sync_lock` (กัน sync ซ้อน), `lock` ตอนสลับ `rows` |
| `watchdog` | ปิดโปรแกรมเมื่อไม่มีใครใช้ (เฉพาะแบบ `.exe`) | — |

## วงจรชีวิตของแบบ `.exe` (ไม่มีหน้าต่าง console)

```mermaid
stateDiagram-v2
    [*] --> ตรวจซ้อน
    ตรวจซ้อน --> เปิดอันเดิม: เจอ /api/status ที่ app=cline-usage
    เปิดอันเดิม --> [*]
    ตรวจซ้อน --> ทำงาน: ไม่เจอ
    ทำงาน --> ทำงาน: GET /api/ping (ทุก 5 วินาที)
    ทำงาน --> รอปิด: POST /api/bye (ปิดแท็บ)
    รอปิด --> ทำงาน: ping มาใหม่ภายใน 10 วินาที (แค่รีเฟรช)
    รอปิด --> [*]: ครบ 10 วินาทีไม่มี ping
    ทำงาน --> [*]: ไม่มี ping 10 นาที / ไม่มีใครเปิดหน้าเลย 5 นาที / POST /api/quit
```

รายละเอียดการตัดสินใจ: [ADR 0004](adr/0004-windowed-exe-and-auto-exit.md)

## ไฟล์อยู่ที่ไหน

ดูตารางใน [user-guide.md](user-guide.md#4-ไฟล์อยู่ที่ไหน) และเหตุผลใน [ADR 0005](adr/0005-data-and-key-locations.md) — สรุป: ข้อมูล (cache/log) แยกจากไฟล์คีย์ เพื่อไม่ให้โฟลเดอร์ที่ซิงก์ด้วย Drive ถูกเขียนทับถี่ๆ

## การแพ็กเป็น `.exe`

`packaging/cline-usage.spec` (PyInstaller, one-file) สร้าง 2 ไฟล์จาก Analysis เดียวกัน: `ClineUsage.exe` (GUI subsystem, ไม่มี console) และ `ClineUsage-cli.exe` (console) · แพ็ก `src/cline_usage/web/` เป็น data · ไม่ใช้ UPX (ลดโอกาสโดน antivirus เหมา) · ฝัง version info จาก `__version__` และไอคอน `assets/app.ico` · โหลดไฟล์เว็บผ่าน `Path(__file__).parent / "web"` ซึ่ง PyInstaller แตกไว้ที่ `_MEIPASS/cline_usage/web`
