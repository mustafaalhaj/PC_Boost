"""Startup programs: list / enable / disable exactly like Task Manager does.

Windows keeps the on/off state in ...\\Explorer\\StartupApproved. Disabling only flips
that flag, so the original Run entry is never deleted and can always be re-enabled.
"""
from __future__ import annotations

import os
import struct
import time

from . import util

RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN32 = r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"
APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"

USER_STARTUP = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup")
COMMON_STARTUP = os.path.expandvars(r"%PROGRAMDATA%\Microsoft\Windows\Start Menu\Programs\StartUp")

# Never disable these (security / system).
ESSENTIAL = {"securityhealth", "windowsdefender", "avastui.exe", "avastui", "ctfmon", "rtkaudservice"}

SOURCES = [
    # (label, run_key, approved_key, approved_subkey, needs_admin)
    ("المستخدم الحالي", "HKCU\\" + RUN, "HKCU\\" + APPROVED, "Run", False),
    ("كل المستخدمين", "HKLM\\" + RUN, "HKLM\\" + APPROVED, "Run", True),
    ("كل المستخدمين (32-bit)", "HKLM\\" + RUN32, "HKLM\\" + APPROVED, "Run32", True),
]


def _is_enabled(approved_key: str, sub: str, name: str) -> bool:
    ok, v, _ = util.reg_read(approved_key + "\\" + sub, name)
    if not ok or not isinstance(v, (bytes, bytearray)) or not v:
        return True
    return (v[0] & 1) == 0  # 02/06 = enabled, 03/07 = disabled


def list_items() -> list[dict]:
    items = []
    for label, run_key, appr, sub, admin in SOURCES:
        for name, value, _t in util.reg_values(run_key):
            if not name:
                continue
            items.append({
                "name": name,
                "command": str(value),
                "source": label,
                "approved_key": appr,
                "approved_sub": sub,
                "admin": admin,
                "enabled": _is_enabled(appr, sub, name),
                "essential": name.lower() in ESSENTIAL,
            })
    for folder, appr, label, admin in (
        (USER_STARTUP, "HKCU\\" + APPROVED, "مجلد بدء التشغيل", False),
        (COMMON_STARTUP, "HKLM\\" + APPROVED, "مجلد بدء التشغيل (الكل)", True),
    ):
        try:
            entries = os.listdir(folder)
        except OSError:
            continue
        for fn in entries:
            if fn.lower() == "desktop.ini":
                continue
            items.append({
                "name": fn,
                "command": os.path.join(folder, fn),
                "source": label,
                "approved_key": appr,
                "approved_sub": "StartupFolder",
                "admin": admin,
                "enabled": _is_enabled(appr, "StartupFolder", fn),
                "essential": False,
            })
    return items


def _filetime_now() -> int:
    return int((time.time() + 11644473600) * 10_000_000)


def set_enabled(item: dict, enabled: bool) -> None:
    if not enabled and item.get("essential"):
        raise PermissionError("هذا العنصر أساسي للحماية ولا يُنصح بتعطيله.")
    if item["admin"] and not util.is_admin():
        raise PermissionError("تحتاج صلاحيات المسؤول لتعديل هذا العنصر.")
    key = item["approved_key"] + "\\" + item["approved_sub"]
    if enabled:
        data = bytes([2]) + bytes(11)
    else:
        data = bytes([3, 0, 0, 0]) + struct.pack("<Q", _filetime_now())
    util.reg_write(key, item["name"], data, util.REG_TYPES["binary"])
    util.info(f"{'تفعيل' if enabled else 'تعطيل'} بدء التشغيل: {item['name']}")
