"""System analysis: memory, CPU, disks, uptime, OneDrive and recommendations."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import shutil
import string
import time

from . import util

kernel32 = ctypes.windll.kernel32


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wt.DWORD),
        ("dwMemoryLoad", wt.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def memory() -> dict:
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {
        "total": m.ullTotalPhys,
        "avail": m.ullAvailPhys,
        "used": m.ullTotalPhys - m.ullAvailPhys,
        "percent": m.dwMemoryLoad,
        "commit_total": m.ullTotalPageFile,
        "commit_avail": m.ullAvailPageFile,
    }


class _FT(ctypes.Structure):
    _fields_ = [("lo", wt.DWORD), ("hi", wt.DWORD)]

    def val(self) -> int:
        return (self.hi << 32) | self.lo


def _sys_times():
    idle, kern, user = _FT(), _FT(), _FT()
    kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user))
    return idle.val(), kern.val(), user.val()


class CpuMeter:
    """Call percent() periodically; returns CPU usage since previous call."""

    def __init__(self) -> None:
        self._prev = _sys_times()

    def percent(self) -> float:
        cur = _sys_times()
        di, dk, du = (c - p for c, p in zip(cur, self._prev))
        self._prev = cur
        total = dk + du  # kernel time includes idle
        if total <= 0:
            return 0.0
        return max(0.0, min(100.0, (total - di) * 100.0 / total))


def cpu_name() -> str:
    ok, v, _ = util.reg_read(r"HKLM\HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
    return (v or "").strip() if ok else "—"


def os_name() -> str:
    key = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion"
    _, prod, _ = util.reg_read(key, "ProductName")
    _, build, _ = util.reg_read(key, "CurrentBuildNumber")
    _, disp, _ = util.reg_read(key, "DisplayVersion")
    prod = prod or "Windows"
    try:
        if int(build) >= 22000:
            prod = prod.replace("Windows 10", "Windows 11")
    except (TypeError, ValueError):
        pass
    return f"{prod} {disp or ''} (build {build})".replace("  ", " ")


def uptime_seconds() -> int:
    return int(kernel32.GetTickCount64() // 1000)


def fmt_uptime(sec: int) -> str:
    d, rem = divmod(sec, 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    parts = []
    if d:
        parts.append(f"{d} يوم")
    if h:
        parts.append(f"{h} ساعة")
    parts.append(f"{m} دقيقة")
    return " و ".join(parts)


DRIVE_FIXED = 3


def disks() -> list[dict]:
    out = []
    mask = kernel32.GetLogicalDrives()
    for i, letter in enumerate(string.ascii_uppercase):
        if not mask & (1 << i):
            continue
        root = f"{letter}:\\"
        if kernel32.GetDriveTypeW(root) != DRIVE_FIXED:
            continue
        try:
            u = shutil.disk_usage(root)
        except OSError:
            continue
        name_buf = ctypes.create_unicode_buffer(261)
        fs_buf = ctypes.create_unicode_buffer(261)
        kernel32.GetVolumeInformationW(root, name_buf, 261, None, None, None, fs_buf, 261)
        out.append({
            "root": root,
            "label": name_buf.value,
            "fs": fs_buf.value,
            "total": u.total,
            "free": u.free,
            "used": u.used,
            "percent": (u.used * 100.0 / u.total) if u.total else 0,
        })
    return out


def physical_disks() -> list[dict]:
    return util.ps_json(
        "Get-PhysicalDisk | Select-Object FriendlyName,MediaType,BusType,HealthStatus,"
        "@{n='Size';e={[int64]$_.Size}}"
    )


def desktop_path() -> str:
    from ctypes import windll, create_unicode_buffer

    buf = create_unicode_buffer(260)
    windll.shell32.SHGetFolderPathW(None, 0x0010, None, 0, buf)  # CSIDL_DESKTOPDIRECTORY
    return buf.value


def onedrive_folders() -> list[str]:
    """Known folders that live inside OneDrive (Desktop/Documents/Pictures)."""
    key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
    names = {"Desktop": "سطح المكتب", "Personal": "المستندات", "My Pictures": "الصور"}
    out = []
    for reg_name, ar in names.items():
        ok, v, _ = util.reg_read(key, reg_name)
        if ok and v and "onedrive" in os.path.expandvars(v).lower():
            out.append(ar)
    return out


def active_power_plan() -> tuple[str, str]:
    r = util.run(["powercfg", "/getactivescheme"])
    import re

    m = re.search(r"([0-9a-fA-F-]{36})\s*\((.*)\)", r.out)
    return (m.group(1).lower(), m.group(2)) if m else ("", "")


def temp_size_quick(limit_seconds: float = 0.8) -> int:
    """Approximate size of %TEMP% (stops after a time limit)."""
    total = 0
    start = time.time()
    for root, _dirs, files in os.walk(os.environ.get("TEMP", "")):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
        if time.time() - start > limit_seconds:
            break
    return total


# --------------------------------------------------------------------------- recommendations
def analyze() -> dict:
    """Full snapshot + human-readable recommendations (Arabic)."""
    from . import processes, startup

    mem = memory()
    dsk = disks()
    procs = processes.snapshot(sample=False)
    plan_guid, plan_name = active_power_plan()
    od = onedrive_folders()
    st = startup.list_items()
    tmp = temp_size_quick()

    recs: list[tuple[str, str]] = []  # (severity, text)  severity: high/med/low/ok

    free_pct = 100 - mem["percent"]
    if free_pct < 10:
        recs.append(("high", f"الذاكرة شبه ممتلئة: المتاح {util.fmt_size(mem['avail'])} فقط من "
                             f"{util.fmt_size(mem['total'])}. أغلق البرامج الثقيلة من تبويب «العمليات»."))
    elif free_pct < 25:
        recs.append(("med", f"الذاكرة مرتفعة الاستخدام ({mem['percent']}%)."))

    groups = processes.group_heavy(procs)
    for g in groups:
        if g["key"] == "java" and g["count"] >= 4:
            recs.append(("high", f"{g['count']} عمليات java تستهلك {util.fmt_size(g['mem'])}. "
                                 "غالبها من إضافة Java في المحرر وخوادم Gradle؛ أغلق المشاريع غير المستخدمة أو أوقف Gradle."))
        elif g["key"] == "torrent":
            recs.append(("med", "برنامج التورنت يعمل في الخلفية ويستهلك القرص والإنترنت. أوقفه أثناء النسخ أو الألعاب."))

    for d in dsk:
        free_pct_d = 100 - d["percent"]
        if free_pct_d < 5:
            recs.append(("high", f"القرص {d['root']} ممتلئ تقريباً (المتبقي {util.fmt_size(d['free'])}). "
                                 "القرص الممتلئ يبطئ القراءة والكتابة."))
        elif free_pct_d < 12:
            recs.append(("med", f"المساحة الحرة على {d['root']} قليلة ({util.fmt_size(d['free'])})."))

    if od:
        recs.append(("med", "المجلدات التالية داخل OneDrive وتُزامن مع كل نسخ: " + "، ".join(od) +
                            ". أوقف المزامنة مؤقتاً عند نسخ ملفات كبيرة."))

    if plan_guid in ("381b4222-f694-41f0-9685-ff5bb260df2e", "a1841308-3541-4fab-bc81-f71556f20b4a"):
        recs.append(("low", f"خطة الطاقة الحالية «{plan_name}». خطة الأداء العالي أسرع على الحاسوب المكتبي (تبويب «الأداء»)."))

    if tmp > 1024 ** 3:
        recs.append(("med", f"الملفات المؤقتة كبيرة (حوالي {util.fmt_size(tmp)} أو أكثر). نظّفها من تبويب «التنظيف»."))

    enabled_startup = [s for s in st if s["enabled"]]
    if len(enabled_startup) >= 5:
        recs.append(("low", f"{len(enabled_startup)} برامج تعمل مع بدء التشغيل. عطّل غير الضروري منها من تبويب «بدء التشغيل»."))

    up = uptime_seconds()
    if up > 7 * 86400:
        recs.append(("low", f"الجهاز يعمل منذ {fmt_uptime(up)} بدون إعادة تشغيل. إعادة التشغيل تحرر الذاكرة."))

    if not recs:
        recs.append(("ok", "لا توجد مشاكل واضحة. النظام في حالة جيدة."))

    return {
        "memory": mem,
        "disks": dsk,
        "power_plan": plan_name,
        "onedrive": od,
        "temp_size": tmp,
        "startup_count": len(enabled_startup),
        "groups": groups,
        "top": sorted(procs, key=lambda p: p["mem"], reverse=True)[:10],
        "recommendations": recs,
    }
