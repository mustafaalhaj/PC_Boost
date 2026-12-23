"""Junk cleaner: temp files, caches, crash dumps, update cache, recycle bin.

Safety rules:
  * Only the *contents* of known cache folders are removed, never the folder itself.
  * Symbolic links / junctions are never followed (only the link is skipped).
  * Files in use are skipped silently.
  * Temp folders only lose files older than a minimum age (default 24 h).
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import fnmatch
import glob
import os
import stat
import time
from dataclasses import dataclass, field

from . import util

E = os.path.expandvars
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


@dataclass
class Target:
    id: str
    title: str
    desc: str
    patterns: list[str]
    admin: bool = False
    min_age_hours: float = 0
    default: bool = True
    file_glob: str | None = None   # only files matching this name pattern
    special: str | None = None     # "recyclebin" | "delivery"
    services: list[str] = field(default_factory=list)  # stopped during cleaning, restarted after


def _browser(base: str) -> list[str]:
    subs = [r"Cache\Cache_Data", "Code Cache", "GPUCache", r"Service Worker\CacheStorage"]
    return [E(base) + "\\*\\" + s for s in subs] + [E(base) + "\\" + s for s in ("ShaderCache", "GrShaderCache")]


TARGETS: list[Target] = [
    Target("user_temp", "الملفات المؤقتة للمستخدم", "مجلد %TEMP% (الملفات الأقدم من يوم).",
           [E(r"%TEMP%")], min_age_hours=24),
    Target("win_temp", "ملفات Windows المؤقتة", r"C:\Windows\Temp (الأقدم من يوم).",
           [E(r"%SystemRoot%\Temp")], admin=True, min_age_hours=24),
    Target("wu_cache", "ملفات تحديثات Windows المحمّلة", "تحديثات مثبتة سابقاً، ويعيد Windows تحميل ما يحتاجه.",
           [E(r"%SystemRoot%\SoftwareDistribution\Download")], admin=True, services=["wuauserv", "bits"]),
    Target("delivery", "ذاكرة تحسين التسليم (Delivery Optimization)", "ملفات تحديثات تشاركها الأجهزة.",
           [], admin=True, special="delivery"),
    Target("thumbs", "ذاكرة الصور المصغرة", "يعيد Windows إنشاءها تلقائياً.",
           [E(r"%LOCALAPPDATA%\Microsoft\Windows\Explorer")], file_glob="thumbcache_*.db"),
    Target("inet", "ذاكرة الإنترنت المؤقتة (INetCache)", "ملفات مؤقتة لمكونات الويب في Windows.",
           [E(r"%LOCALAPPDATA%\Microsoft\Windows\INetCache")]),
    Target("edge", "ذاكرة Microsoft Edge المؤقتة", "لا يحذف كلمات المرور أو السجل أو الإشارات المرجعية.",
           _browser(r"%LOCALAPPDATA%\Microsoft\Edge\User Data")),
    Target("chrome", "ذاكرة Google Chrome المؤقتة", "لا يحذف كلمات المرور أو السجل أو الإشارات المرجعية.",
           _browser(r"%LOCALAPPDATA%\Google\Chrome\User Data")),
    Target("shader", "ذاكرة الظلال (DirectX / NVIDIA / AMD)", "يعيد نظام الرسوميات بناءها عند الحاجة.",
           [E(r"%LOCALAPPDATA%\D3DSCache"), E(r"%LOCALAPPDATA%\NVIDIA\DXCache"), E(r"%LOCALAPPDATA%\NVIDIA\GLCache"),
            E(r"%LOCALAPPDATA%\AMD\DxCache"), E(r"%LOCALAPPDATA%\AMD\GLCache")]),
    Target("dumps", "ملفات الأعطال وتقارير الأخطاء", "تقارير الأعطال القديمة (Crash Dumps / WER).",
           [E(r"%LOCALAPPDATA%\CrashDumps"), E(r"%SystemRoot%\Minidump"),
            E(r"%PROGRAMDATA%\Microsoft\Windows\WER\ReportArchive"), E(r"%PROGRAMDATA%\Microsoft\Windows\WER\ReportQueue"),
            E(r"%LOCALAPPDATA%\Microsoft\Windows\WER\ReportArchive")], admin=True),
    Target("logs", "سجلات Windows القديمة", "سجلات CBS/DISM الأقدم من أسبوع.",
           [E(r"%SystemRoot%\Logs\CBS"), E(r"%SystemRoot%\Logs\DISM")], admin=True, min_age_hours=24 * 7,
           file_glob="*.log"),
    Target("gradle_logs", "سجلات Gradle", "ملفات سجل خوادم Gradle (لا يحذف ذاكرة المكتبات).",
           [os.path.expanduser(r"~\.gradle\daemon")], file_glob="*.out.log"),
    Target("recycle", "سلة المحذوفات", "يفرغ سلة المحذوفات على كل الأقراص نهائياً.",
           [], special="recyclebin", default=False),
]


# --------------------------------------------------------------------------- recycle bin
class SHQUERYRBINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("i64Size", ctypes.c_longlong), ("i64NumItems", ctypes.c_longlong)]


def _recycle_info() -> tuple[int, int]:
    info = SHQUERYRBINFO()
    info.cbSize = ctypes.sizeof(SHQUERYRBINFO)
    if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info)) != 0:
        return 0, 0
    return int(info.i64Size), int(info.i64NumItems)


def _empty_recycle() -> None:
    # SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
    ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x1 | 0x2 | 0x4)


# --------------------------------------------------------------------------- walking
def _roots(t: Target) -> list[str]:
    out = []
    for pat in t.patterns:
        matches = glob.glob(pat) if any(ch in pat for ch in "*?[") else [pat]
        out.extend(m for m in matches if os.path.isdir(m) and not _is_reparse(m))
    return out


def _is_reparse(path: str) -> bool:
    try:
        return bool(os.lstat(path).st_file_attributes & REPARSE)
    except OSError:
        return True


def _iter_files(root: str, t: Target, cutoff: float):
    """Yield (path, size) for eligible files under root without following links."""
    stack = [root]
    while stack:
        d = stack.pop()
        try:
            it = os.scandir(d)
        except OSError:
            continue
        with it:
            for e in it:
                try:
                    st = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                if st.st_file_attributes & REPARSE:
                    continue
                if e.is_dir(follow_symlinks=False):
                    if t.file_glob is None:
                        stack.append(e.path)
                    continue
                if t.file_glob and not fnmatch.fnmatch(e.name.lower(), t.file_glob.lower()):
                    continue
                if cutoff and st.st_mtime > cutoff:
                    continue
                yield e.path, st.st_size


def _remove_empty_dirs(root: str) -> None:
    for d, dirs, files in os.walk(root, topdown=False, followlinks=False):
        if d == root:
            continue
        if _is_reparse(d):
            continue
        try:
            os.rmdir(d)
        except OSError:
            pass


# --------------------------------------------------------------------------- public API
def scan(t: Target, stop=lambda: False) -> tuple[int, int]:
    """Return (bytes, files) that would be removed."""
    if t.special == "recyclebin":
        return _recycle_info()
    if t.special == "delivery":
        r = util.ps_json("Get-DeliveryOptimizationStatus -ErrorAction SilentlyContinue | "
                         "Where-Object { $_.Status -eq 'Caching' } | "
                         "Measure-Object TotalBytesDownloaded -Sum | "
                         "Select-Object @{n='s';e={[int64]$_.Sum}},Count")
        if r:
            return int(r[0].get("s") or 0), int(r[0].get("Count") or 0)
        return 0, 0
    cutoff = time.time() - t.min_age_hours * 3600 if t.min_age_hours else 0
    size = count = 0
    for root in _roots(t):
        for _p, s in _iter_files(root, t, cutoff):
            size += s
            count += 1
            if stop():
                return size, count
    return size, count


def clean(t: Target, stop=lambda: False) -> tuple[int, int, int]:
    """Delete eligible files. Returns (freed_bytes, deleted, skipped)."""
    if t.admin and not util.is_admin():
        util.warn(f"تخطي «{t.title}»: يحتاج صلاحيات المسؤول.")
        return 0, 0, 0
    if t.special == "recyclebin":
        size, n = _recycle_info()
        _empty_recycle()
        util.info(f"تم تفريغ سلة المحذوفات ({util.fmt_size(size)}).")
        return size, n, 0
    if t.special == "delivery":
        size, n = scan(t)
        util.run_ps("Delete-DeliveryOptimizationCache -Force -ErrorAction SilentlyContinue")
        util.info(f"تم مسح ذاكرة تحسين التسليم ({util.fmt_size(size)}).")
        return size, n, 0

    stopped = []
    for svc in t.services:
        r = util.run(["net", "stop", svc, "/y"], timeout=90)
        if r.ok:
            stopped.append(svc)

    cutoff = time.time() - t.min_age_hours * 3600 if t.min_age_hours else 0
    freed = deleted = skipped = 0
    try:
        for root in _roots(t):
            for p, s in list(_iter_files(root, t, cutoff)):
                if stop():
                    break
                try:
                    os.chmod(p, stat.S_IWRITE)
                except OSError:
                    pass
                try:
                    os.remove(p)
                    freed += s
                    deleted += 1
                except OSError:
                    skipped += 1
            if t.file_glob is None:
                _remove_empty_dirs(root)
    finally:
        for svc in stopped:
            util.run(["net", "start", svc], timeout=90)

    util.info(f"تنظيف «{t.title}»: تم تحرير {util.fmt_size(freed)} ({deleted} ملف"
              + (f"، تم تخطي {skipped} ملف قيد الاستخدام" if skipped else "") + ").")
    return freed, deleted, skipped
