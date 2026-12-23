"""Performance, privacy and service tweaks - every change is journaled and reversible."""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import Callable

from . import backup, util

SERVICES_KEY = r"HKLM\SYSTEM\CurrentControlSet\Services"
_TASK_CACHE: tuple[float, dict[str, str]] = (0.0, {})
_POWER_CACHE: tuple[float, dict[tuple[str, str], int]] = (0.0, {})
_VIDEO_PNP_CACHE: tuple[float, list[str]] = (0.0, [])
_NIC_GUID_CACHE: tuple[float, list[str]] = (0.0, [])
_MMCOMP_CACHE: tuple[float, bool] | None = None


def invalidate_caches() -> None:
    global _TASK_CACHE, _POWER_CACHE, _VIDEO_PNP_CACHE, _NIC_GUID_CACHE, _MMCOMP_CACHE
    _TASK_CACHE = (0.0, {})
    _POWER_CACHE = (0.0, {})
    _VIDEO_PNP_CACHE = (0.0, [])
    _NIC_GUID_CACHE = (0.0, [])
    _MMCOMP_CACHE = None


def _invalidate_task_cache() -> None:
    invalidate_caches()


def _all_task_states() -> dict[str, str]:
    """Batch-read scheduled task states once and cache briefly so the UI stays fast."""
    global _TASK_CACHE
    now = time.time()
    if now - _TASK_CACHE[0] < 8.0 and _TASK_CACHE[1]:
        return _TASK_CACHE[1]
    rows = util.ps_json(
        "Get-ScheduledTask -ErrorAction SilentlyContinue | "
        "Select-Object @{n='p';e={$_.TaskPath + $_.TaskName}},@{n='s';e={$_.State.ToString()}}"
    )
    states = {(r.get("p") or "").lower(): (r.get("s") or "") for r in rows if r.get("p")}
    _TASK_CACHE = (now, states)
    return states


# =========================================================================== actions
class Action:
    admin = False

    def applicable(self) -> bool:
        return True

    def is_applied(self) -> bool:
        raise NotImplementedError

    def capture(self) -> dict:
        raise NotImplementedError

    def apply(self) -> dict | None:
        raise NotImplementedError

    def reg_paths(self) -> list[str]:
        return []


def _to_json(value, rtype):
    if rtype == util.REG_TYPES["binary"] and value is not None:
        return value.hex()
    return value


def _from_json(value, rtype):
    if rtype == util.REG_TYPES["binary"] and value is not None:
        return bytes.fromhex(value)
    return value


class Reg(Action):
    def __init__(self, path: str, name: str, rtype: str, value, cleanup_parent: bool = False):
        self.path, self.name, self.rtype, self.value = path, name, util.REG_TYPES[rtype], value
        self.cleanup_parent = cleanup_parent
        self.admin = path.upper().startswith("HKLM")

    def is_applied(self) -> bool:
        ok, v, _ = util.reg_read(self.path, self.name)
        if not ok:
            return False
        if isinstance(self.value, str):
            return str(v) == self.value
        return v == self.value

    def capture(self) -> dict:
        ok, v, t = util.reg_read(self.path, self.name)
        return {"type": "reg", "path": self.path, "name": self.name, "exists": ok,
                "rtype": t, "value": _to_json(v, t), "key_existed": util.reg_key_exists(self.path),
                "cleanup_parent": self.cleanup_parent}

    def apply(self):
        util.reg_write(self.path, self.name, self.value, self.rtype)

    def reg_paths(self):
        return [self.path]


class SchedTask(Action):
    admin = True

    def __init__(self, task_path: str):
        # task_path like r"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser"
        self.task_path = task_path if task_path.startswith("\\") else "\\" + task_path

    def _state(self) -> str:
        return _all_task_states().get(self.task_path.lower(), "")

    def applicable(self) -> bool:
        return bool(self._state())

    def is_applied(self) -> bool:
        return self._state().lower() == "disabled"

    def capture(self) -> dict:
        return {"type": "task", "path": self.task_path, "was_disabled": self.is_applied()}

    def apply(self):
        r = util.run(["schtasks.exe", "/Change", "/TN", self.task_path, "/DISABLE"])
        _invalidate_task_cache()
        if not r.ok:
            raise RuntimeError(f"schtasks {self.task_path}: {r.text}")


_START_NAMES = {2: "auto", 3: "demand", 4: "disabled"}


class Service(Action):
    admin = True

    def __init__(self, name: str, start: str = "disabled", stop: bool = True):
        self.name, self.start, self.stop = name, start, stop

    def _key(self):
        return f"{SERVICES_KEY}\\{self.name}"

    def applicable(self) -> bool:
        return util.reg_read(self._key(), "Start")[0]

    def current(self) -> tuple[int | None, int]:
        _, start, _ = util.reg_read(self._key(), "Start")
        _, delayed, _ = util.reg_read(self._key(), "DelayedAutostart")
        return start, int(delayed or 0)

    def is_applied(self) -> bool:
        target = {"disabled": 4, "demand": 3, "auto": 2}[self.start]
        return self.current()[0] == target

    def capture(self) -> dict:
        s, d = self.current()
        return {"type": "service", "name": self.name, "start": s, "delayed": d}

    def apply(self):
        r = util.run(["sc.exe", "config", self.name, "start=", self.start])
        if not r.ok:
            raise RuntimeError(f"sc config {self.name}: {r.text}")
        if self.stop and self.start == "disabled":
            util.run(["sc.exe", "stop", self.name])


class Func(Action):
    def __init__(self, check: Callable[[], bool], capture: Callable[[], dict], apply: Callable[[], dict | None],
                 admin: bool = True, applicable: Callable[[], bool] | None = None):
        self._check, self._capture, self._apply, self.admin = check, capture, apply, admin
        self._applicable = applicable

    def applicable(self) -> bool:
        return self._applicable() if self._applicable else True

    def is_applied(self):
        return self._check()

    def capture(self):
        return self._capture()

    def apply(self):
        return self._apply()


# =========================================================================== undo
def _undo_change(c: dict) -> None:
    t = c.get("type")
    if t == "reg":
        if c["exists"]:
            util.reg_write(c["path"], c["name"], _from_json(c["value"], c["rtype"]), c["rtype"])
        else:
            util.reg_delete(c["path"], c["name"])
            if not c.get("key_existed", True):
                util.reg_delete_key_if_empty(c["path"])
                if c.get("cleanup_parent") and "\\" in c["path"]:
                    util.reg_delete_key_if_empty(c["path"].rsplit("\\", 1)[0])
    elif t == "task":
        if not c.get("was_disabled"):
            util.run(["schtasks.exe", "/Change", "/TN", c["path"], "/ENABLE"])
            _invalidate_task_cache()
    elif t == "fsutil":
        if c.get("prev") is not None:
            util.run(["fsutil.exe", "behavior", "set", c["setting"], str(c["prev"])])
    elif t == "nagle" or t == "multi_reg":
        for item in c.get("items", []):
            _undo_change(item)
    elif t == "power_val":
        if c.get("prev") is not None:
            util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", c["sub"], c["setting"], str(c["prev"])])
            util.run(["powercfg.exe", "/setactive", "SCHEME_CURRENT"])
    elif t == "mm_comp":
        cmd = "Enable-MMAgent -mc" if c.get("was_on") else "Disable-MMAgent -mc"
        util.run_ps(cmd)
    elif t == "service":
        if c["start"] is None:
            return
        mode = _START_NAMES.get(c["start"], "demand")
        if mode == "auto" and c.get("delayed"):
            mode = "delayed-auto"
        util.run(["sc.exe", "config", c["name"], "start=", mode])
        if c["start"] == 2:
            util.run(["sc.exe", "start", c["name"]])
    elif t == "power":
        if c.get("prev"):
            util.run(["powercfg", "/setactive", c["prev"]])
        if c.get("created"):
            util.run(["powercfg", "/delete", c["created"]])
    elif t == "hibernate":
        util.run(["powercfg", "/hibernate", "on" if c.get("was_on") else "off"])


# =========================================================================== special functions
HIGH_PERF = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
ULTIMATE = "e9a42b02-d5df-448d-aa00-03f14749eb61"
_GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")


def _active_plan() -> str:
    m = _GUID.search(util.run(["powercfg", "/getactivescheme"]).out)
    return m.group(0).lower() if m else ""


def _power_check() -> bool:
    act = _active_plan()
    created = backup.load_journal().get("power_plan", {}).get("changes", [{}])[0].get("created")
    return act in (HIGH_PERF, ULTIMATE) or (created is not None and act == created)


def _power_capture() -> dict:
    return {"type": "power", "prev": _active_plan(), "created": None}


def _power_apply() -> dict:
    listing = util.run(["powercfg", "/list"]).out.lower()
    target, created = None, None
    for g in (ULTIMATE, HIGH_PERF):
        if g in listing:
            target = g
            break
    if not target:
        r = util.run(["powercfg", "-duplicatescheme", ULTIMATE])
        m = _GUID.findall(r.out)
        if r.ok and m:
            target = created = m[-1].lower()
    if not target:
        r = util.run(["powercfg", "-duplicatescheme", HIGH_PERF])
        m = _GUID.findall(r.out)
        if r.ok and m:
            target = created = m[-1].lower()
    if not target:
        raise RuntimeError("تعذر إنشاء خطة طاقة عالية الأداء.")
    r = util.run(["powercfg", "/setactive", target])
    if not r.ok:
        raise RuntimeError(r.text)
    return {"created": created}


def _hib_on() -> bool:
    ok, v, _ = util.reg_read(r"HKLM\SYSTEM\CurrentControlSet\Control\Power", "HibernateEnabled")
    return bool(v) if ok else False


def _hib_apply():
    r = util.run(["powercfg", "/hibernate", "off"])
    if not r.ok:
        raise RuntimeError(r.text)


def _fsutil_query(setting: str) -> int | None:
    r = util.run(["fsutil.exe", "behavior", "query", setting])
    m = re.search(r"(?:=|is:?)\s*(\d+)", r.out)
    return int(m.group(1)) if m else None


def _fsutil_action(setting: str, target: int) -> Func:
    def check():
        return _fsutil_query(setting) == target

    def capture():
        return {"type": "fsutil", "setting": setting, "prev": _fsutil_query(setting)}

    def apply():
        r = util.run(["fsutil.exe", "behavior", "set", setting, str(target)])
        if not r.ok:
            raise RuntimeError(r.text)

    return Func(check, capture, apply, admin=True)


def _active_nic_paths() -> list[str]:
    import winreg

    base = r"SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces"
    paths = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(k, i)
                except OSError:
                    break
                i += 1
                full = f"HKLM\\{base}\\{sub}"
                _, ip, _ = util.reg_read(full, "IPAddress")
                _, dhcp, _ = util.reg_read(full, "DhcpIPAddress")
                if (ip and ip != ["0.0.0.0"] and ip != "0.0.0.0") or (dhcp and dhcp != "0.0.0.0"):
                    paths.append(full)
    except OSError:
        pass
    return paths


def _nagle_action() -> Func:
    def check():
        paths = _active_nic_paths()
        if not paths:
            return False
        for p in paths:
            ok1, v1, _ = util.reg_read(p, "TcpAckFrequency")
            ok2, v2, _ = util.reg_read(p, "TCPNoDelay")
            if not (ok1 and v1 == 1 and ok2 and v2 == 1):
                return False
        return True

    def capture():
        items = []
        for p in _active_nic_paths():
            for name in ("TcpAckFrequency", "TCPNoDelay"):
                items.append(Reg(p, name, "dword", 1).capture())
        return {"type": "nagle", "items": items}

    def apply():
        paths = _active_nic_paths()
        if not paths:
            raise RuntimeError("لم يتم العثور على بطاقة شبكة نشطة.")
        for p in paths:
            util.reg_write(p, "TcpAckFrequency", 1, util.REG_TYPES["dword"])
            util.reg_write(p, "TCPNoDelay", 1, util.REG_TYPES["dword"])

    return Func(check, capture, apply, admin=True)


def _power_batch_map() -> dict[tuple[str, str], int]:
    """Batch-read all AC power setting values in a single powercfg /qh invocation."""
    global _POWER_CACHE
    now = time.time()
    if now - _POWER_CACHE[0] < 4.0 and _POWER_CACHE[1]:
        return _POWER_CACHE[1]
    r = util.run(["powercfg.exe", "/qh", "SCHEME_CURRENT"], timeout=15)
    table: dict[tuple[str, str], int] = {}
    if r.ok and r.out:
        sub_keys: list[str] = []
        set_keys: list[str] = []
        vals: list[int] = []
        in_sub_hdr = False

        def flush_setting() -> None:
            if sub_keys and set_keys and len(vals) >= 2:
                ac = vals[-2]
                for sk in sub_keys:
                    for tk in set_keys:
                        table[(sk, tk)] = ac

        for line in r.out.splitlines():
            s = line.strip()
            if not s:
                continue
            indent = len(line) - len(line.lstrip())
            # 2-space indent = Subgroup GUID; 4-space indent = Subgroup Alias or Setting GUID; 6-space = Setting Alias
            gm = _GUID.search(s)
            if indent <= 2 and gm and ("subgroup" in s.lower() or s.lower().count("-") >= 4):
                if set_keys:
                    flush_setting()
                    set_keys = []
                    vals = []
                sub_keys = [gm.group(1).lower() if gm.lastindex else gm.group(0).lower()]
                in_sub_hdr = True
            elif "alias:" in s.lower():
                alias = s.split(":", 1)[1].strip().lower()
                if in_sub_hdr and indent <= 5:
                    sub_keys.append(alias)
                elif set_keys:
                    set_keys.append(alias)
            elif 3 <= indent <= 5 and gm and "possible" not in s.lower():
                in_sub_hdr = False
                if set_keys:
                    flush_setting()
                set_keys = [gm.group(0).lower()]
                vals = []
            elif "0x" in s.lower() and set_keys:
                hm = re.search(r"0x([0-9a-fA-F]{8})", s)
                if hm:
                    vals.append(int(hm.group(1), 16))
        if set_keys:
            flush_setting()
    _POWER_CACHE = (now, table)
    return table


def _power_ac_query(sub: str, setting: str) -> int | None:
    key = (sub.lower(), setting.lower())
    batch = _power_batch_map()
    if key in batch:
        return batch[key]
    r = util.run(["powercfg.exe", "/qh", "SCHEME_CURRENT", sub, setting])
    # Match the last AC hex value (works on both Arabic and English Windows).
    vals = re.findall(r"0x([0-9a-fA-F]{8})", r.out)
    # In powercfg /qh output, the final two 0xXXXXXXXX values are Current AC and Current DC.
    if len(vals) >= 2:
        val = int(vals[-2], 16)
        batch[key] = val
        return val
    return None


def _power_val_action(sub: str, setting: str, target: int) -> Func:
    def applicable():
        return _power_ac_query(sub, setting) is not None

    def check():
        return _power_ac_query(sub, setting) == target

    def capture():
        return {"type": "power_val", "sub": sub, "setting": setting, "prev": _power_ac_query(sub, setting)}

    def apply():
        r = util.run(["powercfg.exe", "/setacvalueindex", "SCHEME_CURRENT", sub, setting, str(target)])
        if not r.ok:
            raise RuntimeError(r.text)
        util.run(["powercfg.exe", "/setactive", "SCHEME_CURRENT"])
        invalidate_caches()

    return Func(check, capture, apply, admin=True, applicable=applicable)


def _probe_sys_tweaks() -> None:
    """Batch-read PCI Video PNP IDs, Up physical NIC GUIDs, and Memory Compression in 1 PowerShell call."""
    global _VIDEO_PNP_CACHE, _NIC_GUID_CACHE, _MMCOMP_CACHE
    now = time.time()
    if (now - _VIDEO_PNP_CACHE[0] < 6.0 and now - _NIC_GUID_CACHE[0] < 6.0
            and _MMCOMP_CACHE and now - _MMCOMP_CACHE[0] < 6.0):
        return
    script = r"""
$v = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | Where-Object { $_.PNPDeviceID -like 'PCI\*' } | ForEach-Object { $_.PNPDeviceID })
$n = @(Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } | ForEach-Object { $_.InterfaceGuid })
$m = try { (Get-MMAgent -ErrorAction Stop).MemoryCompression } catch { (Get-Process 'Memory Compression' -ErrorAction SilentlyContinue).Count -gt 0 }
[pscustomobject]@{ video = $v; nic = $n; mc = [bool]$m } | ConvertTo-Json -Depth 3 -Compress
"""
    r = util.run_ps(script, timeout=15)
    if r.ok and r.out.strip():
        try:
            import json
            obj = json.loads(r.out.strip())
            if isinstance(obj, dict):
                v = obj.get("video") or []
                n = obj.get("nic") or []
                _VIDEO_PNP_CACHE = (now, v if isinstance(v, list) else [v])
                _NIC_GUID_CACHE = (now, [str(x).lower() for x in (n if isinstance(n, list) else [n]) if x])
                _MMCOMP_CACHE = (now, bool(obj.get("mc", True)))
                return
        except ValueError:
            pass


def _pci_video_pnp_ids() -> list[str]:
    global _VIDEO_PNP_CACHE
    _probe_sys_tweaks()
    if _VIDEO_PNP_CACHE[1]:
        return _VIDEO_PNP_CACHE[1]
    rows = util.ps_json(
        "Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue | "
        "Where-Object { $_.PNPDeviceID -like 'PCI\\*' } | Select-Object PNPDeviceID"
    )
    ids = [r["PNPDeviceID"] for r in rows if r.get("PNPDeviceID")]
    _VIDEO_PNP_CACHE = (time.time(), ids)
    return ids


def _gpu_affinity_paths() -> list[str]:
    """Find PCI display adapter Affinity Policy keys (for GPU IRQ priority)."""
    out = []
    for pnp in _pci_video_pnp_ids():
        p = rf"HKLM\SYSTEM\CurrentControlSet\Enum\{pnp}\Device Parameters\Interrupt Management\Affinity Policy"
        if util.reg_key_exists(rf"HKLM\SYSTEM\CurrentControlSet\Enum\{pnp}\Device Parameters"):
            out.append(p)
    return out


def _gpu_irq_high_action() -> Func:
    def applicable():
        return bool(_gpu_affinity_paths())

    def check():
        paths = _gpu_affinity_paths()
        return bool(paths) and all(util.reg_read(p, "DevicePriority")[:2] == (True, 3) for p in paths)

    def capture():
        items = [Reg(p, "DevicePriority", "dword", 3).capture() for p in _gpu_affinity_paths()]
        return {"type": "multi_reg", "items": items}

    def apply():
        paths = _gpu_affinity_paths()
        if not paths:
            raise RuntimeError("لم يتم العثور على بطاقة رسوميات PCI.")
        for p in paths:
            util.reg_write(p, "DevicePriority", 3, util.REG_TYPES["dword"])

    return Func(check, capture, apply, admin=True, applicable=applicable)


def _gpu_msi_paths() -> list[str]:
    """Find PCI display adapter registry paths (for MSI Mode)."""
    out = []
    for pnp in _pci_video_pnp_ids():
        p = rf"HKLM\SYSTEM\CurrentControlSet\Enum\{pnp}\Device Parameters\Interrupt Management\MessageSignaledInterruptProperties"
        if util.reg_key_exists(rf"HKLM\SYSTEM\CurrentControlSet\Enum\{pnp}\Device Parameters"):
            out.append(p)
    return out


def _gpu_msi_action() -> Func:
    def check():
        paths = _gpu_msi_paths()
        if not paths:
            return False
        return all(util.reg_read(p, "MSISupported")[:2] == (True, 1) for p in paths)

    def capture():
        items = [Reg(p, "MSISupported", "dword", 1).capture() for p in _gpu_msi_paths()]
        return {"type": "multi_reg", "items": items}

    def apply():
        paths = _gpu_msi_paths()
        if not paths:
            raise RuntimeError("لم يتم العثور على بطاقة رسوميات PCI.")
        for p in paths:
            util.reg_write(p, "MSISupported", 1, util.REG_TYPES["dword"])

    return Func(check, capture, apply, admin=True)


def _nic_power_paths() -> list[str]:
    """Find active physical network adapter class keys under Class\\{4d36e972...}."""
    global _NIC_GUID_CACHE
    _probe_sys_tweaks()
    now = time.time()
    if now - _NIC_GUID_CACHE[0] < 6.0 and _NIC_GUID_CACHE[1]:
        guids = set(_NIC_GUID_CACHE[1])
    else:
        rows = util.ps_json(
            "Get-NetAdapter -Physical -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } | "
            "Select-Object InterfaceGuid"
        )
        glist = [(r.get("InterfaceGuid") or "").lower() for r in rows if r.get("InterfaceGuid")]
        _NIC_GUID_CACHE = (now, glist)
        guids = set(glist)
    if not guids:
        return []
    import winreg

    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
    out = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base, 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            i = 0
            while True:
                try:
                    sub = winreg.EnumKey(k, i)
                except OSError:
                    break
                i += 1
                if not sub.isdigit():
                    continue
                full = f"HKLM\\{base}\\{sub}"
                ok, g, _ = util.reg_read(full, "NetCfgInstanceId")
                if ok and str(g).lower() in guids:
                    out.append(full)
    except OSError:
        pass
    return out


def _nic_power_action() -> Func:
    def check():
        paths = _nic_power_paths()
        if not paths:
            return False
        return all(util.reg_read(p, "PnPCapabilities")[:2] == (True, 24) for p in paths)

    def capture():
        items = [Reg(p, "PnPCapabilities", "dword", 24).capture() for p in _nic_power_paths()]
        return {"type": "multi_reg", "items": items}

    def apply():
        paths = _nic_power_paths()
        if not paths:
            raise RuntimeError("لم يتم العثور على بطاقة شبكة نشطة.")
        for p in paths:
            util.reg_write(p, "PnPCapabilities", 24, util.REG_TYPES["dword"])

    return Func(check, capture, apply, admin=True)


def _mm_comp_on() -> bool:
    global _MMCOMP_CACHE
    _probe_sys_tweaks()
    now = time.time()
    if _MMCOMP_CACHE and now - _MMCOMP_CACHE[0] < 6.0:
        return _MMCOMP_CACHE[1]
    rows = util.ps_json("Get-MMAgent -ErrorAction SilentlyContinue | Select-Object MemoryCompression")
    if rows and "MemoryCompression" in rows[0]:
        res = bool(rows[0]["MemoryCompression"])
    else:
        # Fallback when running without admin (Get-MMAgent requires elevation):
        r = util.run_ps("(Get-Process 'Memory Compression' -ErrorAction SilentlyContinue).Count")
        try:
            res = int(r.out.strip() or "0") > 0
        except ValueError:
            res = True
    _MMCOMP_CACHE = (now, res)
    return res


def _mm_comp_action() -> Func:
    def apply():
        r = util.run_ps("Disable-MMAgent -mc -ErrorAction Stop")
        if not r.ok:
            raise RuntimeError(r.text)

    return Func(lambda: not _mm_comp_on(), lambda: {"type": "mm_comp", "was_on": _mm_comp_on()}, apply, admin=True)


_DX_KEY = r"HKCU\Software\Microsoft\DirectX\UserGpuPreferences"
_DX_VAL = "DirectXUserGlobalSettings"


def _dx_opt_action() -> Func:
    def check():
        ok, v, _ = util.reg_read(_DX_KEY, _DX_VAL)
        s = str(v or "") if ok else ""
        return "SwapEffectUpgradeEnable=1" in s

    def capture():
        return {"type": "multi_reg", "items": [Reg(_DX_KEY, _DX_VAL, "sz", "").capture()]}

    def apply():
        ok, v, _ = util.reg_read(_DX_KEY, _DX_VAL)
        parts = [p for p in str(v or "").split(";") if p.strip()] if ok else []
        kv = {}
        for p in parts:
            if "=" in p:
                k, val = p.split("=", 1)
                kv[k.strip()] = val.strip()
        kv["SwapEffectUpgradeEnable"] = "1"
        kv["VRROptimizeEnable"] = "1"
        new_val = ";".join(f"{k}={val}" for k, val in kv.items()) + ";"
        util.reg_write(_DX_KEY, _DX_VAL, new_val, util.REG_TYPES["sz"])

    return Func(check, capture, apply, admin=False)


# =========================================================================== tweak catalogue
@dataclass
class Tweak:
    id: str
    cat: str            # performance | privacy | services
    level: str          # safe | advanced
    title: str
    desc: str
    actions: list[Action]
    restart: str = ""   # "" | "explorer" | "logoff" | "reboot"
    warning: str = ""
    recommended: bool = False
    extra: dict = field(default_factory=dict)

    @property
    def needs_admin(self) -> bool:
        return any(a.admin for a in self.actions)

    def applicable(self) -> bool:
        return any(a.applicable() for a in self.actions)

    def is_applied(self) -> bool:
        acts = [a for a in self.actions if a.applicable()]
        return bool(acts) and all(a.is_applied() for a in acts)

    def can_undo(self) -> bool:
        return self.id in backup.load_journal()


HKCU_ADV = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
CDM = r"HKCU\Software\Microsoft\Windows\CurrentVersion\ContentDeliveryManager"

RESTART_TEXT = {
    "explorer": "يتطلب إعادة تشغيل مستكشف الملفات",
    "logoff": "يتطلب تسجيل الخروج",
    "reboot": "يتطلب إعادة تشغيل الجهاز",
}

TWEAKS: list[Tweak] = [
    # ------------------------------------------------------------------ performance / safe
    Tweak("power_plan", "performance", "safe", "خطة طاقة «الأداء الفائق»",
          "تفعيل خطة Ultimate/High Performance بدل «متوازن»، فيعمل المعالج بسرعته الكاملة. مناسب للحاسوب المكتبي.",
          [Func(_power_check, _power_capture, _power_apply)], recommended=True),
    Tweak("visual_fx", "performance", "safe", "المؤثرات البصرية: أفضل أداء",
          "إيقاف الحركات والظلال والتأثيرات مع إبقاء تنعيم الخطوط. يخفف الحمل على الواجهة.",
          [Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\VisualEffects", "VisualFXSetting", "dword", 2),
           Reg(r"HKCU\Control Panel\Desktop", "UserPreferencesMask", "binary", bytes.fromhex("9012038010000000")),
           Reg(r"HKCU\Control Panel\Desktop", "FontSmoothing", "sz", "2"),
           Reg(r"HKCU\Control Panel\Desktop\WindowMetrics", "MinAnimate", "sz", "0"),
           Reg(HKCU_ADV, "TaskbarAnimations", "dword", 0),
           Reg(r"HKCU\Software\Microsoft\Windows\DWM", "EnableAeroPeek", "dword", 0)],
          restart="logoff", recommended=True),
    Tweak("transparency", "performance", "safe", "إيقاف الشفافية",
          "إيقاف تأثير الشفافية في شريط المهام وقائمة ابدأ.",
          [Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", "EnableTransparency", "dword", 0)],
          recommended=True),
    Tweak("menu_delay", "performance", "safe", "تسريع ظهور القوائم",
          "تقليل تأخير القوائم الفرعية من 400 إلى 50 ملي ثانية.",
          [Reg(r"HKCU\Control Panel\Desktop", "MenuShowDelay", "sz", "50")], restart="logoff", recommended=True),
    Tweak("startup_delay", "performance", "safe", "إلغاء تأخير برامج بدء التشغيل",
          "يجعل Windows يشغّل برامج بدء التشغيل فوراً بدل الانتظار بعد الدخول.",
          [Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize", "StartupDelayInMSec", "dword", 0),
           Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Serialize", "WaitForIdleState", "dword", 0)],
          recommended=True),
    Tweak("game_mode", "performance", "safe", "تفعيل وضع الألعاب",
          "يعطي الأولوية للعبة أو البرنامج الذي يعمل في الواجهة.",
          [Reg(r"HKCU\Software\Microsoft\GameBar", "AutoGameModeEnabled", "dword", 1),
           Reg(r"HKCU\Software\Microsoft\GameBar", "AllowAutoGameMode", "dword", 1)], recommended=True),
    Tweak("game_dvr", "performance", "safe", "إيقاف التسجيل الخلفي للألعاب (Game DVR)",
          "يوقف تسجيل الفيديو في الخلفية الذي يستهلك المعالج والقرص أثناء اللعب.",
          [Reg(r"HKCU\System\GameConfigStore", "GameDVR_Enabled", "dword", 0),
           Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\GameDVR", "AppCaptureEnabled", "dword", 0)],
          recommended=True),
    Tweak("win11_menu", "performance", "safe", "قائمة النقر الأيمن الكلاسيكية (Windows 11)",
          "يُظهر القائمة الكاملة مباشرة بدون «إظهار المزيد من الخيارات» وبأداء أسرع في مستكشف الملفات.",
          [Reg(r"HKCU\Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32",
               "", "sz", "", cleanup_parent=True)],
          restart="explorer"),
    Tweak("fast_shutdown", "performance", "safe", "تسريع إيقاف التشغيل",
          "يقلل وقت انتظار البرامج المعلّقة عند إغلاق الجهاز إلى ثانيتين.",
          [Reg(r"HKCU\Control Panel\Desktop", "WaitToKillAppTimeout", "sz", "2000"),
           Reg(r"HKCU\Control Panel\Desktop", "HungAppTimeout", "sz", "2000")],
          restart="logoff"),
    # ------------------------------------------------------------------ performance / advanced
    Tweak("ntfs_lastaccess", "performance", "advanced", "تحسين SSD/NTFS: إيقاف تحديث وقت آخر وصول",
          "يمنع نظام الملفات من الكتابة على القرص في كل مرة تقرأ فيها ملفاً؛ يسرّع القراءة والنسخ ويطيل عمر SSD.",
          [_fsutil_action("disablelastaccess", 1)], restart="reboot", recommended=True),
    Tweak("ntfs_8dot3", "performance", "advanced", "تحسين NTFS: إيقاف أسماء الملفات القصيرة (8.3)",
          "يسرّع إنشاء ونسخ المجلدات التي تحتوي على آلاف الملفات الصغيرة (مثل مشاريع البرمجة).",
          [_fsutil_action("disable8dot3", 1)], restart="reboot",
          warning="يؤثر فقط على البرامج القديمة جداً من عصر DOS (16-bit)."),
    Tweak("net_nagle", "performance", "advanced", "تقليل زمن استجابة الشبكة للألعاب (تعطيل Nagle)",
          "يفعّل TcpAckFrequency وTCPNoDelay على بطاقة الشبكة النشطة لتقليل التأخير (Ping/Latency) في الألعاب الأونلاين.",
          [_nagle_action()], restart="reboot",
          warning="مخصص لتقليل التأخير؛ قد يقلل قليلاً من كفاءة نقل الملفات الضخمة عبر الشبكة المحلية."),
    Tweak("bg_apps", "performance", "advanced", "منع تطبيقات المتجر من العمل في الخلفية",
          "يمنع تطبيقات Microsoft Store من العمل وهي مغلقة، فيوفر الذاكرة والمعالج.",
          [Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\AppPrivacy", "LetAppsRunInBackground", "dword", 2)],
          warning="قد تتوقف إشعارات بعض التطبيقات مثل WhatsApp وPhone Link وهي مغلقة."),
    Tweak("gpu_sched", "performance", "advanced", "جدولة معالج الرسوميات بالعتاد (HAGS)",
          "يقلل التأخير في الألعاب مع بطاقات NVIDIA/AMD الحديثة.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "HwSchMode", "dword", 2)],
          restart="reboot", warning="إذا ظهر تقطيع في الألعاب أو البث فتراجع عنه."),
    Tweak("mm_profile", "performance", "advanced", "تحسين استجابة النظام والشبكة",
          "يقلل نسبة المعالج المحجوزة للخلفية ويلغي تقييد الشبكة أثناء تشغيل الوسائط.",
          [Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness", "dword", 10),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "NetworkThrottlingIndex", "dword", 0xFFFFFFFF)],
          restart="reboot"),
    Tweak("hibernate", "performance", "advanced", "إيقاف السبات (Hibernate)",
          "يحذف ملف hiberfil.sys فيحرر عدة غيغابايت من القرص C:.",
          [Func(lambda: not _hib_on(), lambda: {"type": "hibernate", "was_on": _hib_on()}, _hib_apply)],
          warning="يلغي خياري «السبات» و«بدء التشغيل السريع»."),
    # ------------------------------------------------------------------ performance / extreme (Pro)
    Tweak("cpu_unpark", "performance", "extreme", "إلغاء إيقاف أنوية المعالج (CPU Core Unparking)",
          "يبقي جميع أنوية المعالج (i5-13400F P+E) نشطة بنسبة 100% بدون نوم مفاجئ؛ يمنع التقطيع اللحظي في الألعاب والبناء.",
          [_power_val_action("SUB_PROCESSOR", "CPMINCORES", 100)], recommended=True),
    Tweak("power_throttling", "performance", "extreme", "إيقاف خنق طاقة المعالج للتطبيقات (Disable Power Throttling)",
          "يمنع Windows 11 من خفض تردد البرامج في الخلفية والواجهة — ممتاز للحاسوب المكتبي والبرمجة والنسخ والألعاب.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerThrottling", "PowerThrottlingOff", "dword", 1)],
          restart="reboot", recommended=True),
    Tweak("win32_priority", "performance", "extreme", "أولوية قصوى لاستجابة البرامج والألعاب (Win32Priority 0x26)",
          "يضبط جدولة المعالج على «استجابة قصيرة ومتغيرة بأولوية عالية للنافذة النشطة» لتقليل التأخير (Input Lag).",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\PriorityControl", "Win32PrioritySeparation", "dword", 0x26)],
          restart="reboot"),
    Tweak("mmcss_gaming", "performance", "extreme", "أولوية GPU والمعالج والقرص للألعاب (MMCSS Pro)",
          "يرفع أولوية بطاقة الرسوميات (GPU Priority=8) والجدولة (High) والقرص (SFIO High) تلقائياً عند تشغيل الألعاب.",
          [Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "GPU Priority", "dword", 8),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Priority", "dword", 6),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Scheduling Category", "sz", "High"),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "SFIO Priority", "sz", "High")],
          restart="reboot", recommended=True),
    Tweak("gpu_msi", "performance", "extreme", "تفعيل MSI Mode لبطاقة الرسوميات (خفض DPC Latency)",
          "يحوّل مقاطعات بطاقة الرسوميات إلى Message Signaled Interrupts لتقليل زمن الاستجابة والتقطيع.",
          [_gpu_msi_action()], restart="reboot",
          warning="معظم البطاقات الحديثة تدعمه؛ إذا واجهت أي مشكلة في العرض فتراجع عنه."),
    Tweak("mpo_disable", "performance", "extreme", "إيقاف Multi-Plane Overlay (MPO) لمنع التقطيع والوميض",
          "حل معروف وموصى به من NVIDIA/AMD لمشاكل التقطيع والوميض الأسود وبطء Alt-Tab في Windows 11.",
          [Reg(r"HKLM\SOFTWARE\Microsoft\Windows\Dwm", "OverlayTestMode", "dword", 5)],
          restart="reboot"),
    Tweak("dx_windowed_opt", "performance", "extreme", "تحسين عرض الألعاب (DirectX Flip Model + VRR)",
          "يفعّل SwapEffectUpgradeEnable وVRR لتقليل تأخير الإطارات في ألعاب Windowed وBorderless.",
          [_dx_opt_action()], recommended=True),
    Tweak("mouse_raw", "performance", "extreme", "إيقاف تسارع الماوس (Raw 1:1 Precision)",
          "يجعل حركة المؤشر دقيقة بنسبة 1:1 بدون تسارع Windows — أساسي لألعاب التصويب (FPS).",
          [Reg(r"HKCU\Control Panel\Mouse", "MouseSpeed", "sz", "0"),
           Reg(r"HKCU\Control Panel\Mouse", "MouseThreshold1", "sz", "0"),
           Reg(r"HKCU\Control Panel\Mouse", "MouseThreshold2", "sz", "0")],
          restart="logoff"),
    Tweak("ntfs_mem", "performance", "extreme", "توسيع ذاكرة نظام الملفات NTFS (تسريع نسخ آلاف الملفات)",
          "يرفع ذاكرة الكاش الداخلية لنظام الملفات (fsutil memoryusage=2) لتسريع النسخ والفهرسة والمشاريع الضخمة.",
          [_fsutil_action("memoryusage", 2)], restart="reboot", recommended=True),
    Tweak("no_paging_exec", "performance", "extreme", "إبقاء نواة النظام والتعريفات في الذاكرة (DisablePagingExecutive)",
          "يمنع Windows من تفريغ ملفات النواة والتعريفات إلى القرص الصلب، فيرفع سرعة الاستجابة مع 16 GB RAM.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management", "DisablePagingExecutive", "dword", 1)],
          restart="reboot"),
    Tweak("usb_no_suspend", "performance", "extreme", "إيقاف تعليق منافذ USB (سرعة مستقرة للفلاشات والماوس)",
          "يمنع Windows من تقليل طاقة منافذ USB أثناء نسخ الملفات من فلاشة أو استخدام الماوس والسماعة.",
          [_power_val_action("2a737441-1930-4402-8d77-b2bebba308a3", "48e6b7a6-50f5-4782-a5d4-53bb8f07e226", 0)],
          recommended=True),
    Tweak("nic_no_powersave", "performance", "extreme", "إيقاف توفير الطاقة لبطاقة الشبكة (ثبات Ping ومنع التقطع)",
          "يمنع Windows من إطفاء أو تخفيض طاقة بطاقة Ethernet/Wi-Fi أثناء اللعب أو التحميل.",
          [_nic_power_action()], restart="reboot"),
    Tweak("browser_bg_off", "performance", "extreme", "منع Chrome وEdge من العمل في الخلفية بعد الإغلاق",
          "يوقف Edge Startup Boost وعمليات Chrome الخلفية التي تستهلك RAM وCPU حتى بعد إغلاق المتصفح.",
          [Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Edge", "StartupBoostEnabled", "dword", 0),
           Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Edge", "BackgroundModeEnabled", "dword", 0),
           Reg(r"HKLM\SOFTWARE\Policies\Google\Chrome", "BackgroundModeEnabled", "dword", 0)],
          recommended=True),
    Tweak("wu_p2p_off", "performance", "extreme", "إيقاف رفع تحديثات Windows لأجهزة أخرى (P2P Off)",
          "يمنع Delivery Optimization من استهلاك سرعة الرفع والقرص لمشاركة تحديثات Windows عبر الشبكة.",
          [Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization", "DODownloadMode", "dword", 0)],
          recommended=True),
    Tweak("mem_comp_off", "performance", "extreme", "إيقاف ضغط الذاكرة (Disable Memory Compression)",
          "يلغي عملية Memory Compression التي تستهلك المعالج؛ مفيد لتقليل التأخير عند توفر ذاكرة كافية.",
          [_mm_comp_action()], restart="reboot",
          warning="مفيد إذا كانت الذاكرة المتاحة كافية؛ إذا كانت ذاكرتك تمتلئ دائماً 95%+ فأبقِ الضغط مفعلاً."),
    Tweak("hvci_off", "performance", "extreme", "إيقاف عزل النواة للألعاب (Memory Integrity / HVCI Off)",
          "يرفع أداء الألعاب المعتمدة على المعالج بنسبة 5%–15% على Windows 11 (معروف رسمياً من Microsoft).",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled", "dword", 0)],
          restart="reboot",
          warning="أمني: يوقف طبقة عزل النواة (HVCI) لصالح الأداء؛ يمكنك إعادته في أي وقت بضغطة تراجع."),
    Tweak("cpu_epp_max", "performance", "extreme", "إطلاق استجابة المعالج القصوى (EPP 0 + Turbo 100% + P/E)",
          "يضبط سياسة كفاءة الطاقة على 0 (أقصى تردد واستجابة لأنوية الأداء والكفاءة) ويثبّت حد التيربو عند 100%.",
          [_power_val_action("SUB_PROCESSOR", "PERFEPP", 0),
           _power_val_action("SUB_PROCESSOR", "PERFEPP1", 0),
           _power_val_action("SUB_PROCESSOR", "PERFBOOSTPOL", 100),
           _power_val_action("SUB_PROCESSOR", "CPMINCORES1", 100),
           _power_val_action("SUB_PROCESSOR", "PROCTHROTTLEMIN", 100),
           _power_val_action("SUB_PROCESSOR", "PROCTHROTTLEMIN1", 100)],
          recommended=True),
    Tweak("cpu_no_idle", "performance", "extreme", "تثبيت تردد المعالج ومنع الخمول (Disable C-States Idle)",
          "يمنع المعالج من الدخول في حالات السكون اللحظي (C-States) لتثبيت التردد ومنع التقطيع الجزئي في الألعاب التنافسية.",
          [_power_val_action("SUB_PROCESSOR", "IDLEDISABLE", 1)],
          warning="يرفع حرارة المعالج واستهلاك الطاقة أثناء الخمول لأنه يبقي الأنوية مستيقظة دائماً."),
    Tweak("pcie_aspm_off", "performance", "extreme", "إلغاء توفير طاقة PCIe لكرت الشاشة وSSD (ASPM Off)",
          "يبقي مسار PCI Express على الطاقة الكاملة لمنع أي تأخير إيقاظ على كرت الشاشة وأقراص NVMe.",
          [_power_val_action("SUB_PCIEXPRESS", "ASPM", 0)],
          recommended=True),
    Tweak("gpu_msi_high", "performance", "extreme", "أولوية عالية لمقاطعات كرت الشاشة (GPU MSI High Priority)",
          "يضبط DevicePriority = High لمقاطعات كرت الشاشة لتقليل تأخير الإطارات وزمن استجابة التعريف.",
          [_gpu_irq_high_action()], restart="reboot"),
    Tweak("mmcss_max", "performance", "extreme", "تخصيص جدولة المعالج الكاملة للألعاب (SystemResponsiveness 0)",
          "يخفض الحصة المحجوزة للخلفية إلى 0% ويفعّل AlwaysOn للألعاب لتقليل زمن الاستجابة.",
          [Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile", "SystemResponsiveness", "dword", 0),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Affinity", "dword", 0),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Background Only", "sz", "False"),
           Reg(r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\Multimedia\SystemProfile\Tasks\Games", "Clock Rate", "dword", 10000)],
          restart="reboot"),
    Tweak("ram_iopagelock", "performance", "extreme", "رفع حد قفل صفحات الذاكرة للإدخال/الإخراج (IoPageLockLimit)",
          "يوسّع ذاكرة قفل صفحات I/O إلى 128 MB لتسريع التدفق بين الرامات والقرص والعتاد على الأجهزة ذات 16 GB+.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management", "IoPageLockLimit", "dword", 0x08000000)],
          restart="reboot"),
    Tweak("cpu_boost_aggressive", "performance", "extreme", "تفعيل التيربو الهجومي والتبريد النشط للمعالج (Aggressive + Active Cooling)",
          "يضبط PERFBOOSTMODE=Aggressive ويضع سياسة التبريد على Active لدفع المراوح قبل خفض تردد المعالج.",
          [_power_val_action("SUB_PROCESSOR", "PERFBOOSTMODE", 2),
           _power_val_action("SUB_PROCESSOR", "SYSCOOLPOL", 1)],
          recommended=True),
    Tweak("nvme_no_throttle", "performance", "extreme", "منع خمول أقراص NVMe وSSD (Disk Idle Off)",
          "يمنع Windows من إطفاء القرص أو إدخال NVMe في وضع السكون لتفادي تأخير القراءة والكتابة المفاجئ.",
          [_power_val_action("SUB_DISK", "DISKIDLE", 0)],
          recommended=True),
    Tweak("prefetch_off", "performance", "advanced", "إيقاف Prefetch/Superfetch لأقراص NVMe/SSD",
          "يقلل كتابة ملفات التمهيد غير الضرورية على أقراص SSD السريعة ويحرر جزءاً من الذاكرة والقرص.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters", "EnablePrefetcher", "dword", 0),
           Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management\PrefetchParameters", "EnableSuperfetch", "dword", 0)],
          restart="reboot", warning="مفيد لأقراص SSD/NVMe؛ لا يُنصح بإيقافه إذا كان النظام يعمل من قرص HDD ميكانيكي بطيء."),
    Tweak("net_tcp_pro", "performance", "extreme", "تسريع بروتوكول TCP/IP والمنافذ للألعاب والتحميل (TCP Pro)",
          "يفعّل Windows Scaling (Tcp1323Opts) وSACK ويرفع MaxUserPort ويقلل TimeWaitDelay لتدفق أسرع وثبات Ping.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters", "Tcp1323Opts", "dword", 1),
           Reg(r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters", "SackOpts", "dword", 1),
           Reg(r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters", "MaxUserPort", "dword", 65534),
           Reg(r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters", "TcpTimedWaitDelay", "dword", 30),
           Reg(r"HKLM\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters", "DisableTaskOffload", "dword", 0)],
          restart="reboot", recommended=True),
    Tweak("irq_cmos_prio", "performance", "extreme", "رفع أولوية مؤقت النظام الحقيقي (IRQ8 Priority)",
          "يعطي أولوية فورية لمؤقت الساعات في النظام لتقليل التذبذب (Frametime Jitter) في الألعاب.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\PriorityControl", "IRQ8Priority", "dword", 1)],
          restart="reboot"),
    Tweak("gpu_tdr_resilient", "performance", "extreme", "زيادة مهلة استقرار تعريف كرت الشاشة (TdrDelay 10s)",
          "يرفع مهلة TDR إلى 10 ثوانٍ لمنع إعادة تشغيل التعريف المفاجئة تحت أحمال الكسر الثقيلة.",
          [Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "TdrDelay", "dword", 10),
           Reg(r"HKLM\SYSTEM\CurrentControlSet\Control\GraphicsDrivers", "TdrDdiDelay", "dword", 10)],
          restart="reboot"),
    Tweak("cpu_turbo_hold", "performance", "extreme", "أقصى تثبيت وصعود للتيربو على المعالج (IdealAggressive + Turbo Hold)",
          "يدفع صعود التيربو فوراً للمستوى الأعلى (PERFINCPOL=3 IdealAggressive)، ويمنع الهبوط المفاجئ (PERFDECPOL=0)، ويفعّل حساسية زمن الاستجابة 100% وفك الأنوية P+E بالكامل (مهم جداً للمعالجات المقفولة مثل i5-13400F).",
          [_power_val_action("SUB_PROCESSOR", "PERFINCPOL", 3),
           _power_val_action("SUB_PROCESSOR", "PERFDECPOL", 0),
           _power_val_action("SUB_PROCESSOR", "LATENCYHINTPERF", 100),
           _power_val_action("SUB_PROCESSOR", "LATENCYHINTUNPARK", 100),
           _power_val_action("SUB_PROCESSOR", "CPMAXCORES", 100),
           _power_val_action("SUB_PROCESSOR", "CPMAXCORES1", 100)],
          recommended=True),
    # ------------------------------------------------------------------ privacy / safe
    Tweak("ad_id", "privacy", "safe", "إيقاف معرّف الإعلانات",
          "يمنع التطبيقات من استخدام معرّف إعلاني لتتبعك.",
          [Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", "dword", 0)], recommended=True),
    Tweak("tailored", "privacy", "safe", "إيقاف التجارب المخصصة",
          "يمنع Microsoft من استخدام بيانات التشخيص لعرض نصائح وإعلانات مخصصة.",
          [Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\Privacy", "TailoredExperiencesWithDiagnosticDataEnabled", "dword", 0)],
          recommended=True),
    Tweak("suggestions", "privacy", "safe", "إيقاف الاقتراحات والإعلانات في Windows",
          "يوقف الإعلانات في قائمة ابدأ والإعدادات وشاشة القفل، والتثبيت التلقائي للتطبيقات المقترحة.",
          [Reg(CDM, n, "dword", 0) for n in (
              "SubscribedContent-338388Enabled", "SubscribedContent-338389Enabled", "SubscribedContent-338393Enabled",
              "SubscribedContent-353694Enabled", "SubscribedContent-353696Enabled", "SystemPaneSuggestionsEnabled",
              "SilentInstalledAppsEnabled", "SoftLandingEnabled", "RotatingLockScreenOverlayEnabled")]
          + [Reg(HKCU_ADV, "Start_IrisRecommendations", "dword", 0)],
          recommended=True),
    Tweak("web_search", "privacy", "safe", "إيقاف بحث Bing في قائمة ابدأ",
          "يجعل البحث في قائمة ابدأ محلياً فقط، فيصبح أسرع ولا يرسل ما تكتبه للإنترنت.",
          [Reg(r"HKCU\Software\Policies\Microsoft\Windows\Explorer", "DisableSearchBoxSuggestions", "dword", 1),
           Reg(r"HKCU\Software\Microsoft\Windows\CurrentVersion\SearchSettings", "IsDynamicSearchBoxEnabled", "dword", 0)],
          restart="explorer", recommended=True),
    Tweak("feedback", "privacy", "safe", "إيقاف طلبات التقييم والملاحظات",
          "يوقف النوافذ التي تطلب رأيك في Windows.",
          [Reg(r"HKCU\Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", "dword", 0)], recommended=True),
    Tweak("inking", "privacy", "safe", "إيقاف جمع بيانات الكتابة والحبر",
          "يمنع إرسال عينات مما تكتبه بلوحة المفاتيح أو القلم لتحسين التعرف.",
          [Reg(r"HKCU\Software\Microsoft\InputPersonalization", "RestrictImplicitInkCollection", "dword", 1),
           Reg(r"HKCU\Software\Microsoft\InputPersonalization", "RestrictImplicitTextCollection", "dword", 1),
           Reg(r"HKCU\Software\Microsoft\Personalization\Settings", "AcceptedPrivacyPolicy", "dword", 0)]),
    # ------------------------------------------------------------------ privacy / advanced
    Tweak("telemetry", "privacy", "advanced", "تقليل بيانات التشخيص (Telemetry) للحد الأدنى",
          "يضبط سياسة جمع البيانات على أقل مستوى تسمح به نسخة Windows.",
          [Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection", "AllowTelemetry", "dword", 0),
           Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\DataCollection", "DoNotShowFeedbackNotifications", "dword", 1)],
          warning="جهازك على إصدار Insider (build 26300)، وقد يطلب برنامج Insider بيانات تشخيص كاملة؛ هذا الخيار قد يوقف وصول التحديثات التجريبية."),
    Tweak("activity", "privacy", "advanced", "إيقاف سجل النشاط",
          "يمنع Windows من حفظ ورفع سجل البرامج والملفات التي تفتحها.",
          [Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Windows\System", n, "dword", 0)
           for n in ("EnableActivityFeed", "PublishUserActivities", "UploadUserActivities")]),
    Tweak("widgets", "privacy", "advanced", "إيقاف الأدوات (Widgets) والأخبار",
          "يزيل لوحة الأخبار والطقس، وهي تستهلك ذاكرة عبر Edge WebView2.",
          [Reg(r"HKLM\SOFTWARE\Policies\Microsoft\Dsh", "AllowNewsAndInterests", "dword", 0)], restart="explorer"),
    Tweak("ai_features", "privacy", "advanced", "إيقاف Copilot وRecall",
          "يوقف مساعد Copilot المدمج وميزة Recall التي تلتقط صوراً للشاشة.",
          [Reg(r"HKCU\Software\Policies\Microsoft\Windows\WindowsCopilot", "TurnOffWindowsCopilot", "dword", 1),
           Reg(r"HKCU\Software\Policies\Microsoft\Windows\WindowsAI", "DisableAIDataAnalysis", "dword", 1)],
          restart="logoff", warning="تطبيق Copilot الحديث يمكن إلغاء تثبيته من الإعدادات إذا بقي ظاهراً."),
    Tweak("wer", "privacy", "advanced", "إيقاف تقارير الأخطاء لـ Microsoft",
          "لا يرسل Windows تقارير الأعطال إلى Microsoft.",
          [Reg(r"HKLM\SOFTWARE\Microsoft\Windows\Windows Error Reporting", "Disabled", "dword", 1)]),
    Tweak("tasks_telemetry", "privacy", "advanced", "تعطيل مهام الجدولة الخاصة بالتتبع (Scheduled Tasks)",
          "يعطّل مهام Windows الخلفية التي تجمع بيانات التوافق والاستخدام وتقارير الأخطاء تلقائياً.",
          [SchedTask(r"\Microsoft\Windows\Application Experience\Microsoft Compatibility Appraiser"),
           SchedTask(r"\Microsoft\Windows\Application Experience\ProgramDataUpdater"),
           SchedTask(r"\Microsoft\Windows\Autochk\Proxy"),
           SchedTask(r"\Microsoft\Windows\Customer Experience Improvement Program\Consolidator"),
           SchedTask(r"\Microsoft\Windows\Customer Experience Improvement Program\UsbCeip"),
           SchedTask(r"\Microsoft\Windows\DiskDiagnostic\Microsoft-Windows-DiskDiagnosticDataCollector"),
           SchedTask(r"\Microsoft\Windows\Windows Error Reporting\QueueReporting")],
          warning="يمكن إعادة تفعيل كل هذه المهام بضغطة «تراجع»."),
    Tweak("tasks_feedback", "privacy", "advanced", "تعطيل مهام الملاحظات والخرائط المجدولة",
          "يعطّل مهام DmClient وMapsUpdate التي تعمل دورياً في الخلفية.",
          [SchedTask(r"\Microsoft\Windows\Feedback\Siuf\DmClient"),
           SchedTask(r"\Microsoft\Windows\Feedback\Siuf\DmClientOnScenarioDownload"),
           SchedTask(r"\Microsoft\Windows\Maps\MapsToastTask"),
           SchedTask(r"\Microsoft\Windows\Maps\MapsUpdateTask")]),
    # ------------------------------------------------------------------ services / safe
    Tweak("svc_diagtrack", "services", "safe", "خدمة التتبع والقياس (DiagTrack)",
          "تجمع بيانات الاستخدام وترسلها إلى Microsoft باستمرار.",
          [Service("DiagTrack")], recommended=True),
    Tweak("svc_dmwap", "services", "safe", "خدمة توجيه رسائل WAP (dmwappushservice)",
          "خدمة مساعدة للقياس عن بعد، ولا يحتاجها المستخدم العادي.",
          [Service("dmwappushservice")], recommended=True),
    Tweak("svc_maps", "services", "safe", "مدير الخرائط المحملة (MapsBroker)",
          "لا يلزم إلا إذا كنت تستخدم تطبيق خرائط Windows بدون إنترنت.",
          [Service("MapsBroker")], recommended=True),
    Tweak("svc_retail", "services", "safe", "خدمة العرض التجريبي للمتاجر (RetailDemo)",
          "تخص أجهزة العرض في المحلات فقط.", [Service("RetailDemo")], recommended=True),
    Tweak("svc_fax", "services", "safe", "خدمة الفاكس (Fax)", "غير مستخدمة على أغلب الأجهزة.",
          [Service("Fax")], recommended=True),
    # ------------------------------------------------------------------ services / advanced
    Tweak("svc_sysmain", "services", "advanced", "خدمة SysMain (Superfetch)",
          "تحمّل البرامج مسبقاً في الذاكرة. على أقراص NVMe فائدتها قليلة، وقد تزيد ضغط الذاكرة.",
          [Service("SysMain")], warning="قد يصبح أول فتح لبعض البرامج أبطأ قليلاً."),
    Tweak("svc_search", "services", "advanced", "خدمة الفهرسة (Windows Search)",
          "تفهرس الملفات باستمرار وتستهلك القرص. إيقافها يقلل الحمل على القرص.",
          [Service("WSearch")], warning="سيصبح البحث في قائمة ابدأ ومستكشف الملفات وOutlook أبطأ بكثير."),
    Tweak("svc_spooler", "services", "advanced", "خدمة الطباعة (Print Spooler)",
          "عطّلها فقط إذا لم تكن لديك طابعة.", [Service("Spooler")],
          warning="لن تعمل الطباعة ولا «الطباعة إلى PDF» حتى تتراجع."),
    Tweak("svc_xbox", "services", "advanced", "خدمات Xbox",
          "خدمات تسجيل الدخول والحفظ لألعاب Xbox وGame Pass.",
          [Service("XblAuthManager"), Service("XblGameSave"), Service("XboxNetApiSvc"), Service("XboxGipSvc")],
          warning="لا تعطلها إذا كنت تلعب ألعاب Game Pass أو تستخدم يد Xbox."),
    Tweak("svc_geo", "services", "advanced", "خدمة تحديد الموقع (lfsvc)",
          "تعطيلها يمنع التطبيقات من معرفة موقعك.", [Service("lfsvc")],
          warning="الطقس والخرائط و«العثور على جهازي» لن تحدد موقعك تلقائياً."),
]

TWEAKS_BY_ID = {t.id: t for t in TWEAKS}


# =========================================================================== apply / undo
def apply(tweak: Tweak, export: bool = True) -> None:
    if tweak.needs_admin and not util.is_admin():
        raise PermissionError("هذا التعديل يحتاج تشغيل الأداة كمسؤول.")
    acts = [a for a in tweak.actions if a.applicable()]
    if not acts:
        util.warn(f"«{tweak.title}»: غير متوفر على هذا الجهاز.")
        return
    journal = backup.load_journal()
    already = tweak.id in journal
    changes = [a.capture() for a in acts]
    if export:
        paths = [p for a in acts for p in a.reg_paths()]
        if paths:
            backup.export_registry(paths, tweak.id)
    for a, c in zip(acts, changes):
        extra = a.apply()
        if extra:
            c.update(extra)
    if not already:
        backup.record(tweak.id, tweak.title, changes)
    invalidate_caches()
    util.info(f"تم تطبيق: {tweak.title}" + (f" ({RESTART_TEXT[tweak.restart]})" if tweak.restart else ""))


def undo(tweak_id: str) -> None:
    entry = backup.load_journal().get(tweak_id)
    if not entry:
        raise LookupError("لا يوجد سجل تراجع لهذا التعديل.")
    t = TWEAKS_BY_ID.get(tweak_id)
    if t and t.needs_admin and not util.is_admin():
        raise PermissionError("التراجع يحتاج تشغيل الأداة كمسؤول.")
    for c in reversed(entry["changes"]):
        _undo_change(c)
    backup.remove(tweak_id)
    invalidate_caches()
    util.info(f"تم التراجع عن: {entry.get('title', tweak_id)}")


def restart_explorer() -> None:
    util.run(["taskkill", "/F", "/IM", "explorer.exe"])
    # Relaunch with a normal (non-elevated) token even if this tool runs as administrator.
    r = util.run(["runas.exe", "/trustlevel:0x20000", "explorer.exe"], timeout=20)
    if not r.ok:
        util.run(["cmd.exe", "/c", "start", "", "explorer.exe"])
    util.info("تمت إعادة تشغيل مستكشف الملفات.")
