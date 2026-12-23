"""Native Windows System Tray icon (Shell_NotifyIconW) + Background Automation (Auto RAM & Auto Game Mode).

Uses pure Win32 ctypes (zero external dependencies) with full 64-bit pointer safety.
"""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import os
import threading
import time

from . import modes, ram, settings, sysinfo, util
from . import focus

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_COMMAND = 0x0111
WM_USER = 0x0400
WM_TRAY = WM_USER + 20
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002

NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
NIF_INFO = 0x00000010
NIIF_INFO = 0x00000001

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
MF_STRING = 0x00000000
MF_SEPARATOR = 0x00000800
TPM_LEFTALIGN = 0x0000
TPM_BOTTOMALIGN = 0x0020
TPM_RIGHTBUTTON = 0x0002

ID_OPEN = 1001
ID_RAM = 1002
ID_GAME = 1003
ID_EXIT = 1004

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM)


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wt.DWORD),
        ("Data2", wt.WORD),
        ("Data3", wt.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wt.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wt.HINSTANCE),
        ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE),
        ("hbrBackground", wt.HBRUSH),
        ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("hWnd", wt.HWND),
        ("uID", wt.UINT),
        ("uFlags", wt.UINT),
        ("uCallbackMessage", wt.UINT),
        ("hIcon", wt.HICON),
        ("szTip", wt.WCHAR * 128),
        ("dwState", wt.DWORD),
        ("dwStateMask", wt.DWORD),
        ("szInfo", wt.WCHAR * 256),
        ("uVersion", wt.UINT),
        ("szInfoTitle", wt.WCHAR * 64),
        ("dwInfoFlags", wt.DWORD),
        ("guidItem", GUID),
        ("hBalloonIcon", wt.HICON),
    ]


# Explicit 64-bit safe prototypes
user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wt.ATOM
user32.CreateWindowExW.argtypes = [
    wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID,
]
user32.CreateWindowExW.restype = wt.HWND
user32.DestroyWindow.argtypes = [wt.HWND]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.LoadImageW.argtypes = [wt.HINSTANCE, wt.LPCWSTR, wt.UINT, ctypes.c_int, ctypes.c_int, wt.UINT]
user32.LoadImageW.restype = wt.HANDLE
user32.LoadIconW.argtypes = [wt.HINSTANCE, ctypes.c_void_p]
user32.LoadIconW.restype = wt.HICON
user32.DestroyIcon.argtypes = [wt.HICON]
user32.CreatePopupMenu.restype = wt.HMENU
user32.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, ctypes.c_void_p]
user32.DestroyMenu.argtypes = [wt.HMENU]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.GetCursorPos.argtypes = [ctypes.POINTER(wt.POINT)]
shell32.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wt.BOOL
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE

_class_counter = 0


class TrayIcon:
    """Runs a hidden Win32 window + system tray icon in a background thread."""

    def __init__(self, on_open, on_ram, on_game, on_exit, icon_path: str | None = None):
        self._on_open = on_open
        self._on_ram = on_ram
        self._on_game = on_game
        self._on_exit = on_exit
        self._icon_path = str(icon_path) if icon_path else ""
        self._hwnd = None
        self._hicon = None
        self._started = threading.Event()
        self._stopped = False
        self._wndproc_ref = None
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self._started.wait(timeout=3.0)

    def _run(self):
        global _class_counter
        _class_counter += 1
        cls_name = f"PCBoostTrayWnd_{os.getpid()}_{_class_counter}"
        hinst = kernel32.GetModuleHandleW(None)

        def wndproc(hwnd, msg, wparam, lparam):
            if msg == WM_TRAY:
                ev = lparam & 0xFFFF
                if ev in (WM_LBUTTONUP, WM_LBUTTONDBLCLK):
                    self._safe_call(self._on_open)
                elif ev == WM_RBUTTONUP:
                    self._show_menu(hwnd)
                return 0
            if msg == WM_COMMAND:
                cmd = wparam & 0xFFFF
                if cmd == ID_OPEN:
                    self._safe_call(self._on_open)
                elif cmd == ID_RAM:
                    self._safe_call(self._on_ram)
                elif cmd == ID_GAME:
                    self._safe_call(self._on_game)
                elif cmd == ID_EXIT:
                    self._safe_call(self._on_exit)
                return 0
            if msg == WM_CLOSE:
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                self._remove_icon()
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._wndproc_ref = WNDPROC(wndproc)
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        user32.RegisterClassW(ctypes.byref(wc))

        hwnd = user32.CreateWindowExW(0, cls_name, "PCBoostTray", 0, 0, 0, 0, 0, None, None, hinst, None)
        if not hwnd:
            self._started.set()
            return
        self._hwnd = hwnd

        if self._icon_path and os.path.isfile(self._icon_path):
            self._hicon = user32.LoadImageW(None, self._icon_path, IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
        if not self._hicon:
            self._hicon = user32.LoadIconW(None, ctypes.c_void_p(32512))  # IDI_APPLICATION

        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAY
        nid.hIcon = self._hicon
        nid.szTip = "PC Boost"
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        self._started.set()

        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _safe_call(self, fn):
        if fn:
            try:
                fn()
            except Exception:
                pass

    def _show_menu(self, hwnd):
        menu = user32.CreatePopupMenu()
        if not menu:
            return
        user32.AppendMenuW(menu, MF_STRING, ID_OPEN, settings.tr("tray_open"))
        user32.AppendMenuW(menu, MF_STRING, ID_RAM, settings.tr("tray_ram"))
        user32.AppendMenuW(menu, MF_STRING, ID_GAME, settings.tr("tray_game"))
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(menu, MF_STRING, ID_EXIT, settings.tr("tray_exit"))
        pt = wt.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        user32.TrackPopupMenu(menu, TPM_LEFTALIGN | TPM_BOTTOMALIGN | TPM_RIGHTBUTTON, pt.x, pt.y, 0, hwnd, None)
        user32.PostMessageW(hwnd, 0, 0, 0)
        user32.DestroyMenu(menu)

    def notify(self, title: str, message: str) -> None:
        if not self._hwnd or self._stopped:
            return
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self._hwnd
        nid.uID = 1
        nid.uFlags = NIF_INFO
        nid.szInfoTitle = title[:63]
        nid.szInfo = message[:255]
        nid.dwInfoFlags = NIIF_INFO
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))

    def _remove_icon(self):
        if self._hwnd:
            nid = NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
            nid.hWnd = self._hwnd
            nid.uID = 1
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
        if self._hicon and self._icon_path:
            user32.DestroyIcon(self._hicon)
            self._hicon = None

    def stop(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        if self._hwnd:
            user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)


# =========================================================================== Background Automation
KNOWN_GAMES: set[str] = {
    "cs2.exe", "csgo.exe", "valorant-win64-shipping.exe", "fortniteclient-win64-shipping.exe",
    "gta5.exe", "gtav.exe", "playgta5.exe", "rdr2.exe", "cyberpunk2077.exe", "eldenring.exe",
    "cod.exe", "modernwarfare.exe", "r5apex.exe", "dota2.exe", "league of legends.exe",
    "tslgame.exe", "overwatch.exe", "rainbowsix.exe", "rainbowsix_vulkan.exe",
    "fc24.exe", "fc25.exe", "fifa23.exe", "efootball.exe", "witcher3.exe", "starfield.exe",
    "helldivers2.exe", "palworld-win64-shipping.exe", "bg3.exe", "bg3_dx11.exe",
    "rocketleague.exe", "rustclient.exe", "destiny2.exe", "warframe.x64.exe",
    "genshinimpact.exe", "starrail.exe", "client-win64-shipping.exe",
    "robloxplayerbeta.exe", "minecraft.windows.exe", "forzahorizon5.exe", "forzahorizon4.exe",
    "eurotrucks2.exe", "amtrucks.exe", "beamng.drive.x64.exe", "arma3_x64.exe",
    "escapefromtarkov.exe", "bf2042.exe", "bfv.exe", "bf1.exe", "halo_infinite.exe",
    "hogwartslegacy.exe", "spider-man.exe", "godofwar.exe", "sekiro.exe", "darksoulsiii.exe",
    "pubg.exe", "deadbydaylight-win64-shipping.exe", "valheim.exe", "terraria.exe",
    "subnautica.exe", "dayz_x64.exe", "scum.exe", "thefinals.exe", "discovery.exe",
    "marvel-win64-shipping.exe", "blackmythwukong.exe", "b1-win64-shipping.exe",
}


def _running_exe_names() -> set[str]:
    """Fast Win32 snapshot of running process executable names (lowercase, with .exe)."""
    names: set[str] = set()
    for pid in ram._enum_pids():
        if pid in (0, 4):
            continue
        h = kernel32.OpenProcess(ram.PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            continue
        try:
            buf = ctypes.create_unicode_buffer(260)
            n = wt.DWORD(260)
            if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                names.add(os.path.basename(buf.value).lower())
        finally:
            kernel32.CloseHandle(h)
    return names


class AutomationWorker:
    """Periodic background automation for Auto RAM Cleaner and Auto Game Mode."""

    def __init__(self, notify_fn=None, on_mode_change=None):
        self._notify = notify_fn or (lambda t, m: None)
        self._on_mode_change = on_mode_change or (lambda: None)
        self._stop = threading.Event()
        self._last_ram_clean = 0.0
        self._auto_game: str | None = None
        self._auto_focus_app: str | None = None
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def status(self) -> dict:
        return {"auto_game_active": self._auto_game, "last_ram_clean": self._last_ram_clean}

    def _loop(self):
        # Wait briefly on startup before first check.
        if self._stop.wait(8.0):
            return
        while not self._stop.is_set():
            try:
                cfg = settings.load()
                self._check_auto_ram(cfg)
                self._check_auto_game(cfg)
                self._check_auto_focus()
            except Exception as e:  # noqa: BLE001
                util.warn(f"الأتمتة الخلفية: {e}")
            if self._stop.wait(10.0):
                break

    def _check_auto_ram(self, cfg: dict) -> None:
        if not cfg.get("auto_ram_enabled"):
            return
        threshold = int(cfg.get("auto_ram_threshold", 85))
        cooldown = max(1, int(cfg.get("auto_ram_cooldown_min", 5))) * 60
        if time.time() - self._last_ram_clean < cooldown:
            return
        mem = sysinfo.memory()
        if mem["percent"] >= threshold:
            self._last_ram_clean = time.time()
            res = ram.clean_ram(flush_standby=True)
            util.info(f"[تلقائي] الذاكرة وصلت {mem['percent']}% -> تم تحرير {util.fmt_size(res['freed'])}.")
            self._notify(
                "PC Boost — تحرير RAM تلقائي",
                f"الذاكرة وصلت {mem['percent']}% — تم تحرير {util.fmt_size(res['freed'])} تلقائياً.",
            )

    def _check_auto_game(self, cfg: dict) -> None:
        if not cfg.get("auto_game_enabled"):
            return
        if not util.is_admin():
            return
        custom = {g.strip().lower() for g in (cfg.get("custom_games") or []) if g.strip()}
        custom = {g if g.endswith(".exe") else g + ".exe" for g in custom}
        watch = KNOWN_GAMES | custom
        running = _running_exe_names()
        active_hit = next((g for g in watch if g in running), None)

        if active_hit and not self._auto_game:
            if modes.active_mode() is None:
                modes.activate("gaming")
                self._auto_game = active_hit
                util.info(f"[كاشف الألعاب] تم اكتشاف {active_hit} -> تفعيل وضع الألعاب تلقائياً.")
                self._notify("PC Boost — وضع الألعاب التلقائي", f"تم اكتشاف {active_hit} وتفعيل وضع الألعاب.")
                self._on_mode_change()
        elif not active_hit and self._auto_game:
            prev_game = self._auto_game
            self._auto_game = None
            am = modes.active_mode()
            if am and am.get("id") == "gaming":
                modes.revert()
                util.info(f"[كاشف الألعاب] تم إغلاق {prev_game} -> استعادة الوضع العادي.")
                self._notify("PC Boost — وضع الألعاب التلقائي", f"أُغلقت {prev_game} وتمت استعادة الإعدادات العادية.")
                self._on_mode_change()

    def _check_auto_focus(self) -> None:
        wl = focus.load_watchlist()
        apps = wl.get("apps") or []
        if not wl.get("enabled") or not apps:
            self._auto_focus_app = None
            return

        running = _running_exe_names()
        hit = next((a for a in apps if (a.lower() + ".exe") in running), None)
        cur = focus.active_focus()

        if hit and cur is None:
            try:
                focus.activate_focus(app_name=hit, display_title=hit)
                self._auto_focus_app = hit
                util.info(f"[التركيز التلقائي] تم اكتشاف {hit} -> توجيه طاقة الجهاز إليه تلقائياً.")
                self._notify("PC Boost — التركيز التلقائي 🔥", f"تم اكتشاف {hit} وتوجيه كامل الطاقة إليه.")
                self._on_mode_change()
            except Exception as e:  # noqa: BLE001
                util.warn(f"[التركيز التلقائي] {hit}: {e}")
        elif self._auto_focus_app:
            if cur and cur.get("app_name", "").lower() == self._auto_focus_app.lower():
                if (self._auto_focus_app.lower() + ".exe") in running:
                    focus.maintain_focus()
                else:
                    prev_app = self._auto_focus_app
                    self._auto_focus_app = None
                    focus.stop_focus()
                    util.info(f"[التركيز التلقائي] أُغلق {prev_app} -> استعادة الوضع الطبيعي.")
                    self._notify("PC Boost — التركيز التلقائي", f"أُغلق {prev_app} وتمت استعادة الوضع الطبيعي.")
                    self._on_mode_change()
            else:
                self._auto_focus_app = None

    def stop(self) -> None:
        self._stop.set()
