"""System maintenance (SFC/DISM), SSD health & TRIM, and network optimization (DNS/Ping/TCP)."""
from __future__ import annotations

import re

from . import util

# =========================================================================== system repair
def dism_check_health() -> tuple[bool, str]:
    if not util.is_admin():
        raise PermissionError("يحتاج تشغيل الأداة كمسؤول.")
    util.info("جاري فحص صحة صورة النظام (DISM CheckHealth)...")
    r = util.run(["dism.exe", "/Online", "/Cleanup-Image", "/CheckHealth"], timeout=180)
    util.info("انتهى DISM CheckHealth.")
    return r.ok, r.text


def dism_restore_health() -> tuple[bool, str]:
    if not util.is_admin():
        raise PermissionError("يحتاج تشغيل الأداة كمسؤول.")
    util.info("جاري إصلاح صورة النظام (DISM RestoreHealth) — قد يستغرق عدة دقائق...")
    r = util.run(["dism.exe", "/Online", "/Cleanup-Image", "/RestoreHealth"], timeout=1200)
    util.info("انتهى DISM RestoreHealth.")
    return r.ok, r.text


def dism_component_cleanup() -> tuple[bool, str]:
    if not util.is_admin():
        raise PermissionError("يحتاج تشغيل الأداة كمسؤول.")
    util.info("جاري تنظيف مخزن مكونات Windows (WinSxS Cleanup)...")
    r = util.run(["dism.exe", "/Online", "/Cleanup-Image", "/StartComponentCleanup"], timeout=900)
    util.info("انتهى تنظيف مكونات Windows.")
    return r.ok, r.text


def sfc_scan() -> tuple[bool, str]:
    if not util.is_admin():
        raise PermissionError("يحتاج تشغيل الأداة كمسؤول.")
    util.info("جاري فحص وإصلاح ملفات النظام (sfc /scannow) — قد يستغرق عدة دقائق...")
    # sfc outputs UTF-16-LE on Windows.
    r = util.run(["sfc.exe", "/scannow"], timeout=1200, encoding="utf-16-le")
    txt = r.text.replace("\x00", "")
    util.info("انتهى فحص SFC.")
    return r.ok, txt


# =========================================================================== disks & SSD TRIM
def disk_health() -> list[dict]:
    script = r"""
Get-PhysicalDisk -ErrorAction SilentlyContinue | ForEach-Object {
  $rel = $null
  try { $rel = $_ | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
  [pscustomobject]@{
    name = $_.FriendlyName
    media = [string]$_.MediaType
    bus = [string]$_.BusType
    health = [string]$_.HealthStatus
    size = [int64]$_.Size
    temp = if($rel -and $rel.Temperature){ [int]$rel.Temperature } else { $null }
    wear = if($rel -and $null -ne $rel.Wear){ [int]$rel.Wear } else { $null }
    read_err = if($rel -and $null -ne $rel.ReadErrorsTotal){ [int64]$rel.ReadErrorsTotal } else { $null }
    hours = if($rel -and $null -ne $rel.PowerOnHours){ [int64]$rel.PowerOnHours } else { $null }
  }
}
"""
    return util.ps_json(script, timeout=60)


def ssd_volumes() -> list[str]:
    """Return drive letters (e.g. ['C', 'D']) backed by SSDs."""
    script = r"""
$ssds = @(Get-PhysicalDisk -ErrorAction SilentlyContinue | Where-Object { $_.MediaType -eq 'SSD' } | ForEach-Object { [string]$_.DeviceId })
Get-Partition -ErrorAction SilentlyContinue | Where-Object { $_.DriveLetter -and ($ssds -contains [string]$_.DiskNumber) } |
  Select-Object @{n='letter';e={[string]$_.DriveLetter}}
"""
    rows = util.ps_json(script, timeout=45)
    return sorted({r["letter"].upper() for r in rows if r.get("letter")})


def run_trim_all_ssds() -> tuple[bool, str]:
    if not util.is_admin():
        raise PermissionError("تشغيل TRIM للـ SSD يحتاج صلاحيات المسؤول.")
    letters = ssd_volumes()
    if not letters:
        return False, "لم يتم العثور على أقسام SSD لتشغيل TRIM عليها."
    lines = []
    for lt in letters:
        util.info(f"جاري تشغيل TRIM للقرص {lt}:\\ ...")
        r = util.run_ps(f"Optimize-Volume -DriveLetter '{lt}' -ReTrim -Verbose 4>&1 | Out-String", timeout=300)
        lines.append(f"=== {lt}:\\ ===\n" + (r.text or "تم بنجاح."))
    util.info(f"اكتمل TRIM للأقراص: {', '.join(letters)}.")
    return True, "\n\n".join(lines)


# =========================================================================== network
DNS_PRESETS = [
    ("cloudflare", "Cloudflare (الأسرع والأكثر خصوصية)", ["1.1.1.1", "1.0.0.1"]),
    ("google", "Google DNS (سريع ومستقر)", ["8.8.8.8", "8.8.4.4"]),
    ("quad9", "Quad9 (حماية من المواقع الضارة)", ["9.9.9.9", "149.112.112.112"]),
    ("adguard", "AdGuard DNS (يحجب الإعلانات)", ["94.140.14.14", "94.140.15.15"]),
    ("dhcp", "تلقائي من الراوتر (DHCP الافتراضي)", []),
]


def active_adapters() -> list[dict]:
    script = r"""
Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } | ForEach-Object {
  $dns = (Get-DnsClientServerAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue).ServerAddresses
  [pscustomobject]@{
    index = [int]$_.ifIndex
    name = $_.Name
    desc = $_.InterfaceDescription
    speed = $_.LinkSpeed
    dns = @($dns)
  }
}
"""
    return util.ps_json(script, timeout=45)


def ping_dns() -> list[dict]:
    """Quick latency benchmark for common DNS servers."""
    targets = [
        ("Cloudflare", "1.1.1.1"),
        ("Google", "8.8.8.8"),
        ("Quad9", "9.9.9.9"),
        ("AdGuard", "94.140.14.14"),
    ]
    out = []
    for name, ip in targets:
        r = util.run(["ping.exe", "-n", "2", "-w", "1500", ip], timeout=10)
        times = [int(m) for m in re.findall(r"(?:time|الوقت)[=<](\d+)\s*ms", r.out, re.I)]
        if not times:
            times = [int(m) for m in re.findall(r"[=<](\d+)\s*ms", r.out, re.I)]
        avg = round(sum(times) / len(times)) if times else None
        out.append({"name": name, "ip": ip, "ms": avg})
    return sorted(out, key=lambda x: x["ms"] if x["ms"] is not None else 9999)


def set_dns(if_index: int, servers: list[str]) -> str:
    if not util.is_admin():
        raise PermissionError("تغيير DNS يحتاج تشغيل الأداة كمسؤول.")
    if servers:
        arr = ",".join(f"'{s}'" for s in servers)
        r = util.run_ps(f"Set-DnsClientServerAddress -InterfaceIndex {if_index} -ServerAddresses @({arr}) -ErrorAction Stop")
        label = ", ".join(servers)
    else:
        r = util.run_ps(f"Set-DnsClientServerAddress -InterfaceIndex {if_index} -ResetServerAddresses -ErrorAction Stop")
        label = "تلقائي (DHCP)"
    if not r.ok:
        raise RuntimeError(r.text)
    util.run(["ipconfig.exe", "/flushdns"])
    util.info(f"تم ضبط DNS على: {label}")
    return label


def flush_dns() -> str:
    r = util.run(["ipconfig.exe", "/flushdns"])
    util.info("تم مسح ذاكرة DNS المؤقتة.")
    return r.text


def optimize_tcp() -> str:
    if not util.is_admin():
        raise PermissionError("تحسين TCP يحتاج تشغيل الأداة كمسؤول.")
    cmds = [
        ["netsh.exe", "int", "tcp", "set", "global", "autotuninglevel=normal"],
        ["netsh.exe", "int", "tcp", "set", "global", "rss=enabled"],
        ["netsh.exe", "int", "tcp", "set", "global", "ecncapability=disabled"],
    ]
    out = []
    for c in cmds:
        r = util.run(c)
        out.append(" ".join(c[3:]) + " -> " + ("OK" if r.ok else r.text))
    util.info("تم تحسين إعدادات TCP/IP.")
    return "\n".join(out)


def reset_network() -> str:
    if not util.is_admin():
        raise PermissionError("إعادة ضبط الشبكة تحتاج تشغيل الأداة كمسؤول.")
    out = []
    for c in (
        ["ipconfig.exe", "/flushdns"],
        ["netsh.exe", "winsock", "reset"],
        ["netsh.exe", "int", "ip", "reset"],
    ):
        r = util.run(c)
        out.append(" ".join(c) + ":\n" + r.text)
    util.info("تمت إعادة ضبط Winsock وTCP/IP. أعد تشغيل الجهاز لتفعيل التغيير بالكامل.")
    return "\n\n".join(out)
