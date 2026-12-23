"""Tkinter GUI (Arabic, right-to-left layout, dark theme)."""
from __future__ import annotations

import logging
import os
import queue
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import __version__, backup, cleaner, gui_v2, gui_v3, gui_v4, modes, processes, ram, self_update, settings, startup, sysinfo, tray, tweaks, util

# --------------------------------------------------------------------------- theme
BG = "#0c1219"
PANEL = "#111924"
CARD = "#16212f"
CARD2 = "#1f2e41"
BORDER = "#283c52"
TEXT = "#e6edf5"
MUTED = "#94a8bd"
ACCENT = "#4fd1a5"
ACCENT_FG = "#071318"
TERM_BG = "#090e14"
GREEN = "#4fd1a5"
YELLOW = "#e9b44c"
RED = "#ea687c"
ADMIN_BG = "#0e2c26"
ADMIN_FG = "#4fd1a5"
WARN_BG = "#2b2110"
WARN_FG = "#e9b44c"
SEV = {"high": RED, "med": YELLOW, "low": ACCENT, "ok": GREEN}
SEV_ICON = {"high": "◆", "med": "▲", "low": "▸", "ok": "●"}


def apply_theme() -> None:
    p = settings.palette()
    globals().update(p)
    globals()["SEV"] = {"high": RED, "med": YELLOW, "low": ACCENT, "ok": GREEN}
    gui_v2.apply_palette(p)
    gui_v3.apply_palette(p)
    gui_v4.apply_palette(p)

F = "Segoe UI"
MONO = "Consolas"
FONT = (F, 10)
FONT_B = (F, 10, "bold")
FONT_S = (F, 9)
FONT_H = (F, 12, "bold")
FONT_T = (F, 17, "bold")
FONT_BIG = (MONO, 22, "bold")
FONT_NUM = (MONO, 17, "bold")
FONT_MONO = (MONO, 9)


def setup_style(root: tk.Tk) -> None:
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=BG, foreground=TEXT, font=FONT, bordercolor=BORDER, focuscolor=ACCENT)
    s.configure("TFrame", background=BG)
    s.configure("Panel.TFrame", background=PANEL)
    s.configure("Card.TFrame", background=CARD)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Card.TLabel", background=CARD, foreground=TEXT)
    s.configure("CardMuted.TLabel", background=CARD, foreground=MUTED, font=FONT_S)
    s.configure("Muted.TLabel", background=BG, foreground=MUTED, font=FONT_S)
    s.configure("H.TLabel", background=BG, foreground=TEXT, font=FONT_H)
    s.configure("T.TLabel", background=BG, foreground=TEXT, font=FONT_T)

    s.configure("TButton", background=CARD2, foreground=TEXT, borderwidth=1, relief="flat", padding=(14, 7), font=FONT)
    s.map("TButton", background=[("disabled", CARD), ("active", BORDER)], foreground=[("disabled", MUTED)])
    s.configure("Accent.TButton", background=ACCENT, foreground=ACCENT_FG, font=FONT_B, padding=(15, 7))
    s.map("Accent.TButton", background=[("disabled", CARD2), ("active", TEXT)], foreground=[("disabled", MUTED), ("active", ACCENT_FG)])
    s.configure("Danger.TButton", background="#7f1d1d", foreground="#ffe4e6", font=FONT_B)
    s.map("Danger.TButton", background=[("disabled", CARD2), ("active", RED)], foreground=[("active", "white")])
    s.configure("Small.TButton", padding=(9, 4), font=FONT_S)

    s.configure("TCheckbutton", background=CARD, foreground=TEXT, font=FONT_B)
    s.map("TCheckbutton", background=[("active", CARD)], indicatorcolor=[("selected", ACCENT), ("!selected", BG)])
    s.configure("Plain.TCheckbutton", background=BG, foreground=TEXT)
    s.map("Plain.TCheckbutton", background=[("active", BG)])
    s.configure("TRadiobutton", background=CARD, foreground=TEXT, font=FONT)
    s.map("TRadiobutton", background=[("active", CARD)], indicatorcolor=[("selected", ACCENT), ("!selected", BG)])

    s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=TEXT, rowheight=28,
                borderwidth=0, font=FONT)
    s.configure("Treeview.Heading", background=CARD2, foreground=ACCENT, font=FONT_B, borderwidth=0, padding=7)
    s.map("Treeview", background=[("selected", CARD2)], foreground=[("selected", ACCENT)])
    s.map("Treeview.Heading", background=[("active", BORDER)])

    for name, col in (("Green", GREEN), ("Yellow", YELLOW), ("Red", RED), ("Blue", ACCENT)):
        s.configure(f"{name}.Horizontal.TProgressbar", background=col, troughcolor=BG, borderwidth=0,
                    lightcolor=col, darkcolor=col, thickness=6)
    s.configure("Vertical.TScrollbar", background=CARD2, troughcolor=PANEL, borderwidth=0, arrowcolor=MUTED)
    s.configure("TNotebook", background=BG, borderwidth=0)
    s.configure("TNotebook.Tab", background=CARD, foreground=MUTED, padding=(14, 7), font=FONT_B, borderwidth=0)
    s.map("TNotebook.Tab", background=[("selected", CARD2), ("active", CARD2)],
          foreground=[("selected", ACCENT), ("active", TEXT)])
    s.configure("TCombobox", fieldbackground=CARD2, background=CARD2, foreground=TEXT, arrowcolor=ACCENT)


def bar_style(pct: float) -> str:
    return "Red.Horizontal.TProgressbar" if pct >= 90 else "Yellow.Horizontal.TProgressbar" if pct >= 75 \
        else "Green.Horizontal.TProgressbar"


# --------------------------------------------------------------------------- widgets
class Scrollable(ttk.Frame):
    """Vertical scrolling container. Put children inside .inner."""

    def __init__(self, master, bg=None):
        super().__init__(master)
        bg = BG if bg is None else bg
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.vsb.pack(side="left", fill="y")
        self.canvas.pack(side="right", fill="both", expand=True)
        self.bind_all("<MouseWheel>", self._wheel, add="+")

    def _wheel(self, e):
        w = self.winfo_containing(e.x_root, e.y_root)
        while w is not None:
            if w is self.canvas:
                self.canvas.yview_scroll(int(-e.delta / 120), "units")
                return
            w = w.master


def card(master, accent: str | None = None, **pack) -> tk.Frame:
    f = tk.Frame(master, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    if accent:
        tk.Frame(f, bg=accent, height=2).pack(fill="x", side="top")
    if pack:
        f.pack(**pack)
    return f


def lbl(master, text="", fg=None, bg=None, font=FONT, **kw) -> tk.Label:
    rtl = settings.is_rtl()
    kw.setdefault("anchor", "e" if rtl else "w")
    kw.setdefault("justify", "right" if rtl else "left")
    return tk.Label(master, text=settings.tx(text), fg=TEXT if fg is None else fg, bg=CARD if bg is None else bg,
                    font=font, **kw)


def make_tree(master, columns: list[tuple[str, str, int]], height=14) -> ttk.Treeview:
    """columns: (id, heading, width) given in logical order (RTL right-to-left, LTR left-to-right)."""
    rtl = settings.is_rtl()
    frame = ttk.Frame(master)
    frame.pack(fill="both", expand=True)
    ids = [c[0] for c in (reversed(columns) if rtl else columns)]
    tv = ttk.Treeview(frame, columns=ids, show="headings", height=height, selectmode="extended")
    anch = "e" if rtl else "w"
    for cid, head, width in columns:
        tv.heading(cid, text=settings.tx(head), anchor=anch)
        tv.column(cid, width=width, anchor=anch, stretch=width >= 250)
    if not rtl:
        _orig_insert = tv.insert

        def _ltr_insert(parent, index, iid=None, **kw):
            if "values" in kw and isinstance(kw["values"], (tuple, list)):
                kw["values"] = tuple(settings.tx(str(v)) if isinstance(v, str) else v for v in reversed(kw["values"]))
            return _orig_insert(parent, index, iid=iid, **kw)

        tv.insert = _ltr_insert  # type: ignore[method-assign]
    sb = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
    tv.configure(yscrollcommand=sb.set)
    sb.pack(side="left" if rtl else "right", fill="y")
    tv.pack(side="right" if rtl else "left", fill="both", expand=True)
    return tv


def _translate_tree(widget) -> None:
    """Walk all child widgets to translate text & flip RTL alignment when running in English."""
    if settings.is_rtl():
        return
    try:
        if isinstance(widget, ttk.Notebook):
            for tid in widget.tabs():
                t = widget.tab(tid, "text")
                if t:
                    widget.tab(tid, text=settings.tx(t))
        elif isinstance(widget, (tk.Label, ttk.Label, ttk.Button, ttk.Checkbutton, ttk.Radiobutton)):
            t = str(widget.cget("text"))
            if t:
                nt = settings.tx(t)
                if nt != t:
                    widget.configure(text=nt)
            if isinstance(widget, (tk.Label, ttk.Label)):
                try:
                    if str(widget.cget("anchor")) == "e":
                        widget.configure(anchor="w")
                except tk.TclError:
                    pass
                try:
                    if str(widget.cget("justify")) == "right":
                        widget.configure(justify="left")
                except tk.TclError:
                    pass
    except Exception:
        pass
    for child in widget.winfo_children():
        _translate_tree(child)


# --------------------------------------------------------------------------- app
class App(tk.Tk):
    def __init__(
        self,
        enable_tray: bool = True,
        start_page: str = "dash",
        show_splash: bool = False,
        minimized: bool = False,
        on_boot: bool = False,
    ):
        apply_theme()
        super().__init__()
        self._reload = False
        self._tray_notified = False
        self._minimized = bool(minimized)
        self._on_boot = bool(on_boot)
        self.tray: tray.TrayIcon | None = None
        self.auto: tray.AutomationWorker | None = None

        try:
            (util.DATA_DIR / ".alive").write_text(f"{os.getpid()}|{int(__import__('time').time())}", encoding="utf-8")
        except OSError:
            pass

        splash = None
        if self._minimized:
            self.withdraw()
            setup_style(self)
        elif show_splash:
            self.withdraw()
            setup_style(self)
            splash = gui_v4.SplashScreen(self)

        self.title(f"{settings.tr('app_title')}  v{__version__}")
        self.configure(bg=BG)
        sw, sh = max(800, self.winfo_screenwidth()), max(600, self.winfo_screenheight())
        w, h = min(1260, sw - 48), min(820, sh - 80)
        x, y = max(0, (sw - w) // 2), max(0, (sh - h) // 2 - 12)
        self.geometry(f"{w}x{h}+{x}+{y}")
        self.minsize(min(1060, w), min(680, h))
        try:
            ico = settings.ensure_icon()
            self.iconbitmap(str(ico))
        except Exception:
            ico = None
        setup_style(self)

        self.q: queue.Queue = queue.Queue()
        self.busy = 0
        self._log_cb = lambda lvl, msg: self.q.put(("log", lvl, msg))
        util.add_log_listener(self._log_cb)

        rtl = settings.is_rtl()
        side_nav = "right" if rtl else "left"
        anchor_nav = "e" if rtl else "w"

        self._build_header()
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        side_wrap = tk.Frame(body, bg=PANEL, width=222)
        side_wrap.pack(side=side_nav, fill="y")
        side_wrap.pack_propagate(False)
        side_scroll = Scrollable(side_wrap, bg=PANEL)
        side_scroll.pack(fill="both", expand=True)
        self.sidebar = side_scroll.inner

        self.content = ttk.Frame(body)
        self.content.pack(side=side_nav, fill="both", expand=True, padx=16, pady=(8, 0))
        self._build_footer()

        self.pages: dict[str, ttk.Frame] = {}
        self.nav_btns: dict[str, tuple[tk.Frame, tk.Frame, tk.Label]] = {}
        nav = [
            ("dash", settings.tr("nav_dash"), DashboardPage, "TELEMETRY"),
            ("bench", settings.tr("nav_bench"), lambda m, a: gui_v4.BenchmarkPage(m, a, Scrollable, make_tree), None),
            ("modes", settings.tr("nav_modes"), lambda m, a: gui_v2.ModesPage(m, a, Scrollable), "PERFORMANCE"),
            ("focus", settings.tr("nav_focus"), lambda m, a: gui_v2.FocusPage(m, a, Scrollable, make_tree), None),
            ("proc", settings.tr("nav_proc"), ProcessesPage, None),
            ("start", settings.tr("nav_start"), StartupPage, None),
            ("clean", settings.tr("nav_clean"), CleanerPage, "STORAGE"),
            ("disk", settings.tr("nav_disk"), lambda m, a: gui_v2.DiskAnalyzerPage(m, a, make_tree), None),
            ("dups", settings.tr("nav_dups"), lambda m, a: gui_v4.DuplicatesPage(m, a, make_tree), None),
            ("perf", settings.tr("nav_perf"), lambda m, a: TweaksPage(m, a, "performance"), "SYSTEM CORE"),
            ("priv", settings.tr("nav_priv"), lambda m, a: TweaksPage(m, a, "privacy"), None),
            ("svc", settings.tr("nav_svc"), lambda m, a: TweaksPage(m, a, "services"), None),
            ("debloat", settings.tr("nav_debloat"), lambda m, a: gui_v2.DebloaterPage(m, a, make_tree), None),
            ("maint", settings.tr("nav_maint"), lambda m, a: gui_v2.MaintenancePage(m, a, Scrollable, make_tree), "NET & HARDWARE"),
            ("netmon", settings.tr("nav_netmon"), lambda m, a: gui_v3.NetworkMonitorPage(m, a, make_tree), None),
            ("updater", settings.tr("nav_updater"), lambda m, a: gui_v3.UpdaterPage(m, a, make_tree), None),
            ("hw", settings.tr("nav_hw"), lambda m, a: gui_v3.HardwarePage(m, a, Scrollable, make_tree), None),
            ("backup", settings.tr("nav_backup"), BackupPage, "CONTROL"),
            ("settings", settings.tr("nav_settings"), lambda m, a: gui_v3.SettingsPage(m, a, Scrollable), None),
        ]
        tk.Frame(self.sidebar, bg=PANEL, height=4).pack()
        rail_side = "right" if rtl else "left"
        for key, title, cls, sec in nav:
            if sec:
                tk.Label(self.sidebar, text=sec, bg=PANEL, fg=MUTED, font=(MONO, 8, "bold"),
                         anchor=anchor_nav, padx=14, pady=3).pack(fill="x", pady=(8, 1))
            row = tk.Frame(self.sidebar, bg=PANEL, cursor="hand2")
            row.pack(fill="x", pady=1)
            rail = tk.Frame(row, bg=PANEL, width=3)
            rail.pack(side=rail_side, fill="y")
            b = tk.Label(row, text=title, bg=PANEL, fg=MUTED, font=(F, 9), anchor=anchor_nav,
                         padx=12, pady=6, cursor="hand2")
            b.pack(side=rail_side, fill="both", expand=True)
            for w in (row, rail, b):
                w.bind("<Button-1>", lambda e, k=key: self.show(k))
                w.bind("<Enter>", lambda e, r=row, rl=rail, lb=b, k=key: (
                    r.configure(bg=CARD), rl.configure(bg=CARD), lb.configure(bg=CARD, fg=TEXT)
                ) if self.current != k else None)
                w.bind("<Leave>", lambda e, r=row, rl=rail, lb=b, k=key: (
                    r.configure(bg=PANEL), rl.configure(bg=PANEL), lb.configure(bg=PANEL, fg=MUTED)
                ) if self.current != k else None)
            self.nav_btns[key] = (row, rail, b)
            self.pages[key] = cls(self.content, self)
        if not rtl:
            _translate_tree(self.content)
        self.current = ""
        self.show(start_page if start_page in self.pages else "dash")

        if enable_tray:
            try:
                self.tray = tray.TrayIcon(
                    on_open=lambda: self.q.put(("tray_open",)),
                    on_ram=lambda: self.q.put(("tray_ram",)),
                    on_game=lambda: self.q.put(("tray_game",)),
                    on_exit=lambda: self.q.put(("tray_exit",)),
                    icon_path=str(ico) if ico else None,
                )
            except Exception as e:  # noqa: BLE001
                util.warn(f"تعذر إنشاء أيقونة شريط المهام: {e}")
            self.auto = tray.AutomationWorker(
                notify_fn=lambda t, m: self.tray.notify(t, m) if self.tray else None,
                on_mode_change=lambda: self.q.put(("refresh_modes",)),
            )

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self_update.mark_boot_ok()
        if self._on_boot:
            self_update.start_boot_update_worker(
                notify_cb=lambda t, m: self.tray.notify(t, m) if self.tray else None,
                relaunch_args=["--minimized"] if self.tray else [],
                shutdown_cb=self.quit_app,
            )
        if splash is not None:
            def _reveal():
                splash.finish()
                self.restore_window()
            splash.bind("<Button-1>", lambda e: _reveal())
            self.after(2200, _reveal)
        elif not self._minimized:
            self.after(50, self.restore_window)
        self.after(150, self._poll)

    # ------------------------------------------------------------------ chrome
    def _build_header(self):
        h = tk.Frame(self, bg=PANEL, height=66)
        h.pack(fill="x")
        h.pack_propagate(False)
        tk.Frame(self, bg=ACCENT, height=1).pack(fill="x")
        side_a = "right" if settings.is_rtl() else "left"
        side_b = "left" if settings.is_rtl() else "right"
        self._hdr_img = None
        png = gui_v4._find_splash_png()
        if png:
            try:
                img = tk.PhotoImage(file=png)
                if img.width() > 90:
                    factor = max(1, round(img.width() / 76))
                    img = img.subsample(factor, factor)
                self._hdr_img = img
                emb = tk.Frame(h, bg=CARD2, highlightbackground=ACCENT, highlightthickness=1)
                emb.pack(side=side_a, padx=(6, 14), pady=10)
                tk.Label(emb, image=img, bg=CARD2, bd=0).pack()
            except Exception:
                self._hdr_img = None
        tk.Label(h, text="PC BOOST", bg=PANEL, fg=TEXT, font=(F, 17, "bold")).pack(
            side=side_a, padx=(6, 8 if self._hdr_img else 18))
        tk.Label(h, text=settings.tr("subtitle"), bg=PANEL, fg=ACCENT, font=(MONO, 9, "bold")).pack(side=side_a)
        insta = tk.Label(
            h, text="@mustafa.alhaj.mustafa", bg=CARD, fg=MUTED,
            font=(MONO, 9, "bold"), padx=10, pady=4, cursor="hand2",
            highlightbackground=BORDER, highlightthickness=1,
        )
        insta.pack(side=side_a, padx=14)
        insta.bind("<Enter>", lambda e: insta.configure(fg=ACCENT, highlightbackground=ACCENT))
        insta.bind("<Leave>", lambda e: insta.configure(fg=MUTED, highlightbackground=BORDER))
        insta.bind("<Button-1>", lambda e: webbrowser.open("https://www.instagram.com/mustafa.alhaj.mustafa"))
        ttk.Button(h, text=settings.tr("guide_btn"), style="Small.TButton", command=self._open_guide).pack(
            side=side_b, padx=(10, 6))
        lang_code = {"en": "EN", "ar": "ع", "fr": "FR"}.get(settings.lang(), "EN")
        ttk.Button(h, text=f"🌐 {lang_code}", style="Small.TButton", command=self._cycle_lang).pack(
            side=side_b, padx=4)
        if util.is_admin():
            privs = util.enable_admin_privileges()
            adm_txt = settings.tr("admin_ok") + (f" ({len(privs)} Win32)" if privs else "")
            tk.Label(h, text=adm_txt, bg=ADMIN_BG, fg=ADMIN_FG, font=(MONO, 8, "bold"),
                     padx=10, pady=4, highlightbackground=GREEN, highlightthickness=1).pack(side=side_b, padx=6)
        else:
            ttk.Button(h, text=settings.tr("admin_btn"), style="Accent.TButton", command=self._elevate).pack(
                side=side_b, padx=6)
            tk.Label(h, text=settings.tr("admin_warn"), bg=WARN_BG, fg=WARN_FG, font=(MONO, 8, "bold"),
                     padx=10, pady=4, highlightbackground=YELLOW, highlightthickness=1).pack(side=side_b)

    def _cycle_lang(self):
        order = ("en", "ar", "fr")
        cur = settings.lang()
        nxt = order[(order.index(cur) + 1) % len(order)] if cur in order else "en"
        settings.save({"lang": nxt})
        self.request_reload(keep_page=self.current or "dash")

    def _build_footer(self):
        tk.Frame(self, bg=BORDER, height=1).pack(fill="x", side="bottom")
        f = tk.Frame(self, bg=PANEL)
        f.pack(fill="x", side="bottom")
        top = tk.Frame(f, bg=PANEL)
        top.pack(fill="x", padx=12, pady=(6, 0))
        self.status = tk.Label(top, text=settings.tr("ready"), bg=PANEL, fg=ACCENT, font=FONT_MONO, anchor="e")
        self.status.pack(side="right")
        self.pbar = ttk.Progressbar(top, mode="indeterminate", length=180, style="Blue.Horizontal.TProgressbar")
        self.pbar.pack(side="left")
        self.log = tk.Text(f, height=4, bg=TERM_BG, fg=MUTED, font=FONT_MONO, bd=0,
                           highlightbackground=BORDER, highlightthickness=1, wrap="word", padx=10, pady=5)
        self.log.pack(fill="x", padx=12, pady=6)
        self.log.tag_configure("r", justify="right")
        self.log.tag_configure("err", foreground=RED)
        self.log.tag_configure("warn", foreground=YELLOW)
        self.log.configure(state="disabled")

    def _on_close(self):
        if self.tray:
            self.withdraw()
            self.tray.notify(settings.tr("tray_min_title"), settings.tr("tray_min_msg"))
        else:
            self.quit_app()

    def restore_window(self):
        import ctypes

        self.deiconify()
        self.state("normal")
        self.lift()
        try:
            u32 = ctypes.windll.user32
            hwnd = self.winfo_id()
            if hwnd:
                parent = u32.GetParent(hwnd) or hwnd
                u32.ShowWindow(parent, 9)  # SW_RESTORE
                u32.SetForegroundWindow(parent)
            self.attributes("-topmost", True)
            self.after(80, lambda: self.winfo_exists() and self.attributes("-topmost", False))
        except Exception:
            pass
        self.focus_force()

    def request_reload(self, keep_page: str = "settings"):
        self._reload = keep_page or "settings"
        self._cleanup_bg()
        self.destroy()

    def quit_app(self):
        self._reload = False
        self._cleanup_bg()
        try:
            (util.DATA_DIR / ".alive").unlink(missing_ok=True)
        except OSError:
            pass
        self.destroy()

    def _cleanup_bg(self):
        util.remove_log_listener(self._log_cb)
        if self.auto:
            self.auto.stop()
            self.auto = None
        if self.tray:
            self.tray.stop()
            self.tray = None

    def _open_guide(self):
        for base in (util.APP_DIR, util.BUNDLE_DIR):
            guide = base / "PCBoost_Guide.html"
            if guide.is_file():
                os.startfile(guide)
                return
        messagebox.showinfo("PC Boost", f"Guide file not found:\n{util.APP_DIR / 'PCBoost_Guide.html'}")

    def _elevate(self):
        if util.relaunch_as_admin():
            self.destroy()
        else:
            messagebox.showwarning("PC Boost", "لم يتم منح صلاحيات المسؤول.")

    def show(self, key: str):
        if self.current:
            self.pages[self.current].pack_forget()
            r, rl, lb = self.nav_btns[self.current]
            r.configure(bg=PANEL)
            rl.configure(bg=PANEL)
            lb.configure(bg=PANEL, fg=MUTED, font=(F, 9))
        self.current = key
        r, rl, lb = self.nav_btns[key]
        r.configure(bg=CARD2)
        rl.configure(bg=ACCENT)
        lb.configure(bg=CARD2, fg=TEXT, font=(F, 9, "bold"))
        page = self.pages[key]
        page.pack(fill="both", expand=True)
        if hasattr(page, "on_show"):
            page.on_show()

    # ------------------------------------------------------------------ background work
    def run_bg(self, label: str, fn, done=None):
        """Run fn() in a worker thread; done(result) runs on the UI thread."""
        self.busy += 1
        self.status.configure(text=label + " …")
        self.pbar.start(12)

        def worker():
            try:
                res, err = fn(), None
            except Exception as e:  # noqa: BLE001
                util.exception(f"خطأ: {e}")
                res, err = None, e
            self.q.put(("done", done, res, err))

        threading.Thread(target=worker, daemon=True).start()

    def _poll(self):
        wake_file = util.DATA_DIR / ".wake"
        if wake_file.is_file():
            try:
                wake_file.unlink(missing_ok=True)
            except OSError:
                pass
            self.restore_window()
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "log":
                    self._append_log(item[1], item[2])
                elif item[0] == "tray_open":
                    self.restore_window()
                elif item[0] == "tray_ram":
                    self.run_bg(settings.bi("تحرير الذاكرة", "Cleaning RAM", "Nettoyage RAM"), lambda: ram.clean_ram(flush_standby=True),
                                lambda res: self.tray.notify("PC Boost", settings.bi(f"تم تحرير {util.fmt_size(res['freed'])}", f"Freed {util.fmt_size(res['freed'])}", f"Libéré {util.fmt_size(res['freed'])}")) if self.tray else None)
                elif item[0] == "tray_game":
                    def _toggle_game():
                        am = modes.active_mode()
                        if am and am.get("id") == "gaming":
                            modes.revert()
                            return settings.bi("تم إلغاء وضع الألعاب.", "Game Mode turned OFF.", "Mode Jeu désactivé.")
                        if am:
                            return settings.bi(f"يوجد وضع نشط حالياً: {am['title']}", f"Mode already active: {settings.tx(am['title'])}", f"Mode déjà actif : {settings.tx(am['title'])}")
                        modes.activate("gaming")
                        return settings.bi("تم تفعيل وضع الألعاب!", "Game Mode enabled!", "Mode Jeu activé !")
                    self.run_bg(settings.bi("وضع الألعاب", "Game Mode", "Mode Jeu"), _toggle_game,
                                lambda msg: (self.tray.notify("PC Boost", msg) if self.tray else None,
                                             self.pages["modes"].refresh()))
                elif item[0] == "tray_exit":
                    self.quit_app()
                    return
                elif item[0] == "refresh_modes":
                    if "modes" in self.pages:
                        self.pages["modes"].refresh()
                elif item[0] == "done":
                    _, done, res, err = item
                    self.busy = max(0, self.busy - 1)
                    if not self.busy:
                        self.pbar.stop()
                        self.status.configure(text=settings.tr("ready"))
                    if err is not None:
                        messagebox.showerror("PC Boost", str(err))
                    elif done:
                        try:
                            done(res)
                        except Exception as e:  # noqa: BLE001
                            util.exception(f"خطأ في الواجهة: {e}")
        except queue.Empty:
            pass
        self.after(180, self._poll)

    def _append_log(self, lvl: int, msg: str):
        self.log.configure(state="normal")
        tags = ("r", "err") if lvl >= logging.ERROR else ("r", "warn") if lvl >= logging.WARNING else ("r",)
        self.log.insert("end", msg + "\n", tags)
        self.log.see("end")
        self.log.configure(state="disabled")

    def page_header(self, master, title: str, sub: str = "") -> ttk.Frame:
        f = ttk.Frame(master)
        f.pack(fill="x", pady=(4, 10))
        anch = "e" if settings.is_rtl() else "w"
        just = "right" if settings.is_rtl() else "left"
        ttk.Label(f, text=settings.tx(title), style="T.TLabel").pack(anchor=anch)
        if sub:
            ttk.Label(f, text=settings.tx(sub), style="Muted.TLabel", wraplength=900, justify=just).pack(anchor=anch)
        return f


# =========================================================================== pages
class DashboardPage(ttk.Frame):
    def __init__(self, master, app: App):
        super().__init__(master)
        self.app = app
        self.cpu = sysinfo.CpuMeter()
        self.disk_meter = ram.DiskMeter()
        self.loaded = False

        side_s = "right" if settings.is_rtl() else "left"
        head = app.page_header(self, "لوحة التحليل", "مراقبة حية للأداء مع رسوم بيانية وتوصيات مبنية على تحليل جهازك.")
        btns = ttk.Frame(head)
        btns.pack(anchor="e" if settings.is_rtl() else "w", pady=(8, 0))
        ttk.Button(btns, text="تحليل النظام", style="Accent.TButton", command=self.analyze).pack(side=side_s)
        ttk.Button(btns, text="تحرير الذاكرة (RAM)", command=self.boost_ram).pack(side=side_s, padx=8)
        ttk.Button(btns, text="تسريع سريع", command=self.quick_boost).pack(side=side_s)

        sc = Scrollable(self)
        sc.pack(fill="both", expand=True)
        root = sc.inner

        row = tk.Frame(root, bg=BG)
        row.pack(fill="x")
        self.mem_card = self._stat_card(row, "الذاكرة (RAM)", YELLOW)
        self.cpu_card = self._stat_card(row, "المعالج (CPU)", ACCENT)
        self.dsk_card = self._stat_card(row, "نشاط القرص (Disk)", GREEN)

        info = card(root, fill="x", pady=(10, 0))
        self.sys_lbl = lbl(info, "", fg=MUTED, font=FONT_S)
        self.sys_lbl.pack(fill="x", padx=14, pady=10)

        lbl(root, "الأقراص", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        self.disk_box = tk.Frame(root, bg=BG)
        self.disk_box.pack(fill="x")

        lbl(root, "التوصيات", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        self.rec_box = card(root, fill="x")
        lbl(self.rec_box, "اضغط «تحليل النظام» للحصول على توصيات.", fg=MUTED).pack(fill="x", padx=14, pady=12)

        lbl(root, "أكثر البرامج استهلاكاً للذاكرة", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        self.top_box = card(root, fill="x", pady=(0, 14))

        self._tick()

    def _stat_card(self, master, title, color):
        c = card(master, accent=color)
        c.pack(side="right", fill="both", expand=True, padx=(0, 10))
        top = tk.Frame(c, bg=CARD)
        top.pack(fill="x", padx=14, pady=(10, 0))
        lbl(top, title, fg=MUTED, font=FONT_S).pack(side="right")
        big = lbl(top, "—", fg=color, font=FONT_NUM)
        big.pack(side="left")
        chart = gui_v2.LiveChart(c, color=color, height=62)
        chart.pack(fill="x", padx=12, pady=(4, 4))
        bar = ttk.Progressbar(c, maximum=100, style="Green.Horizontal.TProgressbar")
        bar.pack(fill="x", padx=12, pady=(0, 4))
        sub = lbl(c, "", fg=MUTED, font=FONT_S)
        sub.pack(fill="x", padx=12, pady=(0, 10))
        return {"big": big, "bar": bar, "sub": sub, "chart": chart}

    def _tick(self):
        try:
            m = sysinfo.memory()
            self.mem_card["big"].configure(text=f"{m['percent']}%")
            self.mem_card["bar"].configure(value=m["percent"], style=bar_style(m["percent"]))
            self.mem_card["chart"].push(m["percent"])
            self.mem_card["sub"].configure(text=settings.tx(f"المتاح {util.fmt_size(m['avail'])} من {util.fmt_size(m['total'])}"))

            c = self.cpu.percent()
            self.cpu_card["big"].configure(text=f"{c:.0f}%")
            self.cpu_card["bar"].configure(value=c, style=bar_style(c))
            self.cpu_card["chart"].push(c)

            dp, bps = self.disk_meter.sample()
            self.dsk_card["big"].configure(text=f"{dp:.0f}%")
            self.dsk_card["bar"].configure(value=dp, style=bar_style(dp))
            self.dsk_card["chart"].push(dp)
            self.dsk_card["sub"].configure(text=settings.tx(f"النقل: {util.fmt_size(bps)}/ث  •  التشغيل: {sysinfo.fmt_uptime(sysinfo.uptime_seconds())}"))
        except Exception:
            pass
        self.after(1200, self._tick)

    def boost_ram(self):
        def done(res):
            messagebox.showinfo(
                "تحرير الذاكرة (RAM)",
                f"تم تحرير {util.fmt_size(res['freed'])}.\n"
                f"تم ضغط {res['trimmed']} عملية"
                + (" وتفريغ Standby List." if res["standby_flushed"] else ".")
                + f"\nالمتاح الآن: {util.fmt_size(res['after_avail'])} ({100 - res['after_percent']}% حر).",
            )

        self.app.run_bg("جاري تحرير الذاكرة", lambda: ram.clean_ram(flush_standby=True), done)

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.cpu_card["sub"].configure(text=sysinfo.cpu_name())
            self.sys_lbl.configure(text=f"{sysinfo.os_name()}   •   {sysinfo.cpu_name()}   •   "
                                        f"سطح المكتب: {sysinfo.desktop_path()}")
            self._render_disks(sysinfo.disks())
            self.analyze()

    def _render_disks(self, disks):
        for w in self.disk_box.winfo_children():
            w.destroy()
        for d in disks:
            c = card(self.disk_box, fill="x", pady=3)
            top = tk.Frame(c, bg=CARD)
            top.pack(fill="x", padx=14, pady=(8, 2))
            lbl(top, f"{d['root']}  {d['label']}", font=FONT_B).pack(side="right")
            free_col = RED if d["percent"] >= 95 else YELLOW if d["percent"] >= 88 else MUTED
            lbl(top, f"المتاح {util.fmt_size(d['free'])} من {util.fmt_size(d['total'])}  ({d['fs']})",
                fg=free_col, font=FONT_S).pack(side="left")
            ttk.Progressbar(c, maximum=100, value=d["percent"], style=bar_style(d["percent"])).pack(
                fill="x", padx=14, pady=(0, 10))

    def analyze(self):
        self.app.run_bg("جاري تحليل النظام", sysinfo.analyze, self._show_analysis)

    def _show_analysis(self, r):
        self._render_disks(r["disks"])
        for w in self.rec_box.winfo_children():
            w.destroy()
        for sev, text in r["recommendations"]:
            row = tk.Frame(self.rec_box, bg=CARD)
            row.pack(fill="x", padx=14, pady=5)
            tk.Label(row, text=SEV_ICON[sev], fg=SEV[sev], bg=CARD, font=(F, 12)).pack(side="right", anchor="n")
            lbl(row, text, wraplength=820).pack(side="right", fill="x", padx=8)
        for w in self.top_box.winfo_children():
            w.destroy()
        for p in r["top"]:
            row = tk.Frame(self.top_box, bg=CARD)
            row.pack(fill="x", padx=14, pady=2)
            lbl(row, p["name"], font=FONT_B, width=22).pack(side="right")
            lbl(row, p["kind"], fg=MUTED, font=FONT_S).pack(side="right", padx=10)
            lbl(row, util.fmt_size(p["mem"]), fg=YELLOW if p["mem"] > 400 * 1024 ** 2 else TEXT).pack(side="left")
        tk.Frame(self.top_box, bg=CARD, height=8).pack()

    def quick_boost(self):
        safe_targets = [t for t in cleaner.TARGETS if t.default and (util.is_admin() or not t.admin)]
        msg = ("سيتم:\n\n• تنظيف: " + "، ".join(t.title for t in safe_targets) +
               "\n• إيقاف خوادم Gradle/Kotlin الخاملة\n\nلن يتم تغيير أي إعداد في النظام. متابعة؟")
        if not messagebox.askyesno("تسريع سريع", msg):
            return

        def job():
            freed = 0
            for t in safe_targets:
                freed += cleaner.clean(t)[0]
            n = processes.stop_gradle_daemons()
            return freed, n

        def done(res):
            freed, n = res
            messagebox.showinfo("تسريع سريع", f"تم تحرير {util.fmt_size(freed)} من القرص.\nتم إيقاف {n} خادم Gradle.")
            self.analyze()

        self.app.run_bg("جاري التسريع السريع", job, done)


class ProcessesPage(ttk.Frame):
    def __init__(self, master, app: App):
        super().__init__(master)
        self.app = app
        self.procs: list[dict] = []
        app.page_header(self, "العمليات الجارية", "البرامج التي تعمل الآن مرتبة حسب استهلاك الذاكرة. "
                                                   "العمليات الأساسية للنظام والحماية محمية ولا يمكن إغلاقها من هنا.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="🔄 تحديث", style="Accent.TButton", command=self.refresh).pack(side="right")
        ttk.Button(bar, text="✖ إغلاق المحدد", style="Danger.TButton", command=self.kill_selected).pack(side="right", padx=6)
        ttk.Button(bar, text="إيقاف Gradle", command=self.stop_gradle).pack(side="right", padx=6)
        ttk.Button(bar, text="🧠 تحرير RAM", command=lambda: app.run_bg("تحرير الذاكرة", ram.clean_ram, lambda r: self.refresh())).pack(side="right")
        ttk.Button(bar, text="تشغيل OneDrive", command=lambda: app.run_bg("تشغيل OneDrive", processes.onedrive_start)).pack(side="left")
        ttk.Button(bar, text="⏸ إيقاف OneDrive مؤقتاً", command=self.pause_onedrive).pack(side="left", padx=6)

        self.groups_box = tk.Frame(self, bg=BG)
        self.groups_box.pack(fill="x", pady=(0, 8))

        self.tv = make_tree(self, [("name", "البرنامج", 180), ("kind", "النوع", 260), ("mem", "الذاكرة", 100),
                                   ("cpu", "المعالج", 80), ("pid", "PID", 70), ("path", "المسار", 360)])
        self.tv.tag_configure("prot", foreground=MUTED)
        self.tv.tag_configure("heavy", foreground=YELLOW)
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.refresh()

    def refresh(self):
        self.app.run_bg("جاري قراءة العمليات", lambda: processes.snapshot(sample=True), self._render)

    def _render(self, procs):
        self.procs = procs
        self.tv.delete(*self.tv.get_children())
        for p in sorted(procs, key=lambda p: p["mem"], reverse=True):
            tag = "prot" if p["protected"] else "heavy" if p["mem"] > 300 * 1024 ** 2 or p["cpu"] > 15 else ""
            self.tv.insert("", "end", iid=str(p["id"]), tags=(tag,), values=(
                p["path"], p["id"], f"{p['cpu']:.1f}%", util.fmt_size(p["mem"]),
                p["kind"] + ("  (محمي)" if p["protected"] else ""), p["name"]))
        for w in self.groups_box.winfo_children():
            w.destroy()
        for g in processes.group_heavy(procs)[:4]:
            c = card(self.groups_box)
            c.pack(side="right", fill="both", expand=True, padx=(0, 8))
            lbl(c, g["title"], font=FONT_B).pack(fill="x", padx=12, pady=(8, 0))
            lbl(c, f"{g['count']} عملية • {util.fmt_size(g['mem'])} • معالج {g['cpu']}%", fg=MUTED,
                font=FONT_S).pack(fill="x", padx=12)
            ttk.Button(c, text="إغلاق المجموعة", style="Small.TButton",
                       command=lambda g=g: self.kill_group(g)).pack(anchor="e", padx=12, pady=8)

    def _confirm_kill(self, names: list[str], note: str = "") -> bool:
        shown = "\n".join(f"• {n}" for n in names[:15]) + ("\n…" if len(names) > 15 else "")
        return messagebox.askyesno("تأكيد الإغلاق", f"سيتم إغلاق:\n{shown}\n\n{note}\nقد تفقد العمل غير المحفوظ. متابعة؟",
                                   icon="warning")

    def kill_selected(self):
        sel = [int(i) for i in self.tv.selection()]
        procs = {p["id"]: p for p in self.procs}
        sel = [i for i in sel if i in procs and not procs[i]["protected"]]
        if not sel:
            messagebox.showinfo("PC Boost", "حدد عملية أو أكثر (غير محمية) من القائمة.")
            return
        if self._confirm_kill([f"{procs[i]['name']} (PID {i})" for i in sel]):
            self.app.run_bg("جاري الإغلاق", lambda: processes.kill(sel), lambda r: self.refresh())

    def kill_group(self, g):
        if self._confirm_kill([f"{g['title']} — {g['count']} عملية"], g["note"]):
            self.app.run_bg("جاري الإغلاق", lambda: processes.kill(g["ids"]), lambda r: self.refresh())

    def stop_gradle(self):
        self.app.run_bg("إيقاف Gradle", lambda: processes.stop_gradle_daemons(self.procs or None),
                        lambda r: self.refresh())

    def pause_onedrive(self):
        if messagebox.askyesno("OneDrive", "سيتم إيقاف OneDrive حتى تعيد تشغيله أو تعيد تشغيل الجهاز.\n"
                                           "الملفات لن تُرفع خلال هذه الفترة. متابعة؟"):
            self.app.run_bg("إيقاف OneDrive", processes.onedrive_shutdown, lambda r: self.refresh())


class StartupPage(ttk.Frame):
    def __init__(self, master, app: App):
        super().__init__(master)
        self.app = app
        self.items: list[dict] = []
        app.page_header(self, "برامج بدء التشغيل",
                        "التعطيل هنا يعمل بنفس طريقة مدير المهام: لا يحذف البرنامج ولا الإدخال، ويمكن إعادة التفعيل في أي وقت.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="🔄 تحديث", style="Accent.TButton", command=self.refresh).pack(side="right")
        ttk.Button(bar, text="⛔ تعطيل المحدد", command=lambda: self.toggle(False)).pack(side="right", padx=6)
        ttk.Button(bar, text="✔ تفعيل المحدد", command=lambda: self.toggle(True)).pack(side="right")
        self.tv = make_tree(self, [("name", "الاسم", 230), ("state", "الحالة", 90), ("source", "المصدر", 170),
                                   ("cmd", "الأمر", 520)])
        self.tv.tag_configure("off", foreground=MUTED)
        self.tv.tag_configure("ess", foreground=GREEN)
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.refresh()

    def refresh(self):
        self.app.run_bg("قراءة بدء التشغيل", startup.list_items, self._render)

    def _render(self, items):
        self.items = items
        self.tv.delete(*self.tv.get_children())
        for i, it in enumerate(items):
            state = "مفعّل" if it["enabled"] else "معطّل"
            tag = "ess" if it["essential"] else "" if it["enabled"] else "off"
            self.tv.insert("", "end", iid=str(i), tags=(tag,), values=(
                it["command"], it["source"], state + ("  (أساسي)" if it["essential"] else ""), it["name"]))

    def toggle(self, enabled: bool):
        sel = [self.items[int(i)] for i in self.tv.selection()]
        if not sel:
            messagebox.showinfo("PC Boost", "حدد عنصراً أو أكثر من القائمة.")
            return

        def job():
            errs = []
            for it in sel:
                try:
                    startup.set_enabled(it, enabled)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{it['name']}: {e}")
            return errs

        def done(errs):
            if errs:
                messagebox.showwarning("PC Boost", "\n".join(errs))
            self.refresh()

        self.app.run_bg("تحديث بدء التشغيل", job, done)


class CleanerPage(ttk.Frame):
    def __init__(self, master, app: App):
        super().__init__(master)
        self.app = app
        app.page_header(self, "تنظيف الملفات غير الضرورية",
                        "يحذف محتوى مجلدات الكاش والملفات المؤقتة فقط. الملفات المستخدمة حالياً يتم تخطيها، "
                        "ولا يتم المساس بملفاتك الشخصية.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="🔍 فحص", style="Accent.TButton", command=self.scan).pack(side="right")
        ttk.Button(bar, text="🧹 تنظيف المحدد", style="Danger.TButton", command=self.clean).pack(side="right", padx=6)
        self.total = ttk.Label(bar, text="", style="H.TLabel")
        self.total.pack(side="left")

        sc = Scrollable(self)
        sc.pack(fill="both", expand=True)
        self.vars: dict[str, tk.BooleanVar] = {}
        self.size_lbls: dict[str, tk.Label] = {}
        self.sizes: dict[str, int] = {}
        for t in cleaner.TARGETS:
            c = card(sc.inner, fill="x", pady=3)
            top = tk.Frame(c, bg=CARD)
            top.pack(fill="x", padx=12, pady=(8, 0))
            v = tk.BooleanVar(value=t.default and (util.is_admin() or not t.admin))
            self.vars[t.id] = v
            ttk.Checkbutton(top, text=t.title, variable=v, command=self._update_total).pack(side="right")
            if t.admin:
                lbl(top, "  مسؤول", fg=YELLOW, font=FONT_S).pack(side="right")
            sl = lbl(top, "—", fg=MUTED, font=FONT_B)
            sl.pack(side="left")
            self.size_lbls[t.id] = sl
            lbl(c, t.desc, fg=MUTED, font=FONT_S).pack(fill="x", padx=36, pady=(0, 8))
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.scan()

    def scan(self):
        def job():
            return {t.id: cleaner.scan(t) for t in cleaner.TARGETS}

        self.app.run_bg("جاري فحص الملفات", job, self._render)

    def _render(self, res):
        for tid, (size, count) in res.items():
            self.sizes[tid] = size
            txt = f"{util.fmt_size(size)}  ({count} ملف)" if count else "نظيف"
            self.size_lbls[tid].configure(text=settings.tx(txt),
                                          fg=YELLOW if size > 500 * 1024 ** 2 else MUTED)
        self._update_total()

    def _update_total(self):
        total = sum(sz for tid, sz in self.sizes.items() if self.vars[tid].get())
        self.total.configure(text=settings.tx(f"يمكن تحرير حوالي {util.fmt_size(total)}"))

    def clean(self):
        sel = [t for t in cleaner.TARGETS if self.vars[t.id].get()]
        if not sel:
            return
        if not messagebox.askyesno("تأكيد التنظيف", "سيتم حذف محتوى:\n" + "\n".join(f"• {t.title}" for t in sel)
                                   + "\n\nلا يمكن استرجاع هذه الملفات. متابعة؟"):
            return

        def job():
            return sum(cleaner.clean(t)[0] for t in sel)

        def done(freed):
            messagebox.showinfo("التنظيف", f"تم تحرير {util.fmt_size(freed)}.")
            self.scan()

        self.app.run_bg("جاري التنظيف", job, done)


CAT_INFO = {
    "performance": ("تويكات الأداء", "تعديلات تسرّع الواجهة والاستجابة. كل تعديل يُحفظ قبله نسخة احتياطية ويمكن التراجع عنه."),
    "privacy": ("الخصوصية وإيقاف التتبع", "تقليل البيانات التي يرسلها Windows وإيقاف الإعلانات والاقتراحات."),
    "services": ("الخدمات", "تعطيل خدمات Windows غير الضرورية. التراجع يعيد نوع التشغيل الأصلي لكل خدمة."),
}


class TweaksPage(ttk.Frame):
    def __init__(self, master, app: App, cat: str):
        super().__init__(master)
        self.app = app
        self.cat = cat
        self.items = [t for t in tweaks.TWEAKS if t.cat == cat]
        title, sub = CAT_INFO[cat]
        app.page_header(self, title, sub)

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="تطبيق المحدد", style="Accent.TButton", command=self.apply_selected).pack(side="right")
        ttk.Button(bar, text="تراجع عن المحدد", command=self.undo_selected).pack(side="right", padx=6)
        ttk.Button(bar, text="تحديد المستحسن", command=self.select_recommended).pack(side="right")
        if any(t.level == "extreme" for t in self.items):
            ttk.Button(bar, text="تحديد الاحترافي", command=self.select_extreme).pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="إلغاء التحديد", command=lambda: [v.set(False) for v in self.vars.values()]).pack(
            side="right", padx=6)
        self.rp_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="إنشاء نقطة استعادة قبل التطبيق", variable=self.rp_var,
                        style="Plain.TCheckbutton").pack(side="left")

        sc = Scrollable(self)
        sc.pack(fill="both", expand=True)
        self.vars: dict[str, tk.BooleanVar] = {}
        self.status_lbls: dict[str, tk.Label] = {}
        self.undo_btns: dict[str, ttk.Button] = {}
        lvl_meta = (
            ("safe", "آمن — مستحسن لمعظم المستخدمين", GREEN),
            ("advanced", "متقدم — اقرأ التحذير قبل التطبيق", YELLOW),
            ("extreme", "احترافي — أقصى أداء وزمن استجابة (قابل للتراجع)", "#ff6b35"),
        )
        for level, head, col in lvl_meta:
            group = [t for t in self.items if t.level == level]
            if not group:
                continue
            lbl(sc.inner, head, bg=BG, fg=col, font=FONT_H).pack(fill="x", pady=(10, 4))
            for t in group:
                self._row(sc.inner, t)
        self.loaded = False

    def _row(self, master, t: tweaks.Tweak):
        c = card(master, fill="x", pady=3)
        top = tk.Frame(c, bg=CARD)
        top.pack(fill="x", padx=12, pady=(8, 0))
        v = tk.BooleanVar(value=False)
        self.vars[t.id] = v
        ttk.Checkbutton(top, text=t.title, variable=v).pack(side="right")
        if t.recommended:
            tk.Label(top, text=" مستحسن ", bg="#1e3a8a", fg="#bfdbfe", font=FONT_S).pack(side="right", padx=8)
        if t.needs_admin:
            lbl(top, "مسؤول", fg=YELLOW, font=FONT_S).pack(side="right", padx=4)
        ub = ttk.Button(top, text="تراجع", style="Small.TButton", command=lambda: self.undo([t]))
        ub.pack(side="left")
        self.undo_btns[t.id] = ub
        st = lbl(top, "…", fg=MUTED, font=FONT_B)
        st.pack(side="left", padx=10)
        self.status_lbls[t.id] = st
        lbl(c, t.desc, fg=MUTED, font=FONT_S, wraplength=860).pack(fill="x", padx=36)
        notes = []
        if t.restart:
            notes.append("↻ " + tweaks.RESTART_TEXT[t.restart])
        if notes:
            lbl(c, "   ".join(notes), fg=ACCENT, font=FONT_S).pack(fill="x", padx=36)
        if t.warning:
            lbl(c, "⚠ " + t.warning, fg=YELLOW, font=FONT_S, wraplength=860).pack(fill="x", padx=36)
        tk.Frame(c, bg=CARD, height=6).pack()

    def on_show(self):
        self.refresh_status()

    def refresh_status(self):
        def job():
            return {t.id: (t.applicable(), t.is_applied(), t.can_undo()) for t in self.items}

        self.app.run_bg("قراءة حالة التعديلات", job, self._render_status)

    def _render_status(self, res):
        for tid, (avail, applied, can_undo) in res.items():
            if not avail:
                self.status_lbls[tid].configure(text=settings.tx("غير متوفر"), fg=MUTED)
            elif applied:
                self.status_lbls[tid].configure(text=settings.tx("✔ مطبّق"), fg=GREEN)
            else:
                self.status_lbls[tid].configure(text=settings.tx("غير مطبّق"), fg=MUTED)
            self.undo_btns[tid].state(["!disabled"] if can_undo else ["disabled"])

    def select_recommended(self):
        for t in self.items:
            self.vars[t.id].set(t.recommended and t.level != "extreme")

    def select_extreme(self):
        for t in self.items:
            self.vars[t.id].set(t.level == "extreme" and not t.warning)

    def _selected(self):
        return [t for t in self.items if self.vars[t.id].get()]

    def apply_selected(self):
        sel = self._selected()
        if not sel:
            messagebox.showinfo("PC Boost", "حدد تعديلاً أو أكثر.")
            return
        if any(t.needs_admin for t in sel) and not util.is_admin():
            messagebox.showwarning("PC Boost", "بعض التعديلات المحددة تحتاج صلاحيات المسؤول.\n"
                                               "استخدم زر «إعادة التشغيل كمسؤول» في الأعلى.")
            return
        warn = [t for t in sel if t.warning]
        msg = "سيتم تطبيق:\n" + "\n".join(f"• {t.title}" for t in sel)
        if warn:
            msg += "\n\nتحذيرات:\n" + "\n".join(f"⚠ {t.title}: {t.warning}" for t in warn)
        msg += "\n\nسيتم حفظ نسخة احتياطية ويمكنك التراجع لاحقاً. متابعة؟"
        if not messagebox.askyesno("تأكيد التطبيق", msg, icon="warning" if warn else "question"):
            return
        make_rp = self.rp_var.get() and util.is_admin()

        def job():
            if make_rp:
                backup.create_restore_point("PC Boost - قبل التويكات")
            errs, restart = [], set()
            for t in sel:
                try:
                    tweaks.apply(t)
                    if t.restart:
                        restart.add(t.restart)
                except Exception as e:  # noqa: BLE001
                    util.error(f"فشل «{t.title}»: {e}")
                    errs.append(f"{t.title}: {e}")
            return errs, restart

        self.app.run_bg("جاري تطبيق التعديلات", job, self._after_apply)

    def _after_apply(self, res):
        errs, restart = res
        self.refresh_status()
        if errs:
            messagebox.showwarning("PC Boost", "بعض التعديلات لم تُطبّق:\n\n" + "\n".join(errs))
        if "reboot" in restart:
            messagebox.showinfo("PC Boost", "تم التطبيق. أعد تشغيل الجهاز لتفعيل كل التغييرات.")
        elif "logoff" in restart:
            messagebox.showinfo("PC Boost", "تم التطبيق. سجّل الخروج ثم الدخول لتفعيل كل التغييرات.")
        elif "explorer" in restart:
            if messagebox.askyesno("PC Boost", "تم التطبيق. إعادة تشغيل مستكشف الملفات الآن لتفعيل التغييرات؟"):
                self.app.run_bg("إعادة تشغيل المستكشف", tweaks.restart_explorer)
        elif not errs:
            messagebox.showinfo("PC Boost", "تم تطبيق التعديلات بنجاح.")

    def undo_selected(self):
        sel = [t for t in self._selected() if t.can_undo()]
        if not sel:
            messagebox.showinfo("PC Boost", "لا توجد تعديلات محددة يمكن التراجع عنها (يجب أن تكون طُبّقت من هذه الأداة).")
            return
        self.undo(sel)

    def undo(self, items):
        if not messagebox.askyesno("تأكيد التراجع", "إرجاع الإعدادات الأصلية لـ:\n" +
                                   "\n".join(f"• {t.title}" for t in items)):
            return

        def job():
            errs = []
            for t in items:
                try:
                    tweaks.undo(t.id)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{t.title}: {e}")
            return errs

        def done(errs):
            self.refresh_status()
            if errs:
                messagebox.showwarning("PC Boost", "\n".join(errs))
            else:
                messagebox.showinfo("PC Boost", "تم التراجع. بعض التغييرات تحتاج إعادة تشغيل أو تسجيل خروج.")

        self.app.run_bg("جاري التراجع", job, done)


class BackupPage(ttk.Frame):
    def __init__(self, master, app: App):
        super().__init__(master)
        self.app = app
        app.page_header(self, "النسخ الاحتياطي والتراجع",
                        "كل تعديل تطبقه الأداة يُسجَّل هنا مع قيمه الأصلية، وتُحفظ نسخة من مفاتيح الريجستري "
                        "بصيغة ‎.reg‎ في مجلد data\\backups.")
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="💾 إنشاء نقطة استعادة", style="Accent.TButton", command=self.restore_point).pack(side="right")
        ttk.Button(bar, text="تفعيل حماية النظام", command=self.enable_protection).pack(side="right", padx=6)
        ttk.Button(bar, text="فتح استعادة النظام", command=lambda: util.run(["rstrui.exe"], timeout=2)).pack(side="right")
        ttk.Button(bar, text="📤 تصدير الإعدادات", command=self.export_profile).pack(side="right", padx=6)
        ttk.Button(bar, text="📥 استيراد إعدادات", command=self.import_profile).pack(side="right")
        ttk.Button(bar, text="📂 مجلد النسخ", command=lambda: os.startfile(util.BACKUP_DIR)).pack(side="left")
        ttk.Button(bar, text="📄 ملف السجل", command=lambda: os.startfile(util.LOG_DIR / "pcboost.log")).pack(
            side="left", padx=6)

        bar2 = ttk.Frame(self)
        bar2.pack(fill="x", pady=(4, 8))
        ttk.Label(bar2, text="التعديلات المطبقة بواسطة الأداة", style="H.TLabel").pack(side="right")
        ttk.Button(bar2, text="↩ تراجع عن الكل", style="Danger.TButton", command=self.undo_all).pack(side="left")
        ttk.Button(bar2, text="↩ تراجع عن المحدد", command=self.undo_selected).pack(side="left", padx=6)
        self.tv = make_tree(self, [("title", "التعديل", 380), ("when", "تاريخ التطبيق", 160),
                                   ("n", "عدد التغييرات", 110), ("id", "المعرّف", 160)])

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.tv.delete(*self.tv.get_children())
        for tid, e in backup.load_journal().items():
            self.tv.insert("", "end", iid=tid, values=(tid, len(e.get("changes", [])), e.get("applied_at", ""),
                                                      e.get("title", tid)))

    def restore_point(self):
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "إنشاء نقطة استعادة يحتاج صلاحيات المسؤول.")
            return
        self.app.run_bg("جاري إنشاء نقطة استعادة", lambda: backup.create_restore_point("PC Boost - يدوي"),
                        lambda r: messagebox.showinfo("نقطة استعادة", r[1]))

    def enable_protection(self):
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "يحتاج صلاحيات المسؤول.")
            return
        self.app.run_bg("تفعيل حماية النظام", backup.enable_system_protection,
                        lambda r: messagebox.showinfo("حماية النظام", r[1]))

    def _undo(self, ids):
        if not ids:
            return
        if not messagebox.askyesno("تأكيد التراجع", f"إرجاع الإعدادات الأصلية لـ {len(ids)} تعديل؟"):
            return

        def job():
            errs = []
            for tid in ids:
                try:
                    tweaks.undo(tid)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{tid}: {e}")
            return errs

        def done(errs):
            self.refresh()
            messagebox.showinfo("PC Boost", "\n".join(errs) if errs else "تم التراجع بنجاح. قد تحتاج إعادة التشغيل.")

        self.app.run_bg("جاري التراجع", job, done)

    def undo_selected(self):
        self._undo(list(self.tv.selection()))

    def undo_all(self):
        self._undo(list(backup.load_journal().keys()))

    def export_profile(self):
        applied = [t.id for t in tweaks.TWEAKS if t.can_undo() or t.is_applied()]
        if not applied:
            messagebox.showinfo("تصدير الإعدادات", "لا توجد تعديلات مطبقة لتصديرها حالياً.")
            return
        path = filedialog.asksaveasfilename(
            title="حفظ ملف إعدادات PC Boost",
            defaultextension=".json",
            initialfile="pcboost_profile.json",
            filetypes=[("PC Boost Profile", "*.json")],
        )
        if not path:
            return
        try:
            backup.export_profile(path, applied)
            messagebox.showinfo("تصدير الإعدادات", f"تم تصدير {len(applied)} تعديل بنجاح.")
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("PC Boost", str(e))

    def import_profile(self):
        path = filedialog.askopenfilename(
            title="استيراد ملف إعدادات PC Boost",
            filetypes=[("PC Boost Profile", "*.json")],
        )
        if not path:
            return
        try:
            prof = backup.import_profile(path)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("PC Boost", str(e))
            return
        valid = [tweaks.TWEAKS_BY_ID[tid] for tid in prof["tweaks"] if tid in tweaks.TWEAKS_BY_ID]
        if not valid:
            messagebox.showinfo("استيراد إعدادات", "الملف لا يحتوي على تعديلات معروفة.")
            return
        if any(t.needs_admin for t in valid) and not util.is_admin():
            messagebox.showwarning("PC Boost", "بعض التعديلات في هذا الملف تحتاج تشغيل الأداة كمسؤول.")
            return
        msg = f"تطبيق {len(valid)} تعديل من الملف المستورد؟\n\n" + "\n".join(f"• {t.title}" for t in valid[:15])
        if len(valid) > 15:
            msg += f"\n… و{len(valid) - 15} أخرى"
        if not messagebox.askyesno("تأكيد استيراد الإعدادات", msg):
            return

        def job():
            errs = []
            for t in valid:
                try:
                    tweaks.apply(t)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{t.title}: {e}")
            return errs

        def done(errs):
            self.refresh()
            messagebox.showinfo("استيراد الإعدادات", "\n".join(errs) if errs else "تم تطبيق ملف الإعدادات بنجاح.")

        self.app.run_bg("جاري تطبيق ملف الإعدادات", job, done)


def _show_splash():
    """Brief developer splash shown once on startup."""
    import tkinter as tk
    import webbrowser

    sp = tk.Tk()
    sp.overrideredirect(True)
    sp.configure(bg="#0f1420")
    sp.attributes("-topmost", True)

    W, H = 440, 220
    sw = sp.winfo_screenwidth()
    sh = sp.winfo_screenheight()
    x = (sw - W) // 2
    y = (sh - H) // 2
    sp.geometry(f"{W}x{H}+{x}+{y}")

    # ── subtle border frame ──
    frame = tk.Frame(sp, bg="#1e2a45", bd=0)
    frame.place(x=1, y=1, width=W - 2, height=H - 2)

    tk.Label(
        frame,
        text="⚡  PC Boost",
        bg="#1e2a45",
        fg="#3b82f6",
        font=("Segoe UI", 26, "bold"),
    ).pack(pady=(30, 6))

    tk.Label(
        frame,
        text="Developed by  Mustafa Alhaj Mustafa",
        bg="#1e2a45",
        fg="#e8ecf4",
        font=("Segoe UI", 12),
    ).pack()

    insta = tk.Label(
        frame,
        text="📷  mustafa.alhaj.mustafa",
        bg="#1e2a45",
        fg="#60a5fa",
        font=("Segoe UI", 10, "underline"),
        cursor="hand2",
    )
    insta.pack(pady=(6, 0))
    insta.bind(
        "<Button-1>",
        lambda e: webbrowser.open(
            "https://www.instagram.com/mustafa.alhaj.mustafa"
        ),
    )

    tk.Label(
        frame,
        text="Click anywhere to continue",
        bg="#1e2a45",
        fg="#4b5563",
        font=("Segoe UI", 8),
    ).pack(pady=(14, 0))

    # close on click anywhere or after 2.5 s
    sp.bind("<Button-1>", lambda e: sp.destroy())
    frame.bind("<Button-1>", lambda e: sp.destroy())
    sp.after(2500, sp.destroy)
    sp.mainloop()


def main(minimized: bool = False, on_boot: bool = False):
    import ctypes
    import ctypes.wintypes as wt

    try:
        ctypes_dpi()
    except Exception:
        pass

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
    k32.CreateMutexW.restype = wt.HANDLE
    k32.CloseHandle.argtypes = [wt.HANDLE]
    k32.CloseHandle.restype = wt.BOOL
    mutex = k32.CreateMutexW(None, False, "Local\\PCBoostAppMutex")
    if ctypes.get_last_error() == 183:
        if not minimized:
            try:
                (util.DATA_DIR / ".wake").write_text("1", encoding="utf-8")
            except OSError:
                pass
        if mutex:
            k32.CloseHandle(mutex)
        return

    start_page = "dash"
    first = True
    try:
        while True:
            app = App(
                enable_tray=True,
                start_page=start_page,
                show_splash=(first and not minimized),
                minimized=(minimized and first),
                on_boot=(on_boot and first),
            )
            first = False
            app.mainloop()
            if app._reload:
                start_page = app._reload if isinstance(app._reload, str) else "settings"
                minimized = False
                on_boot = False
                continue
            break
    finally:
        try:
            (util.DATA_DIR / ".alive").unlink(missing_ok=True)
        except OSError:
            pass
        if mutex:
            k32.CloseHandle(mutex)


def ctypes_dpi():
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        ctypes.windll.user32.SetProcessDPIAware()
