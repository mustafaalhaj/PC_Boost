"""Process inspection and control (heavy process detection, safe termination)."""
from __future__ import annotations

import os

from . import util

# Never offered for termination.
PROTECTED = {
    "system", "idle", "registry", "smss", "csrss", "wininit", "winlogon", "services", "lsass",
    "lsaiso", "svchost", "dwm", "fontdrvhost", "memory compression", "secure system", "explorer",
    "sihost", "ctfmon", "conhost", "runtimebroker", "searchhost", "startmenuexperiencehost",
    "shellexperiencehost", "textinputhost", "msmpeng", "nissrv", "securityhealthservice",
    "securityhealthsystray", "avastsvc", "avastui", "aswidsagent", "aswengsrv", "wudfhost",
    "audiodg", "spoolsv", "dllhost", "taskhostw", "smartscreen", "lsm", "python", "pythonw",
    "powershell", "pwsh", "py",
}

# Known heavy/background groups that are safe to close.
GROUPS = [
    {"key": "java", "title": "Java / Gradle / إضافات المحرر", "match": ("java", "javaw", "kotlin-daemon"),
     "note": "إغلاقها يوقف ميزات Java في المحرر وبناء Gradle حتى تعيد فتحها."},
    {"key": "torrent", "title": "uTorrent / BitTorrent", "match": ("utweb", "utorrent", "bittorrent", "qbittorrent"),
     "note": "يوقف التحميلات الجارية."},
    {"key": "onedrive", "title": "OneDrive", "match": ("onedrive", "onedrive.sync.service"),
     "note": "يوقف المزامنة حتى تعيد تشغيل OneDrive أو تعيد تشغيل الجهاز."},
    {"key": "steam", "title": "Steam", "match": ("steam", "steamwebhelper", "steamservice"),
     "note": "يغلق Steam."},
    {"key": "edgewebview", "title": "Edge WebView2", "match": ("msedgewebview2",),
     "note": "تستخدمه برامج كثيرة لعرض واجهاتها؛ إغلاقه قد يغلق تلك الواجهات."},
    {"key": "android", "title": "Android Studio / المحاكي", "match": ("studio64", "qemu-system-x86_64", "emulator", "adb"),
     "note": "احفظ عملك قبل الإغلاق."},
]

_PS_SNAPSHOT = r"""
$n=[Environment]::ProcessorCount
$a=@{}; Get-Process | ForEach-Object { if($_.CPU){ $a[$_.Id]=$_.CPU } }
Start-Sleep -Milliseconds %SLEEP%
$cim=@{}; try { Get-CimInstance Win32_Process -Property ProcessId,CommandLine -ErrorAction Stop | ForEach-Object { $cim[[int]$_.ProcessId]=$_.CommandLine } } catch {}
Get-Process | ForEach-Object {
  $c=0; if($_.CPU -and $a.ContainsKey($_.Id)){ $c=[math]::Round((($_.CPU-$a[$_.Id])/(%SLEEP%/1000)/$n)*100,1) }
  $cl=$cim[[int]$_.Id]; if($cl -and $cl.Length -gt 400){ $cl=$cl.Substring(0,400) }
  [pscustomobject]@{ id=$_.Id; name=$_.ProcessName; mem=[int64]$_.WorkingSet64; cpu=$c; path=$_.Path; cmd=$cl }
}
"""


def snapshot(sample: bool = True) -> list[dict]:
    script = _PS_SNAPSHOT.replace("%SLEEP%", "1000" if sample else "50")
    rows = util.ps_json(script, timeout=90)
    out = []
    for r in rows:
        name = r.get("name") or ""
        out.append({
            "id": int(r.get("id") or 0),
            "name": name,
            "mem": int(r.get("mem") or 0),
            "cpu": float(r.get("cpu") or 0),
            "path": r.get("path") or "",
            "cmd": r.get("cmd") or "",
            "kind": describe(name, r.get("cmd") or ""),
            "protected": name.lower() in PROTECTED or int(r.get("id") or 0) in (0, 4, os.getpid()),
        })
    return out


def describe(name: str, cmd: str) -> str:
    n, c = name.lower(), (cmd or "").lower()
    if n in ("java", "javaw"):
        if "gradledaemon" in c or "gradle-launcher" in c:
            return "خادم Gradle (بناء مشاريع Android/Java)"
        if "kotlin" in c and "daemon" in c:
            return "خادم Kotlin"
        if "jdt.ls" in c or "redhat.java" in c or "org.eclipse.equinox" in c:
            return "خادم لغة Java (إضافة المحرر)"
        if "android studio" in c:
            return "Java من Android Studio"
        return "Java"
    for g in GROUPS:
        if n in g["match"]:
            return g["title"]
    return ""


def group_heavy(procs: list[dict]) -> list[dict]:
    out = []
    for g in GROUPS:
        members = [p for p in procs if p["name"].lower() in g["match"]]
        if members:
            out.append({
                "key": g["key"],
                "title": g["title"],
                "note": g["note"],
                "count": len(members),
                "mem": sum(p["mem"] for p in members),
                "cpu": round(sum(p["cpu"] for p in members), 1),
                "ids": [p["id"] for p in members],
            })
    return sorted(out, key=lambda g: g["mem"], reverse=True)


def kill(pids: list[int], tree: bool = False) -> tuple[int, list[str]]:
    """Terminate processes. Returns (killed_count, errors)."""
    killed, errors = 0, []
    for pid in pids:
        if pid in (0, 4, os.getpid()):
            continue
        args = ["taskkill", "/PID", str(pid), "/F"] + (["/T"] if tree else [])
        r = util.run(args)
        if r.ok:
            killed += 1
        else:
            errors.append(f"PID {pid}: {r.text.strip()}")
    util.info(f"تم إغلاق {killed} عملية." + (f" فشل {len(errors)}." if errors else ""))
    return killed, errors


def stop_gradle_daemons(procs: list[dict] | None = None) -> int:
    procs = procs if procs is not None else snapshot(sample=False)
    pids = [p["id"] for p in procs if p["kind"].startswith("خادم Gradle") or p["kind"] == "خادم Kotlin"]
    if not pids:
        util.info("لا توجد خوادم Gradle تعمل.")
        return 0
    n, _ = kill(pids)
    return n


def onedrive_shutdown() -> bool:
    exe = _onedrive_exe()
    if not exe:
        util.warn("لم أجد OneDrive.exe.")
        return False
    util.run([exe, "/shutdown"], timeout=30)
    util.info("تم إيقاف OneDrive مؤقتاً. شغّله مجدداً من زر «تشغيل OneDrive» أو بعد إعادة التشغيل.")
    return True


def onedrive_start() -> bool:
    exe = _onedrive_exe()
    if not exe:
        return False
    # Launch through Explorer so OneDrive runs with the normal (non-elevated) user token.
    util.run(["explorer.exe", exe], timeout=15)
    util.info("تم تشغيل OneDrive.")
    return True


def _onedrive_exe() -> str:
    cands = [
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\OneDrive\OneDrive.exe"),
        r"C:\Program Files\Microsoft OneDrive\OneDrive.exe",
        r"C:\Program Files (x86)\Microsoft OneDrive\OneDrive.exe",
    ]
    for c in cands:
        if os.path.isfile(c):
            return c
    return ""
