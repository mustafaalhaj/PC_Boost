"""One-click reversible optimization modes & packs (Safe, Balanced, Gaming, Fast Copy, Ultra Max, Extreme Turbo)."""
from __future__ import annotations

import datetime as dt
import json
import os
from dataclasses import dataclass

from . import backup, hardware, overclock, processes, ram, settings, tweaks, util

STATE_FILE = util.DATA_DIR / "active_mode.json"


@dataclass
class ModeDef:
    id: str
    title: str
    subtitle: str
    bullets: list[str]
    needs_admin: bool
    accent: str
    supports_fans: bool = False


MODES: list[ModeDef] = [
    ModeDef(
        "max_perf",
        "الحزمة الآمنة الشاملة (Safe Pack)",
        "تطبّق كل التعديلات الآمنة المستحسنة (أداء + خصوصية + خدمات) بضغطة واحدة بدون أي مخاطرة.",
        [
            "تفعيل خطة الطاقة «الأداء الفائق» وتسريع الواجهة والقوائم والإقلاع",
            "تفعيل وضع الألعاب وإيقاف Game DVR ومنع الإعلانات والبحث الشبكي في ابدأ",
            "تعطيل خدمات التتبع الآمنة غير الضرورية (DiagTrack، MapsBroker، Fax...)",
            "إيقاف خوادم Gradle الخاملة وتفريغ الذاكرة (RAM + Standby)",
            "آمنة 100% — وزر «إلغاء الوضع» يعيد كل شيء لحالته الأصلية",
        ],
        needs_admin=True,
        accent="#12e3c2",
    ),
    ModeDef(
        "balanced_pro",
        "الحزمة المتوسطة الاحترافية (Balanced Pack)",
        "مزيج قوي ومتوازن: كل الحزمة الآمنة + تحسينات SSD وGPU والشبكة بدون زيادة حرارة أو إيقاف حماية.",
        [
            "كل تعديلات الحزمة الآمنة + تسريع NTFS/NVMe (LastAccess + 8.3 + memoryusage=2)",
            "تفعيل HAGS + DirectX Flip VRR + إيقاف MPO + أولوية MMCSS Pro",
            "منع تعليق USB وتوفير طاقة الشبكة ومنع عمل Chrome/Edge بالخلفية",
            "تعطيل مهام التتبع المجدولة وإيقاف P2P لتحديثات Windows + تفريغ RAM",
            "لا يرفع حرارة الخمول — مناسب للاستخدام اليومي الدائم مع تراجع كامل",
        ],
        needs_admin=True,
        accent="#38bdf8",
    ),
    ModeDef(
        "fast_copy",
        "وضع النسخ ونقل الملفات السريع (Fast Copy)",
        "مصمم خصيصاً لتسريع نسخ ونقل الملفات الضخمة والألعاب والمشاريع (خصوصاً إلى سطح المكتب).",
        [
            "إيقاف OneDrive مؤقتاً حتى لا يزاحم النسخ بالرفع السحابي",
            "إغلاق برامج التورنت (uTorrent / qBittorrent) لتفريغ عرض نطاق القرص",
            "توسيع كاش NTFS ومنع خمول USB وإيقاف الفهرسة WSearch مؤقتاً (عند صلاحية المسؤول)",
            "تحرير الذاكرة (RAM + Standby) لتسريع التخزين المؤقت للنسخ",
            "زر «إلغاء الوضع» يعيد تشغيل OneDrive والفهرسة وكل الإعدادات تلقائياً",
        ],
        needs_admin=False,
        accent="#00d4ff",
    ),
    ModeDef(
        "gaming",
        "حزمة الألعاب الاحترافية (Gaming Pro)",
        "يطلق قوة المعالج والكرت والشبكة بأقل زمن استجابة (Input Lag / Ping) ويوقف المشتتات.",
        [
            "المعالج: خطة الأداء الفائق + Turbo Aggressive + EPP=0 + فك ركن الأنوية P+E",
            "الرسوميات: GPU MSI High + HAGS + PCIe ASPM Off + MMCSS Max + إيقاف MPO",
            "التحكم والشبكة: ماوس Raw 1:1 + تعطيل Nagle + TCP Pro + إيقاف توفير طاقة NIC/USB",
            "النظام: مؤقت النواة الدقيق 0.5ms + إيقاف Game DVR + إيقاف OneDrive وGradle + تفريغ RAM",
            "زر «إلغاء الوضع» يعيد خطة الطاقة والمؤقت وOneDrive وكل الإعدادات",
        ],
        needs_admin=True,
        accent="#8dff5e",
    ),
    ModeDef(
        "ultra_max",
        "حزمة أقصى أداء للنظام (Max Everything)",
        "أقوى حزمة شاملة للنظام والعتاد والشبكة والتخزين في الأداة (بدون تثبيت خمول CPU أو ضوضاء مراوح).",
        [
            "تدمج الحزمة الآمنة + المتوسطة + الألعاب + جميع تعديلات SSD وTCP Pro",
            "تحسين الذاكرة والنواة (NoPagingExecutive + IoPageLockLimit 128MB + NVMe NoIdle)",
            "استقرار تعريف الرسوميات (TdrDelay 10s + GPU MSI High + HAGS + ASPM Off)",
            "تشغيل مؤقت النواة الدقيق 0.5ms + تفريغ RAM الكامل + إيقاف Gradle",
            "نسخة احتياطية كاملة — وزر «إلغاء الوضع» يعيد الجهاز كما كان تماماً",
        ],
        needs_admin=True,
        accent="#ffb627",
    ),
    ModeDef(
        "extreme_turbo",
        "وضع التيربو الاحترافي الخارق 🔥 (Extreme Turbo)",
        "الأقوى إطلاقاً: يفعل كل قوة الجهاز — جميع التويكات + كسر السرعة + قفل بوست الكرت + خيار المراوح 100%.",
        [
            "يشغّل جميع تعديلات الأداء القصوى (بما فيها منع خمول CPU C-States Off + IRQ8 + Disable Memory Compression)",
            "يفعّل محرك كسر السرعة: Turbo Aggressive + قفل تردد بوست كرت NVIDIA + رفع حد الطاقة",
            "تفعيل التبريد الأقصى (مراوح كرت الشاشة 100% + Active Cooling) للسيطرة الكاملة على الحرارة",
            "مؤقت النواة 0.5ms + إيقاف المشتتات (OneDrive / Torrent / Gradle) + تفريغ RAM",
            "زر «إلغاء الوضع» يفك كسر السرعة ويعيد المراوح Auto والمؤقت وكل التعديلات فوراً",
        ],
        needs_admin=True,
        accent="#ff4d6d",
        supports_fans=True,
    ),
]

MODES_BY_ID = {m.id: m for m in MODES}


def active_mode() -> dict | None:
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, dict) and d.get("id") else None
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


def _service_running(name: str) -> bool:
    r = util.run(["sc.exe", "query", name])
    return "RUNNING" in r.out.upper()


def _apply_tweaks_tracked(tweak_ids: list[str]) -> tuple[list[str], list[str]]:
    """Apply only tweaks not already recorded in journal; return (newly_applied_ids, errors)."""
    journal = backup.load_journal()
    newly, errs = [], []
    for tid in tweak_ids:
        t = tweaks.TWEAKS_BY_ID.get(tid)
        if not t or not t.applicable():
            continue
        if t.needs_admin and not util.is_admin():
            continue
        had = tid in journal
        if had and t.is_applied():
            continue
        try:
            tweaks.apply(t, export=False)
            if not had:
                newly.append(tid)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{t.title}: {e}")
    return newly, errs


def activate(mode_id: str, max_fans: bool = True) -> dict:
    if active_mode():
        raise RuntimeError(settings.bi(
            "يوجد وضع نشط حالياً. ألغِ الوضع الحالي أولاً قبل تفعيل وضع آخر.",
            "A mode is already active. Revert it first before activating another.",
            "Un mode est déjà actif. Annulez-le d'abord.",
        ))
    m = MODES_BY_ID[mode_id]
    if m.needs_admin and not util.is_admin():
        raise PermissionError(settings.bi(
            f"«{m.title}» يحتاج تشغيل الأداة كمسؤول.",
            f"«{settings.tx(m.title)}» requires Administrator privileges.",
            f"«{settings.tx(m.title)}» nécessite les droits Administrateur.",
        ))

    procs = processes.snapshot(sample=False)
    state = {
        "id": mode_id,
        "title": m.title,
        "activated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "paused_onedrive": False,
        "stopped_services": [],
        "applied_tweaks": [],
        "killed_count": 0,
        "ram_freed": 0,
        "linked_oc": False,
        "linked_fans": False,
        "linked_timer": False,
        "errors": [],
    }

    safe_rec_ids = [t.id for t in tweaks.TWEAKS if t.level == "safe" and t.recommended]
    balanced_ids = safe_rec_ids + [
        "ntfs_lastaccess", "ntfs_8dot3", "ntfs_mem", "nvme_no_throttle",
        "gpu_sched", "dx_windowed_opt", "mpo_disable", "mm_profile", "mmcss_gaming",
        "usb_no_suspend", "nic_no_powersave", "browser_bg_off", "wu_p2p_off",
        "tasks_telemetry", "tasks_feedback",
    ]
    gaming_ids = [
        "power_plan", "cpu_unpark", "cpu_epp_max", "cpu_boost_aggressive", "cpu_turbo_hold", "power_throttling",
        "win32_priority", "mmcss_gaming", "mmcss_max", "gpu_msi", "gpu_msi_high", "gpu_sched",
        "pcie_aspm_off", "mpo_disable", "dx_windowed_opt", "mouse_raw", "net_nagle",
        "nic_no_powersave", "net_tcp_pro", "usb_no_suspend", "nvme_no_throttle",
        "game_mode", "game_dvr",
    ]
    ultra_ids = list(dict.fromkeys(balanced_ids + gaming_ids + [
        "no_paging_exec", "ram_iopagelock", "prefetch_off", "gpu_tdr_resilient",
    ]))

    def _run_pack(ids: list[str], tag: str) -> None:
        valid = [tid for tid in ids if tid in tweaks.TWEAKS_BY_ID]
        paths = [p for tid in valid for a in tweaks.TWEAKS_BY_ID[tid].actions for p in a.reg_paths()]
        if paths:
            backup.export_registry(paths, tag)
        newly, errs = _apply_tweaks_tracked(valid)
        state["applied_tweaks"].extend(newly)
        state["errors"].extend(errs)

    if mode_id == "fast_copy":
        if util.is_admin():
            _run_pack(["ntfs_lastaccess", "ntfs_mem", "usb_no_suspend"], "mode_fast_copy")
        if any(p["name"].lower() == "onedrive" for p in procs):
            if processes.onedrive_shutdown():
                state["paused_onedrive"] = True
        torrents = [p["id"] for p in procs if p["name"].lower() in ("utweb", "utorrent", "bittorrent", "qbittorrent")]
        if torrents:
            n, _ = processes.kill(torrents)
            state["killed_count"] += n
        if util.is_admin() and _service_running("WSearch"):
            r = util.run(["net.exe", "stop", "WSearch", "/y"], timeout=60)
            if r.ok:
                state["stopped_services"].append("WSearch")
                util.info("تم إيقاف خدمة الفهرسة WSearch مؤقتاً.")
        res = ram.clean_ram(flush_standby=True)
        state["ram_freed"] = res["freed"]

    elif mode_id == "max_perf":
        _run_pack(safe_rec_ids, "mode_max_perf")
        state["killed_count"] += processes.stop_gradle_daemons(procs)
        res = ram.clean_ram(flush_standby=True)
        state["ram_freed"] = res["freed"]

    elif mode_id == "balanced_pro":
        _run_pack(balanced_ids, "mode_balanced_pro")
        state["killed_count"] += processes.stop_gradle_daemons(procs)
        res = ram.clean_ram(flush_standby=True)
        state["ram_freed"] = res["freed"]

    elif mode_id == "gaming":
        _run_pack(gaming_ids, "mode_gaming")
        if not overclock.active_timer_05ms():
            tr = overclock.set_timer_05ms(True)
            state["linked_timer"] = bool(tr.get("ok"))
        if any(p["name"].lower() == "onedrive" for p in procs):
            if processes.onedrive_shutdown():
                state["paused_onedrive"] = True
        torrents = [p["id"] for p in procs if p["name"].lower() in ("utweb", "utorrent", "bittorrent", "qbittorrent")]
        if torrents:
            n, _ = processes.kill(torrents)
            state["killed_count"] += n
        state["killed_count"] += processes.stop_gradle_daemons(procs)
        res = ram.clean_ram(flush_standby=True)
        state["ram_freed"] = res["freed"]

    elif mode_id == "ultra_max":
        _run_pack(ultra_ids, "mode_ultra_max")
        if not overclock.active_timer_05ms():
            tr = overclock.set_timer_05ms(True)
            state["linked_timer"] = bool(tr.get("ok"))
        state["killed_count"] += processes.stop_gradle_daemons(procs)
        res = ram.clean_ram(flush_standby=True)
        state["ram_freed"] = res["freed"]

    elif mode_id == "extreme_turbo":
        turbo_ids = list(dict.fromkeys(ultra_ids + [
            "cpu_no_idle", "irq_cmos_prio", "mem_comp_off",
        ]))
        _run_pack(turbo_ids, "mode_extreme_turbo")
        if any(p["name"].lower() == "onedrive" for p in procs):
            if processes.onedrive_shutdown():
                state["paused_onedrive"] = True
        torrents = [p["id"] for p in procs if p["name"].lower() in ("utweb", "utorrent", "bittorrent", "qbittorrent")]
        if torrents:
            n, _ = processes.kill(torrents)
            state["killed_count"] += n
        state["killed_count"] += processes.stop_gradle_daemons(procs)
        # Engage full Hardware Boost + Optional 100% Max Fans Cooling
        if not overclock.active_safe_boost():
            try:
                overclock.apply_safe_boost(
                    cpu_turbo=True,
                    cpu_no_idle=True,
                    ram_tuning=True,
                    gpu_tuning=True,
                    gpu_lock_clocks=True,
                    max_fans=bool(max_fans),
                    timer_05ms=True,
                )
                state["linked_oc"] = True
            except Exception as e:  # noqa: BLE001
                state["errors"].append(f"محرك كسر السرعة: {e}")
        else:
            if max_fans and not hardware.active_max_fans():
                try:
                    overclock.set_max_fans(True, level=100)
                    state["linked_fans"] = True
                except Exception as e:  # noqa: BLE001
                    state["errors"].append(f"المراوح: {e}")
            if not overclock.active_timer_05ms():
                tr = overclock.set_timer_05ms(True)
                state["linked_timer"] = bool(tr.get("ok"))
        res = ram.clean_ram(flush_standby=True)
        state["ram_freed"] = res["freed"]

    _save_state(state)
    util.info(f"تم تفعيل {m.title}.")
    return state


def revert() -> dict:
    st = active_mode()
    if not st:
        raise LookupError(settings.bi(
            "لا يوجد وضع نشط لإلغائه.",
            "No active mode to revert.",
            "Aucun mode actif à annuler.",
        ))
    errs = []
    if st.get("linked_timer") and overclock.active_timer_05ms():
        overclock.set_timer_05ms(False)
    if st.get("linked_fans") and hardware.active_max_fans():
        try:
            overclock.set_max_fans(False)
        except Exception as e:  # noqa: BLE001
            errs.append(f"fans: {e}")
    if st.get("linked_oc") and overclock.active_safe_boost():
        try:
            overclock.revert_safe_boost()
        except Exception as e:  # noqa: BLE001
            errs.append(f"overclock: {e}")
    for tid in reversed(st.get("applied_tweaks", [])):
        try:
            if tid in backup.load_journal():
                tweaks.undo(tid)
        except Exception as e:  # noqa: BLE001
            errs.append(f"{tid}: {e}")
    for svc in st.get("stopped_services", []):
        r = util.run(["net.exe", "start", svc], timeout=60)
        if not r.ok:
            errs.append(f"تشغيل {svc}: {r.text}")
        else:
            util.info(f"تمت إعادة تشغيل الخدمة {svc}.")
    if st.get("paused_onedrive"):
        processes.onedrive_start()
    _save_state(None)
    title_tx = settings.tx(st["title"])
    util.info(f"تم إلغاء «{st['title']}» واستعادة الحالة السابقة.")
    return {"title": title_tx, "errors": errs}
