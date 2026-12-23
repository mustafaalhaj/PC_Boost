"""Safety layer: undo journal, registry exports and system restore points."""
from __future__ import annotations

import datetime as dt
import json
import os
import threading

from . import util

JOURNAL = util.DATA_DIR / "journal.json"
_lock = threading.Lock()


# --------------------------------------------------------------------------- journal
def load_journal() -> dict:
    try:
        with open(JOURNAL, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(j: dict) -> None:
    tmp = JOURNAL.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False, indent=2)
    os.replace(tmp, JOURNAL)


def record(tweak_id: str, title: str, changes: list[dict]) -> None:
    with _lock:
        j = load_journal()
        j[tweak_id] = {
            "title": title,
            "applied_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "changes": changes,
        }
        _save(j)


def remove(tweak_id: str) -> None:
    with _lock:
        j = load_journal()
        if tweak_id in j:
            del j[tweak_id]
            _save(j)


# --------------------------------------------------------------------------- restore point
def create_restore_point(desc: str = "PC Boost") -> tuple[bool, str]:
    desc = desc.replace("'", "").replace('"', "")
    script = (
        "$w=$null; try { Checkpoint-Computer -Description '" + desc + "' -RestorePointType 'MODIFY_SETTINGS' "
        "-ErrorAction Stop -WarningVariable w -WarningAction SilentlyContinue; "
        "if ($w) { 'WARN: ' + ($w -join ' ') } else { 'OK' } } catch { 'ERR: ' + $_.Exception.Message }"
    )
    r = util.run_ps(script, timeout=900)
    out = r.out.strip()
    if out.startswith("OK"):
        util.info("تم إنشاء نقطة استعادة للنظام.")
        return True, "تم إنشاء نقطة الاستعادة بنجاح."
    if out.startswith("WARN"):
        msg = "لم تُنشأ نقطة جديدة: Windows يسمح بنقطة واحدة كل 24 ساعة، وتوجد نقطة حديثة يمكن استخدامها."
        util.warn(msg)
        return False, msg
    msg = "تعذر إنشاء نقطة استعادة (قد تكون حماية النظام معطلة على C:). " + (out or r.err)
    util.error(msg)
    return False, msg


def enable_system_protection() -> tuple[bool, str]:
    r = util.run_ps("try { Enable-ComputerRestore -Drive 'C:\\' -ErrorAction Stop; 'OK' } catch { 'ERR: ' + $_.Exception.Message }")
    if r.out.strip().startswith("OK"):
        util.info("تم تفعيل حماية النظام على القرص C:.")
        return True, "تم تفعيل حماية النظام على C:."
    return False, r.text


# --------------------------------------------------------------------------- registry export
def export_registry(paths, label: str = "tweaks"):
    """Export each existing key to a .reg file (double-click to restore manually)."""
    ts = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = util.BACKUP_DIR / f"{ts}_{label}"
    folder.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted(set(paths)):
        if not util.reg_key_exists(p):
            continue
        n += 1
        safe = p.replace("\\", "_").replace(" ", "")[:120]
        util.run(["reg.exe", "export", p, str(folder / f"{n:02d}_{safe}.reg"), "/y"])
    util.info(f"تم حفظ نسخة احتياطية من {n} مفتاح ريجستري في: {folder}")
    return folder


# --------------------------------------------------------------------------- profiles (export / import)
def export_profile(file_path: str, tweak_ids: list[str], name: str = "PC Boost Profile") -> None:
    data = {
        "app": "PC Boost",
        "name": name,
        "exported_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "tweaks": sorted(set(tweak_ids)),
    }
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    util.info(f"تم تصدير ملف الإعدادات ({len(data['tweaks'])} تعديل) إلى: {file_path}")


def import_profile(file_path: str) -> dict:
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("tweaks"), list):
        raise ValueError("ملف الإعدادات غير صالح.")
    return data
