"""PC Health Score (0-100) and real Disk / CPU Benchmark with Before-vs-After history."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

from . import backup, settings, sysinfo, util

HIST_FILE = util.DATA_DIR / "benchmarks.json"


# =========================================================================== Health Score (0-100)
def health_score(analysis: dict | None = None) -> dict:
    """Compute a transparent 0-100 PC Health Score across 5 real factors (20 pts each)."""
    a = analysis or sysinfo.analyze()
    mem = a["memory"]
    disks = a["disks"]
    tmp = a.get("temp_size", 0)
    st_cnt = a.get("startup_count", 0)
    plan = (a.get("power_plan") or "").lower()
    up_days = sysinfo.uptime_seconds() / 86400.0
    applied_n = len(backup.load_journal())

    # 1. RAM (20 pts)
    ram_free_pct = max(0, 100 - mem["percent"])
    ram_pts = min(20, int(ram_free_pct * 0.65)) if ram_free_pct < 32 else 20
    ram_note = settings.bi(
        f"{mem['percent']}% مستخدم ({util.fmt_size(mem['avail'])} متاح)",
        f"{mem['percent']}% used ({util.fmt_size(mem['avail'])} free)",
        f"{mem['percent']}% utilisé ({util.fmt_size(mem['avail'])} libre)",
    )

    # 2. Disks (20 pts)
    worst_disk = max((d["percent"] for d in disks), default=0)
    full_count = sum(1 for d in disks if d["percent"] >= 92)
    disk_pts = 20 if worst_disk < 80 else 15 if worst_disk < 90 else max(4, 12 - full_count * 4)
    disk_note = settings.bi(
        f"أعلى امتلاء {worst_disk:.0f}%" + (f" ({full_count} قرص ممتلئ)" if full_count else ""),
        f"Peak usage {worst_disk:.0f}%" + (f" ({full_count} full)" if full_count else ""),
        f"Max utilisé {worst_disk:.0f}%" + (f" ({full_count} plein)" if full_count else ""),
    )

    # 3. Temp / Junk (20 pts)
    tmp_gb = tmp / (1024 ** 3)
    tmp_pts = 20 if tmp_gb < 0.3 else 16 if tmp_gb < 1.0 else 10 if tmp_gb < 2.5 else 5
    tmp_note = settings.bi(
        f"~{util.fmt_size(tmp)} ملفات مؤقتة",
        f"~{util.fmt_size(tmp)} temp files",
        f"~{util.fmt_size(tmp)} fichiers temp",
    )

    # 4. Startup & Power (20 pts)
    st_pts = 12 if st_cnt <= 3 else 9 if st_cnt <= 6 else 5
    pwr_pts = 8 if any(w in plan for w in ("high", "ultimate", "عالي", "فائق")) else 4
    boot_pts = st_pts + pwr_pts
    plan_disp = settings.tx_plan(a.get("power_plan"))
    boot_note = settings.bi(
        f"{st_cnt} برامج بدء تشغيل • الخطة: {plan_disp}",
        f"{st_cnt} startup apps • Plan: {plan_disp}",
        f"{st_cnt} apps démarrage • Plan : {plan_disp}",
    )

    # 5. Optimization & Freshness (20 pts)
    up_pts = 10 if up_days < 2 else 7 if up_days < 5 else 4
    tw_pts = min(10, 4 + applied_n)
    opt_pts = up_pts + tw_pts
    opt_note = settings.bi(
        f"{applied_n} تعديل مطبّق • التشغيل منذ {up_days:.1f} يوم",
        f"{applied_n} tweaks applied • Up {up_days:.1f}d",
        f"{applied_n} réglages • Actif {up_days:.1f}j",
    )

    score = max(0, min(100, ram_pts + disk_pts + tmp_pts + boot_pts + opt_pts))
    if score >= 85:
        grade, color = "ممتاز", "#4fd1a5"
    elif score >= 70:
        grade, color = "جيد جداً", "#56b6f7"
    elif score >= 50:
        grade, color = "متوسط — يحتاج تحسين", "#e9b44c"
    else:
        grade, color = "ضعيف — يحتاج تسريع", "#ea687c"

    return {
        "score": score,
        "grade": grade,
        "color": color,
        "breakdown": [
            (settings.bi("الذاكرة (RAM)", "Memory (RAM)", "Mémoire (RAM)"), ram_pts, 20, ram_note),
            ("مساحة الأقراص", disk_pts, 20, disk_note),
            ("نظافة الملفات المؤقتة", tmp_pts, 20, tmp_note),
            ("بدء التشغيل والطاقة", boot_pts, 20, boot_note),
            ("التحسين واستقرار النظام", opt_pts, 20, opt_note),
        ],
    }


# =========================================================================== History
def load_history() -> list[dict]:
    try:
        with open(HIST_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def _append_history(entry: dict) -> None:
    hist = load_history()
    hist.insert(0, entry)
    hist = hist[:30]
    tmp = HIST_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=2)
    os.replace(tmp, HIST_FILE)


# =========================================================================== Real Disk & CPU Benchmark
def run_benchmark(drive_root: str = "C:\\", size_mb: int = 128, label: str = "") -> dict:
    """Measure real sequential disk write/read, small-file copy speed, and CPU throughput."""
    drive_root = drive_root.rstrip("\\") + "\\"
    base_dir = os.path.join(drive_root, "PCBoost_Bench_Tmp")
    # Fall back to user temp if root is not writable (e.g. non-admin on C:\)
    try:
        os.makedirs(base_dir, exist_ok=True)
    except OSError:
        base_dir = tempfile.mkdtemp(prefix="pcboost_bench_")

    seq_file = os.path.join(base_dir, "seq_test.bin")
    small_dir = os.path.join(base_dir, "small_files")
    chunk = os.urandom(1024 * 1024)  # 1 MB non-compressible random block

    try:
        # 1. Sequential Write (with flush + fsync for real disk commit)
        t0 = time.perf_counter()
        with open(seq_file, "wb", buffering=0) as f:
            for _ in range(size_mb):
                f.write(chunk)
            f.flush()
            os.fsync(f.fileno())
        t_write = max(0.001, time.perf_counter() - t0)
        write_mbs = round(size_mb / t_write, 1)

        # 2. Sequential Read
        t0 = time.perf_counter()
        with open(seq_file, "rb", buffering=0) as f:
            while f.read(1024 * 1024):
                pass
        t_read = max(0.001, time.perf_counter() - t0)
        read_mbs = round(size_mb / t_read, 1)

        # 3. Small files test (300 x 8 KB create + read + delete — reflects folder copy speed!)
        os.makedirs(small_dir, exist_ok=True)
        small_data = chunk[:8192]
        n_small = 300
        t0 = time.perf_counter()
        for i in range(n_small):
            p = os.path.join(small_dir, f"f_{i}.tmp")
            with open(p, "wb") as f:
                f.write(small_data)
        for i in range(n_small):
            p = os.path.join(small_dir, f"f_{i}.tmp")
            with open(p, "rb") as f:
                f.read()
            os.remove(p)
        t_small = max(0.001, time.perf_counter() - t0)
        small_fps = round(n_small / t_small, 1)

        # 4. CPU multi-core SHA-256 throughput score
        payload = chunk[:256 * 1024]

        def _cpu_work(_):
            h = payload
            for _i in range(45):
                h = hashlib.sha256(h).digest() + payload[32:]
            return h[:8]

        workers = max(1, min(os.cpu_count() or 4, 16))
        t0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(_cpu_work, range(workers * 2)))
        t_cpu = max(0.001, time.perf_counter() - t0)
        cpu_score = int(round((workers * 2 * 45 * 256) / (t_cpu * 1024)))  # MB/s equivalent
    finally:
        for p in (seq_file,):
            try:
                if os.path.exists(p):
                    os.remove(p)
            except OSError:
                pass
        try:
            if os.path.isdir(small_dir):
                for fn in os.listdir(small_dir):
                    os.remove(os.path.join(small_dir, fn))
                os.rmdir(small_dir)
            if os.path.isdir(base_dir):
                os.rmdir(base_dir)
        except OSError:
            pass

    entry = {
        "at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "drive": drive_root,
        "label": label or (
            settings.bi("بعد التحسين", "After Boost", "Après boost")
            if backup.load_journal()
            else settings.bi("قبل التحسين", "Before Boost", "Avant boost")
        ),
        "write_mbs": write_mbs,
        "read_mbs": read_mbs,
        "small_fps": small_fps,
        "cpu_score": cpu_score,
        "ram_pct": sysinfo.memory()["percent"],
    }
    _append_history(entry)
    util.info(
        f"اختبار السرعة ({drive_root}): كتابة {write_mbs} MB/s • قراءة {read_mbs} MB/s • "
        f"ملفات صغيرة {small_fps}/ث • معالج {cpu_score}"
    )
    return entry
