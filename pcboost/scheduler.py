"""Weekly Automated Maintenance Scheduler via Windows Task Scheduler (Temp/Cache cleanup + SSD TRIM)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from . import cleaner, maintenance, util

TASK_NAME = r"\PCBoost_WeeklyMaintenance"

DAYS = [
    ("FRI", "الجمعة"),
    ("SAT", "السبت"),
    ("SUN", "الأحد"),
    ("MON", "الاثنين"),
    ("TUE", "الثلاثاء"),
    ("WED", "الأربعاء"),
    ("THU", "الخميس"),
]


def _task_command() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --auto-maint'
    pyw = Path(sys.executable).with_name("pythonw.exe")
    exe = str(pyw) if pyw.is_file() else sys.executable
    script = str((util.APP_DIR / "main.py").resolve())
    return f'"{exe}" "{script}" --auto-maint'


def get_status() -> dict:
    rows = util.ps_json(
        "$t = Get-ScheduledTask -TaskName 'PCBoost_WeeklyMaintenance' -ErrorAction SilentlyContinue; "
        "if ($t) { $i = $t | Get-ScheduledTaskInfo -ErrorAction SilentlyContinue; "
        "[pscustomobject]@{ exists=$true; state=[string]$t.State; "
        "next=if($i -and $i.NextRunTime){$i.NextRunTime.ToString('yyyy-MM-dd HH:mm')}else{'—'}; "
        "last=if($i -and $i.LastRunTime -and $i.LastRunTime.Year -gt 2000){$i.LastRunTime.ToString('yyyy-MM-dd HH:mm')}else{'لم تعمل بعد'} } } "
        "else { [pscustomobject]@{ exists=$false; state='غير مفعّلة'; next='—'; last='—' } }"
    )
    if rows:
        return rows[0]
    return {"exists": False, "state": "غير مفعّلة", "next": "—", "last": "—"}


def enable_schedule(day_code: str = "FRI", time_hhmm: str = "03:00") -> str:
    if not util.is_admin():
        raise PermissionError("تفعيل جدول الصيانة التلقائية يحتاج تشغيل الأداة كمسؤول.")
    cmd = _task_command()
    r = util.run([
        "schtasks.exe", "/Create", "/F",
        "/TN", TASK_NAME,
        "/SC", "WEEKLY",
        "/D", day_code,
        "/ST", time_hhmm,
        "/RL", "HIGHEST",
        "/TR", cmd,
    ])
    if not r.ok:
        raise RuntimeError(r.text or "فشل إنشاء مهمة الجدولة.")
    util.info(f"تم تفعيل الصيانة الأسبوعية التلقائية ({day_code} الساعة {time_hhmm}).")
    return f"تمت جدولة الصيانة التلقائية كل {day_code} الساعة {time_hhmm}."


def disable_schedule() -> None:
    if not util.is_admin():
        raise PermissionError("إلغاء جدول الصيانة يحتاج تشغيل الأداة كمسؤول.")
    r = util.run(["schtasks.exe", "/Delete", "/TN", TASK_NAME, "/F"])
    if not r.ok and "cannot find" not in r.text.lower() and "تعذر" not in r.text:
        raise RuntimeError(r.text)
    util.info("تم إيقاف وحذف جدول الصيانة الأسبوعية التلقائية.")


def run_auto_maintenance() -> dict:
    """Safe unattended maintenance: clean safe temp/cache targets + run SSD TRIM."""
    safe_ids = {"user_temp", "win_temp", "thumbs", "inet", "dumps", "logs", "gradle_logs"}
    freed = 0
    for t in cleaner.TARGETS:
        if t.id not in safe_ids:
            continue
        if t.admin and not util.is_admin():
            continue
        freed += cleaner.clean(t)[0]

    trimmed_ok = False
    if util.is_admin():
        try:
            trimmed_ok, _ = maintenance.run_trim_all_ssds()
        except Exception as e:  # noqa: BLE001
            util.warn(f"تخطي SSD TRIM: {e}")

    util.info(
        f"[الصيانة التلقائية] تم تحرير {util.fmt_size(freed)}"
        + (" + تشغيل SSD TRIM بنجاح." if trimmed_ok else ".")
    )
    return {"freed": freed, "trimmed": trimmed_ok}
