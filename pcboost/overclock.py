"""Hardware-aware Safe Boost, Cooling & Overclocking Controller (CPU / GPU / RAM / Fans / Timer)."""
from __future__ import annotations

import ctypes
import json
import os
import re
import shutil

from . import backup, hardware, ram, settings, sysinfo, tweaks, util

STATE_FILE = util.DATA_DIR / "safe_oc_state.json"
_TIMER_ACTIVE = False


def set_timer_05ms(enable: bool = True) -> dict:
    """Engage or release 0.5ms kernel timer resolution via ntdll.NtSetTimerResolution."""
    global _TIMER_ACTIVE
    cur = ctypes.c_ulong(0)
    try:
        ntdll = ctypes.WinDLL("ntdll.dll")
        rc = ntdll.NtSetTimerResolution(5000, 1 if enable else 0, ctypes.byref(cur))
        ok = rc == 0
        if ok:
            _TIMER_ACTIVE = bool(enable)
        return {"ok": ok, "active": _TIMER_ACTIVE, "resolution_ms": round(cur.value / 10000.0, 3)}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "active": _TIMER_ACTIVE, "error": str(e)}


def active_timer_05ms() -> bool:
    return _TIMER_ACTIVE


def set_max_fans(enable: bool = True, level: int = 100) -> dict:
    """Maximize GPU fans (100% via NVAPI) and enable Active System Cooling Policy (SYSCOOLPOL=1)."""
    if not util.is_admin():
        raise PermissionError(settings.bi(
            "تفعيل أقصى سرعة للمراوح يتطلب تشغيل الأداة كمسؤول.",
            "Max fans requires running PC Boost as Administrator.",
            "La vitesse maximale des ventilateurs nécessite les droits Administrateur.",
        ))

    cur_state = hardware.active_max_fans()
    if enable:
        if cur_state:
            return cur_state
        prev_cool_ac = tweaks._power_ac_query("SUB_PROCESSOR", "SYSCOOLPOL")
        # Set Active Cooling Policy (1) on both AC & DC so system/CPU fans ramp proactively
        util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "SYSCOOLPOL", "1"])
        util.run(["powercfg.exe", "/setdcvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "SYSCOOLPOL", "1"])
        util.run(["powercfg.exe", "/setactive", "SCHEME_CURRENT"])
        tweaks.invalidate_caches()

        nv_res = {"ok": False, "fans": 0}
        try:
            nv_res = hardware.set_gpu_fans_max(True, level=level)
        except Exception as e:  # noqa: BLE001
            util.warn(f"تعذر ضبط مراوح GPU مباشرة: {e}")

        state = {
            "active": True,
            "level": level,
            "prev_cool_ac": prev_cool_ac,
            "gpu_fans": nv_res.get("fans", 0),
            "prev_gpus": nv_res.get("prev_gpus", []),
        }
        hardware._save_fans_state(state)
        util.info(
            f"تم تفعيل التبريد الأقصى (SYSCOOLPOL=Active"
            + (f" + مراوح كرت الشاشة {nv_res['fans']}×{level}%" if nv_res.get("ok") else "") + ")."
        )
        return state

    if not cur_state:
        return {"ok": True, "active": False}
    errs: list[str] = []
    if cur_state.get("prev_gpus") or cur_state.get("gpu_fans"):
        try:
            hardware.set_gpu_fans_max(False)
        except Exception as e:  # noqa: BLE001
            errs.append(str(e))
    prev_cool = cur_state.get("prev_cool_ac")
    if prev_cool is not None:
        util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "SYSCOOLPOL", str(prev_cool)])
        util.run(["powercfg.exe", "/setactive", "SCHEME_CURRENT"])
        tweaks.invalidate_caches()
    hardware._save_fans_state(None)
    util.info("تمت استعادة التحكم التلقائي بالمراوح.")
    return {"ok": True, "active": False, "errors": errs}


def active_safe_boost() -> dict | None:
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) and d.get("active") else None
    except (OSError, ValueError):
        return None


def _save_state(state: dict | None) -> None:
    if state is None:
        try:
            os.remove(STATE_FILE)
        except OSError:
            pass
        return
    tmp = STATE_FILE.with_name(f"{STATE_FILE.name}.{os.getpid()}.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_FILE)


def _is_cpu_unlocked(cpu_name: str) -> tuple[bool, str]:
    n = (cpu_name or "").upper()
    if "INTEL" in n:
        if re.search(r"\bI[3579]-\d{4,5}(KF|KS|K|X|XE)\b", n) or re.search(r"CORE ULTRA \d+ \d{3}K", n):
            return True, settings.bi(
                "المعالج مفتوح المعامل (يدعم كسر السرعة والتيربو المفتوح من BIOS / Intel XTU).",
                "Unlocked CPU multiplier (supports manual OC & open Turbo in BIOS / Intel XTU).",
                "Multiplicateur CPU débloqué (supporte OC manuel / Turbo en BIOS / Intel XTU).",
            )
        return False, settings.bi(
            "المعالج مقفول المعامل مصنعياً — لا يمكن رفع معامل الضرب من النظام، لذلك يتم إطلاق أقصى Turbo Boost وEPP=0 وIdealAggressive وفك الأنوية P+E.",
            "Factory-locked CPU multiplier — OS cannot alter ratio fuses, so PC Boost maximizes sustained Turbo Boost, IdealAggressive ramp, EPP=0 & P+E unparking.",
            "Multiplicateur CPU verrouillé en usine — PC Boost maximise Turbo Boost continu, IdealAggressive, EPP=0 et tous les cœurs P+E.",
        )
    if "AMD" in n or "RYZEN" in n:
        if "X3D" in n:
            return False, settings.bi(
                "معالج X3D حساس للفولتية ومقيّد مصنعياً — يقتصر الرفع على Turbo وEPP الآمنين.",
                "X3D chip has factory voltage lock — boost optimizes Turbo bins and EPP=0 safely.",
                "Processeur X3D verrouillé en tension — boost limité au Turbo et EPP=0 sûrs.",
            )
        if re.search(r"\b\d{4}(U|H|HS)\b", n):
            return False, settings.bi(
                "معالج لابتوب مقيّد حرارياً — يقتصر الرفع على استجابة التيربو الآمنة.",
                "Mobile/thermal-limited CPU — optimizes safe Turbo response and EPP.",
                "CPU portable limité thermiquement — optimise la réactivité Turbo.",
            )
        if "RYZEN" in n:
            return True, settings.bi(
                "المعالج يدعم رفع حدود التيربو الآمن (PBO/Turbo) من BIOS / Ryzen Master.",
                "CPU supports PBO / Turbo tuning via BIOS / AMD Ryzen Master.",
                "Le CPU supporte PBO / Turbo via BIOS / AMD Ryzen Master.",
            )
    return False, settings.bi(
        "لم يتم التحقق من فتح معامل المعالج — يقتصر الرفع على إعدادات التيربو والاستجابة الآمنة.",
        "CPU unlock status unverified — applies safe Turbo, IdealAggressive & EPP tuning.",
        "Statut de déblocage non vérifié — réglages Turbo et EPP sûrs appliqués.",
    )


def _nvidia_power_info() -> dict | None:
    if not shutil.which("nvidia-smi"):
        return None
    r = util.run(
        [
            "nvidia-smi",
            "--query-gpu=name,power.default_limit,power.limit,power.max_limit,temperature.gpu,clocks.max.gr,clocks.max.mem",
            "--format=csv,noheader,nounits",
        ],
        timeout=15,
    )
    if not r.ok or not r.out.strip():
        return None
    parts = [p.strip() for p in r.out.strip().splitlines()[0].split(",")]
    if len(parts) < 7:
        return None

    def _f(v):
        try:
            return float(v)
        except ValueError:
            return None

    return {
        "name": parts[0],
        "default_w": _f(parts[1]),
        "current_w": _f(parts[2]),
        "max_w": _f(parts[3]),
        "temp_c": _f(parts[4]),
        "max_core_mhz": _f(parts[5]),
        "max_mem_mhz": _f(parts[6]),
    }


def _ram_bios_hint(board: str, mods: list[dict]) -> str:
    b = (board or "").upper()
    ddr = mods[0]["ddr"] if mods else "RAM"
    xmp_name = "EXPO / DOCP" if "AMD" in b else "XMP"
    if "ASUS" in b:
        path = f"Del/F2 -> F7 (Advanced) -> Ai Tweaker -> Ai Overclock Tuner -> {xmp_name} I"
    elif "MSI" in b:
        path = f"Del -> F7 (Advanced) -> OC -> Extreme Memory Profile ({xmp_name}) -> Enabled"
    elif "GIGABYTE" in b:
        path = f"Del -> Tweaker -> Extreme Memory Profile ({xmp_name}) -> Profile 1"
    elif "ASROCK" in b:
        path = f"F2/Del -> OC Tweaker -> DRAM Configuration -> Load {xmp_name} Setting"
    else:
        path = f"BIOS -> Enable {xmp_name} / DOCP profile"
    return f"{path} ({ddr})."


def inspect_capabilities(cb: dict | None = None, mods: list[dict] | None = None, gpus: list[dict] | None = None) -> dict:
    """Detect CPU, GPU, Fan cooling, and RAM overclocking/safe-boost capabilities on this machine."""
    cb = cb if cb is not None else hardware.cpu_and_board()
    cpu_name = cb.get("cpu_name") or sysinfo.cpu_name()
    board_name = cb.get("board") or "—"
    cpu_unlocked, cpu_note = _is_cpu_unlocked(cpu_name)

    # GPU inspection
    nv = _nvidia_power_info()
    fans_info = hardware.gpu_fan_caps()
    if nv:
        temp = nv["temp_c"] or 0.0
        safe_temp = temp < 78.0
        def_w = nv["default_w"] or 0.0
        max_w = nv["max_w"] or 0.0
        max_core = int(round(nv["max_core_mhz"] or 0))
        max_mem = int(round(nv["max_mem_mhz"] or 0))
        pl_headroom = safe_temp and (max_w > def_w + 1.0)
        safe_target_w = round(min(max_w, def_w * 1.12), 1) if pl_headroom else def_w
        if not safe_temp:
            gpu_note = settings.bi(
                f"حرارة الكرت مرتفعة ({temp:.0f}°C ≥ 78°C) — لن يتم رفع الطاقة أو قفل التردد حفاظاً على الكرت (شغّل المراوح 100%).",
                f"GPU temp is elevated ({temp:.0f}°C >= 78°C) — power/clock lock paused for safety (enable 100% fans).",
                f"Température GPU élevée ({temp:.0f}°C >= 78°C) — verrouillage limité par sécurité.",
            )
        elif pl_headroom:
            gpu_note = settings.bi(
                f"يدعم رفع حد الطاقة من {def_w:.0f}W إلى {safe_target_w:.0f}W (الأقصى {max_w:.0f}W)"
                + (f" + تثبيت Boost حتى {max_core} MHz" if max_core else "") + ".",
                f"Supports Power Limit boost {def_w:.0f}W -> {safe_target_w:.0f}W (max {max_w:.0f}W)"
                + (f" + Boost clock lock up to {max_core} MHz" if max_core else "") + ".",
                f"Supporte hausse limite puissance {def_w:.0f}W -> {safe_target_w:.0f}W (max {max_w:.0f}W)"
                + (f" + Boost jusqu'à {max_core} MHz" if max_core else "") + ".",
            )
        else:
            gpu_note = settings.bi(
                f"يعمل عند الحد المصنعي للطاقة ({def_w:.0f}W) — يدعم تحسين الاستجابة (MSI High + HAGS + ASPM Off)"
                + (f" وتثبيت Boost حتى {max_core} MHz / ذاكرة {max_mem} MHz" if max_core and max_mem else "") + ".",
                f"Running at stock power limit ({def_w:.0f}W) — supports MSI High + HAGS + ASPM Off"
                + (f" & Boost clock lock up to {max_core} MHz / mem {max_mem} MHz" if max_core and max_mem else "") + ".",
                f"Limite d'alimentation d'origine ({def_w:.0f}W) — supporte MSI High + HAGS + ASPM Off"
                + (f" et verrouillage Boost {max_core} MHz / mém. {max_mem} MHz" if max_core and max_mem else "") + ".",
            )
        gpu_info = {
            "name": nv["name"],
            "vendor": "NVIDIA",
            "temp_c": temp,
            "safe_temp": safe_temp,
            "default_w": def_w,
            "current_w": nv["current_w"],
            "max_w": max_w,
            "max_core_mhz": max_core,
            "max_mem_mhz": max_mem,
            "can_lock_clocks": safe_temp and max_core > 0 and max_mem > 0,
            "pl_headroom": pl_headroom,
            "safe_target_w": safe_target_w,
            "note": gpu_note,
        }
    else:
        gpus = gpus if gpus is not None else hardware.gpu_sensors()
        gname = gpus[0]["name"] if gpus else "كرت الشاشة"
        gpu_info = {
            "name": gname,
            "vendor": "Other",
            "temp_c": gpus[0].get("temp_c") if gpus else None,
            "safe_temp": True,
            "default_w": None,
            "current_w": None,
            "max_w": None,
            "max_core_mhz": None,
            "max_mem_mhz": None,
            "can_lock_clocks": False,
            "pl_headroom": False,
            "safe_target_w": None,
            "note": settings.bi(
                "هذا الكرت لا يدعم تحكم nvidia-smi — سيتم تطبيق تحسينات استجابة الرسوميات (MSI High + HAGS + PCIe ASPM Off).",
                "GPU does not expose nvidia-smi — OS latency optimizations (MSI High + HAGS + PCIe ASPM Off) still apply.",
                "Ce GPU ne supporte pas nvidia-smi — optimisations MSI High + HAGS + PCIe ASPM Off appliquées.",
            ),
        }

    # RAM inspection (uses real clock_mhz / speed_mhz from hardware.ram_modules)
    mods = mods if mods is not None else hardware.ram_modules()
    clocks = [m["clock_mhz"] for m in mods if m.get("clock_mhz")]
    rated = [m["speed_mhz"] for m in mods if m.get("speed_mhz")]
    ram_clock = max(clocks) if clocks else None
    ram_rated = max(rated) if rated else None
    xmp_active = all(m.get("xmp_note") == "جيد" for m in mods) if mods else False
    total_gb = round(sum(m.get("capacity", 0) for m in mods) / (1024 ** 3), 1) if mods else None
    bios_hint = _ram_bios_hint(board_name, mods)

    if ram_clock:
        if xmp_active:
            ram_note = settings.bi(
                f"السرعة الفعلية: {ram_clock} MHz (XMP/EXPO مفعّل ✔ — {total_gb or '?'} GB). من Windows يمكن تحسين تدفق الذاكرة وزمن الوصول (IoPageLockLimit + NoPaging + NTFS).",
                f"Active clock: {ram_clock} MHz (XMP/EXPO ON ✔ — {total_gb or '?'} GB). Windows optimizes throughput & latency (IoPageLockLimit + NoPaging + NTFS).",
                f"Fréquence réelle : {ram_clock} MHz (XMP/EXPO actif ✔ — {total_gb or '?'} Go). Optimisation IoPageLockLimit + NoPaging + NTFS.",
            )
        else:
            ram_note = settings.bi(
                f"السرعة الفعلية: {ram_clock} MHz (قد يكون XMP غير مفعّل — أقصى سرعة شريحة {ram_rated or ram_clock} MHz). {bios_hint}",
                f"Active clock: {ram_clock} MHz (XMP may be off — rated {ram_rated or ram_clock} MHz). {bios_hint}",
                f"Fréquence réelle : {ram_clock} MHz (XMP possiblement inactif — max {ram_rated or ram_clock} MHz). {bios_hint}",
            )
    else:
        ram_note = settings.bi(
            f"تعديل تردد الرام (XMP/EXPO) يتم من BIOS فقط: {bios_hint}",
            f"RAM clock / XMP / EXPO can only be changed in BIOS: {bios_hint}",
            f"La fréquence RAM (XMP/EXPO) se règle dans le BIOS : {bios_hint}",
        )

    return {
        "cpu": {
            "name": cpu_name,
            "board": board_name,
            "unlocked": cpu_unlocked,
            "cores": cb.get("cores"),
            "threads": cb.get("threads"),
            "max_mhz": cb.get("max_mhz"),
            "note": cpu_note,
        },
        "gpu": gpu_info,
        "fans": fans_info,
        "ram": {
            "modules": len(mods),
            "total_gb": total_gb,
            "speed_mhz": ram_clock,
            "rated_mhz": ram_rated,
            "xmp_active": xmp_active,
            "bios_hint": bios_hint,
            "oc_from_os": False,
            "note": ram_note,
        },
    }


def apply_safe_boost(
    cpu_turbo: bool = True,
    cpu_no_idle: bool = False,
    ram_tuning: bool = True,
    gpu_tuning: bool = True,
    gpu_lock_clocks: bool = False,
    max_fans: bool = False,
    timer_05ms: bool = False,
) -> dict:
    """Apply customizable, reversible performance & cooling boosts for CPU, RAM, GPU, Fans, and Timer."""
    if not util.is_admin():
        raise PermissionError(settings.bi(
            "الرفع الآمن وكسر الاستجابة يحتاج تشغيل الأداة كمسؤول.",
            "Safe Boost & Overclock requires running PC Boost as Administrator.",
            "Safe Boost & Overclock nécessite les droits Administrateur.",
        ))
    if active_safe_boost():
        raise RuntimeError(settings.bi(
            "وضع الرفع الآمن مفعل حالياً بالفعل — أوقفه أولاً قبل تغيير الإعدادات.",
            "Safe Boost is already active — disable it first before changing options.",
            "Safe Boost est déjà actif — désactivez-le d'abord.",
        ))

    caps = inspect_capabilities()
    journal = backup.load_journal()
    applied_tweaks: list[str] = []
    actions_done: list[str] = []

    def _apply_list(ids: list[str]) -> None:
        for tid in ids:
            t = tweaks.TWEAKS_BY_ID.get(tid)
            if not t or not t.applicable():
                continue
            if tid not in journal:
                try:
                    tweaks.apply(t, export=False)
                    applied_tweaks.append(tid)
                    journal[tid] = True
                except Exception as e:  # noqa: BLE001
                    util.warn(f"تخطي {t.title}: {e}")

    # 0. Max Fans Cooling first (keeps thermal headroom open before clocks lock)
    started_max_fans = False
    if max_fans and not hardware.active_max_fans():
        fres = set_max_fans(True, level=100)
        started_max_fans = bool(fres.get("active"))
        actions_done.append(
            settings.bi(
                "التبريد الأقصى: تفعيل Active Cooling"
                + (f" + رفع مراوح كرت الشاشة ({fres['gpu_fans']}) إلى 100%" if fres.get("gpu_fans") else ""),
                "Max Cooling: Active Cooling ON"
                + (f" + GPU Fans ({fres['gpu_fans']}) set to 100%" if fres.get("gpu_fans") else ""),
                "Refroidissement Max : Active Cooling"
                + (f" + Ventilateurs GPU ({fres['gpu_fans']}) à 100%" if fres.get("gpu_fans") else ""),
            )
        )

    # 1. CPU Turbo / EPP / Unparking / Turbo Hold / optional C-States Off + IRQ8
    prev_boost_mode = None
    if cpu_turbo or cpu_no_idle:
        prev_boost_mode = tweaks._power_ac_query("SUB_PROCESSOR", "PERFBOOSTMODE")
        cpu_ids = ["power_plan", "cpu_unpark", "cpu_epp_max", "cpu_boost_aggressive", "cpu_turbo_hold", "power_throttling", "win32_priority"]
        if cpu_no_idle:
            cpu_ids.extend(["cpu_no_idle", "irq_cmos_prio"])
        _apply_list(cpu_ids)
        util.run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PERFBOOSTMODE", "2"])
        util.run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PROCTHROTTLEMAX", "100"])
        util.run(["powercfg", "/setactive", "SCHEME_CURRENT"])
        actions_done.append(
            settings.bi(
                "المعالج: تفعيل Turbo Aggressive + IdealAggressive + EPP=0 + فك الأنوية P+E"
                + (" + منع الخمول (C-States Off) + IRQ8" if cpu_no_idle else ""),
                "CPU: Turbo Aggressive + IdealAggressive + EPP=0 + P+E Core Unparking"
                + (" + C-States Idle Off + IRQ8" if cpu_no_idle else ""),
                "CPU : Turbo Aggressive + IdealAggressive + EPP=0 + P+E Déparqués"
                + (" + C-States Off + IRQ8" if cpu_no_idle else ""),
            )
        )

    # 2. RAM, NVMe & Network Latency/Throughput Tuning
    if ram_tuning:
        mem_gb = caps["ram"].get("total_gb") or (sysinfo.memory()["total"] / (1024 ** 3))
        ram_ids = ["no_paging_exec", "ntfs_mem", "nvme_no_throttle", "net_tcp_pro"]
        if mem_gb >= 12:
            ram_ids.append("ram_iopagelock")
        if mem_gb >= 15.5:
            ram_ids.append("mem_comp_off")
        _apply_list(ram_ids)
        freed = ram.clean_ram(flush_standby=True)["freed"]
        actions_done.append(
            settings.bi(
                "الرامات والتخزين والشبكة: NoPaging + NTFS + NVMe NoIdle + TCP Pro"
                + (" + IoPageLockLimit 128MB" if mem_gb >= 12 else "")
                + f" + تفريغ {util.fmt_size(freed)}",
                "RAM, Storage & Net: NoPaging + NTFS + NVMe NoIdle + TCP Pro"
                + (" + IoPageLockLimit 128MB" if mem_gb >= 12 else "")
                + f" + Freed {util.fmt_size(freed)}",
                "RAM, Stockage & Réseau : NoPaging + NTFS + NVMe NoIdle + TCP Pro"
                + (" + IoPageLockLimit 128Mo" if mem_gb >= 12 else "")
                + f" + Libéré {util.fmt_size(freed)}",
            )
        )

    # 3. GPU Response + Power Limit + optional Tight Boost Clock Lock
    prev_gpu_w = None
    locked_gpu_clocks = False
    if gpu_tuning or gpu_lock_clocks:
        _apply_list([
            "gpu_msi", "gpu_msi_high", "gpu_sched", "dx_windowed_opt",
            "pcie_aspm_off", "mmcss_gaming", "mmcss_max", "mpo_disable", "gpu_tdr_resilient",
        ])
        gpu = caps["gpu"]
        if gpu.get("pl_headroom") and gpu.get("safe_temp") and gpu.get("safe_target_w"):
            target_w = int(round(gpu["safe_target_w"]))
            r = util.run(["nvidia-smi", "-pl", str(target_w)], timeout=15)
            if r.ok:
                prev_gpu_w = int(round(gpu["current_w"] or gpu["default_w"] or target_w))
                actions_done.append(settings.bi(
                    f"كرت الشاشة: رفع حد الطاقة إلى {target_w}W + MSI High + HAGS + ASPM Off",
                    f"GPU: Power Limit {target_w}W + MSI High + HAGS + ASPM Off",
                    f"GPU : Limite d'alimentation {target_w}W + MSI High + HAGS + ASPM Off",
                ))
            else:
                actions_done.append(settings.bi(
                    "كرت الشاشة: تفعيل MSI High + HAGS + PCIe ASPM Off + MMCSS Max + TDR 10s",
                    "GPU: MSI High + HAGS + PCIe ASPM Off + MMCSS Max + TDR 10s",
                    "GPU : MSI High + HAGS + PCIe ASPM Off + MMCSS Max + TDR 10s",
                ))
        else:
            actions_done.append(settings.bi(
                "كرت الشاشة: تفعيل MSI High + HAGS + ASPM Off + DirectX Flip + MMCSS Max + TDR 10s",
                "GPU: MSI High + HAGS + ASPM Off + DirectX Flip + MMCSS Max + TDR 10s",
                "GPU : MSI High + HAGS + ASPM Off + DirectX Flip + MMCSS Max + TDR 10s",
            ))

        if gpu_lock_clocks:
            if gpu.get("vendor") == "NVIDIA" and gpu.get("can_lock_clocks"):
                max_core = int(gpu["max_core_mhz"])
                ratio = 0.88 if max_fans else 0.82
                floor_core = max(1200, int(round(max_core * ratio / 15.0) * 15))
                max_mem = int(gpu["max_mem_mhz"])
                r1 = util.run(["nvidia-smi", "-lgc", f"{floor_core},{max_core}"], timeout=15)
                r2 = util.run(["nvidia-smi", "-lmc", f"{max_mem},{max_mem}"], timeout=15)
                if r1.ok or r2.ok:
                    locked_gpu_clocks = True
                    actions_done.append(settings.bi(
                        f"تثبيت بوست الكرت: النواة {floor_core}–{max_core} MHz والذاكرة {max_mem} MHz",
                        f"GPU Clocks Locked: Core {floor_core}–{max_core} MHz, Memory {max_mem} MHz",
                        f"Fréquences GPU verrouillées : Cœur {floor_core}–{max_core} MHz, Mémoire {max_mem} MHz",
                    ))
                else:
                    actions_done.append(settings.bi(
                        "تعذر قفل تردد الكرت من التعريف (تم تطبيق تحسينات الاستجابة فقط)",
                        "GPU clock lock unavailable on driver (latency & MSI tweaks applied)",
                        "Verrouillage horloge GPU indisponible sur ce pilote (latence appliquée)",
                    ))
            else:
                actions_done.append(settings.bi(
                    "لم يُقفل تردد الكرت (إما غير مدعوم أو الحرارة ≥ 78°C)",
                    "GPU clock lock skipped (unsupported or temp ≥ 78°C)",
                    "Verrouillage GPU ignoré (non supporté ou temp ≥ 78°C)",
                ))

    # 4. 0.5ms Precision OS Kernel Timer
    started_timer = False
    if timer_05ms and not active_timer_05ms():
        tr = set_timer_05ms(True)
        if tr.get("ok"):
            started_timer = True
            ms_v = tr.get("resolution_ms", 0.5)
            actions_done.append(settings.bi(
                f"مؤقت النواة الدقيق: {ms_v} ms (استجابة فورية للإطارات)",
                f"Precision Kernel Timer: {ms_v} ms active (instant frame pacing)",
                f"Minuterie noyau précise : {ms_v} ms active",
            ))

    if not caps["cpu"]["unlocked"]:
        actions_done.append(settings.bi(
            "ملاحظة: المعالج مقفول المعامل مصنعياً — رفع التردد اليدوي أو XMP للرام يتم من BIOS فقط.",
            "Note: CPU multiplier is factory-locked — manual ratio OC and RAM XMP require BIOS.",
            "Note : multiplicateur CPU verrouillé en usine — l'OC manuel et XMP exigent le BIOS.",
        ))

    tweaks.invalidate_caches()
    state = {
        "active": True,
        "applied_tweaks": applied_tweaks,
        "prev_boost_mode": prev_boost_mode,
        "prev_gpu_w": prev_gpu_w,
        "locked_gpu_clocks": locked_gpu_clocks,
        "started_max_fans": started_max_fans,
        "started_timer_05ms": started_timer,
        "actions": actions_done,
    }
    _save_state(state)
    util.info("تم تطبيق حزمة كسر الاستجابة والتعزيز الاحترافي (CPU / RAM / GPU / Fans).")
    return state


def revert_safe_boost() -> dict:
    if not util.is_admin():
        raise PermissionError(settings.bi(
            "إلغاء الرفع الآمن يحتاج تشغيل الأداة كمسؤول.",
            "Reverting Safe Boost requires Administrator privileges.",
            "Annuler Safe Boost nécessite les droits Administrateur.",
        ))
    st = active_safe_boost()
    if not st:
        raise LookupError(settings.bi(
            "الرفع الآمن غير مفعل حالياً.",
            "Safe Boost is not currently active.",
            "Safe Boost n'est pas actif actuellement.",
        ))

    errs: list[str] = []
    if st.get("started_timer_05ms"):
        set_timer_05ms(False)

    if st.get("started_max_fans") and hardware.active_max_fans():
        try:
            set_max_fans(False)
        except Exception as e:  # noqa: BLE001
            errs.append(f"fans: {e}")

    for tid in reversed(st.get("applied_tweaks", [])):
        try:
            if tid in backup.load_journal():
                tweaks.undo(tid)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{tid}: {e}")

    prev_boost = st.get("prev_boost_mode")
    if prev_boost is not None:
        util.run(["powercfg", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PERFBOOSTMODE", str(prev_boost)])
        util.run(["powercfg", "/setactive", "SCHEME_CURRENT"])

    if st.get("locked_gpu_clocks"):
        util.run(["nvidia-smi", "-rgc"], timeout=15)
        util.run(["nvidia-smi", "-rmc"], timeout=15)

    if st.get("prev_gpu_w"):
        util.run(["nvidia-smi", "-pl", str(st["prev_gpu_w"])], timeout=15)

    tweaks.invalidate_caches()
    _save_state(None)
    util.info("تم إلغاء التعزيز واستعادة الإعدادات الأصلية والمراوح التلقائية.")
    return {"ok": True, "errors": errs}


# =========================================================================== v1.1.0: GPU Fan Curve, Power Limit, CPU Profiles & Thermal Failsafe
FAN_CURVE_FILE = util.DATA_DIR / "fan_curve.json"
CPU_PROFILE_FILE = util.DATA_DIR / "cpu_profile.json"

FAN_CURVE_PRESETS: dict[str, list[list[int]]] = {
    "auto": [],
    "silent": [[40, 30], [60, 45], [75, 65], [85, 90]],
    "balanced": [[40, 35], [58, 55], [70, 75], [80, 100]],
    "aggressive": [[35, 50], [50, 70], [65, 90], [75, 100]],
    "max": [[0, 100]],
}

CPU_PROFILES: dict[str, dict] = {
    "silent": {"boost": 0, "cool": 0, "epp": 70},
    "balanced": {"boost": 1, "cool": 1, "epp": 33},
    "performance": {"boost": 2, "cool": 1, "epp": 0},
    "max_cooling": {"boost": 3, "cool": 1, "epp": 0},
}

_FAN_CURVE_STOP = None
_FAN_CURVE_THREAD = None
_LAST_FAILSAFE_AT = 0.0


def _interpolate_fan_pct(temp_c: float, points: list[list[int]]) -> int:
    if not points:
        return 0
    pts = sorted([(int(t), max(30, min(100, int(p)))) for t, p in points], key=lambda x: x[0])
    if temp_c <= pts[0][0]:
        return pts[0][1]
    if temp_c >= pts[-1][0]:
        return pts[-1][1]
    for (t0, p0), (t1, p1) in zip(pts, pts[1:]):
        if t0 <= temp_c <= t1:
            if t1 == t0:
                return p1
            ratio = (temp_c - t0) / (t1 - t0)
            return max(30, min(100, int(round(p0 + ratio * (p1 - p0)))))
    return pts[-1][1]


def get_fan_curve() -> dict:
    try:
        d = json.loads(FAN_CURVE_FILE.read_text(encoding="utf-8"))
        if isinstance(d, dict) and d.get("preset") in FAN_CURVE_PRESETS:
            return d
    except (OSError, ValueError):
        pass
    return {"preset": "auto", "points": [], "active": False}


def _stop_fan_curve_loop() -> None:
    global _FAN_CURVE_STOP, _FAN_CURVE_THREAD
    if _FAN_CURVE_STOP is not None:
        _FAN_CURVE_STOP.set()
    _FAN_CURVE_STOP = None
    _FAN_CURVE_THREAD = None


def set_fan_curve(preset: str = "auto", points: list[list[int]] | None = None) -> dict:
    """Apply a live temperature->fan% curve (NVAPI) or restore Auto firmware curve."""
    import threading
    import time

    global _FAN_CURVE_STOP, _FAN_CURVE_THREAD

    if not util.is_admin():
        raise PermissionError(settings.bi(
            "التحكم بمنحنى المراوح يتطلب تشغيل الأداة كمسؤول.",
            "GPU Fan Curve control requires running PC Boost as Administrator.",
            "Le contrôle de la courbe ventilateur nécessite les droits Administrateur.",
        ))

    preset = preset if preset in FAN_CURVE_PRESETS else "auto"
    _stop_fan_curve_loop()

    if preset == "auto":
        try:
            hardware.set_gpu_fans_max(False)
        except Exception:
            pass
        hardware._save_fans_state(None)
        data = {"preset": "auto", "points": [], "active": False}
        FAN_CURVE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
        util.info("تمت استعادة التحكم التلقائي بالمراوح.")
        return data

    curve_pts = points if (points and len(points) >= 1) else FAN_CURVE_PRESETS[preset]
    # Apply immediately based on current GPU temp
    gpus = hardware.gpu_sensors()
    cur_temp = float(gpus[0]["temp_c"]) if (gpus and gpus[0].get("temp_c") is not None) else 60.0
    target_pct = _interpolate_fan_pct(cur_temp, curve_pts)
    hardware.set_gpu_fans_max(True, level=target_pct)

    data = {"preset": preset, "points": curve_pts, "active": True, "last_pct": target_pct, "last_temp": cur_temp}
    FAN_CURVE_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

    stop_ev = threading.Event()
    _FAN_CURVE_STOP = stop_ev

    def _loop() -> None:
        last_applied = target_pct
        while not stop_ev.wait(3.0):
            try:
                gs = hardware.gpu_sensors()
                if not gs or gs[0].get("temp_c") is None:
                    continue
                t = float(gs[0]["temp_c"])
                pct = _interpolate_fan_pct(t, curve_pts)
                if abs(pct - last_applied) >= 3:
                    hardware.set_gpu_fans_max(True, level=pct)
                    last_applied = pct
                check_thermal_failsafe(gpu_temp=t)
            except Exception:
                pass

    th = threading.Thread(target=_loop, daemon=True, name="pcboost-fan-curve")
    _FAN_CURVE_THREAD = th
    th.start()
    return data


def set_gpu_power_limit(watts: int | None = None) -> dict:
    """Set NVIDIA GPU Power Limit (in Watts) within safe driver bounds, or reset to stock default."""
    if not util.is_admin():
        raise PermissionError(settings.bi(
            "تعديل حد طاقة كرت الشاشة يتطلب صلاحيات المسؤول.",
            "Adjusting GPU Power Limit requires Administrator privileges.",
            "Modifier la limite de puissance GPU nécessite les droits Administrateur.",
        ))
    nv = _nvidia_power_info()
    if not nv:
        raise RuntimeError(settings.bi(
            "التحكم بحد الطاقة متاح لبطاقات NVIDIA عبر nvidia-smi فقط.",
            "Power Limit control is available for NVIDIA GPUs via nvidia-smi only.",
            "Le contrôle de puissance est disponible uniquement pour les GPU NVIDIA.",
        ))
    def_w = int(round(nv["default_w"] or 0))
    max_w = int(round(nv["max_w"] or def_w))
    min_w = max(50, int(round(def_w * 0.6))) if def_w else 50
    target = def_w if watts is None else max(min_w, min(max_w, int(watts)))
    r = util.run(["nvidia-smi", "-pl", str(target)], timeout=15)
    if not r.ok:
        raise RuntimeError(r.text or "nvidia-smi -pl failed")
    return {"watts": target, "default_w": def_w, "min_w": min_w, "max_w": max_w}


def active_cpu_profile() -> str:
    try:
        d = json.loads(CPU_PROFILE_FILE.read_text(encoding="utf-8"))
        if isinstance(d, dict) and d.get("profile") in CPU_PROFILES:
            return d["profile"]
    except (OSError, ValueError):
        pass
    return "balanced"


def apply_cpu_profile(profile_id: str) -> dict:
    """Apply one of 4 CPU thermal & Turbo profiles (silent | balanced | performance | max_cooling)."""
    if not util.is_admin():
        raise PermissionError(settings.bi(
            "تغيير وضع المعالج والتبريد يتطلب صلاحيات المسؤول.",
            "Changing CPU thermal & Turbo profile requires Administrator privileges.",
            "Changer le profil CPU/refroidissement nécessite les droits Administrateur.",
        ))
    if profile_id not in CPU_PROFILES:
        raise ValueError("Unknown CPU profile")
    p = CPU_PROFILES[profile_id]
    util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PERFBOOSTMODE", str(p["boost"])])
    util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "SYSCOOLPOL", str(p["cool"])])
    util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", "SUB_PROCESSOR", "PERFEPP", str(p["epp"])])
    util.run(["powercfg.exe", "/setactive", "SCHEME_CURRENT"])
    tweaks.invalidate_caches()
    CPU_PROFILE_FILE.write_text(json.dumps({"profile": profile_id}, indent=2), encoding="utf-8")
    return {"profile": profile_id, **p}


def check_thermal_failsafe(gpu_temp: float | None = None, limit_c: float = 85.0) -> bool:
    """Auto-disengage OC and ramp fans to 100% if GPU reaches critical temperature (>= 85°C)."""
    import time

    global _LAST_FAILSAFE_AT
    if not active_safe_boost():
        return False
    now = time.time()
    if now - _LAST_FAILSAFE_AT < 30.0:
        return False
    if gpu_temp is None:
        gs = hardware.gpu_sensors()
        if not gs or gs[0].get("temp_c") is None:
            return False
        gpu_temp = float(gs[0]["temp_c"])
    if gpu_temp < limit_c:
        return False
    _LAST_FAILSAFE_AT = now
    try:
        revert_safe_boost()
    except Exception:
        pass
    try:
        set_max_fans(True, level=100)
    except Exception:
        pass
    util.warn(settings.bi(
        f"⚠ الأمان الحراري: وصلت حرارة GPU إلى {gpu_temp:.0f}°C — تم فك كسر السرعة تلقائياً ورفع المراوح إلى 100%.",
        f"⚠ Thermal Failsafe: GPU reached {gpu_temp:.0f}°C — OC automatically disengaged and fans set to 100%.",
        f"⚠ Sécurité thermique : GPU à {gpu_temp:.0f}°C — OC désactivé et ventilateurs à 100%.",
    ))
    return True
