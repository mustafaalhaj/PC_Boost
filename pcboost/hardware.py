"""Hardware & Sensors Monitor: GPU temp/load/VRAM/fan (NVIDIA + WMI + NVAPI fan control), RAM, CPU/Board, Battery."""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import time

from . import settings, util

STATE_FANS_FILE = util.DATA_DIR / "max_fans_state.json"
_STATIC_HW_CACHE: tuple[float, dict] | None = None

DDR_TYPES = {
    20: "DDR", 21: "DDR2", 24: "DDR3", 26: "DDR4", 34: "DDR5",
}


# --------------------------------------------------------------------------- NVIDIA NVAPI Fan Control
_NVAPI_INIT = False
_NV_DLL = None
_NV_QI = None


def _nvapi_qi(func_id: int) -> int | None:
    global _NVAPI_INIT, _NV_DLL, _NV_QI
    if _NV_DLL is None:
        try:
            _NV_DLL = ctypes.WinDLL("nvapi64.dll")
            _NV_QI = _NV_DLL.nvapi_QueryInterface
            _NV_QI.argtypes = [ctypes.c_uint32]
            _NV_QI.restype = ctypes.c_void_p
        except OSError:
            return None
    if not _NVAPI_INIT:
        init_ptr = _NV_QI(0x0150E828)
        if not init_ptr:
            return None
        rc = ctypes.CFUNCTYPE(ctypes.c_int)(init_ptr)()
        if rc != 0:
            return None
        _NVAPI_INIT = True
    return _NV_QI(func_id) or None


def _nv_enum_gpus() -> list[int]:
    p = _nvapi_qi(0xE5AC921F)
    if not p:
        return []
    gpus = (ctypes.c_void_p * 64)()
    cnt = ctypes.c_uint32(0)
    fn = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_uint32))(p)
    if fn(gpus, ctypes.byref(cnt)) != 0:
        return []
    return [int(gpus[i]) for i in range(cnt.value) if gpus[i]]


def _nv_read_fan_info(gpu_handle: int) -> tuple[int, list[dict]]:
    """Return (cooler_count, [{id, min_pct, max_pct, rpm_min, rpm_max}]) for modern RTX/GTX cards."""
    p_info = _nvapi_qi(0x35AED5E8)  # NvAPI_GPU_ClientFanCoolersGetInfo (sz=1704 = 40 + 32*52)
    if not p_info:
        return 0, []
    buf = ctypes.create_string_buffer(1704)
    ctypes.c_uint32.from_buffer(buf, 0).value = 1704 | (1 << 16)
    rc = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(p_info)(gpu_handle, buf)
    if rc != 0:
        return 0, []
    cnt = ctypes.c_uint32.from_buffer(buf, 4).value
    # Read optional live RPM status
    rpm_map: dict[int, dict] = {}
    p_stat = _nvapi_qi(0xFB85B01E)  # NvAPI_GPU_ClientFanCoolersGetStatus (sz=1580 = 44 + 32*48)
    if p_stat:
        sbuf = ctypes.create_string_buffer(1580)
        ctypes.c_uint32.from_buffer(sbuf, 0).value = 1580 | (1 << 16)
        if ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(p_stat)(gpu_handle, sbuf) == 0:
            scnt = min(32, ctypes.c_uint32.from_buffer(sbuf, 8).value)
            for i in range(scnt):
                off = 44 + i * 48
                cid = ctypes.c_uint32.from_buffer(sbuf, off).value
                active_st = ctypes.c_uint32.from_buffer(sbuf, off + 4).value
                rmin = ctypes.c_uint32.from_buffer(sbuf, off + 8).value
                rmax = ctypes.c_uint32.from_buffer(sbuf, off + 12).value
                rpm_map[cid] = {"active": bool(active_st), "rpm_min": rmin, "rpm_max": rmax}
    # Read current control levels (Auto vs Manual)
    ctrl_map: dict[int, tuple[int, int]] = {}
    p_ctrl = _nvapi_qi(0x814B209F)  # NvAPI_GPU_ClientFanCoolersGetControl (sz=1452 = 44 + 32*44)
    if p_ctrl:
        cbuf = ctypes.create_string_buffer(1452)
        ctypes.c_uint32.from_buffer(cbuf, 0).value = 1452 | (1 << 16)
        if ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(p_ctrl)(gpu_handle, cbuf) == 0:
            ccnt = min(32, ctypes.c_uint32.from_buffer(cbuf, 8).value)
            for i in range(ccnt):
                off = 44 + i * 44
                cid = ctypes.c_uint32.from_buffer(cbuf, off).value
                lvl = ctypes.c_uint32.from_buffer(cbuf, off + 4).value
                mode = ctypes.c_uint32.from_buffer(cbuf, off + 8).value
                ctrl_map[cid] = (lvl, mode)
    out = []
    for i in range(min(32, cnt)):
        off = 40 + i * 52
        cid = ctypes.c_uint32.from_buffer(buf, off).value
        min_pct = ctypes.c_uint32.from_buffer(buf, off + 8).value or 0
        max_pct = ctypes.c_uint32.from_buffer(buf, off + 12).value or 100
        lvl, mode = ctrl_map.get(cid, (0, 0))
        st = rpm_map.get(cid, {})
        out.append({
            "id": cid, "min_pct": min_pct, "max_pct": max_pct,
            "level": lvl, "mode": mode, **st,
        })
    return cnt, out


def active_max_fans() -> dict | None:
    try:
        with open(STATE_FANS_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) and d.get("active") else None
    except (OSError, ValueError):
        return None


def _save_fans_state(state: dict | None) -> None:
    if state is None:
        try:
            os.remove(STATE_FANS_FILE)
        except OSError:
            pass
        return
    tmp = STATE_FANS_FILE.with_name(f"{STATE_FANS_FILE.name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_FANS_FILE)


def gpu_fan_caps() -> dict:
    """Inspect NVIDIA GPU fan controller capabilities without changing fan speed."""
    handles = _nv_enum_gpus()
    all_coolers: list[dict] = []
    for h in handles:
        _, coolers = _nv_read_fan_info(h)
        all_coolers.extend(coolers)
    has_set = bool(_nvapi_qi(0xA58971A5))
    supported = bool(all_coolers and has_set)
    st = active_max_fans()
    manual_now = any(c.get("mode") == 1 for c in all_coolers)
    note = settings.bi(
        f"تم اكتشاف {len(all_coolers)} مروحة لكرت الشاشة (NVAPI جاهز — يدعم الضبط المباشر 100%)."
        if supported else
        "لا يدعم الكرت التحكم المباشر بالمراوح عبر NVAPI — سيُفعَّل التبريد النشط للنظام (Active Cooling Policy).",
        f"Detected {len(all_coolers)} GPU cooler fan(s) (NVAPI ready — direct 100% max control)."
        if supported else
        "GPU does not expose NVAPI fan control — system Active Cooling Policy will be used.",
        f"{len(all_coolers)} ventilateur(s) GPU détecté(s) (NVAPI prêt — contrôle direct 100%)."
        if supported else
        "Contrôle NVAPI indisponible — refroidissement actif système appliqué.",
    )
    return {
        "supported": supported,
        "count": len(all_coolers),
        "max_pct": max((c.get("max_pct", 100) for c in all_coolers), default=100),
        "manual": bool(st) or manual_now,
        "coolers": all_coolers,
        "note": note,
    }


def set_gpu_fans_max(enable: bool = True, level: int = 100) -> dict:
    """Set all NVIDIA GPU fans to 100% Manual (enable=True) or restore Auto curve (enable=False)."""
    if not util.is_admin():
        raise PermissionError("التحكم المباشر بسرعة المراوح يتطلب تشغيل الأداة كمسؤول.")
    p_set = _nvapi_qi(0xA58971A5)
    p_get = _nvapi_qi(0x814B209F)
    handles = _nv_enum_gpus()
    if not (p_set and p_get and handles):
        return {"ok": False, "fans": 0, "reason": "NVAPI fan control unavailable"}

    fn_get = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(p_get)
    fn_set = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)(p_set)

    if enable:
        prev_gpus = []
        total_fans = 0
        for idx, h in enumerate(handles):
            _, info = _nv_read_fan_info(h)
            max_map = {c["id"]: c.get("max_pct", 100) for c in info}
            cbuf = ctypes.create_string_buffer(1452)
            ctypes.c_uint32.from_buffer(cbuf, 0).value = 1452 | (1 << 16)
            rc = fn_get(h, cbuf)
            if rc != 0:
                continue
            cnt = min(32, ctypes.c_uint32.from_buffer(cbuf, 8).value)
            prev_items = []
            for i in range(cnt):
                off = 44 + i * 44
                cid = ctypes.c_uint32.from_buffer(cbuf, off).value
                old_lvl = ctypes.c_uint32.from_buffer(cbuf, off + 4).value
                old_mode = ctypes.c_uint32.from_buffer(cbuf, off + 8).value
                prev_items.append({"id": cid, "level": old_lvl, "mode": old_mode})
                target_lvl = min(int(max_map.get(cid, 100)), max(30, int(level)))
                ctypes.c_uint32.from_buffer(cbuf, off + 4).value = target_lvl
                ctypes.c_uint32.from_buffer(cbuf, off + 8).value = 1  # NvFanControlMode.Manual
            rc_s = fn_set(h, cbuf)
            if rc_s == 0:
                total_fans += cnt
                prev_gpus.append({"gpu": idx, "items": prev_items})
        if total_fans == 0:
            raise RuntimeError("تعذر ضبط مراوح كرت الشاشة عبر تعريف NVIDIA.")
        return {"ok": True, "fans": total_fans, "level": level, "prev_gpus": prev_gpus}

    # Restore automatic firmware curve (or saved values)
    st = active_max_fans() or {}
    saved_map = {g["gpu"]: {it["id"]: it for it in g.get("items", [])} for g in st.get("prev_gpus", [])}
    restored = 0
    for idx, h in enumerate(handles):
        cbuf = ctypes.create_string_buffer(1452)
        ctypes.c_uint32.from_buffer(cbuf, 0).value = 1452 | (1 << 16)
        if fn_get(h, cbuf) != 0:
            continue
        cnt = min(32, ctypes.c_uint32.from_buffer(cbuf, 8).value)
        g_saved = saved_map.get(idx, {})
        for i in range(cnt):
            off = 44 + i * 44
            cid = ctypes.c_uint32.from_buffer(cbuf, off).value
            prev_it = g_saved.get(cid)
            ctypes.c_uint32.from_buffer(cbuf, off + 4).value = int(prev_it["level"]) if prev_it else 0
            ctypes.c_uint32.from_buffer(cbuf, off + 8).value = int(prev_it["mode"]) if prev_it else 0  # Auto=0
        if fn_set(h, cbuf) == 0:
            restored += cnt
    return {"ok": True, "restored": restored}


def gpu_sensors() -> list[dict]:
    """Read live GPU sensors via nvidia-smi if available, falling back to WMI VideoController."""
    gpus: list[dict] = []
    if shutil.which("nvidia-smi"):
        r = util.run(
            [
                "nvidia-smi",
                "--query-gpu=name,temperature.gpu,utilization.gpu,memory.used,memory.total,fan.speed,power.draw,clocks.gr,driver_version",
                "--format=csv,noheader,nounits",
            ],
            timeout=10,
            encoding="utf-8",
        )
        if r.ok and r.out.strip():
            for ln in r.out.strip().splitlines():
                parts = [p.strip() for p in ln.split(",")]
                if len(parts) >= 9:
                    gpus.append({
                        "vendor": "NVIDIA",
                        "name": parts[0],
                        "temp_c": _num(parts[1]),
                        "load_pct": _num(parts[2]),
                        "vram_used_mb": _num(parts[3]),
                        "vram_total_mb": _num(parts[4]),
                        "fan_pct": _num(parts[5]),
                        "power_w": _num(parts[6]),
                        "clock_mhz": _num(parts[7]),
                        "driver": parts[8],
                    })
    if gpus:
        return gpus

    # Fallback: WMI VideoController (works for AMD / Intel / integrated / any GPU)
    rows = util.ps_json(
        "Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | "
        "Select-Object Name,AdapterRAM,DriverVersion,CurrentRefreshRate,CurrentHorizontalResolution,CurrentVerticalResolution"
    )
    for r in rows:
        vram = r.get("AdapterRAM")
        gpus.append({
            "vendor": "WMI",
            "name": r.get("Name") or "GPU",
            "temp_c": None,
            "load_pct": None,
            "vram_used_mb": None,
            "vram_total_mb": round(int(vram) / (1024 * 1024)) if vram else None,
            "fan_pct": None,
            "power_w": None,
            "clock_mhz": None,
            "driver": r.get("DriverVersion") or "—",
            "res": f"{r.get('CurrentHorizontalResolution') or '?'}x{r.get('CurrentVerticalResolution') or '?'} @ {r.get('CurrentRefreshRate') or '?'}Hz",
        })
    return gpus


def _num(s: str):
    try:
        v = float(s)
        return int(v) if v.is_integer() else round(v, 1)
    except (ValueError, TypeError):
        return None


def _static_hw_snapshot(force: bool = False) -> dict:
    """Batch-read CPU, Motherboard, BIOS, RAM DIMMs in 1 PowerShell call and cache it."""
    global _STATIC_HW_CACHE
    now = time.time()
    if not force and _STATIC_HW_CACHE and (now - _STATIC_HW_CACHE[0] < 300.0):
        return _STATIC_HW_CACHE[1]
    script = r"""
$cpu = Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Select-Object -First 1
$mb  = Get-CimInstance Win32_BaseBoard -ErrorAction SilentlyContinue | Select-Object -First 1
$bios = Get-CimInstance Win32_BIOS -ErrorAction SilentlyContinue | Select-Object -First 1
$ram = @(Get-CimInstance Win32_PhysicalMemory -ErrorAction SilentlyContinue | Select-Object DeviceLocator,Manufacturer,PartNumber,Capacity,Speed,ConfiguredClockSpeed,SMBIOSMemoryType)
$bat = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue | Select-Object -First 1 Name,EstimatedChargeRemaining,BatteryStatus
[pscustomobject]@{
  cpu = [pscustomobject]@{
    cpu_name = if($cpu){$cpu.Name.Trim()}else{''}
    cores = if($cpu){$cpu.NumberOfCores}else{0}
    threads = if($cpu){$cpu.NumberOfLogicalProcessors}else{0}
    max_mhz = if($cpu){$cpu.MaxClockSpeed}else{0}
    cur_mhz = if($cpu){$cpu.CurrentClockSpeed}else{0}
    l3_kb = if($cpu){$cpu.L3CacheSize}else{0}
    board = if($mb){("$($mb.Manufacturer) $($mb.Product)").Trim()}else{'—'}
    bios = if($bios){$bios.SMBIOSBIOSVersion}else{'—'}
  }
  ram = $ram
  bat = $bat
} | ConvertTo-Json -Depth 4 -Compress
"""
    r = util.run_ps(script, timeout=30)
    data: dict = {"cpu": {}, "ram": [], "bat": None}
    if r.ok and r.out.strip():
        try:
            obj = json.loads(r.out.strip())
            if isinstance(obj, dict):
                data = obj
        except ValueError:
            pass
    _STATIC_HW_CACHE = (now, data)
    return data


def ram_modules(force: bool = False) -> list[dict]:
    rows = _static_hw_snapshot(force=force).get("ram") or []
    if isinstance(rows, dict):
        rows = [rows]
    out = []
    for r in rows:
        ddr = DDR_TYPES.get(int(r.get("SMBIOSMemoryType") or 0), "RAM")
        speed = int(r.get("Speed") or 0)
        conf = int(r.get("ConfiguredClockSpeed") or speed)
        cap = int(r.get("Capacity") or 0)
        xmp_note = ""
        if ddr == "DDR4" and 0 < conf <= 2666:
            xmp_note = "قد يكون XMP غير مفعّل في BIOS"
        elif ddr == "DDR5" and 0 < conf <= 4800:
            xmp_note = "السرعة الأساسية (تحقق من XMP/EXPO)"
        else:
            xmp_note = "جيد"
        out.append({
            "slot": str(r.get("DeviceLocator") or "—").strip(),
            "maker": str(r.get("Manufacturer") or "—").strip(),
            "part": str(r.get("PartNumber") or "—").strip(),
            "capacity": cap,
            "ddr": ddr,
            "speed_mhz": speed,
            "clock_mhz": conf,
            "xmp_note": xmp_note,
        })
    return out


def cpu_and_board(force: bool = False) -> dict:
    return dict(_static_hw_snapshot(force=force).get("cpu") or {})


def battery_status() -> dict | None:
    r = _static_hw_snapshot().get("bat")
    if not r or not isinstance(r, dict):
        return None
    status_map = {1: "يعمل على البطارية", 2: "موصول بالشاحن", 3: "مشحونة بالكامل", 6: "جاري الشحن"}
    return {
        "name": r.get("Name") or "Battery",
        "percent": int(r.get("EstimatedChargeRemaining") or 0),
        "status": status_map.get(int(r.get("BatteryStatus") or 0), "متصلة"),
    }


def generate_battery_report() -> str:
    out_path = str(util.DATA_DIR / "battery-report.html")
    r = util.run(["powercfg.exe", "/batteryreport", "/output", out_path], timeout=30)
    if not os.path.isfile(out_path):
        raise RuntimeError(r.text or "لم يتمكن Windows من إنشاء تقرير البطارية (غالباً الجهاز مكتبي بدون بطارية).")
    util.info(f"تم إنشاء تقرير صحة البطارية: {out_path}")
    return out_path
