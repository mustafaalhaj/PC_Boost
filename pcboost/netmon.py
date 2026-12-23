"""Live Network Monitor (upload/download speed, active connections per process, Firewall blocker)."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import time

from . import processes, util

iphlpapi = ctypes.windll.iphlpapi

# Windows MIB_IFROW (for GetIfTable) - 64-bit safe fixed layout.
MAX_INTERFACE_NAME_LEN = 256
MAXLEN_PHYSADDR = 8
MAXLEN_IFDESCR = 256


class MIB_IFROW(ctypes.Structure):
    _fields_ = [
        ("wszName", wt.WCHAR * MAX_INTERFACE_NAME_LEN),
        ("dwIndex", wt.DWORD),
        ("dwType", wt.DWORD),
        ("dwMtu", wt.DWORD),
        ("dwSpeed", wt.DWORD),
        ("dwPhysAddrLen", wt.DWORD),
        ("bPhysAddr", ctypes.c_ubyte * MAXLEN_PHYSADDR),
        ("dwAdminStatus", wt.DWORD),
        ("dwOperStatus", wt.DWORD),
        ("dwLastChange", wt.DWORD),
        ("dwInOctets", wt.DWORD),
        ("dwInUcastPkts", wt.DWORD),
        ("dwInNUcastPkts", wt.DWORD),
        ("dwInDiscards", wt.DWORD),
        ("dwInErrors", wt.DWORD),
        ("dwInUnknownProtos", wt.DWORD),
        ("dwOutOctets", wt.DWORD),
        ("dwOutUcastPkts", wt.DWORD),
        ("dwOutNUcastPkts", wt.DWORD),
        ("dwOutDiscards", wt.DWORD),
        ("dwOutErrors", wt.DWORD),
        ("dwOutQLen", wt.DWORD),
        ("dwDescrLen", wt.DWORD),
        ("bDescr", ctypes.c_ubyte * MAXLEN_IFDESCR),
    ]


IF_TYPE_SOFTWARE_LOOPBACK = 24


def _net_totals() -> tuple[int, int]:
    """Return cumulative (bytes_in, bytes_out) across non-loopback active interfaces."""
    size = wt.DWORD(0)
    iphlpapi.GetIfTable(None, ctypes.byref(size), False)
    if size.value == 0:
        return 0, 0
    buf = (ctypes.c_ubyte * size.value)()
    if iphlpapi.GetIfTable(buf, ctypes.byref(size), False) != 0:
        return 0, 0
    count = ctypes.cast(buf, ctypes.POINTER(wt.DWORD)).contents.value
    base_addr = ctypes.addressof(buf) + ctypes.sizeof(wt.DWORD)
    rx = tx = 0
    row_sz = ctypes.sizeof(MIB_IFROW)
    for i in range(count):
        row = MIB_IFROW.from_address(base_addr + i * row_sz)
        if row.dwType == IF_TYPE_SOFTWARE_LOOPBACK:
            continue
        if row.dwOperStatus >= 4:  # Operational / Connected
            rx += int(row.dwInOctets)
            tx += int(row.dwOutOctets)
    return rx, tx


class NetSpeedMeter:
    """Zero-subprocess live network download/upload speed meter (bytes/sec)."""

    def __init__(self) -> None:
        self._rx, self._tx = _net_totals()
        self._t = time.monotonic()

    def sample(self) -> tuple[float, float]:
        """Returns (download_bytes_per_sec, upload_bytes_per_sec)."""
        now = time.monotonic()
        rx, tx = _net_totals()
        dt = max(0.05, now - self._t)
        drx = (rx - self._rx) if rx >= self._rx else 0
        dtx = (tx - self._tx) if tx >= self._tx else 0
        self._rx, self._tx, self._t = rx, tx, now
        return drx / dt, dtx / dt


# =========================================================================== Active Connections
_PS_CONNECTIONS = r"""
$procs = @{}
Get-Process -ErrorAction SilentlyContinue | ForEach-Object {
  $procs[$_.Id] = [pscustomobject]@{ name = $_.ProcessName; path = $_.Path; mem = [int64]$_.WorkingSet64 }
}
$conns = Get-NetTCPConnection -ErrorAction SilentlyContinue | Where-Object { $_.State -in @('Established','SynSent','TimeWait','CloseWait','Listen') }
$grouped = $conns | Group-Object OwningProcess
foreach ($g in $grouped) {
  $pidNum = [int]$g.Name
  $info = $procs[$pidNum]
  $est = @($g.Group | Where-Object { $_.State -eq 'Established' })
  $remotes = @($est | Select-Object -ExpandProperty RemoteAddress -Unique | Where-Object { $_ -and $_ -notin @('0.0.0.0','::','127.0.0.1','::1') } | Select-Object -First 4)
  $ports = @($est | Select-Object -ExpandProperty RemotePort -Unique | Select-Object -First 4)
  [pscustomobject]@{
    pid = $pidNum
    name = if($info){ $info.name } else { "PID $pidNum" }
    path = if($info -and $info.path){ $info.path } else { "" }
    established = $est.Count
    total = $g.Count
    remotes = ($remotes -join ', ')
    ports = ($ports -join ', ')
  }
}
"""


def active_connections() -> list[dict]:
    rows = util.ps_json(_PS_CONNECTIONS, timeout=45)
    out = []
    for r in rows:
        name = str(r.get("name") or "")
        out.append({
            "pid": int(r.get("pid") or 0),
            "name": name,
            "path": str(r.get("path") or ""),
            "established": int(r.get("established") or 0),
            "total": int(r.get("total") or 0),
            "remotes": str(r.get("remotes") or ""),
            "ports": str(r.get("ports") or ""),
            "protected": name.lower() in processes.PROTECTED or int(r.get("pid") or 0) in (0, 4, os.getpid()),
        })
    return sorted(out, key=lambda x: (x["established"], x["total"]), reverse=True)


# =========================================================================== Firewall Blocker
RULE_PREFIX = "PCBoost_Block_"


def _is_system_binary(path: str) -> bool:
    p = os.path.abspath(path).lower()
    return p.startswith("c:\\windows\\")


def block_program(exe_path: str, name: str = "") -> str:
    if not util.is_admin():
        raise PermissionError("حظر البرامج في الجدار الناري يحتاج تشغيل الأداة كمسؤول.")
    if not exe_path or not os.path.isfile(exe_path):
        raise ValueError("مسار الملف التنفيذي غير متوفر لهذه العملية.")
    if _is_system_binary(exe_path):
        raise PermissionError("محمي: لا يمكن حظر ملفات نظام Windows من هنا.")
    base = (name or os.path.splitext(os.path.basename(exe_path))[0]).replace('"', "")
    rule_out = f"{RULE_PREFIX}{base}_OUT"
    rule_in = f"{RULE_PREFIX}{base}_IN"
    r1 = util.run(["netsh.exe", "advfirewall", "firewall", "add", "rule",
                   f"name={rule_out}", "dir=out", "action=block", f"program={exe_path}", "enable=yes"])
    r2 = util.run(["netsh.exe", "advfirewall", "firewall", "add", "rule",
                   f"name={rule_in}", "dir=in", "action=block", f"program={exe_path}", "enable=yes"])
    if not (r1.ok or r2.ok):
        raise RuntimeError(r1.text or r2.text)
    util.info(f"تم حظر الاتصال بالإنترنت للبرنامج: {base} ({exe_path})")
    return base


def list_blocked() -> list[dict]:
    script = (
        f"Get-NetFirewallRule -DisplayName '{RULE_PREFIX}*' -ErrorAction SilentlyContinue | ForEach-Object {{ "
        "$af = $_ | Get-NetFirewallApplicationFilter -ErrorAction SilentlyContinue; "
        "[pscustomobject]@{ name=$_.DisplayName; dir=[string]$_.Direction; enabled=[string]$_.Enabled; "
        "program=if($af){$af.Program}else{''} } }"
    )
    return util.ps_json(script, timeout=30)


def unblock_rule(rule_name: str) -> None:
    if not util.is_admin():
        raise PermissionError("إزالة قواعد الجدار الناري تحتاج تشغيل الأداة كمسؤول.")
    r = util.run(["netsh.exe", "advfirewall", "firewall", "delete", "rule", f"name={rule_name}"])
    if not r.ok:
        raise RuntimeError(r.text)
    util.info(f"تم رفع الحظر (حذف القاعدة): {rule_name}")
