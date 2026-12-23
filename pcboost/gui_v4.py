"""PC Boost v4.0 UI: SplashScreen, HealthGauge, BenchmarkPage, DuplicatesPage."""
from __future__ import annotations

import math
import os
import subprocess
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import __version__, benchmark, disk_analyzer, duplicates, report, settings, sysinfo, util

BG = "#0c1219"
PANEL = "#111924"
CARD = "#16212f"
CARD2 = "#1f2e41"
BORDER = "#283c52"
TEXT = "#e6edf5"
MUTED = "#94a8bd"
ACCENT = "#4fd1a5"
GREEN = "#4fd1a5"
YELLOW = "#e9b44c"
RED = "#ea687c"

F = "Segoe UI"
MONO = "Consolas"
FONT = (F, 10)
FONT_B = (F, 10, "bold")
FONT_S = (F, 9)
FONT_H = (F, 12, "bold")


def apply_palette(p: dict[str, str]) -> None:
    globals().update({k: p[k] for k in ("BG", "PANEL", "CARD", "CARD2", "BORDER", "TEXT", "MUTED", "ACCENT", "GREEN", "YELLOW", "RED")})


def _card(master, accent: str | None = None, **pack) -> tk.Frame:
    f = tk.Frame(master, bg=CARD, highlightbackground=BORDER, highlightthickness=1)
    if accent:
        tk.Frame(f, bg=accent, height=2).pack(fill="x", side="top")
    if pack:
        f.pack(**pack)
    return f


def _lbl(master, text="", fg=None, bg=None, font=FONT, **kw) -> tk.Label:
    rtl = settings.is_rtl()
    kw.setdefault("anchor", "e" if rtl else "w")
    kw.setdefault("justify", "right" if rtl else "left")
    return tk.Label(master, text=settings.tx(text), fg=fg or TEXT, bg=bg or CARD, font=font, **kw)


# =========================================================================== 1. Splash Screen
def _find_splash_png() -> str | None:
    for base in (util.APP_DIR, util.BUNDLE_DIR):
        p = base / "assets" / "splash.png"
        if p.is_file():
            return str(p)
    return None


class SplashScreen(tk.Toplevel):
    """Borderless centered Year-3000 HUD splash window displaying assets/splash.png."""

    def __init__(self, master: tk.Tk):
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.configure(bg="#0c1219")

        w, h = 560, 495
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

        frame = tk.Frame(self, bg="#0c1219", highlightbackground="#4fd1a5", highlightthickness=1)
        frame.pack(fill="both", expand=True)
        tk.Frame(frame, bg="#4fd1a5", height=2).pack(fill="x", side="top")

        self._img = None
        png = _find_splash_png()
        if png:
            try:
                img = tk.PhotoImage(file=png)
                if img.width() > 580:
                    factor = max(1, round(img.width() / 556))
                    img = img.subsample(factor, factor)
                self._img = img
                tk.Label(frame, image=img, bg="#05070c", bd=0).pack(fill="x")
            except Exception:
                self._img = None

        if self._img is None:
            c = tk.Canvas(frame, width=556, height=280, bg="#111924", highlightthickness=0)
            c.pack(fill="x")
            c.create_line(14, 14, 38, 14, fill="#4fd1a5", width=2)
            c.create_line(14, 14, 14, 38, fill="#4fd1a5", width=2)
            c.create_line(542, 14, 518, 14, fill="#56b6f7", width=2)
            c.create_line(542, 14, 542, 38, fill="#56b6f7", width=2)
            c.create_text(278, 125, text="PC BOOST", fill="#e6edf5", font=(F, 28, "bold"))
            c.create_text(278, 165, text=f"SYS.TELEMETRY // V{__version__}", fill="#4fd1a5", font=(MONO, 11, "bold"))

        foot = tk.Frame(frame, bg="#0c1219")
        foot.pack(fill="both", expand=True, padx=20, pady=(10, 14))

        # ── Developer & Instagram Module ──
        dev_card = tk.Frame(foot, bg="#16212f", highlightbackground="#283c52", highlightthickness=1)
        dev_card.pack(fill="x", pady=(0, 12))
        tk.Frame(dev_card, bg="#4fd1a5", width=3).pack(side="left", fill="y")

        tk.Label(
            dev_card,
            text="ENGINEERED BY  MUSTAFA ALHAJ MUSTAFA",
            bg="#16212f", fg="#e6edf5", font=(MONO, 10, "bold"),
        ).pack(anchor="center", pady=(10, 3))

        insta = tk.Label(
            dev_card,
            text="IG // @mustafa.alhaj.mustafa",
            bg="#16212f", fg="#56b6f7", font=(MONO, 10, "bold"), cursor="hand2",
        )
        insta.pack(anchor="center", pady=(0, 10))
        insta.bind("<Button-1>", lambda e: webbrowser.open("https://www.instagram.com/mustafa.alhaj.mustafa"))

        self.msg = tk.Label(
            foot,
            text=f"[BOOT] PC BOOST v{__version__} — {settings.bi('جاري تهيئة النظام...', 'INITIALIZING SYSTEM...', 'INITIALISATION...')}",
            bg="#0c1219", fg="#94a8bd", font=(MONO, 9),
        )
        self.msg.pack(anchor="w")
        self.bar = ttk.Progressbar(foot, mode="indeterminate", style="Blue.Horizontal.TProgressbar")
        self.bar.pack(fill="x", pady=(5, 0))
        self.bar.start(10)
        self.update()

    def set_status(self, text: str) -> None:
        try:
            self.msg.configure(text=text)
            self.update_idletasks()
        except Exception:
            pass

    def finish(self) -> None:
        try:
            self.bar.stop()
            self.destroy()
        except Exception:
            pass


# =========================================================================== 2. Circular Health Gauge
class HealthGauge(tk.Canvas):
    """Year-3000 orbital telemetry dial gauge."""

    def __init__(self, master, size: int = 166):
        super().__init__(master, width=size, height=size, bg=CARD, highlightthickness=0, bd=0)
        self.size = size
        self.set_score(0, "—", MUTED)

    def set_score(self, score: int, grade: str, color: str) -> None:
        self.delete("all")
        s = self.size
        cx = cy = s / 2.0
        r_outer = s / 2.0 - 6
        r_arc = s / 2.0 - 18
        r_inner = s / 2.0 - 30

        # Outer orbital tick marks (24 precision ticks)
        for i in range(24):
            ang = math.radians(i * 15 - 90)
            r0 = r_outer - (5 if i % 6 == 0 else 2)
            col = color if (i / 24.0 * 100.0) <= score else BORDER
            self.create_line(
                cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
                cx + r_outer * math.cos(ang), cy + r_outer * math.sin(ang),
                fill=col, width=2 if i % 6 == 0 else 1,
            )

        # Track ring & inner dashed reticle
        self.create_oval(cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc, outline=CARD2, width=10)
        self.create_oval(cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner, outline=BORDER, width=1, dash=(2, 4))

        extent = -max(1, min(359.9, score * 3.6))
        self.create_arc(cx - r_arc, cy - r_arc, cx + r_arc, cy + r_arc,
                        start=90, extent=extent, style="arc", outline=color, width=10)

        self.create_text(cx, cy - 12, text=str(score), fill=color, font=(MONO, 27, "bold"))
        self.create_text(cx, cy + 16, text="/ 100", fill=MUTED, font=(MONO, 8))
        self.create_text(cx, cy + 35, text=settings.tx(grade), fill=TEXT, font=(F, 9, "bold"))


# =========================================================================== 3. Benchmark & Health Score Page
class BenchmarkPage(ttk.Frame):
    def __init__(self, master, app, scrollable_cls, make_tree_fn):
        super().__init__(master)
        self.app = app
        app.page_header(
            self,
            "درجة صحة الجهاز واختبار السرعة (Benchmark)",
            "احصل على تقييم شامل لصحة جهازك (0–100)، وقِس سرعة القرص والمعالج الحقيقية للمقارنة قبل وبعد التحسين، وصدّر تقريراً احترافياً.",
        )

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        side_s = "right" if settings.is_rtl() else "left"
        ttk.Button(bar, text="🔄 تحديث التقييم", style="Accent.TButton", command=self.refresh_health).pack(side=side_s)
        ttk.Button(bar, text="📄 تصدير تقرير فحص شامل (HTML)", command=self.export_report).pack(side=side_s, padx=8)

        sc = scrollable_cls(self)
        sc.pack(fill="both", expand=True)
        root = sc.inner

        # Health Score card
        hcard = _card(root, fill="x")
        hrow = tk.Frame(hcard, bg=CARD)
        hrow.pack(fill="x", padx=14, pady=12)
        self.gauge = HealthGauge(hrow, size=156)
        self.gauge.pack(side=side_s, padx=(10, 14))
        self.bd_box = tk.Frame(hrow, bg=CARD)
        self.bd_box.pack(side=side_s, fill="both", expand=True)
        _lbl(self.bd_box, "جاري حساب التقييم...", fg=MUTED).pack(fill="x", pady=20)

        # Benchmark runner card
        _lbl(root, "⏱ اختبار السرعة الحقيقي (قبل / بعد التحسين)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        bcard = _card(root, fill="x")
        brow = tk.Frame(bcard, bg=CARD)
        brow.pack(fill="x", padx=14, pady=10)
        _lbl(brow, "القرص:", font=FONT_B).pack(side=side_s)
        self.drv_var = tk.StringVar(value="C:\\")
        drives = [d["root"] for d in sysinfo.disks()] or ["C:\\"]
        self.drv_cb = ttk.Combobox(brow, textvariable=self.drv_var, values=drives, state="readonly", width=8)
        self.drv_cb.pack(side=side_s, padx=6)

        _lbl(brow, "الوسم:", font=FONT_B).pack(side=side_s, padx=(8, 0))
        self.lbl_var = tk.StringVar(value=settings.bi("بعد التحسين", "After Tweaks"))
        tk.Entry(brow, textvariable=self.lbl_var, bg=BG, fg=TEXT, insertbackground=TEXT, width=20,
                 relief="flat", highlightthickness=1, highlightbackground=BORDER, font=FONT).pack(side=side_s, padx=6)

        ttk.Button(brow, text="⚡ بدء اختبار السرعة (128 MB)", style="Accent.TButton",
                   command=self.run_bench).pack(side="left" if settings.is_rtl() else "right")

        self.bench_res_lbl = _lbl(bcard, "يقيس سرعة الكتابة والقراءة المتتابعة، وسرعة نسخ 300 ملف صغير، وأداء المعالج متعدد الأنوية.",
                                  fg=MUTED, font=FONT_S)
        self.bench_res_lbl.pack(fill="x", padx=14, pady=(0, 10))

        # History table
        _lbl(root, "📊 سجل المقارنة (قبل / بعد)", bg=BG, font=FONT_H).pack(fill="x", pady=(12, 6))
        hframe = tk.Frame(root, bg=BG)
        hframe.pack(fill="x", pady=(0, 14))
        self.tv_hist = make_tree_fn(
            hframe,
            [("at", "التاريخ", 140), ("label", "الوسم", 150), ("drive", "القرص", 70),
             ("write", "كتابة (MB/s)", 110), ("read", "قراءة (MB/s)", 110),
             ("small", "ملفات صغيرة/ث", 115), ("cpu", "نقاط المعالج", 110)],
            height=7,
        )
        self.loaded = False

    def on_show(self):
        self._render_history()
        if not self.loaded:
            self.loaded = True
            self.refresh_health()

    def refresh_health(self):
        self.app.run_bg("حساب درجة صحة الجهاز", benchmark.health_score, self._render_health)

    def _render_health(self, hs: dict):
        self.gauge.set_score(hs["score"], hs["grade"], hs["color"])
        for w in self.bd_box.winfo_children():
            w.destroy()
        side_s = "right" if settings.is_rtl() else "left"
        side_e = "left" if settings.is_rtl() else "right"
        for name, pts, mx, note in hs["breakdown"]:
            r = tk.Frame(self.bd_box, bg=CARD)
            r.pack(fill="x", pady=3)
            top = tk.Frame(r, bg=CARD)
            top.pack(fill="x")
            _lbl(top, f"{settings.tx(name)}  —  {note}", font=FONT_S).pack(side=side_s)
            _lbl(top, f"{pts} / {mx}", fg=GREEN if pts >= 15 else YELLOW if pts >= 10 else RED,
                 font=FONT_B).pack(side=side_e)
            st = "Green.Horizontal.TProgressbar" if pts >= 15 else "Yellow.Horizontal.TProgressbar" if pts >= 10 else "Red.Horizontal.TProgressbar"
            ttk.Progressbar(r, maximum=mx, value=pts, style=st).pack(fill="x", pady=(2, 0))

    def run_bench(self):
        drv = self.drv_var.get() or "C:\\"
        tag = self.lbl_var.get().strip()

        def done(e):
            self.bench_res_lbl.configure(
                text=f"✔ النتيجة ({e['drive']}):  كتابة {e['write_mbs']} MB/s  •  قراءة {e['read_mbs']} MB/s  •  "
                     f"ملفات صغيرة {e['small_fps']}/ث  •  المعالج {e['cpu_score']}",
                fg=GREEN,
            )
            self._render_history()

        self.app.run_bg(f"اختبار السرعة ({drv})", lambda: benchmark.run_benchmark(drv, 128, tag), done)

    def _render_history(self):
        self.tv_hist.delete(*self.tv_hist.get_children())
        for e in benchmark.load_history():
            self.tv_hist.insert("", "end", values=(
                e.get("cpu_score", ""), f"{e.get('small_fps', '')}/s",
                f"{e.get('read_mbs', '')} MB/s", f"{e.get('write_mbs', '')} MB/s",
                e.get("drive", ""), e.get("label", ""), e.get("at", ""),
            ))

    def export_report(self):
        def done(path):
            os.startfile(path)
            messagebox.showinfo("تقرير النظام", f"تم إنشاء وفتح تقرير الفحص الشامل:\n{path}")

        self.app.run_bg("إنشاء تقرير فحص HTML", report.generate_html_report, done)


# =========================================================================== 4. Duplicate File Finder Page
class DuplicatesPage(ttk.Frame):
    def __init__(self, master, app, make_tree_fn):
        super().__init__(master)
        self.app = app
        self._cancel = threading.Event()
        self.cur_root = ""
        self.groups: list[dict] = []

        app.page_header(
            self,
            "مكتشف الملفات المكررة (Duplicate Finder)",
            "يبحث عن الملفات المتطابقة تماماً (SHA-256) لتفريغ المساحة المهدرة. يبقي دائماً على نسخة أصلية وينقل المكررات لسلة المحذوفات فقط.",
        )

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))
        side_s = "right" if settings.is_rtl() else "left"
        side_e = "left" if settings.is_rtl() else "right"

        ttk.Button(bar, text="📂 اختر مجلداً للفحص...", style="Accent.TButton", command=self.pick_folder).pack(side=side_s)
        ttk.Button(bar, text="🖥 سطح المكتب", command=lambda: self.start_scan(sysinfo.desktop_path())).pack(side=side_s, padx=5)
        ttk.Button(bar, text="📥 التنزيلات", command=lambda: self.start_scan(os.path.expanduser(r"~\Downloads"))).pack(side=side_s)

        _lbl(bar, "الحد الأدنى:", bg=BG, fg=MUTED, font=FONT_S).pack(side=side_s, padx=(12, 4))
        self.min_var = tk.StringVar(value="1 MB")
        ttk.Combobox(bar, textvariable=self.min_var, values=["100 KB", "1 MB", "10 MB", "50 MB"],
                     state="readonly", width=9).pack(side=side_s)

        self.stop_btn = ttk.Button(bar, text="⏹ إيقاف الفحص", style="Danger.TButton", command=self._cancel.set)
        self.stop_btn.pack(side=side_e)
        self.stop_btn.state(["disabled"])

        bar2 = ttk.Frame(self)
        bar2.pack(fill="x", pady=(0, 6))
        ttk.Button(bar2, text="☑ تحديد النسخ الزائدة (إبقاء نسخة أصلية)", command=self.select_extras).pack(side=side_s)
        ttk.Button(bar2, text="📂 إظهار في المستكشف", command=self.open_selected).pack(side=side_s, padx=6)
        ttk.Button(bar2, text="🗑 نقل المحدد لسلة المحذوفات", style="Danger.TButton", command=self.recycle_selected).pack(side=side_e)

        self.sum_lbl = _lbl(self, "اختر مجلداً أو قرصاً لبدء البحث عن الملفات المكررة.", bg=BG, fg=MUTED, font=FONT_B)
        self.sum_lbl.pack(fill="x", pady=(0, 6))

        self.tv = make_tree_fn(
            self,
            [("grp", "المجموعة", 85), ("role", "النوع", 95), ("size", "الحجم", 100),
             ("name", "اسم الملف", 220), ("path", "المسار الكامل", 480)],
            height=15,
        )
        self.tv.tag_configure("orig", foreground=GREEN)
        self.tv.tag_configure("dup", foreground=YELLOW)

    def _min_kb(self) -> int:
        return {"100 KB": 100, "1 MB": 1024, "10 MB": 10240, "50 MB": 51200}.get(self.min_var.get(), 1024)

    def pick_folder(self):
        p = filedialog.askdirectory(title="اختر مجلداً للبحث عن المكررات")
        if p:
            self.start_scan(p)

    def start_scan(self, path: str):
        if not os.path.isdir(path):
            return
        self._cancel.clear()
        self.cur_root = os.path.abspath(path)
        self.stop_btn.state(["!disabled"])
        min_kb = self._min_kb()

        def prog(msg):
            self.after(0, lambda m=msg: self.sum_lbl.configure(text=m, fg=ACCENT))

        def done(res):
            self.stop_btn.state(["disabled"])
            self._render(res)

        self.app.run_bg(f"فحص المكررات ({self.cur_root})",
                        lambda: duplicates.find_duplicates(self.cur_root, min_kb, self._cancel.is_set, prog), done)

    def _render(self, res: dict):
        self.groups = res["groups"]
        self.tv.delete(*self.tv.get_children())
        self.sum_lbl.configure(
            text=f"{res['root']} — تم فحص {res['scanned']:,} ملف • {len(self.groups)} مجموعة مكررة • "
                 f"مساحة مهدرة: {util.fmt_size(res['wasted'])} ({res['elapsed']:.1f} ث)",
            fg=YELLOW if res["wasted"] > 50 * 1024 ** 2 else GREEN,
        )
        for gi, g in enumerate(self.groups, 1):
            for fi, p in enumerate(g["files"]):
                is_orig = fi == 0
                role = "أصلي (يُبقى)" if is_orig else "نسخة مكررة"
                self.tv.insert("", "end", iid=p, tags=("orig" if is_orig else "dup",), values=(
                    p, os.path.basename(p), util.fmt_size(g["size"]), role, f"#{gi}",
                ))

    def select_extras(self):
        extras = [p for g in self.groups for p in g["files"][1:] if self.tv.exists(p)]
        if not extras:
            messagebox.showinfo("PC Boost", "لا توجد نسخ مكررة زائدة لتحديدها.")
            return
        self.tv.selection_set(extras)

    def open_selected(self):
        sel = self.tv.selection()
        if sel and os.path.exists(sel[0]):
            subprocess.Popen(["explorer.exe", f"/select,{os.path.abspath(sel[0])}"])

    def recycle_selected(self):
        sel = list(self.tv.selection())
        if not sel:
            messagebox.showinfo("PC Boost", "حدد الملفات المكررة أولاً (أو اضغط «تحديد النسخ الزائدة»).")
            return
        # Safety check: warn if user selected every copy in any group
        sel_set = set(sel)
        for g in self.groups:
            if all(p in sel_set for p in g["files"]):
                if not messagebox.askyesno("تنبيه أمان",
                                           "لقد حددت جميع نسخ أحد الملفات بما فيها النسخة الأصلية! هل أنت متأكد؟",
                                           icon="warning"):
                    return
                break
        if not messagebox.askyesno("تأكيد النقل لسلة المحذوفات",
                                   f"نقل {len(sel)} ملف مكرر إلى سلة المحذوفات؟"):
            return

        def job():
            errs = []
            for p in sel:
                try:
                    disk_analyzer.send_to_recycle_bin(p)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{os.path.basename(p)}: {e}")
            return errs

        def done(errs):
            if errs:
                messagebox.showwarning("PC Boost", "\n".join(errs))
            if self.cur_root:
                self.start_scan(self.cur_root)

        self.app.run_bg("نقل المكررات لسلة المحذوفات", job, done)
