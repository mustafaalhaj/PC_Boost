"""RAM optimization (working set trimming & standby flush) and live PDH disk telemetry."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os

from . import sysinfo, util

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

kernel32.GetCurrentProcess.restype = wt.HANDLE
kernel32.CloseHandle.argtypes = [wt.HANDLE]
kernel32.CloseHandle.restype = wt.BOOL
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.OpenProcess.restype = wt.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.QueryFullProcessImageNameW.restype = wt.BOOL
psapi.EmptyWorkingSet.argtypes = [wt.HANDLE]
psapi.EmptyWorkingSet.restype = wt.BOOL

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_SET_QUOTA = 0x0100
TOKEN_ADJUST_PRIVILEGES = 0x0020
TOKEN_QUERY = 0x0008
SE_PRIVILEGE_ENABLED = 0x00000002

# Never trim critical kernel / security / audio processes.
SKIP_TRIM = {
    "system", "idle", "registry", "smss", "csrss", "wininit", "winlogon", "services",
    "lsass", "lsaiso", "dwm", "memory compression", "secure system", "audiodg",
    "msmpeng", "nissrv", "avastsvc",
}


class LUID(ctypes.Structure):
    _fields_ = [("LowPart", wt.DWORD), ("HighPart", wt.LONG)]


class LUID_AND_ATTRIBUTES(ctypes.Structure):
    _fields_ = [("Luid", LUID), ("Attributes", wt.DWORD)]


class TOKEN_PRIVILEGES(ctypes.Structure):
    _fields_ = [("PrivilegeCount", wt.DWORD), ("Privileges", LUID_AND_ATTRIBUTES * 1)]


def _enable_privilege(name: str) -> bool:
    advapi32.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    advapi32.OpenProcessToken.restype = wt.BOOL
    advapi32.LookupPrivilegeValueW.argtypes = [wt.LPCWSTR, wt.LPCWSTR, ctypes.POINTER(LUID)]
    advapi32.LookupPrivilegeValueW.restype = wt.BOOL
    advapi32.AdjustTokenPrivileges.argtypes = [wt.HANDLE, wt.BOOL, ctypes.POINTER(TOKEN_PRIVILEGES), wt.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    advapi32.AdjustTokenPrivileges.restype = wt.BOOL

    token = wt.HANDLE()
    if not advapi32.OpenProcessToken(kernel32.GetCurrentProcess(),
                                     TOKEN_ADJUST_PRIVILEGES | TOKEN_QUERY, ctypes.byref(token)):
        return False
    try:
        luid = LUID()
        if not advapi32.LookupPrivilegeValueW(None, name, ctypes.byref(luid)):
            return False
        tp = TOKEN_PRIVILEGES()
        tp.PrivilegeCount = 1
        tp.Privileges[0].Luid = luid
        tp.Privileges[0].Attributes = SE_PRIVILEGE_ENABLED
        ctypes.set_last_error(0)
        return bool(advapi32.AdjustTokenPrivileges(token, False, ctypes.byref(tp), 0, None, None) and ctypes.get_last_error() == 0)
    finally:
        kernel32.CloseHandle(token)


def _flush_standby_list() -> bool:
    """Ask Windows to flush Modified Page List & purge Standby Memory List (requires Administrator)."""
    if not util.is_admin():
        return False
    util.enable_admin_privileges()
    _enable_privilege("SeProfileSingleProcessPrivilege")
    _enable_privilege("SeIncreaseQuotaPrivilege")
    try:
        ntdll = ctypes.windll.ntdll
        ok = False
        # SystemMemoryListInformation = 80; 3 = MemoryFlushModifiedList, 4 = MemoryPurgeStandbyList
        for op in (3, 4):
            cmd = ctypes.c_int(op)
            if ntdll.NtSetSystemInformation(80, ctypes.byref(cmd), ctypes.sizeof(cmd)) == 0:
                ok = True
        return ok
    except Exception:
        return False


def _enum_pids() -> list[int]:
    size = 2048
    while True:
        arr = (wt.DWORD * size)()
        needed = wt.DWORD()
        if not psapi.EnumProcesses(ctypes.byref(arr), ctypes.sizeof(arr), ctypes.byref(needed)):
            return []
        count = needed.value // ctypes.sizeof(wt.DWORD)
        if count < size:
            return [int(arr[i]) for i in range(count)]
        size *= 2


def _proc_basename(handle) -> str:
    buf = ctypes.create_unicode_buffer(260)
    n = wt.DWORD(260)
    if kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(n)):
        return os.path.splitext(os.path.basename(buf.value))[0].lower()
    return ""


def clean_ram(flush_standby: bool = True, exclude_names: set[str] | None = None) -> dict:
    """Trim excess working sets of accessible user processes (and optionally purge standby list).

    Safe: Windows only pages out unused pages and reloads anything needed transparently.
    """
    before = sysinfo.memory()
    my_pid = os.getpid()
    skip = SKIP_TRIM | {n.lower() for n in exclude_names} if exclude_names else SKIP_TRIM
    trimmed = 0
    _enable_privilege("SeDebugPrivilege")

    for pid in _enum_pids():
        if pid in (0, 4, my_pid):
            continue
        h = kernel32.OpenProcess(PROCESS_SET_QUOTA | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            continue
        try:
            name = _proc_basename(h)
            if name in skip:
                continue
            if psapi.EmptyWorkingSet(h):
                trimmed += 1
        finally:
            kernel32.CloseHandle(h)

    standby_ok = _flush_standby_list() if flush_standby else False
    after = sysinfo.memory()
    freed = max(0, after["avail"] - before["avail"])
    util.info(
        f"تحرير الذاكرة: تم ضغط {trimmed} عملية"
        + (" وتفريغ Standby List" if standby_ok else "")
        + f" — تم تحرير {util.fmt_size(freed)} (المتاح الآن {util.fmt_size(after['avail'])})."
    )
    return {
        "before_avail": before["avail"],
        "after_avail": after["avail"],
        "freed": freed,
        "trimmed": trimmed,
        "standby_flushed": standby_ok,
        "after_percent": after["percent"],
    }


# --------------------------------------------------------------------------- live disk meter (PDH)
class _PDH_FMT_VALUE(ctypes.Structure):
    _fields_ = [("CStatus", wt.DWORD), ("doubleValue", ctypes.c_double)]


PDH_FMT_DOUBLE = 0x00000200


class DiskMeter:
    """Fast, zero-subprocess live disk activity (%) and throughput (bytes/sec) via PDH.

    Uses PdhAddEnglishCounterW so it works on Arabic/localized Windows builds.
    """

    def __init__(self) -> None:
        self._query = wt.HANDLE()
        self._c_pct = wt.HANDLE()
        self._c_bps = wt.HANDLE()
        self._ok = False
        try:
            self._pdh = ctypes.windll.pdh
            if self._pdh.PdhOpenQueryW(None, 0, ctypes.byref(self._query)) != 0:
                return
            r1 = self._pdh.PdhAddEnglishCounterW(
                self._query, r"\PhysicalDisk(_Total)\% Disk Time", 0, ctypes.byref(self._c_pct)
            )
            r2 = self._pdh.PdhAddEnglishCounterW(
                self._query, r"\PhysicalDisk(_Total)\Disk Bytes/sec", 0, ctypes.byref(self._c_bps)
            )
            if r1 == 0 and r2 == 0:
                self._pdh.PdhCollectQueryData(self._query)
                self._ok = True
        except Exception:
            self._ok = False

    def sample(self) -> tuple[float, float]:
        """Returns (disk_busy_percent, bytes_per_sec)."""
        if not self._ok:
            return 0.0, 0.0
        try:
            if self._pdh.PdhCollectQueryData(self._query) != 0:
                return 0.0, 0.0
            v_pct, v_bps = _PDH_FMT_VALUE(), _PDH_FMT_VALUE()
            pct = 0.0
            bps = 0.0
            if self._pdh.PdhGetFormattedCounterValue(self._c_pct, PDH_FMT_DOUBLE, None, ctypes.byref(v_pct)) == 0:
                pct = max(0.0, min(100.0, v_pct.doubleValue))
            if self._pdh.PdhGetFormattedCounterValue(self._c_bps, PDH_FMT_DOUBLE, None, ctypes.byref(v_bps)) == 0:
                bps = max(0.0, v_bps.doubleValue)
            return pct, bps
        except Exception:
            return 0.0, 0.0

    def close(self) -> None:
        if self._ok:
            try:
                self._pdh.PdhCloseQuery(self._query)
            except Exception:
                pass
            self._ok = False
