"""PC Boost 1.0 - local web UI backend + native app-window launcher (standard library only).

The UI lives in ./static (HTML/CSS/JS/SVG). This module:
  * serves it on 127.0.0.1 (random port, one-time boot code -> HttpOnly session cookie),
  * exposes the existing pcboost modules as a small JSON API (/api/call/<name>),
  * opens a chrome-less Edge/Chrome "--app" window (de-elevated when we run as admin),
  * keeps the tray icon + background automation alive after the window is closed.
"""
from __future__ import annotations

import collections
import ctypes
import ctypes.wintypes as wt
import http.cookies
import http.server
import json
import mimetypes
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path

from .. import (
    __version__, backup, benchmark, cleaner, debloater, disk_analyzer, duplicates, focus, hardware,
    maintenance, modes, netmon, overclock, processes, ram, report, scheduler, self_update, settings, startup,
    sysinfo, tweaks, updater, util,
)

STATIC = Path(__file__).resolve().parent / "static"
INSTAGRAM = "https://www.instagram.com/mustafa.alhaj.mustafa"
MAX_BODY = 2 * 1024 * 1024

T = settings.tx  # Arabic -> English when UI language is English


# =========================================================================== helpers
def _safe(obj):
    """JSON-safe copy (sets/tuples/bytes/paths -> plain types)."""
    return json.loads(json.dumps(obj, default=_default, ensure_ascii=False))


def _default(o):
    if isinstance(o, (set, frozenset, tuple)):
        return list(o)
    if isinstance(o, bytes):
        return o.hex()
    return str(o)


class _Log:
    """Ring buffer of the application log (fed by util.add_log_listener)."""

    def __init__(self) -> None:
        self.items: collections.deque = collections.deque(maxlen=250)
        self.seq = 0
        self.lock = threading.Lock()

    def push(self, level: int, msg: str) -> None:
        with self.lock:
            self.seq += 1
            self.items.append({"n": self.seq, "lvl": level, "msg": msg, "t": time.strftime("%H:%M:%S")})

    def since(self, n: int) -> dict:
        with self.lock:
            return {"seq": self.seq, "items": [i for i in self.items if i["n"] > n]}


LOG = _Log()
util.add_log_listener(LOG.push)


class _Meters:
    """Lazy singletons for live meters (shared by all /api/live polls)."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.cpu = self.disk = self.net = None

    def sample(self) -> dict:
        with self.lock:
            if self.cpu is None:
                self.cpu = sysinfo.CpuMeter()
                try:
                    self.disk = ram.DiskMeter()
                except Exception:  # noqa: BLE001
                    self.disk = None
                self.net = netmon.NetSpeedMeter()
                time.sleep(0.25)
            cpu = self.cpu.percent()
            dp, bps = self.disk.sample() if self.disk else (0.0, 0.0)
            dl, ul = self.net.sample()
        m = sysinfo.memory()
        return {
            "cpu": round(cpu, 1), "ram": m["percent"], "ram_used": m["used"], "ram_total": m["total"],
            "ram_avail": m["avail"], "disk": round(dp, 1), "disk_bps": bps, "dl": dl, "ul": ul,
            "uptime": sysinfo.uptime_seconds(),
        }


METERS = _Meters()
_STATIC_INFO: dict = {}


# =========================================================================== API: state / live
def api_state(a: dict) -> dict:
    if not _STATIC_INFO:
        _STATIC_INFO.update(os=sysinfo.os_name(), cpu=sysinfo.cpu_name())
    cfg = settings.load()
    privs = util.enable_admin_privileges() if util.is_admin() else []
    act = modes.active_mode()
    if act and act.get("title"):
        act = {**act, "title": T(act["title"])}
    foc = focus.active_focus()
    if foc and foc.get("priority_label"):
        foc = {**foc, "priority_label": T(foc["priority_label"])}
    return {
        "version": __version__,
        "admin": util.is_admin(),
        "privileges": privs,
        "lang": settings.lang(),
        "theme": cfg.get("theme", "dark"),
        "settings": cfg,
        "os": _STATIC_INFO.get("os", ""),
        "cpu": _STATIC_INFO.get("cpu", ""),
        "active_mode": act,
        "oc_active": bool(overclock.active_safe_boost()),
        "focus": foc,
        "update_status": self_update.status_summary(),
        "instagram": INSTAGRAM,
    }


def api_live(a: dict) -> dict:
    return METERS.sample()


def api_log(a: dict) -> dict:
    data = LOG.since(int(a.get("since", 0)))
    return {
        "seq": data["seq"],
        "items": [{**i, "msg": T(i["msg"])} for i in data["items"]],
    }


def api_save_settings(a: dict) -> dict:
    allowed = {"theme": ("dark", "light"), "lang": ("en", "ar", "fr")}
    upd: dict = {}
    for k, vals in allowed.items():
        if a.get(k) in vals:
            upd[k] = a[k]
    for k in ("minimize_to_tray", "auto_ram_enabled", "auto_game_enabled", "low_motion", "auto_update_enabled"):
        if k in a:
            upd[k] = bool(a[k])
    if "github_repo" in a:
        upd["github_repo"] = settings.normalize_github_repo(str(a["github_repo"]))
    if "auto_ram_threshold" in a:
        upd["auto_ram_threshold"] = max(60, min(98, int(a["auto_ram_threshold"])))
    if "custom_games" in a and isinstance(a["custom_games"], list):
        upd["custom_games"] = [str(x).strip()[:60] for x in a["custom_games"] if str(x).strip()][:40]
    return settings.save(upd)


def api_open_external(a: dict) -> dict:
    url = str(a.get("url", ""))
    if url != INSTAGRAM:
        raise PermissionError("Blocked URL")
    webbrowser.open(url)
    return {"ok": True}


# =========================================================================== API: dashboard / health
def api_analyze(a: dict) -> dict:
    r = sysinfo.analyze()
    hs = benchmark.health_score(r)
    recs = [{"sev": sev, "text": T(text)} for sev, text in r.get("recommendations", [])]
    return {
        "memory": r["memory"], "disks": r["disks"], "groups": r.get("groups", []), "top": r.get("top", []),
        "recs": recs, "power_plan": settings.tx_plan(r.get("power_plan")), "temp_size": r.get("temp_size", 0),
        "startup_count": r.get("startup_count", 0),
        "health": {
            "score": hs["score"], "grade": T(hs["grade"]), "color": hs["color"],
            "breakdown": [{"name": T(n), "pts": p, "max": m, "note": note} for n, p, m, note in hs["breakdown"]],
        },
    }


def api_ram_clean(a: dict) -> dict:
    return ram.clean_ram(flush_standby=True)


def api_quick_boost(a: dict) -> dict:
    procs = processes.snapshot(sample=False)
    killed = processes.stop_gradle_daemons(procs)
    res = ram.clean_ram(flush_standby=True)
    res["gradle_stopped"] = killed
    return res


def api_bench_run(a: dict) -> dict:
    drive = str(a.get("drive", "C:\\"))
    if drive not in [d["root"] for d in sysinfo.disks()]:
        raise ValueError("Unknown drive")
    label = str(a.get("label", ""))[:40] or time.strftime("%Y-%m-%d %H:%M")
    return benchmark.run_benchmark(drive, 128, label)


def api_bench_history(a: dict) -> list:
    return benchmark.load_history()


def api_report(a: dict) -> dict:
    path = report.generate_html_report()
    try:
        os.startfile(path)  # type: ignore[attr-defined]
    except OSError:
        pass
    return {"path": path}


# =========================================================================== API: modes
def api_modes(a: dict) -> dict:
    act = modes.active_mode()
    if act and act.get("title"):
        act = {**act, "title": T(act["title"])}
    return {
        "active": act,
        "fans_max": bool(hardware.active_max_fans()),
        "modes": [{
            "id": m.id, "title": T(m.title), "subtitle": T(m.subtitle),
            "bullets": [T(b) for b in m.bullets], "admin": m.needs_admin,
            "supports_fans": m.supports_fans,
        } for m in modes.MODES],
    }


def api_mode_activate(a: dict) -> dict:
    mid = str(a.get("id", ""))
    if mid not in modes.MODES_BY_ID:
        raise ValueError("Unknown mode")
    return modes.activate(mid, max_fans=bool(a.get("max_fans", True)))


def api_mode_revert(a: dict) -> dict:
    return modes.revert()


# =========================================================================== API: tweaks
def api_tweaks(a: dict) -> list:
    cat = str(a.get("cat", "performance"))
    out = []
    for t in tweaks.TWEAKS:
        if t.cat != cat:
            continue
        ok = t.applicable()
        out.append({
            "id": t.id, "title": T(t.title), "desc": T(t.desc), "level": t.level, "warning": T(t.warning),
            "recommended": t.recommended, "restart": T(tweaks.RESTART_TEXT.get(t.restart, "")),
            "admin": t.needs_admin, "applicable": ok, "applied": bool(ok and t.is_applied()),
            "can_undo": t.can_undo(),
        })
    return out


def api_tweaks_apply(a: dict) -> dict:
    ids = [str(i) for i in a.get("ids", [])]
    if a.get("restore_point") and util.is_admin():
        backup.create_restore_point("PC Boost - Tweaks")
    done, errs = [], []
    for tid in ids:
        t = tweaks.TWEAKS_BY_ID.get(tid)
        if not t:
            continue
        try:
            tweaks.apply(t)
            done.append(tid)
        except Exception as e:  # noqa: BLE001
            errs.append({"id": tid, "title": T(t.title), "error": str(e)})
    return {"done": done, "errors": errs}


def api_tweaks_undo(a: dict) -> dict:
    done, errs = [], []
    for tid in [str(i) for i in a.get("ids", [])]:
        try:
            tweaks.undo(tid)
            done.append(tid)
        except Exception as e:  # noqa: BLE001
            errs.append({"id": tid, "error": str(e)})
    return {"done": done, "errors": errs}


# =========================================================================== API: hardware / overclock
def api_hardware(a: dict) -> dict:
    cb = hardware.cpu_and_board()
    mods = hardware.ram_modules()
    gpus = hardware.gpu_sensors()
    caps = overclock.inspect_capabilities(cb=cb, mods=mods, gpus=gpus)
    mods_tx = [{**m, "xmp_ok": m.get("xmp_note") == "جيد", "xmp_note": T(m.get("xmp_note", ""))} for m in mods]
    bat = hardware.battery_status()
    if bat and bat.get("status"):
        bat = {**bat, "status": T(bat["status"])}
    oc = overclock.active_safe_boost()
    if oc and oc.get("actions"):
        oc = {**oc, "actions": [T(x) for x in oc["actions"]]}
    return {
        "gpus": gpus, "cpu": cb, "ram": mods_tx, "disks": maintenance.disk_health(),
        "battery": bat, "caps": caps, "oc": oc,
        "fans_max": bool(hardware.active_max_fans()), "timer_05ms": overclock.active_timer_05ms(),
        "fan_curve": overclock.get_fan_curve(), "cpu_profile": overclock.active_cpu_profile(),
    }


def api_gpu_live(a: dict) -> list:
    gpus = hardware.gpu_sensors()
    if gpus and gpus[0].get("temp_c") is not None:
        overclock.check_thermal_failsafe(gpu_temp=float(gpus[0]["temp_c"]))
    return gpus


def api_fan_curve(a: dict) -> dict:
    if "preset" in a:
        return overclock.set_fan_curve(str(a.get("preset", "auto")), a.get("points"))
    return overclock.get_fan_curve()


def api_gpu_power(a: dict) -> dict:
    w = a.get("watts")
    return overclock.set_gpu_power_limit(None if w is None else int(w))


def api_cpu_profile(a: dict) -> dict:
    return overclock.apply_cpu_profile(str(a.get("profile", "balanced")))


def api_oc_apply(a: dict) -> dict:
    keys = ("cpu_turbo", "cpu_no_idle", "ram_tuning", "gpu_tuning", "gpu_lock_clocks", "max_fans", "timer_05ms")
    return overclock.apply_safe_boost(**{k: bool(a.get(k, False)) for k in keys})


def api_oc_revert(a: dict) -> dict:
    return overclock.revert_safe_boost()


def api_fans_max(a: dict) -> dict:
    enable = bool(a.get("enable", True))
    level = max(30, min(100, int(a.get("level", 100))))
    return overclock.set_max_fans(enable, level=level)


# =========================================================================== API: cleaner
def api_clean_scan(a: dict) -> list:
    out = []
    for t in cleaner.TARGETS:
        size, n = cleaner.scan(t)
        out.append({"id": t.id, "title": T(t.title), "desc": T(t.desc), "admin": t.admin,
                    "default": t.default, "size": size, "files": n})
    return out


def api_clean_run(a: dict) -> dict:
    want = set(str(i) for i in a.get("ids", []))
    freed = files = skipped = 0
    rows = []
    for t in cleaner.TARGETS:
        if t.id not in want:
            continue
        f, d, s = cleaner.clean(t)
        freed, files, skipped = freed + f, files + d, skipped + s
        rows.append({"id": t.id, "freed": f})
    return {"freed": freed, "files": files, "skipped": skipped, "rows": rows}


# =========================================================================== API: processes / startup / focus
def api_proc_list(a: dict) -> dict:
    procs = processes.snapshot(sample=True)
    top = sorted(procs, key=lambda p: p["mem"], reverse=True)[:70]
    return {
        "groups": [{**g, "title": T(g["title"]), "note": T(g["note"])} for g in processes.group_heavy(procs)],
        "top": [{k: p[k] for k in ("id", "name", "mem", "cpu", "protected")} | {"kind": T(p["kind"])} for p in top],
        "count": len(procs),
    }


def api_proc_kill(a: dict) -> dict:
    pids = {int(p) for p in a.get("pids", [])}
    protected = {p["id"] for p in processes.snapshot(sample=False) if p["protected"]}
    safe = sorted(pids - protected)
    n, errs = processes.kill(safe)
    return {"killed": n, "errors": errs, "skipped": len(pids) - len(safe)}


def api_proc_action(a: dict) -> dict:
    act = a.get("action")
    if act == "gradle":
        return {"n": processes.stop_gradle_daemons()}
    if act == "onedrive_stop":
        return {"ok": processes.onedrive_shutdown()}
    if act == "onedrive_start":
        return {"ok": processes.onedrive_start()}
    raise ValueError("Unknown action")


def api_startup_list(a: dict) -> list:
    return [{"name": i["name"], "source": T(i["source"]), "src_raw": i["source"], "command": i["command"],
             "enabled": i["enabled"], "essential": i["essential"], "admin": i["admin"]}
            for i in startup.list_items()]


def api_startup_toggle(a: dict) -> dict:
    for it in startup.list_items():
        if it["name"] == a.get("name") and it["source"] == a.get("src_raw"):
            startup.set_enabled(it, bool(a.get("enabled")))
            return {"ok": True}
    raise LookupError("Item not found")


def api_focus_apps(a: dict) -> dict:
    apps = focus.list_running_apps(only_windowed=bool(a.get("windowed", True)))
    act = focus.active_focus()
    if act and act.get("priority_label"):
        act = {**act, "priority_label": T(act["priority_label"])}
    return {
        "apps": [
            {k: x[k] for k in ("name", "title", "count", "mem", "has_window")} | {"priority_label": T(x["priority_label"])}
            for x in apps[:80]
        ],
        "active": act,
        "watch": focus.load_watchlist(),
        "priorities": [{"key": k, "label": T(v[1])} for k, v in focus.PRIORITY_MAP.items()],
    }


def api_focus_live(a: dict) -> dict:
    st = focus.active_focus()
    if not st:
        return {"active": None}
    focus.maintain_focus()
    st_tx = {**st, "priority_label": T(st.get("priority_label", ""))}
    live = focus.app_live_stats(st["app_name"])
    if live and live.get("priority_label"):
        live = {**live, "priority_label": T(live["priority_label"])}
    return {"active": st_tx, "live": live}


def api_focus_start(a: dict) -> dict:
    name = str(a.get("name", ""))
    if not name or name.lower() in processes.PROTECTED:
        raise ValueError("Invalid app")
    return focus.activate_focus(
        app_name=name, display_title=str(a.get("title", ""))[:80] or name,
        priority_key=a.get("priority", "high") if a.get("priority") in focus.PRIORITY_MAP else "high",
        io_boost=bool(a.get("io", True)), throttle_bg=bool(a.get("bg", True)),
        trim_bg_ram=bool(a.get("ram", True)), power_plan=bool(a.get("plan", True)),
        pause_distractors=bool(a.get("pause", True)),
    )


def api_focus_stop(a: dict) -> dict:
    return focus.stop_focus()


def api_focus_watch(a: dict) -> dict:
    act, name = a.get("action"), str(a.get("name", ""))
    if act == "add":
        return focus.add_to_watchlist(name)
    if act == "remove":
        return focus.remove_from_watchlist(name)
    if act == "enable":
        return focus.set_watchlist_enabled(bool(a.get("enabled")))
    raise ValueError("Unknown action")


# =========================================================================== API: storage
_LAST_SCAN = {"root": ""}


def api_drives(a: dict) -> list:
    return sysinfo.disks()


def api_disk_scan(a: dict) -> dict:
    root = os.path.abspath(str(a.get("path", "")))
    if not os.path.isdir(root):
        raise FileNotFoundError(settings.bi("المجلد غير موجود.", "Folder not found.", "Dossier introuvable."))
    res = disk_analyzer.scan_path(root, top_files=40, top_folders=25)
    _LAST_SCAN["root"] = root
    res["categories"] = [{**c, "name": T(c["name"])} for c in res.get("categories", [])]
    res["folders"] = [{**f, "name": T(f["name"]) if not f.get("is_dir") else f["name"]} for f in res.get("folders", [])]
    return res


def _inside_scan(path: str) -> str:
    p = os.path.normpath(os.path.abspath(path))
    root = os.path.normpath(_LAST_SCAN["root"] or "")
    if not root or p == root or len(p) <= 3 or not p.lower().startswith(root.lower() + os.sep):
        raise PermissionError("Protected path")
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    return p


def api_disk_open(a: dict) -> dict:
    p = os.path.normpath(os.path.abspath(str(a.get("path", ""))))
    if os.path.exists(p):
        subprocess.Popen(["explorer.exe", f"/select,{p}"])
    return {"ok": True}


def api_disk_recycle(a: dict) -> dict:
    ok, errs = 0, []
    for p in a.get("paths", []):
        try:
            disk_analyzer.send_to_recycle_bin(_inside_scan(str(p)))
            ok += 1
        except Exception as e:  # noqa: BLE001
            errs.append(f"{p}: {e}")
    return {"ok": ok, "errors": errs}


def api_dups_scan(a: dict) -> dict:
    root = os.path.abspath(str(a.get("path", "")))
    if not os.path.isdir(root):
        raise FileNotFoundError("Folder not found")
    res = duplicates.find_duplicates(root, min_size_kb=max(1, int(a.get("min_kb", 512))))
    _LAST_SCAN["root"] = root
    return res


# =========================================================================== API: network
def api_net_connections(a: dict) -> list:
    return netmon.active_connections()


def api_net_blocked(a: dict) -> list:
    return netmon.list_blocked()


def api_net_block(a: dict) -> dict:
    path = str(a.get("path", ""))
    if not path.lower().endswith(".exe"):
        raise ValueError("Not an executable")
    return {"rule": netmon.block_program(path, str(a.get("name", ""))[:60])}


def api_net_unblock(a: dict) -> dict:
    name = str(a.get("name", ""))
    if not name.startswith(netmon.RULE_PREFIX):
        raise PermissionError("Not a PC Boost rule")
    netmon.unblock_rule(name)
    return {"ok": True}


def api_net_dns(a: dict) -> dict:
    return {
        "adapters": maintenance.active_adapters(),
        "presets": [{"id": i, "title": T(t), "servers": s} for i, t, s in maintenance.DNS_PRESETS],
    }


def api_net_ping(a: dict) -> list:
    return maintenance.ping_dns()


def api_net_set_dns(a: dict) -> dict:
    preset = next((p for p in maintenance.DNS_PRESETS if p[0] == a.get("preset")), None)
    if not preset:
        raise ValueError("Unknown preset")
    return {"label": T(maintenance.set_dns(int(a.get("index")), list(preset[2])))}


def api_net_action(a: dict) -> dict:
    act = a.get("action")
    if act == "flush":
        return {"text": maintenance.flush_dns()}
    if act == "tcp":
        return {"text": maintenance.optimize_tcp()}
    if act == "reset":
        return {"text": maintenance.reset_network()}
    raise ValueError("Unknown action")


def api_maint_action(a: dict) -> dict:
    act = a.get("action")
    if act == "disk_health":
        return {"rows": maintenance.disk_health()}
    table = {
        "trim": maintenance.run_trim_all_ssds, "sfc": maintenance.sfc_scan,
        "dism_check": maintenance.dism_check_health, "dism_restore": maintenance.dism_restore_health,
        "dism_clean": maintenance.dism_component_cleanup,
    }
    if act not in table:
        raise ValueError("Unknown action")
    ok, text = table[act]()
    return {"ok": ok, "text": text[-1800:]}


# =========================================================================== API: apps
def api_debloat_scan(a: dict) -> list:
    return [{**i, "title": T(i["title"]), "desc": T(i["desc"])} for i in debloater.scan_installed()]


def api_debloat_run(a: dict) -> dict:
    pkg, act = str(a.get("pkg", "")), a.get("action")
    item = next((i for i in debloater.scan_installed() if i["pkg"] == pkg), None)
    if not item:
        raise LookupError("Unknown package")
    if act == "remove":
        debloater.remove_app(item)
        return {"ok": True}
    return {"mode": debloater.restore_app(item)}


def api_updates_check(a: dict) -> list:
    return updater.check_updates()


def api_updates_run(a: dict) -> dict:
    ok_n, fail = 0, []
    for pid in [str(i) for i in a.get("ids", [])]:
        ok, _out = updater.upgrade_package(pid, pid)
        if ok:
            ok_n += 1
        else:
            fail.append(pid)
    return {"ok": ok_n, "failed": fail}


# =========================================================================== API: backup / settings extras
def api_backup_list(a: dict) -> list:
    return [{"id": k, "title": T(v.get("title", k)), "when": v.get("applied_at", ""), "n": len(v.get("changes", []))}
            for k, v in backup.load_journal().items()]


def api_backup_action(a: dict) -> dict:
    act = a.get("action")
    if act == "restore_point":
        ok, msg = backup.create_restore_point("PC Boost - Manual")
        return {"ok": ok, "msg": T(msg)}
    if act == "protection":
        ok, msg = backup.enable_system_protection()
        return {"ok": ok, "msg": T(msg)}
    if act == "open_backups":
        os.startfile(str(util.BACKUP_DIR))  # type: ignore[attr-defined]
    elif act == "open_log":
        os.startfile(str(util.LOG_DIR / "pcboost.log"))  # type: ignore[attr-defined]
    elif act == "restore_ui":
        subprocess.Popen(["rstrui.exe"])
    else:
        raise ValueError("Unknown action")
    return {"ok": True}


def api_sched(a: dict) -> dict:
    act = a.get("action")
    if act == "status":
        st = scheduler.get_status()
        return {**st, "state": settings.tx_sched_state(st.get("state")), "last": T(st.get("last", ""))}
    if act == "enable":
        days = [d[0] for d in scheduler.DAYS]
        day, tm = a.get("day", "FRI"), str(a.get("time", "03:00"))
        if day not in days or len(tm) != 5:
            raise ValueError("Bad schedule")
        return {"msg": T(scheduler.enable_schedule(day, tm))}
    if act == "disable":
        scheduler.disable_schedule()
        return {"ok": True}
    if act == "run":
        return scheduler.run_auto_maintenance()
    raise ValueError("Unknown action")


def api_autostart(a: dict) -> dict:
    if "enabled" in a:
        return {"enabled": focus.set_autostart(bool(a["enabled"]))}
    return {"enabled": focus.is_autostart_enabled()}


def api_elevate(a: dict) -> dict:
    if util.relaunch_as_admin():
        threading.Timer(0.8, lambda: APP and APP.quit()).start()
        return {"ok": True}
    raise PermissionError("UAC cancelled")


def api_quit(a: dict) -> dict:
    threading.Timer(0.3, lambda: APP and APP.quit()).start()
    return {"ok": True}


def api_check_update(a: dict) -> dict:
    repo = settings.normalize_github_repo(str(a.get("repo", "")))
    if "repo" in a and repo != settings.load().get("github_repo", ""):
        settings.save({"github_repo": repo})
    return settings.check_github_update(repo or None)


def api_update_status(a: dict) -> dict:
    return self_update.status_summary()


def api_update_now(a: dict) -> dict:
    if "repo" in a:
        repo = settings.normalize_github_repo(str(a.get("repo", "")))
        settings.save({"github_repo": repo})
    relaunch = ["--minimized"] if (APP and APP.tray and not APP.window_alive()) else []
    res = self_update.run_update_now(
        relaunch_args=relaunch,
        shutdown_cb=lambda: threading.Timer(0.25, lambda: APP and APP.quit()).start(),
        manual=True,
    )
    if res.get("reason"):
        res["reason"] = T(res["reason"])
    res["status"] = self_update.status_summary()
    return res


def api_export_profile(a: dict) -> dict:
    ids = sorted(backup.load_journal().keys())
    return {
        "app": "PC Boost",
        "version": __version__,
        "name": "PC Boost Profile",
        "exported_at": time.strftime("%Y-%m-%d %H:%M"),
        "tweaks": ids,
    }


def api_import_profile(a: dict) -> dict:
    raw_ids = a.get("tweaks")
    if not isinstance(raw_ids, list):
        raise ValueError("Invalid profile format")
    done, errs = [], []
    for tid in [str(x) for x in raw_ids]:
        t = tweaks.TWEAKS_BY_ID.get(tid)
        if not t or not t.applicable():
            continue
        try:
            tweaks.apply(t)
            done.append(tid)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{T(t.title)}: {e}")
    return {"done": done, "errors": errs}


def api_pick_folder(a: dict) -> dict:
    r = util.run_ps(
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
        "$d.Description = 'PC Boost'; "
        "if ($d.ShowDialog() -eq 'OK') { $d.SelectedPath }",
        timeout=120,
    )
    return {"path": r.out.strip()}


def api_guide(a: dict) -> dict:
    for base in (util.APP_DIR, util.BUNDLE_DIR):
        p = base / "PCBoost_Guide.html"
        if p.is_file():
            os.startfile(str(p))  # type: ignore[attr-defined]
            return {"ok": True}
    raise FileNotFoundError("Guide file not found")


def api_ping(a: dict) -> dict:
    return {"ok": True}


API = {n[4:]: f for n, f in list(globals().items()) if n.startswith("api_") and callable(f)}
FAST = {"state", "live", "log", "ping", "gpu_live"}


# =========================================================================== job runner
class Jobs:
    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}
        self.lock = threading.Lock()

    def submit(self, name: str, args: dict) -> dict:
        fn = API[name]
        job = {"ev": threading.Event(), "ok": None, "data": None, "error": None, "t": time.time()}

        def runner() -> None:
            try:
                job["data"] = _safe(fn(args))
                job["ok"] = True
            except Exception as e:  # noqa: BLE001
                util.warn(f"[{name}] {e}")
                job["ok"], job["error"] = False, T(str(e) or e.__class__.__name__)
            finally:
                job["ev"].set()

        jid = secrets.token_hex(6)
        with self.lock:
            for k in [k for k, v in self.jobs.items() if time.time() - v["t"] > 900]:
                self.jobs.pop(k, None)
            self.jobs[jid] = job
        threading.Thread(target=runner, daemon=True).start()
        if job["ev"].wait(1.2):
            return self._result(jid)
        return {"job": jid}

    def _result(self, jid: str) -> dict:
        job = self.jobs.get(jid)
        if not job:
            return {"ok": False, "error": "Job expired"}
        if not job["ev"].is_set():
            return {"pending": True}
        self.jobs.pop(jid, None)
        return {"ok": True, "data": job["data"]} if job["ok"] else {"ok": False, "error": job["error"]}

    def poll(self, jid: str) -> dict:
        return self._result(jid)


JOBS = Jobs()


# =========================================================================== HTTP server
class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "PCBoost/" + __version__

    def log_message(self, *args) -> None:  # silence
        pass

    # ---- security
    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").lower()
        return host in (f"127.0.0.1:{APP.port}", f"localhost:{APP.port}")

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        return origin is None or origin in (f"http://127.0.0.1:{APP.port}", f"http://localhost:{APP.port}")

    def _session_ok(self) -> bool:
        raw = self.headers.get("Cookie")
        if not raw:
            return False
        try:
            c = http.cookies.SimpleCookie(raw)
        except http.cookies.CookieError:
            return False
        m = c.get("pcb")
        return bool(m) and secrets.compare_digest(m.value, APP.session)

    # ---- responses
    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, json.dumps(obj, default=_default, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    # ---- GET
    def do_GET(self) -> None:  # noqa: N802
        if not self._host_ok():
            return self._send(403, b"Forbidden", "text/plain")
        url = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(url.path)
        extra = None

        if path == "/":
            q = urllib.parse.parse_qs(url.query)
            boot = (q.get("boot") or [""])[0]
            if boot and APP.boot_valid(boot):
                extra = {"Set-Cookie": f"pcb={APP.session}; Path=/; HttpOnly; SameSite=Strict"}
            elif not self._session_ok():
                return self._send(401, b"<h3>Open PC Boost from its launcher.</h3>", "text/html; charset=utf-8")
            path = "/index.html"
        elif not self._session_ok():
            return self._send(401, b"Unauthorized", "text/plain")

        if path.startswith("/api/job/"):
            return self._json(JOBS.poll(path.rsplit("/", 1)[-1]))

        if path == "/brand.png":
            for base in (util.APP_DIR, util.BUNDLE_DIR):
                bp = base / "assets" / "splash.png"
                if bp.is_file():
                    return self._send(200, bp.read_bytes(), "image/png")

        if path == "/icon.png":
            static_ico = (STATIC / "icon.png").resolve()
            if static_ico.is_file():
                return self._send(200, static_ico.read_bytes(), "image/png")
            return self._send(200, settings._make_png_rgba(128), "image/png")

        rel = path.lstrip("/")
        target = (STATIC / rel).resolve()
        if STATIC.resolve() not in target.parents or not target.is_file():
            return self._send(404, b"Not found", "text/plain")
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        self._send(200, target.read_bytes(), ctype, extra)

    # ---- POST
    def do_POST(self) -> None:  # noqa: N802
        if not (self._host_ok() and self._origin_ok() and self._session_ok()):
            return self._send(403, b"Forbidden", "text/plain")
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/bye":                      # sendBeacon: cannot set custom headers
            APP.last_bye = time.time()
            return self._send(204, b"", "text/plain")
        if self.headers.get("X-PCB") != "1" or not path.startswith("/api/call/"):
            return self._send(403, b"Forbidden", "text/plain")
        name = path.rsplit("/", 1)[-1]
        if name not in API:
            return self._json({"ok": False, "error": "Unknown API"}, 404)
        try:
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                return self._json({"ok": False, "error": "Too large"}, 413)
            args = json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(args, dict):
                raise ValueError("Bad body")
        except (ValueError, OSError):
            return self._json({"ok": False, "error": "Bad request"}, 400)

        if name == "ping":
            APP.last_ping = time.time()
        if name in FAST:
            try:
                return self._json({"ok": True, "data": _safe(API[name](args))})
            except Exception as e:  # noqa: BLE001
                return self._json({"ok": False, "error": str(e) or e.__class__.__name__})
        self._json(JOBS.submit(name, args))


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False

    def handle_error(self, request, client_address) -> None:
        exc = sys.exc_info()[1]
        if isinstance(exc, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


# =========================================================================== app / window launcher
def find_browser() -> str | None:
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    la = os.environ.get("LOCALAPPDATA", "")
    cands = [
        rf"{pf86}\Microsoft\Edge\Application\msedge.exe", rf"{pf}\Microsoft\Edge\Application\msedge.exe",
        rf"{la}\Microsoft\Edge\Application\msedge.exe",
        rf"{pf}\Google\Chrome\Application\chrome.exe", rf"{pf86}\Google\Chrome\Application\chrome.exe",
        rf"{la}\Google\Chrome\Application\chrome.exe",
    ]
    return next((c for c in cands if c and os.path.isfile(c)), None)


def profile_dir() -> Path:
    bases = []
    if os.environ.get("LOCALAPPDATA"):
        bases.append(Path(os.environ["LOCALAPPDATA"]) / "PCBoost" / "webview")
    bases.append(util.DATA_DIR / "webview")
    for p in bases:
        try:
            p.mkdir(parents=True, exist_ok=True)
            probe = p / ".write_ok"
            probe.write_text("1", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return p
        except OSError:
            continue
    return util.DATA_DIR


class PCBoostApp:
    def __init__(self) -> None:
        self.session = secrets.token_urlsafe(32)
        self._boots: dict[str, float] = {}
        self.port = 0
        self.httpd: _Server | None = None
        self.last_ping = 0.0
        self.last_bye = 0.0
        self.opened_at = 0.0
        self.quit_ev = threading.Event()
        self.tray = None
        self.auto = None
        self.lock = threading.Lock()

    # ---- boot codes (single-purpose, short-lived)
    def new_boot(self) -> str:
        code = secrets.token_urlsafe(18)
        with self.lock:
            self._boots = {k: v for k, v in self._boots.items() if v > time.time()}
            self._boots[code] = time.time() + 90
        return code

    def boot_valid(self, code: str) -> bool:
        with self.lock:
            exp = self._boots.get(code)
        return bool(exp and exp > time.time())

    # ---- server
    def start_server(self, port: int = 0) -> None:
        self.httpd = _Server(("127.0.0.1", port), Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True, name="pcboost-http").start()

    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}/?boot={self.new_boot()}"

    # ---- window
    def window_alive(self) -> bool:
        now = time.time()
        if self.last_ping < self.opened_at:                 # never connected yet
            return now - self.opened_at < 25
        if self.last_bye > self.last_ping and now - self.last_bye > 3.5:
            return False
        return now - self.last_ping < 9

    @staticmethod
    def _window_geometry() -> tuple[int, int, int, int]:
        w_dip, h_dip, ox, oy = 1280, 800, 60, 40
        try:
            u32 = ctypes.windll.user32
            rect = ctypes.wintypes.RECT()
            if u32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
                scale = 1.0
                try:
                    aw = u32.GetAwarenessFromDpiAwarenessContext(u32.GetThreadDpiAwarenessContext())
                    if aw != 0:
                        dpi = u32.GetDpiForSystem() if hasattr(u32, "GetDpiForSystem") else 96
                        scale = max(1.0, dpi / 96.0)
                except Exception:  # noqa: BLE001
                    pass
                wa_w = int((rect.right - rect.left) / scale)
                wa_h = int((rect.bottom - rect.top) / scale)
                wa_x = int(rect.left / scale)
                wa_y = int(rect.top / scale)
                w_dip = max(860, min(1280, wa_w - 48))
                h_dip = max(600, min(820, wa_h - 48))
                ox = wa_x + max(0, (wa_w - w_dip) // 2)
                oy = wa_y + max(0, (wa_h - h_dip) // 2)
        except Exception:  # noqa: BLE001
            pass
        return w_dip, h_dip, ox, oy

    def open_window(self) -> bool:
        exe = find_browser()
        if not exe:
            return False
        url = self.url()
        self.opened_at = time.time()
        w, h, x, y = self._window_geometry()
        base_flags = [
            f"--window-size={w},{h}",
            f"--window-position={x},{y}",
            "--disable-extensions",
            "--disable-component-extensions-with-background-pages",
            "--disable-default-apps",
            "--disable-sync",
            "--disable-background-networking",
            "--no-service-autorun",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-features=Translate,msEdgeSidebarV2,msEdgeFRE,msEdgeShoppingAssist",
            "--hide-crash-restore-bubble",
            "--disable-session-crashed-bubble",
        ]

        def _try_launch(pdir: Path) -> bool:
            cmd = [exe, f"--app={url}", f"--user-data-dir={pdir}", *base_flags]
            p = subprocess.Popen(cmd, creationflags=util.CREATE_NO_WINDOW)
            time.sleep(0.55)
            return p.poll() in (None, 0)

        try:
            primary = profile_dir()
            if _try_launch(primary):
                return True
            alt = util.DATA_DIR / "webview"
            alt.mkdir(parents=True, exist_ok=True)
            if alt != primary and _try_launch(alt):
                return True
            util.warn("تعذّر فتح نافذة التطبيق المستقلة (--app).")
            return False
        except OSError as e:
            util.warn(f"تعذّر فتح نافذة التطبيق: {e}")
            return False

    # ---- tray + automation
    def start_background(self) -> None:
        from .. import tray

        icon = None
        try:
            icon = str(settings.ensure_icon())
        except Exception:  # noqa: BLE001
            pass
        if settings.load().get("minimize_to_tray", True):
            try:
                self.tray = tray.TrayIcon(
                    on_open=lambda: self.open_window(),
                    on_ram=lambda: threading.Thread(target=self._tray_ram, daemon=True).start(),
                    on_game=lambda: threading.Thread(target=self._tray_game, daemon=True).start(),
                    on_exit=self.quit, icon_path=icon,
                )
            except Exception as e:  # noqa: BLE001
                util.warn(f"تعذر إنشاء أيقونة شريط المهام: {e}")
        self.auto = tray.AutomationWorker(
            notify_fn=lambda t, m: self.tray.notify(t, m) if self.tray else None,
            on_mode_change=lambda: None,
        )
        threading.Thread(target=self._warmup, daemon=True, name="pcboost-warmup").start()

    @staticmethod
    def _warmup() -> None:
        for fn in (hardware._static_hw_snapshot, tweaks._power_batch_map, tweaks._probe_sys_tweaks):
            threading.Thread(target=fn, daemon=True, name="pcboost-warm").start()

    def _tray_ram(self) -> None:
        res = ram.clean_ram(flush_standby=True)
        if self.tray:
            self.tray.notify("PC Boost", f"{util.fmt_size(res['freed'])} ✓")

    def _tray_game(self) -> None:
        am = modes.active_mode()
        msg = "—"
        try:
            if am and am.get("id") == "gaming":
                modes.revert()
                msg = "Game mode OFF"
            elif not am:
                modes.activate("gaming")
                msg = "Game mode ON"
        except Exception as e:  # noqa: BLE001
            msg = str(e)
        if self.tray:
            self.tray.notify("PC Boost", msg)

    def quit(self) -> None:
        overclock.set_timer_05ms(False)
        self.quit_ev.set()

    # ---- main loop
    def run(self, minimized: bool = False, on_boot: bool = False) -> int:
        wake_file = util.DATA_DIR / ".wake"
        alive_file = util.DATA_DIR / ".alive"
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
        k32.CreateMutexW.restype = wt.HANDLE
        k32.CloseHandle.argtypes = [wt.HANDLE]
        k32.CloseHandle.restype = wt.BOOL
        mutex = k32.CreateMutexW(None, False, "Local\\PCBoostWebUIMutex")
        already = ctypes.get_last_error() == 183
        if already:
            if not minimized:
                try:
                    wake_file.write_text("1", encoding="utf-8")
                except OSError:
                    pass
            return 0

        try:
            wake_file.unlink(missing_ok=True)
        except OSError:
            pass
        try:
            alive_file.write_text(f"{os.getpid()}|{int(time.time())}", encoding="utf-8")
        except OSError:
            pass

        self.start_background()
        self_update.mark_boot_ok()
        if on_boot:
            self_update.start_boot_update_worker(
                notify_cb=lambda t, m: self.tray.notify(t, m) if self.tray else None,
                relaunch_args=["--minimized"] if self.tray else [],
                shutdown_cb=self.quit,
            )

        if not minimized or not self.tray:
            self.open_window()
        while not self.quit_ev.wait(0.6):
            if wake_file.is_file():
                try:
                    wake_file.unlink(missing_ok=True)
                except OSError:
                    pass
                self.open_window()
            if self.opened_at and not self.window_alive():
                was_connected = self.last_ping >= self.opened_at
                self.opened_at = 0.0
                if not self.tray:                      # no tray -> closing the window quits the app
                    break
                if was_connected:
                    try:
                        self.tray.notify(settings.tr("tray_min_title"), settings.tr("tray_min_msg"))
                    except Exception:
                        pass
        try:
            alive_file.unlink(missing_ok=True)
        except OSError:
            pass
        for fn in (lambda: self.auto and self.auto._stop.set(), lambda: self.tray and self.tray.stop(),
                   lambda: self.httpd and self.httpd.shutdown()):
            try:
                fn()
            except Exception:  # noqa: BLE001
                pass
        if mutex:
            k32.CloseHandle(mutex)
        return 0


APP: PCBoostApp = PCBoostApp()


def run(minimized: bool = False, on_boot: bool = False) -> int:
    """Start the PC Boost app (server + tray + native window). Returns a process exit code."""
    if sys.platform != "win32":
        print("PC Boost works on Windows only.")
        return 1
    APP.start_server()
    return APP.run(minimized=minimized, on_boot=on_boot)


def serve_only(port: int = 0) -> None:
    """Dev/testing: serve without opening a window; prints the one-time URL."""
    APP.start_server(port)
    print(APP.url(), flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    serve_only(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
