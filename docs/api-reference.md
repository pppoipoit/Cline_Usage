# API reference

## ก) Cline API ที่โปรแกรมเรียก

> สรุปจากโค้ดที่ใช้งานได้จริงของสคริปต์เดิม ไม่ใช่เอกสารทางการของ Cline — รูปแบบอาจเปลี่ยนได้โดยไม่แจ้ง

ฐาน URL: `https://api.cline.bot/api/v1` (เปลี่ยนด้วย env `CLINE_API_BASE`) · ทุกคำขอส่ง `Authorization: Bearer <API key>`

| เมธอด/พาธ | ใช้ทำอะไร | ผลลัพธ์ที่โค้ดอ่าน |
|---|---|---|
| `GET /users/me` | หา user id + อีเมล | `{"data": {"id": "...", "email": "..."}}` (ห่อ `data` หรือไม่ห่อก็ได้ — `api.unwrap`) |
| `GET /users/{id}/usages?limit=100[&cursor=…]` | ประวัติการใช้งาน เรียง**ใหม่→เก่า** | `{"data": {"items": [...], "nextToken": "..."}}` — ตัวชี้หน้าถัดไปอ่านจาก `nextToken` หรือ `nextCursor`; ไม่มี = หน้าสุดท้าย |

พฤติกรรมของไคลเอนต์ (`api.api_get`): timeout 60 วินาที · ลองใหม่สูงสุด 3 ครั้งเมื่อ 429/5xx/เครือข่ายล่ม (หน่วงเพิ่มทีละ 1.5 วินาที) · 401/403 → `ClineError` ทันที · ระหว่างหน้าพัก 0.2 วินาที

ฟิลด์ของแต่ละ item: ดู [data-model.md](data-model.md)

## ข) HTTP API ในเครื่องของ Dashboard

ผูก `127.0.0.1` เท่านั้น · ทุกคำขอตรวจ `Host` ∈ {`127.0.0.1`, `localhost`, `::1`} มิฉะนั้น **403**

| เมธอด/พาธ | Header ที่ต้องมี | ผลลัพธ์ |
|---|---|---|
| `GET /` | — | หน้า Dashboard (`web/index.html`) |
| `GET /favicon.ico` · `GET /assets/logo.png` · `GET /assets/favicon.ico` | — | ไอคอน (รายชื่อไฟล์ whitelist; พาธอื่น → 404) |
| `GET /api/status` | — | `{app:"cline-usage", version, syncing, progress:{page,new}, error, warn, last_sync(ms), last_added, has_key}` |
| `GET /api/data` | — | ข้อมูลทั้งหมด (ด้านล่าง) |
| `GET /api/ping` | — | `{ok:true}` — heartbeat จากหน้าเว็บ |
| `POST /api/sync` | `X-Cline-GUI: 1` (+ `Origin` ต้องเป็น localhost ถ้ามี) | body `{"full": bool}` → `{started, syncing}` (sync เบื้องหลัง ให้ poll `/api/status`) |
| `POST /api/bye` | `Origin` ต้องเป็น localhost ถ้ามี | `204` — หน้าเว็บส่งผ่าน `sendBeacon` ตอนปิดแท็บ (ตั้ง header เองไม่ได้) |
| `POST /api/quit` | `X-Cline-GUI: 1` | `{ok:true}` แล้วปิดโปรแกรมใน ~0.3 วินาที |

### `GET /api/data`

```jsonc
{
  "models":    ["deepseek-v4-flash", "..."],   // ตารางชื่อ (ลดขนาดข้อมูล)
  "providers": ["openrouter", "vercel", "-"],
  "rows": [                                    // เรียงเก่า→ใหม่
    [1795143600000, 0, 0, 50000, 300, 45000, 0.01, 0]
    // [ts_ms, model_idx, provider_idx, prompt, completion, cached, usd, is_fee]
  ],
  "meta": {
    "app": "cline-usage", "version": "2.1.0",
    "email": "...", "user_id": "...",
    "key_file": "…\\cline_api_key.txt",       // พาธที่แนะนำให้วางคีย์ (ไม่ใช่ตัวคีย์)
    "csv_path": "…", "divisor": 100000000.0, "frozen": true,
    "has_key": true, "syncing": false, "error": null, "warn": null,
    "last_sync": 1795148589306, "last_added": 150, "progress": {"page": 6, "new": 150}
  }
}
```

`usd` คำนวณฝั่งเซิร์ฟเวอร์แล้ว (หารตัวหารแล้ว) · `cached` ถูกตัดไม่ให้เกิน `prompt` แล้ว · **ไม่มี API key ใน payload ใดๆ** (มีเทสต์ยืนยัน)
