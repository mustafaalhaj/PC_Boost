"""App Focus Mode: dedicate CPU, I/O, RAM, and power-plan resources to a chosen running app."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import datetime as dt
import json
import os
from pathlib import Path

from . import backup, processes, ram, settings, sysinfo, tweaks, util

STATE_FILE = util.DATA_DIR / "focus_state.json"
WATCHLIST_FILE = util.DATA_DIR / "focus_watchlist.json"

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32
psapi = ctypes.windll.psapi
ntdll = ctypes.windll.ntdll

# Access rights
PROCESS_SET_INFORMATION = 0x0200
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_VM_READ = 0x0010

# Priority classes
IDLE_PRIORITY_CLASS = 0x00000040
BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
NORMAL_PRIORITY_CLASS = 0x00000020
ABOVE_NORMAL_PRIORITY_CLASS = 0x00008000
HIGH_PRIORITY_CLASS = 0x00000080
REALTIME_PRIORITY_CLASS = 0x00000100

PRIORITY_MAP = {
    "above_normal": (ABOVE_NORMAL_PRIORITY_CLASS, "فوق العادي"),
    "high": (HIGH_PRIORITY_CLASS, "عالي (موصى به)"),
    "realtime": (REALTIME_PRIORITY_CLASS, "الوقت الحقيقي (للمحترفين)"),
}

PRIORITY_NAMES = {
    IDLE_PRIORITY_CLASS: "منخفض جداً",
    BELOW_NORMAL_PRIORITY_CLASS: "أقل من العادي",
    NORMAL_PRIORITY_CLASS: "عادي",
    ABOVE_NORMAL_PRIORITY_CLASS: "فوق العادي",
    HIGH_PRIORITY_CLASS: "عالي",
    REALTIME_PRIORITY_CLASS: "الوقت الحقيقي",
}


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD),
        ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class _POWER_THROTTLING_STATE(ctypes.Structure):
    _fields_ = [
        ("Version", wt.ULONG),
        ("ControlMask", wt.ULONG),
        ("StateMask", wt.ULONG),
    ]


class _MEMORY_PRIORITY_INFORMATION(ctypes.Structure):
    _fields_ = [("MemoryPriority", wt.ULONG)]


# --------------------------------------------------------------------------- state persistence
def active_focus() -> dict | None:
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) and d.get("app_name") else None
    except (OSError, ValueError):
        return None


def _save_state(state: dict | None) -> None:
    if state is None:
        try:
            os.remove(STATE_FILE)
        except OSError:
            pass
        return
    tmp = STATE_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_FILE)


# --------------------------------------------------------------------------- fast Win32 inspection
def _visible_windows_by_pid() -> dict[int, str]:
    """Return {pid: window_title} for top-level visible windows."""
    titles: dict[int, str] = {}
    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def _cb(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if not title:
            return True
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value and pid.value not in titles:
            titles[int(pid.value)] = title
        return True

    user32.EnumWindows(WNDENUMPROC(_cb), 0)
    return titles


def _proc_info(pid: int) -> dict | None:
    h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ, False, pid)
    if not h:
        h = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(260)
        n = wt.DWORD(260)
        path = buf.value if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
        if not path:
            return None
        name = os.path.splitext(os.path.basename(path))[0]

        mem = 0
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(pmc)
        if psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            mem = int(pmc.WorkingSetSize)

        prio = int(kernel32.GetPriorityClass(h) or NORMAL_PRIORITY_CLASS)

        c_t, e_t, k_t, u_t = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
        cpu_sec = 0.0
        if kernel32.GetProcessTimes(h, ctypes.byref(c_t), ctypes.byref(e_t), ctypes.byref(k_t), ctypes.byref(u_t)):
            k = (k_t.dwHighDateTime << 32) | k_t.dwLowDateTime
            u = (u_t.dwHighDateTime << 32) | u_t.dwLowDateTime
            cpu_sec = (k + u) / 1e7

        return {
            "pid": pid,
            "name": name,
            "path": path,
            "mem": mem,
            "priority": prio,
            "cpu_sec": cpu_sec,
        }
    finally:
        kernel32.CloseHandle(h)


def list_running_apps(only_windowed: bool = False) -> list[dict]:
    """Group running user applications by executable name (fast Win32 snapshot)."""
    win_titles = _visible_windows_by_pid()
    my_pid = os.getpid()
    groups: dict[str, dict] = {}

    for pid in ram._enum_pids():
        if pid in (0, 4, my_pid):
            continue
        info = _proc_info(pid)
        if not info:
            continue
        low = info["name"].lower()
        if low in processes.PROTECTED:
            continue
        title = win_titles.get(pid, "")
        if low not in groups:
            groups[low] = {
                "name": info["name"],
                "key": low,
                "title": title,
                "has_window": bool(title),
                "pids": [pid],
                "count": 1,
                "mem": info["mem"],
                "path": info["path"],
                "priority": info["priority"],
                "priority_label": PRIORITY_NAMES.get(info["priority"], "عادي"),
            }
        else:
            g = groups[low]
            g["pids"].append(pid)
            g["count"] += 1
            g["mem"] += info["mem"]
            if title and not g["title"]:
                g["title"] = title
                g["has_window"] = True

    apps = list(groups.values())
    if only_windowed:
        apps = [a for a in apps if a["has_window"]]
    # Sort: windowed apps first, then by memory usage descending
    apps.sort(key=lambda a: (a["has_window"], a["mem"]), reverse=True)
    return apps


def app_live_stats(app_name: str) -> dict:
    """Fast live stats for a focused app (all matching PIDs)."""
    target = app_name.lower()
    pids: list[int] = []
    mem = 0
    cpu_sec = 0.0
    prio_label = "—"
    for pid in ram._enum_pids():
        if pid in (0, 4):
            continue
        info = _proc_info(pid)
        if info and info["name"].lower() == target:
            pids.append(pid)
            mem += info["mem"]
            cpu_sec += info["cpu_sec"]
            prio_label = PRIORITY_NAMES.get(info["priority"], prio_label)
    return {
        "running": len(pids) > 0,
        "pids": pids,
        "count": len(pids),
        "mem": mem,
        "cpu_sec": cpu_sec,
        "priority_label": prio_label,
    }


# --------------------------------------------------------------------------- Win32 boost primitives
def _set_priority(pid: int, prio_class: int) -> int | None:
    """Set process priority class; returns previous priority class or None on failure."""
    h = kernel32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return None
    try:
        prev = int(kernel32.GetPriorityClass(h) or 0)
        if prev == prio_class:
            return prev
        if kernel32.SetPriorityClass(h, prio_class):
            return prev or NORMAL_PRIORITY_CLASS
        return None
    finally:
        kernel32.CloseHandle(h)


def _set_timer_resolution(enable: bool) -> bool:
    """Set Windows system timer resolution to 0.5ms (5000 * 100ns) for lower latency."""
    try:
        cur = wt.ULONG()
        # NtSetTimerResolution(DesiredResolution=5000 (0.5ms), SetResolution=True/False, CurrentResolution)
        status = ntdll.NtSetTimerResolution(5000, wt.BOOL(1 if enable else 0), ctypes.byref(cur))
        return status == 0
    except Exception:
        return False


def _set_io_and_power(pid: int, boost: bool) -> None:
    """Boost or reset I/O priority, memory priority, priority boost, and power throttling (EcoQoS)."""
    h = kernel32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return
    try:
        # Ensure dynamic priority boost is enabled for target (bDisablePriorityBoost = False)
        kernel32.SetProcessPriorityBoost(h, wt.BOOL(0))

        # 1. Disable/restore EcoQoS power throttling (ProcessPowerThrottling = 4)
        if hasattr(kernel32, "SetProcessInformation"):
            pts = _POWER_THROTTLING_STATE()
            pts.Version = 1
            if boost:
                pts.ControlMask = 0x1  # PROCESS_POWER_THROTTLING_EXECUTION_SPEED
                pts.StateMask = 0x0    # 0 = disable throttling (force P-cores / max clock)
            else:
                pts.ControlMask = 0x0  # return control to OS
                pts.StateMask = 0x0
            kernel32.SetProcessInformation(h, 4, ctypes.byref(pts), ctypes.sizeof(pts))

            # 2. Memory priority (ProcessMemoryPriority = 0): 5=normal/high
            mpi = _MEMORY_PRIORITY_INFORMATION()
            mpi.MemoryPriority = 5
            kernel32.SetProcessInformation(h, 0, ctypes.byref(mpi), ctypes.sizeof(mpi))

        # 3. I/O Priority via NtSetInformationProcess(ProcessIoPriority=33)
        # 3 = High, 2 = Normal, 1 = Low
        io_prio = ctypes.c_int(3 if boost else 2)
        rc = ntdll.NtSetInformationProcess(h, 33, ctypes.byref(io_prio), ctypes.sizeof(io_prio))
        if rc != 0 and boost:
            io_prio = ctypes.c_int(2)
            ntdll.NtSetInformationProcess(h, 33, ctypes.byref(io_prio), ctypes.sizeof(io_prio))
    except Exception:
        pass
    finally:
        kernel32.CloseHandle(h)


def _set_bg_throttle(pid: int, enable: bool) -> None:
    """Push background processes to E-cores (EcoQoS ON), Low I/O, and Very Low Memory priority."""
    h = kernel32.OpenProcess(PROCESS_SET_INFORMATION | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return
    try:
        kernel32.SetProcessPriorityBoost(h, wt.BOOL(1 if enable else 0))
        if hasattr(kernel32, "SetProcessInformation"):
            pts = _POWER_THROTTLING_STATE()
            pts.Version = 1
            if enable:
                pts.ControlMask = 0x1  # PROCESS_POWER_THROTTLING_EXECUTION_SPEED
                pts.StateMask = 0x1    # 1 = enable EcoQoS (move to E-cores / save P-cores)
            else:
                pts.ControlMask = 0x0
                pts.StateMask = 0x0
            kernel32.SetProcessInformation(h, 4, ctypes.byref(pts), ctypes.sizeof(pts))

            mpi = _MEMORY_PRIORITY_INFORMATION()
            mpi.MemoryPriority = 1 if enable else 5  # 1 = Very Low, 5 = Normal
            kernel32.SetProcessInformation(h, 0, ctypes.byref(mpi), ctypes.sizeof(mpi))

        io_prio = ctypes.c_int(1 if enable else 2)  # 1 = Low, 2 = Normal
        ntdll.NtSetInformationProcess(h, 33, ctypes.byref(io_prio), ctypes.sizeof(io_prio))
    except Exception:
        pass
    finally:
        kernel32.CloseHandle(h)


# --------------------------------------------------------------------------- Activate / Maintain / Stop
def activate_focus(
    app_name: str,
    display_title: str = "",
    priority_key: str = "high",
    io_boost: bool = True,
    throttle_bg: bool = True,
    trim_bg_ram: bool = True,
    power_plan: bool = True,
    pause_distractors: bool = True,
) -> dict:
    """Focus system resources onto all processes of `app_name`."""
    if active_focus():
        stop_focus()

    ram._enable_privilege("SeDebugPrivilege")
    ram._enable_privilege("SeIncreaseBasePriorityPrivilege")

    prio_class, prio_label = PRIORITY_MAP.get(priority_key, PRIORITY_MAP["high"])
    if prio_class == REALTIME_PRIORITY_CLASS and not util.is_admin():
        prio_class, prio_label = PRIORITY_MAP["high"]

    target_low = app_name.lower()
    my_pid = os.getpid()

    # 1. Pause background distractors first (so we don't bother throttling processes we're closing)
    paused_onedrive = False
    killed_distractors = 0
    if pause_distractors:
        snap = processes.snapshot(sample=False)
        if target_low != "onedrive" and any(p["name"].lower() == "onedrive" for p in snap):
            if processes.onedrive_shutdown():
                paused_onedrive = True
        if target_low not in ("utweb", "utorrent", "bittorrent", "qbittorrent"):
            torrents = [p["id"] for p in snap if p["name"].lower() in ("utweb", "utorrent", "bittorrent", "qbittorrent")]
            if torrents:
                n, _ = processes.kill(torrents)
                killed_distractors += n
        if target_low not in ("java", "javaw", "kotlin-daemon"):
            killed_distractors += processes.stop_gradle_daemons(snap)

    # 2. Boost target PIDs & throttle background PIDs
    target_prev: dict[str, int] = {}
    bg_prev: dict[str, int] = {}
    boosted_count = 0
    throttled_count = 0

    for pid in ram._enum_pids():
        if pid in (0, 4, my_pid):
            continue
        info = _proc_info(pid)
        if not info:
            continue
        low = info["name"].lower()
        if low == target_low:
            prev = _set_priority(pid, prio_class)
            if prev is not None:
                target_prev[str(pid)] = prev
                boosted_count += 1
            if io_boost:
                _set_io_and_power(pid, boost=True)
        elif throttle_bg and low not in processes.PROTECTED and low not in ram.SKIP_TRIM:
            # Don't downgrade processes that are already Idle or Below Normal
            if info["priority"] in (NORMAL_PRIORITY_CLASS, ABOVE_NORMAL_PRIORITY_CLASS, HIGH_PRIORITY_CLASS):
                prev = _set_priority(pid, BELOW_NORMAL_PRIORITY_CLASS)
                if prev is not None:
                    bg_prev[str(pid)] = prev
                    throttled_count += 1
                _set_bg_throttle(pid, enable=True)

    if boosted_count == 0:
        # Revert any background throttling we just did if target wasn't found
        for pid_s, prev in bg_prev.items():
            _set_priority(int(pid_s), prev)
        raise RuntimeError(f"لم يتم العثور على عمليات نشطة للتطبيق «{app_name}» أو تعذّر الوصول إليها.")

    # 3. Trim RAM of all other processes (excluding target app!)
    ram_freed = 0
    if trim_bg_ram:
        res = ram.clean_ram(flush_standby=True, exclude_names={target_low})
        ram_freed = res["freed"]

    # 4. High / Ultimate Performance power plan
    prev_plan_guid = ""
    applied_power_tweak = False
    if power_plan:
        prev_guid, _ = sysinfo.active_power_plan()
        prev_plan_guid = prev_guid
        if util.is_admin():
            journal = backup.load_journal()
            if "power_plan" not in journal:
                try:
                    tweaks.apply(tweaks.TWEAKS_BY_ID["power_plan"], export=False)
                    applied_power_tweak = True
                except Exception as e:  # noqa: BLE001
                    util.warn(f"تعذّر تفعيل خطة الطاقة: {e}")
        else:
            # Non-admin can still switch to an existing High Performance scheme if present
            listing = util.run(["powercfg", "/list"]).out
            for line in listing.splitlines():
                if "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c" in line.lower():
                    util.run(["powercfg", "/setactive", "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"])
                    break

    # 5. 0.5ms High-Resolution Timer + Pause Windows Update/BITS during focus
    timer_set = _set_timer_resolution(True)
    stopped_svcs: list[str] = []
    if pause_distractors and util.is_admin():
        for svc in ("wuauserv", "BITS"):
            q = util.run(["sc.exe", "query", svc])
            if "RUNNING" in q.out.upper():
                r = util.run(["net.exe", "stop", svc, "/y"], timeout=20)
                if r.ok:
                    stopped_svcs.append(svc)

    state = {
        "app_name": app_name,
        "display_title": display_title or app_name,
        "activated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "priority_key": priority_key,
        "priority_class": prio_class,
        "priority_label": prio_label,
        "io_boost": io_boost,
        "throttle_bg": throttle_bg,
        "target_prev": target_prev,
        "bg_prev": bg_prev,
        "boosted_count": boosted_count,
        "throttled_count": throttled_count,
        "ram_freed": ram_freed,
        "killed_distractors": killed_distractors,
        "paused_onedrive": paused_onedrive,
        "stopped_services": stopped_svcs,
        "timer_05ms": timer_set,
        "prev_plan_guid": prev_plan_guid,
        "applied_power_tweak": applied_power_tweak,
    }
    _save_state(state)
    util.info(
        f"تم تفعيل تركيز الطاقة على «{state['display_title']}»: "
        f"رفع أولوية {boosted_count} عملية إلى {prio_label}، "
        f"تخفيف {throttled_count} عملية خلفية، تحرير {util.fmt_size(ram_freed)} RAM."
    )
    return state


def maintain_focus() -> dict | None:
    """Boost any newly spawned worker/child processes of the focused app. Returns updated state or None."""
    st = active_focus()
    if not st:
        return None
    target_low = st["app_name"].lower()
    prio_class = int(st.get("priority_class", HIGH_PRIORITY_CLASS))
    io_boost = bool(st.get("io_boost", True))
    target_prev = st.setdefault("target_prev", {})
    added = 0

    for pid in ram._enum_pids():
        if pid in (0, 4) or str(pid) in target_prev:
            continue
        info = _proc_info(pid)
        if info and info["name"].lower() == target_low:
            prev = _set_priority(pid, prio_class)
            if prev is not None:
                target_prev[str(pid)] = prev
                added += 1
            if io_boost:
                _set_io_and_power(pid, boost=True)

    if added:
        st["boosted_count"] = len(target_prev)
        _save_state(st)
        util.info(f"تم تلقائياً توسيع تركيز الطاقة إلى {added} عملية جديدة تابعة لـ «{st['display_title']}».")
    return st


def stop_focus() -> dict:
    """Restore all modified processes, power plan, and OneDrive."""
    st = active_focus()
    if not st:
        raise LookupError("لا يوجد تركيز نشط حالياً.")

    restored_target = 0
    for pid_s, prev in st.get("target_prev", {}).items():
        pid = int(pid_s)
        if _set_priority(pid, int(prev)) is not None:
            restored_target += 1
        if st.get("io_boost"):
            _set_io_and_power(pid, boost=False)

    restored_bg = 0
    for pid_s, prev in st.get("bg_prev", {}).items():
        pid = int(pid_s)
        if _set_priority(pid, int(prev)) is not None:
            restored_bg += 1
        _set_bg_throttle(pid, enable=False)

    if st.get("timer_05ms"):
        _set_timer_resolution(False)

    for svc in st.get("stopped_services", []):
        util.run(["net.exe", "start", svc], timeout=20)

    if st.get("applied_power_tweak") and "power_plan" in backup.load_journal():
        try:
            tweaks.undo("power_plan")
        except Exception as e:  # noqa: BLE001
            util.warn(f"تعذّر إرجاع خطة الطاقة: {e}")
    elif st.get("prev_plan_guid"):
        util.run(["powercfg", "/setactive", st["prev_plan_guid"]])

    if st.get("paused_onedrive"):
        processes.onedrive_start()

    title = st.get("display_title", st.get("app_name", ""))
    _save_state(None)
    util.info(f"تم إيقاف تركيز الطاقة عن «{title}» واستعادة أولوية {restored_target + restored_bg} عملية.")
    return {
        "title": title,
        "restored_target": restored_target,
        "restored_bg": restored_bg,
    }


# --------------------------------------------------------------------------- Auto-Focus Watchlist
def _norm_app_name(name: str) -> str:
    n = name.strip()
    if n.lower().endswith(".exe"):
        n = n[:-4]
    return n


def load_watchlist() -> dict:
    try:
        with open(WATCHLIST_FILE, encoding="utf-8") as f:
            d = json.load(f)
            if isinstance(d, dict):
                return {
                    "enabled": bool(d.get("enabled", True)),
                    "apps": [str(a) for a in (d.get("apps") or []) if str(a).strip()],
                }
    except (OSError, ValueError):
        pass
    return {"enabled": True, "apps": []}


def save_watchlist(data: dict) -> None:
    tmp = WATCHLIST_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, WATCHLIST_FILE)


def add_to_watchlist(app_name: str) -> dict:
    clean = _norm_app_name(app_name)
    if not clean:
        return load_watchlist()
    wl = load_watchlist()
    if not any(a.lower() == clean.lower() for a in wl["apps"]):
        wl["apps"].append(clean)
        save_watchlist(wl)
        util.info(f"تمت إضافة «{clean}» إلى مفضلة التركيز التلقائي.")
    return wl


def remove_from_watchlist(app_name: str) -> dict:
    clean = _norm_app_name(app_name).lower()
    wl = load_watchlist()
    wl["apps"] = [a for a in wl["apps"] if a.lower() != clean]
    save_watchlist(wl)
    util.info(f"تمت إزالة «{app_name}» من مفضلة التركيز التلقائي.")
    return wl


def set_watchlist_enabled(enabled: bool) -> dict:
    wl = load_watchlist()
    wl["enabled"] = bool(enabled)
    save_watchlist(wl)
    return wl


# --------------------------------------------------------------------------- Windows Auto-Start & First-Run Setup
_RUN_KEY = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_NAME = "PCBoost"
_TASK_NAME = "PCBoost_AutoStart"
SETUP_DONE_FILE = util.DATA_DIR / ".setup_done"
AUTOSTART_OPTOUT_FILE = util.DATA_DIR / ".autostart_disabled"


def _computer_name() -> str:
    return (os.environ.get("COMPUTERNAME") or "PC").strip().upper()


def _read_lines(path) -> list[str]:
    try:
        return [ln.strip() for ln in Path(path).read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
    except OSError:
        return []


def _is_opted_out() -> bool:
    me = _computer_name().lower()
    return any(ln.lower() == me for ln in _read_lines(AUTOSTART_OPTOUT_FILE))


def _set_opt_out(disabled: bool) -> None:
    me = _computer_name()
    lines = [ln for ln in _read_lines(AUTOSTART_OPTOUT_FILE) if ln.lower() != me.lower()]
    if disabled:
        lines.append(me)
    if lines:
        AUTOSTART_OPTOUT_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        try:
            AUTOSTART_OPTOUT_FILE.unlink(missing_ok=True)
        except OSError:
            pass


def _setup_level() -> str:
    """Return '' | 'basic' | 'elevated' for the current computer."""
    me = _computer_name().lower()
    has_basic = False
    for ln in _read_lines(SETUP_DONE_FILE):
        low = ln.lower()
        if low in (me, f"{me}|basic"):
            has_basic = True
        elif low == f"{me}|elevated":
            return "elevated"
    return "basic" if has_basic else ""


def _mark_setup_done(level: str) -> None:
    me = _computer_name()
    lines = [
        ln for ln in _read_lines(SETUP_DONE_FILE)
        if ln.lower() not in (me.lower(), f"{me.lower()}|basic", f"{me.lower()}|elevated")
    ]
    lines.append(f"{me}|{level}")
    SETUP_DONE_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _autostart_target(no_admin: bool = False) -> tuple[str, str, str]:
    """Return (executable, arguments, working_dir) for Windows startup."""
    import sys

    extra = " --no-admin" if no_admin else ""
    if getattr(sys, "frozen", False):
        return sys.executable, f"--on-boot{extra}", str(util.APP_DIR)

    bundled_pyw = util.APP_DIR / "python" / "pythonw.exe"
    if bundled_pyw.is_file():
        exe = str(bundled_pyw)
    else:
        py_dir = os.path.dirname(sys.executable)
        pyw = os.path.join(py_dir, "pythonw.exe")
        exe = pyw if os.path.isfile(pyw) else sys.executable
    main_py = str((util.APP_DIR / "main.py").resolve())
    return exe, f'"{main_py}" --on-boot{extra}', str(util.APP_DIR)


def _create_elevated_task(exe: str, args: str, workdir: str) -> bool:
    """Create a logon scheduled task with highest privileges & laptop-friendly power settings."""
    def _q(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    ps = (
        "$ErrorActionPreference = 'Stop'; "
        f"$act = New-ScheduledTaskAction -Execute {_q(exe)} -Argument {_q(args)} -WorkingDirectory {_q(workdir)}; "
        "$trg = New-ScheduledTaskTrigger -AtLogOn; "
        "$usr = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name; "
        "$prn = New-ScheduledTaskPrincipal -UserId $usr -LogonType Interactive -RunLevel Highest; "
        "$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
        "-StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Seconds 0) -MultipleInstances IgnoreNew; "
        f"Register-ScheduledTask -TaskName {_q(_TASK_NAME)} -Action $act -Trigger $trg -Principal $prn -Settings $set -Force | Out-Null"
    )
    r = util.run_ps(ps, timeout=30)
    if r.ok:
        return True
    cmd = f'"{exe}" {args}'
    r2 = util.run(["schtasks", "/Create", "/TN", _TASK_NAME, "/TR", cmd, "/SC", "ONLOGON", "/RL", "HIGHEST", "/F"])
    return r2.ok


def create_shortcuts() -> None:
    """Create or refresh Desktop PC Boost.lnk shortcut cleanly (keeping project root clutter-free)."""
    exe, _, _ = _autostart_target()
    main_py = util.APP_DIR / "main.py"
    if getattr(__import__("sys"), "frozen", False):
        target = exe
        args = ""
        win_style = 1
    else:
        target = exe
        args = f'"{main_py.resolve()}"' if main_py.is_file() else ""
        win_style = 1
    ico = str(settings.ensure_icon())

    def _q(s: str) -> str:
        return "'" + s.replace("'", "''") + "'"

    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$desk = [Environment]::GetFolderPath('Desktop'); "
        f"foreach ($old in @('PC Boost.lnk', 'PCBoost.lnk')) {{ $op = Join-Path {_q(str(util.APP_DIR))} $old; if (Test-Path -LiteralPath $op) {{ Remove-Item -LiteralPath $op -Force -ErrorAction SilentlyContinue }} }}; "
        "$p = Join-Path $desk 'PC Boost.lnk'; "
        "$s = $ws.CreateShortcut($p); "
        f"$s.TargetPath = {_q(target)}; "
        f"$s.Arguments = {_q(args)}; "
        f"$s.WorkingDirectory = {_q(str(util.APP_DIR))}; "
        f"$s.IconLocation = {_q(ico)}; "
        f"$s.WindowStyle = {win_style}; "
        "$s.Description = 'PC Boost - Mustafa Alhaj Mustafa (@mustafa.alhaj.mustafa)'; "
        "$s.Save()"
    )
    util.run_ps(ps, timeout=20)


def is_autostart_enabled() -> bool:
    r = util.run(["schtasks", "/Query", "/TN", _TASK_NAME])
    if r.ok:
        return True
    exists, _, _ = util.reg_read(_RUN_KEY, _RUN_NAME)
    return exists


def set_autostart(enabled: bool, user_action: bool = True) -> bool:
    import winreg

    if not enabled:
        util.run(["schtasks", "/Delete", "/TN", _TASK_NAME, "/F"])
        util.reg_delete(_RUN_KEY, _RUN_NAME)
        if user_action:
            _set_opt_out(True)
        util.info("تم إيقاف التشغيل التلقائي لـ PC Boost مع Windows.")
        return False

    if user_action:
        _set_opt_out(False)

    exe, args, workdir = _autostart_target(no_admin=False)
    if util.is_admin() and _create_elevated_task(exe, args, workdir):
        util.reg_delete(_RUN_KEY, _RUN_NAME)  # avoid duplicate launch
        _mark_setup_done("elevated")
        util.info("تم تفعيل التشغيل التلقائي الدائم بصلاحيات المسؤول (بدون رسائل UAC لاحقاً).")
        return True

    # Non-admin fallback: try schtasks, else HKCU Run (--no-admin avoids UAC loop on boot)
    if _create_elevated_task(exe, args, workdir):
        util.reg_delete(_RUN_KEY, _RUN_NAME)
        _mark_setup_done("elevated")
        util.info("تم تفعيل التشغيل التلقائي لـ PC Boost مع Windows.")
        return True

    _, args_basic, _ = _autostart_target(no_admin=True)
    util.reg_write(_RUN_KEY, _RUN_NAME, f'"{exe}" {args_basic}', winreg.REG_SZ)
    _mark_setup_done("basic")
    util.info("تم تفعيل التشغيل التلقائي في الوضع العادي (بدون نافذة UAC).")
    return True


def ensure_first_run_setup() -> None:
    """Register permanent Windows auto-start on first run (and upgrade to elevated task once admin)."""
    if _is_opted_out():
        return
    lvl = _setup_level()
    is_adm = util.is_admin()
    if lvl == "elevated" and is_autostart_enabled():
        return
    if lvl == "basic" and not is_adm and is_autostart_enabled():
        return

    set_autostart(True, user_action=False)
    try:
        create_shortcuts()
    except Exception:  # noqa: BLE001
        pass


def uninstall_integration() -> dict:
    """Cleanly remove PC Boost auto-start, weekly maintenance task, and Desktop shortcut."""
    from . import scheduler

    if active_focus():
        try:
            stop_focus()
        except Exception:  # noqa: BLE001
            pass

    util.run(["schtasks", "/Delete", "/TN", _TASK_NAME, "/F"])
    util.reg_delete(_RUN_KEY, _RUN_NAME)
    _set_opt_out(True)

    weekly_removed = False
    r = util.run(["schtasks", "/Delete", "/TN", scheduler.TASK_NAME, "/F"])
    if r.ok or "cannot find" in r.text.lower() or "غير موجود" in r.text or "تعذر" in r.text:
        weekly_removed = True

    shortcut_removed = False
    ps = (
        "$p = Join-Path ([Environment]::GetFolderPath('Desktop')) 'PC Boost.lnk'; "
        "if (Test-Path $p) { Remove-Item -LiteralPath $p -Force; 'REMOVED' }"
    )
    rs = util.run_ps(ps, timeout=15)
    shortcut_removed = "REMOVED" in rs.out

    try:
        SETUP_DONE_FILE.unlink(missing_ok=True)
    except OSError:
        pass
    util.info("تمت إزالة التشغيل التلقائي وجدولة الصيانة واختصار سطح المكتب بنجاح.")
    return {
        "autostart_removed": True,
        "weekly_removed": weekly_removed,
        "shortcut_removed": shortcut_removed,
    }

