"""Shared helpers: paths, logging, command execution and registry access."""
from __future__ import annotations

import base64
import ctypes
import ctypes.wintypes as wt
import logging
import re
import subprocess
import sys
import winreg
from dataclasses import dataclass
from pathlib import Path

if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
else:
    APP_DIR = Path(__file__).resolve().parent.parent
    BUNDLE_DIR = APP_DIR

DATA_DIR = APP_DIR / "data"
BACKUP_DIR = DATA_DIR / "backups"
LOG_DIR = DATA_DIR / "logs"
for _d in (DATA_DIR, BACKUP_DIR, LOG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

CREATE_NO_WINDOW = 0x08000000

# --------------------------------------------------------------------------- logging
_log = logging.getLogger("pcboost")
if not _log.handlers:
    _log.setLevel(logging.INFO)
    _fh = logging.FileHandler(LOG_DIR / "pcboost.log", encoding="utf-8")
    _fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _log.addHandler(_fh)

_listeners: list = []


def add_log_listener(fn) -> None:
    """fn(level:int, message:str) is called for every log line (from any thread)."""
    _listeners.append(fn)


def remove_log_listener(fn) -> None:
    try:
        _listeners.remove(fn)
    except ValueError:
        pass


def _emit(level: int, msg: str) -> None:
    _log.log(level, msg)
    for fn in list(_listeners):
        try:
            fn(level, msg)
        except Exception:
            pass


def info(msg: str) -> None:
    _emit(logging.INFO, msg)


def warn(msg: str) -> None:
    _emit(logging.WARNING, msg)


def error(msg: str) -> None:
    _emit(logging.ERROR, msg)


def exception(msg: str) -> None:
    _log.exception(msg)
    for fn in list(_listeners):
        try:
            fn(logging.ERROR, msg)
        except Exception:
            pass


# --------------------------------------------------------------------------- formatting
def fmt_size(n: float | int | None) -> str:
    if n is None:
        return "—"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(n) < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


# --------------------------------------------------------------------------- admin
def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin(extra_args: list[str] | None = None) -> bool:
    """Start a new elevated copy of the current script/exe. Returns True if started."""
    if getattr(sys, "frozen", False):
        args = sys.argv[1:] + (extra_args or [])
    else:
        args = [str(Path(sys.argv[0]).resolve())] + sys.argv[1:] + (extra_args or [])
    params = " ".join(f'"{a}"' for a in args)
    shell32 = ctypes.windll.shell32
    shell32.ShellExecuteW.argtypes = [wt.HWND, wt.LPCWSTR, wt.LPCWSTR, wt.LPCWSTR, wt.LPCWSTR, ctypes.c_int]
    shell32.ShellExecuteW.restype = ctypes.c_ssize_t
    rc = shell32.ShellExecuteW(None, "runas", sys.executable, params, str(APP_DIR), 1)
    return rc > 32


class _LUID(ctypes.Structure):
    _fields_ = [("LowPart", wt.DWORD), ("HighPart", wt.LONG)]


class _LUID_ATTR(ctypes.Structure):
    _fields_ = [("Luid", _LUID), ("Attributes", wt.DWORD)]


class _TOKEN_PRIVILEGES(ctypes.Structure):
    _fields_ = [("PrivilegeCount", wt.DWORD), ("Privileges", _LUID_ATTR * 1)]


_ENABLED_PRIVS: list[str] = []


def enable_admin_privileges() -> list[str]:
    """Enable documented Win32 Administrator token privileges (SeDebug, SeIncreaseBasePriority, etc.)."""
    global _ENABLED_PRIVS
    if _ENABLED_PRIVS:
        return list(_ENABLED_PRIVS)
    if not is_admin():
        return []
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    adv = ctypes.WinDLL("advapi32", use_last_error=True)
    k32.GetCurrentProcess.restype = wt.HANDLE
    k32.CloseHandle.argtypes = [wt.HANDLE]
    k32.CloseHandle.restype = wt.BOOL
    adv.OpenProcessToken.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(wt.HANDLE)]
    adv.OpenProcessToken.restype = wt.BOOL
    adv.LookupPrivilegeValueW.argtypes = [wt.LPCWSTR, wt.LPCWSTR, ctypes.POINTER(_LUID)]
    adv.LookupPrivilegeValueW.restype = wt.BOOL
    adv.AdjustTokenPrivileges.argtypes = [wt.HANDLE, wt.BOOL, ctypes.POINTER(_TOKEN_PRIVILEGES), wt.DWORD, ctypes.c_void_p, ctypes.c_void_p]
    adv.AdjustTokenPrivileges.restype = wt.BOOL

    token = wt.HANDLE()
    if not adv.OpenProcessToken(k32.GetCurrentProcess(), 0x0028, ctypes.byref(token)):  # ADJUST_PRIVILEGES | QUERY
        return []
    names = (
        "SeDebugPrivilege",
        "SeIncreaseBasePriorityPrivilege",
        "SeProfileSingleProcessPrivilege",
        "SeIncreaseQuotaPrivilege",
        "SeTakeOwnershipPrivilege",
        "SeBackupPrivilege",
        "SeRestorePrivilege",
        "SeShutdownPrivilege",
        "SeSystemtimePrivilege",
    )
    enabled = []
    try:
        for name in names:
            luid = _LUID()
            if not adv.LookupPrivilegeValueW(None, name, ctypes.byref(luid)):
                continue
            tp = _TOKEN_PRIVILEGES()
            tp.PrivilegeCount = 1
            tp.Privileges[0].Luid = luid
            tp.Privileges[0].Attributes = 0x00000002  # SE_PRIVILEGE_ENABLED
            ctypes.set_last_error(0)
            if adv.AdjustTokenPrivileges(token, False, ctypes.byref(tp), 0, None, None) and ctypes.get_last_error() == 0:
                enabled.append(name)
    finally:
        k32.CloseHandle(token)
    _ENABLED_PRIVS = enabled
    return list(enabled)


# --------------------------------------------------------------------------- commands
@dataclass
class CmdResult:
    rc: int
    out: str
    err: str

    @property
    def ok(self) -> bool:
        return self.rc == 0

    @property
    def text(self) -> str:
        return (self.out + "\n" + self.err).strip()


def run(args: list[str], timeout: int = 300, encoding: str = "oem") -> CmdResult:
    try:
        p = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=CREATE_NO_WINDOW)
    except FileNotFoundError as e:
        return CmdResult(127, "", str(e))
    except subprocess.TimeoutExpired:
        return CmdResult(124, "", "انتهت مهلة الأمر")
    return CmdResult(
        p.returncode,
        (p.stdout or b"").decode(encoding, errors="replace"),
        (p.stderr or b"").decode(encoding, errors="replace"),
    )


_CLIXML_S = re.compile(r'<S S="Error">(.*?)</S>', re.S)


def _clean_ps_err(err: str) -> str:
    if "#< CLIXML" not in err:
        return err
    parts = _CLIXML_S.findall(err)
    return "".join(parts).replace("_x000D_", "").replace("_x000A_", "\n").strip()


def run_ps(script: str, timeout: int = 300) -> CmdResult:
    """Run a PowerShell script (passed base64-encoded, so quoting is never an issue)."""
    prefix = "$ProgressPreference='SilentlyContinue';[Console]::OutputEncoding=[System.Text.Encoding]::UTF8;"
    enc = base64.b64encode((prefix + script).encode("utf-16-le")).decode("ascii")
    r = run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
        timeout=timeout,
        encoding="utf-8",
    )
    r.err = _clean_ps_err(r.err)
    return r


def ps_json(script: str, timeout: int = 120) -> list[dict]:
    import json

    wrapped = f"& {{\n{script.strip()}\n}} | ConvertTo-Json -Compress -Depth 3"
    r = run_ps(wrapped, timeout=timeout)
    txt = r.out.strip()
    if not txt:
        return []
    try:
        data = json.loads(txt)
    except ValueError:
        return []
    if isinstance(data, dict):
        return [data]
    return data or []


# --------------------------------------------------------------------------- registry
HIVES = {
    "HKCU": winreg.HKEY_CURRENT_USER,
    "HKEY_CURRENT_USER": winreg.HKEY_CURRENT_USER,
    "HKLM": winreg.HKEY_LOCAL_MACHINE,
    "HKEY_LOCAL_MACHINE": winreg.HKEY_LOCAL_MACHINE,
    "HKU": winreg.HKEY_USERS,
    "HKCR": winreg.HKEY_CLASSES_ROOT,
}
REG_TYPES = {
    "dword": winreg.REG_DWORD,
    "qword": winreg.REG_QWORD,
    "sz": winreg.REG_SZ,
    "expand_sz": winreg.REG_EXPAND_SZ,
    "multi_sz": winreg.REG_MULTI_SZ,
    "binary": winreg.REG_BINARY,
}
_WOW = winreg.KEY_WOW64_64KEY


def _split(path: str):
    hive, _, sub = path.partition("\\")
    return HIVES[hive.upper()], sub


def reg_key_exists(path: str) -> bool:
    h, sub = _split(path)
    try:
        winreg.CloseKey(winreg.OpenKey(h, sub, 0, winreg.KEY_READ | _WOW))
        return True
    except OSError:
        return False


def reg_read(path: str, name: str):
    """Returns (exists, value, type)."""
    h, sub = _split(path)
    try:
        with winreg.OpenKey(h, sub, 0, winreg.KEY_READ | _WOW) as k:
            v, t = winreg.QueryValueEx(k, name)
            return True, v, t
    except OSError:
        return False, None, None


def reg_write(path: str, name: str, value, rtype: int) -> None:
    h, sub = _split(path)
    with winreg.CreateKeyEx(h, sub, 0, winreg.KEY_SET_VALUE | _WOW) as k:
        winreg.SetValueEx(k, name, 0, rtype, value)


def reg_delete(path: str, name: str) -> None:
    h, sub = _split(path)
    try:
        with winreg.OpenKey(h, sub, 0, winreg.KEY_SET_VALUE | _WOW) as k:
            winreg.DeleteValue(k, name)
    except FileNotFoundError:
        pass


def reg_delete_key_if_empty(path: str) -> None:
    h, sub = _split(path)
    try:
        with winreg.OpenKey(h, sub, 0, winreg.KEY_READ | _WOW) as k:
            nsub, nval, _ = winreg.QueryInfoKey(k)
        if nsub == 0 and nval == 0:
            winreg.DeleteKeyEx(h, sub, _WOW, 0)
    except OSError:
        pass


def reg_values(path: str) -> list[tuple]:
    """List of (name, value, type) for a key (empty if missing)."""
    h, sub = _split(path)
    out = []
    try:
        with winreg.OpenKey(h, sub, 0, winreg.KEY_READ | _WOW) as k:
            i = 0
            while True:
                try:
                    out.append(winreg.EnumValue(k, i))
                except OSError:
                    break
                i += 1
    except OSError:
        pass
    return out
