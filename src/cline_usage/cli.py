"""โหมดข้อความ (terminal): สรุปยอด usage แล้วพิมพ์ออกหน้าจอ."""

from __future__ import annotations

import argparse
import datetime as dt
import os
import time

from . import api, config, store
from .errors import ClineError
from .stats import aggregate, usd_str


def period_since(args, now: dt.datetime):
    """คืน (เวลาเริ่ม | None, ป้ายชื่อช่วง) — ``--days N`` = วันนี้ + ย้อนหลัง N-1 วัน."""
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if args.today:
        return midnight, f"วันนี้ ({midnight:%Y-%m-%d})"
    if args.days:
        since = midnight - dt.timedelta(days=max(args.days, 1) - 1)
        return since, f"{args.days} วันล่าสุด (ตั้งแต่ {since:%Y-%m-%d})"
    return None, "ทั้งหมด (all time)"


def render(user: dict, rows, since, label: str, prev=None) -> dict:
    totals, per_model, fees, times = aggregate(rows, since)
    tz = config.local_tz()
    now = dt.datetime.now(tz)
    zone = now.strftime("%z")
    print("=" * 72)
    print(f"Cline usage • อัปเดต {now:%Y-%m-%d %H:%M:%S} (UTC{zone[:3]}:{zone[3:]})")
    print(f"บัญชี: {user.get('email', '?')} ({user.get('id', '?')})")
    if times:
        print(f"ช่วงข้อมูล: {times[0].astimezone(tz):%Y-%m-%d %H:%M} → {times[-1].astimezone(tz):%Y-%m-%d %H:%M}")
    print("=" * 72)

    requests = int(totals["requests"])
    hit = (totals["cached"] / totals["prompt"] * 100) if totals["prompt"] else 0.0
    print(f"\n[{label}]")
    extra = f"   (+{fees['count']} ค่าบริการอื่นที่ไม่ใช้โทเคน)" if fees["count"] else ""
    print(f"  requests            : {requests:,}{extra}")
    print(f"  input  (ใหม่)        : {int(totals['fresh']):,}")
    print(f"  input  (cache hit)  : {int(totals['cached']):,}   ({hit:.1f}% ของ input)")
    print(f"  output tokens       : {int(totals['completion']):,}")
    print(f"  ==> TOTAL TOKENS    : {int(totals['total']):,}")
    print(f"  ==> COST (USD)      : {usd_str(totals['usd'])}"
          f"   (≈ {int(round(totals['usd'] * config.CREDITS_PER_USD)):,} credits)")
    if requests:
        print(f"  เฉลี่ย / request     : {usd_str(totals['usd'] / requests)}")
    if fees["count"]:
        print(f"  ค่าบริการอื่นรวม       : {usd_str(fees['usd'])}  ({fees['count']} ครั้ง)")

    if prev and totals["requests"] >= prev["requests"]:
        print("\n[เพิ่มขึ้นตั้งแต่รอบก่อน]")
        print(f"  requests +{int(totals['requests'] - prev['requests']):,}   "
              f"tokens +{int(totals['total'] - prev['total']):,}   "
              f"cost +{usd_str(totals['usd'] - prev['usd'])}")

    if per_model:
        print("\n[แยกตามโมเดล]")
        print(f"  {'model':<28}{'provider':<12}{'req':>6}{'tokens':>15}{'cost':>12}")
        ordered = sorted(per_model.items(), key=lambda kv: (-kv[1]["usd"], -kv[1]["total"]))
        for (model, provider), b in ordered:
            print(f"  {model:<28}{provider:<12}{b['requests']:>6}{int(b['total']):>15,}{usd_str(b['usd']):>12}")
    return totals


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="cline-usage cli", description="รวมยอด usage ของ Cline")
    ap.add_argument("--watch", type=int, metavar="SEC", help="อัปเดตอัตโนมัติทุก N วินาที")
    ap.add_argument("--days", type=int, help="นับเฉพาะ N วันล่าสุด (รวมวันนี้)")
    ap.add_argument("--today", action="store_true", help="นับเฉพาะของวันนี้")
    ap.add_argument("--full", action="store_true", help="ดึงใหม่ทั้งหมด ไม่ใช้ cache")
    ap.add_argument("--offline", action="store_true", help="ไม่ยิง API ใช้ CSV ที่มีอยู่")
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        key = None if args.offline else api.load_key()
        me = store.load_me_cache()
        rows = store.load_cache()
        prev, loop = None, 0
        while True:
            if loop:
                print(f"\n(รอ {args.watch} วินาที — กด Ctrl+C เพื่อออก)", flush=True)
                time.sleep(args.watch)
            if args.offline:
                if not rows:
                    raise ClineError(f"ไม่มีข้อมูลใน {config.csv_path()} (ลองรันโดยไม่ใส่ --offline ก่อน)")
            else:
                def progress(page, new, _n, _first=(loop == 0)):
                    if not args.watch or _first:
                        print(f"  ...หน้า {page}: พบแถวใหม่สะสม {new}", flush=True)

                me, rows, added = api.sync(key, rows, full=(args.full and loop == 0), progress=progress)
                try:
                    store.save_csv(rows)
                except OSError as exc:  # เช่น เปิด CSV ค้างใน Excel
                    print(f"[เตือน] บันทึก CSV ไม่ได้ ({exc}) — ปิดไฟล์ที่เปิดค้างอยู่แล้วรันใหม่")
                print(f"  sync เสร็จ: +{added} แถวใหม่ (รวม {len(rows):,})")

            now = dt.datetime.now(config.local_tz())
            since, label = period_since(args, now)
            if args.watch:
                os.system("cls" if os.name == "nt" else "clear")
            totals = render(me, rows, since, label, prev=prev)
            print(f"\nข้อมูลเก็บที่: {config.csv_path()} ({len(rows):,} แถว)")
            prev = totals
            try:
                store.write_summary(me, rows)
            except OSError:
                pass
            loop += 1
            if not args.watch:
                break
    except ClineError as exc:
        print(f"\n[ERROR] {exc}\n", flush=True)
        return 1
    except KeyboardInterrupt:
        print("\nออกแล้ว 👋")
    return 0
