"""PC Boost v2.0 UI components: LiveChart, ModesPage, DiskAnalyzerPage, DebloaterPage, MaintenancePage."""
from __future__ import annotations

import os
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import debloater, disk_analyzer, focus, maintenance, modes, settings, sysinfo, util

# Palette shared with gui.py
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
ADMIN_BG = "#0e2c26"
ADMIN_FG = "#4fd1a5"

F = "Segoe UI"
MONO = "Consolas"
FONT = (F, 10)
FONT_B = (F, 10, "bold")
FONT_S = (F, 9)
FONT_H = (F, 12, "bold")


def apply_palette(p: dict[str, str]) -> None:
    globals().update({k: p[k] for k in ("BG", "PANEL", "CARD", "CARD2", "BORDER", "TEXT", "MUTED", "ACCENT", "GREEN", "YELLOW", "RED", "ADMIN_BG", "ADMIN_FG")})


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


# =========================================================================== Live sparkline chart
class LiveChart(tk.Canvas):
    """Lightweight rolling sparkline/area chart (0-100 scale)."""

    def __init__(self, master, color: str | None = None, max_points: int = 50, height: int = 62, bg: str | None = None):
        super().__init__(master, height=height, bg=bg or BG, highlightthickness=0, bd=0)
        self.color = color or ACCENT
        self.max_points = max_points
        self.data: list[float] = [0.0] * max_points
        self.bind("<Configure>", lambda e: self._draw())

    def push(self, val: float) -> None:
        v = max(0.0, min(100.0, float(val)))
        self.data.append(v)
        if len(self.data) > self.max_points:
            self.data = self.data[-self.max_points:]
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 40)
        h = max(self.winfo_height(), 30)
        pad_y = 5
        plot_h = h - pad_y * 2

        # Calibrated telemetry micro-grid
        for frac in (0.25, 0.5, 0.75):
            y = pad_y + plot_h * frac
            self.create_line(0, y, w, y, fill=BORDER, dash=(1, 4))
        for vx in range(1, 6):
            x = w * (vx / 6.0)
            self.create_line(x, 0, x, h, fill=BORDER, dash=(1, 5))

        n = len(self.data)
        if n < 2:
            return
        step = (w - 4) / (n - 1)
        pts: list[float] = []
        for i, v in enumerate(self.data):
            x = i * step
            y = pad_y + plot_h * (1.0 - v / 100.0)
            pts.extend((x, y))

        fill_pts = [0.0, float(h)] + pts + [pts[-2], float(h)]
        self.create_polygon(fill_pts, fill=self.color, stipple="gray12", outline="")
        self.create_line(pts, fill=self.color, width=2, smooth=False)
        # Live terminal head marker
        hx, hy = pts[-2], pts[-1]
        self.create_oval(hx - 4, hy - 4, hx + 4, hy + 4, fill=BG, outline=self.color, width=2)
        self.create_text(w - 4, 8, text="100%", fill=MUTED, font=(MONO, 7), anchor="ne")


# =========================================================================== One-Click Modes Page
class ModesPage(ttk.Frame):
    def __init__(self, master, app, scrollable_cls):
        super().__init__(master)
        self.app = app
        app.page_header(
            self,
            "الأوضاع السريعة (بضغطة زر)",
            "أوضاع جاهزة تجمع أفضل الإجراءات لحالتك الحالية مع زر «إلغاء الوضع» لإرجاع كل شيء كما كان.",
        )

        self.banner = tk.Frame(self, bg=ADMIN_BG, highlightbackground=GREEN, highlightthickness=1)
        self.banner_lbl = _lbl(self.banner, "", fg=ADMIN_FG, bg=ADMIN_BG, font=FONT_B)
        self.banner_lbl.pack(side="right", padx=14, pady=10)
        ttk.Button(self.banner, text="↩ إلغاء الوضع واستعادة الحالة", style="Danger.TButton",
                   command=self.revert_mode).pack(side="left", padx=12, pady=8)

        sc = scrollable_cls(self)
        sc.pack(fill="both", expand=True)
        self.cards_box = sc.inner
        self.act_btns: dict[str, ttk.Button] = {}

        for m in modes.MODES:
            c = _card(self.cards_box, fill="x", pady=6)
            stripe = tk.Frame(c, bg=m.accent, width=5)
            stripe.pack(side="right", fill="y")

            body = tk.Frame(c, bg=CARD)
            body.pack(side="right", fill="both", expand=True, padx=14, pady=12)

            top = tk.Frame(body, bg=CARD)
            top.pack(fill="x")
            _lbl(top, m.title, font=FONT_H).pack(side="right")
            if m.needs_admin:
                _lbl(top, "  مسؤول", fg=YELLOW, font=FONT_S).pack(side="right", padx=6)
            btn = ttk.Button(top, text="▶ تفعيل الوضع", style="Accent.TButton",
                             command=lambda mid=m.id: self.activate_mode(mid))
            btn.pack(side="left")
            self.act_btns[m.id] = btn

            _lbl(body, m.subtitle, fg=MUTED, font=FONT_S).pack(fill="x", pady=(2, 6))
            for b in m.bullets:
                _lbl(body, f"•  {settings.tx(b)}", fg=TEXT, font=FONT_S).pack(fill="x", pady=1)
            if m.supports_fans:
                self.v_mode_fans = tk.BooleanVar(value=True)
                ttk.Checkbutton(
                    body,
                    text=settings.bi("تفعيل جميع المراوح بأقصى سرعة (100% Cooling — موصى به)", "Max all GPU/cooling fans to 100% (Recommended)", "Ventilateurs max à 100% (Recommandé)"),
                    variable=self.v_mode_fans,
                ).pack(anchor="e" if settings.is_rtl() else "w", pady=(6, 0))

    def on_show(self):
        self.refresh()

    def refresh(self):
        st = modes.active_mode()
        if st:
            extra = []
            if st.get("ram_freed"):
                extra.append(f"RAM {settings.bi('محرر', 'freed', 'libérée')}: {util.fmt_size(st['ram_freed'])}")
            if st.get("applied_tweaks"):
                extra.append(f"{len(st['applied_tweaks'])} {settings.bi('تعديل', 'tweaks', 'réglages')}")
            if st.get("paused_onedrive"):
                extra.append(settings.bi("OneDrive متوقف مؤقتاً", "OneDrive paused", "OneDrive en pause"))
            if st.get("stopped_services"):
                extra.append(settings.bi("خدمات متوقفة: ", "Stopped: ", "Arrêtés : ") + ", ".join(st["stopped_services"]))
            info = "  •  ".join(extra)
            self.banner_lbl.configure(
                text=f"✔ {settings.bi('الوضع النشط الآن:', 'Active Profile:', 'Profil actif :')} {settings.tx(st['title'])}  ({st.get('activated_at', '')})"
                + (f"\n{info}" if info else "")
            )
            self.banner.pack(fill="x", pady=(0, 10), before=self.banner.master.winfo_children()[2])
            for mid, btn in self.act_btns.items():
                btn.state(["disabled"])
        else:
            self.banner.pack_forget()
            for mid, btn in self.act_btns.items():
                btn.state(["!disabled"])

    def activate_mode(self, mode_id: str):
        m = modes.MODES_BY_ID[mode_id]
        m_title = settings.tx(m.title)
        if m.needs_admin and not util.is_admin():
            messagebox.showwarning("PC Boost", settings.bi(f"«{m_title}» يحتاج تشغيل الأداة كمسؤول.", f"«{m_title}» requires Administrator privileges.", f"«{m_title}» nécessite les droits Administrateur."))
            return
        msg = f"{settings.bi('تفعيل', 'Activate', 'Activer')} «{m_title}»?\n\n" + "\n".join(f"• {settings.tx(b)}" for b in m.bullets)
        if not messagebox.askyesno(settings.bi("تأكيد تفعيل الوضع", "Confirm Profile", "Confirmer le profil"), msg):
            return
        want_fans = bool(getattr(self, "v_mode_fans", tk.BooleanVar(value=True)).get()) if m.supports_fans else True

        def done(st):
            self.refresh()
            summary = f"{settings.bi('تم تفعيل', 'Activated', 'Activé')} «{settings.tx(st['title'])}».\n• RAM: {util.fmt_size(st.get('ram_freed', 0))}"
            if st.get("killed_count"):
                summary += f"\n• {settings.bi('عمليات مغلقة', 'Closed processes', 'Processus arrêtés')}: {st['killed_count']}"
            if st.get("errors"):
                summary += "\n\nNotes:\n" + "\n".join(st["errors"])
            messagebox.showinfo("PC Boost", summary)

        self.app.run_bg(f"{settings.bi('تفعيل', 'Activating', 'Activation')} {m_title}", lambda: modes.activate(mode_id, max_fans=want_fans), done)

    def revert_mode(self):
        if not messagebox.askyesno(settings.bi("إلغاء الوضع", "Revert Profile", "Annuler le profil"), settings.bi("استعادة الحالة السابقة وإلغاء الوضع النشط؟", "Restore previous settings and revert active mode?", "Restaurer l'état précédent ?")):
            return

        def done(res):
            self.refresh()
            errs = res.get("errors") or []
            msg = f"{settings.bi('تم إلغاء', 'Reverted', 'Annulé')} «{settings.tx(res['title'])}»." + ("\n\nNotes:\n" + "\n".join(errs) if errs else "")
            messagebox.showinfo("PC Boost", msg)

        self.app.run_bg(settings.bi("جاري إلغاء الوضع", "Reverting profile", "Annulation"), modes.revert, done)


# =========================================================================== Disk Space Analyzer Page
class DiskAnalyzerPage(ttk.Frame):
    def __init__(self, master, app, make_tree_fn):
        super().__init__(master)
        self.app = app
        self._cancel = threading.Event()
        self.cur_path = ""
        self.result: dict | None = None

        app.page_header(
            self,
            "محلل المساحة والملفات الضخمة",
            "اكتشف بسرعة ما يستهلك المساحة على أي قرص (خصوصاً الأقراص الممتلئة مثل E:\\). "
            "الحذف ينقل إلى سلة المحذوفات فقط ومجلدات النظام محمية.",
        )

        # Target bar
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))
        self.drive_btns_frame = ttk.Frame(bar)
        self.drive_btns_frame.pack(side="right")
        ttk.Button(bar, text="📂 اختر مجلداً...", command=self.pick_folder).pack(side="right", padx=6)
        ttk.Button(bar, text="🖥 سطح المكتب", command=lambda: self.start_scan(sysinfo.desktop_path())).pack(side="right")
        self.stop_btn = ttk.Button(bar, text="⏹ إيقاف الفحص", style="Danger.TButton", command=self.stop_scan)
        self.stop_btn.pack(side="left")
        self.stop_btn.state(["disabled"])

        # Progress & summary card
        sum_card = _card(self, fill="x", pady=(0, 8))
        top_sum = tk.Frame(sum_card, bg=CARD)
        top_sum.pack(fill="x", padx=12, pady=8)
        self.sum_lbl = _lbl(top_sum, "اختر قرصاً أو مجلداً لبدء الفحص.", fg=MUTED, font=FONT_B)
        self.sum_lbl.pack(side="right")
        self.up_btn = ttk.Button(top_sum, text="⬆ المجلد الأعلى", style="Small.TButton", command=self.go_up)
        self.up_btn.pack(side="left")
        self.up_btn.state(["disabled"])
        self.cats_frame = tk.Frame(sum_card, bg=CARD)
        self.cats_frame.pack(fill="x", padx=12, pady=(0, 8))

        # Notebook: Folders vs Largest Files
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)

        f_tab = ttk.Frame(nb)
        l_tab = ttk.Frame(nb)
        nb.add(f_tab, text="  📁 أكبر المجلدات (انقر مرتين للدخول)  ")
        nb.add(l_tab, text="  📄 أكبر 50 ملفاً  ")

        # Folder actions
        fbar = ttk.Frame(f_tab)
        fbar.pack(fill="x", pady=6)
        ttk.Button(fbar, text="📂 فتح في مستكشف الملفات", command=lambda: self.open_selected(self.tv_dirs)).pack(side="right")
        ttk.Button(fbar, text="🔍 فحص المجلد المحدد", style="Accent.TButton", command=self.drill_selected).pack(side="right", padx=6)
        ttk.Button(fbar, text="🗑 نقل إلى سلة المحذوفات", style="Danger.TButton",
                   command=lambda: self.recycle_selected(self.tv_dirs)).pack(side="left")
        self.tv_dirs = make_tree_fn(
            f_tab,
            [("name", "المجلد", 260), ("size", "الحجم", 110), ("pct", "النسبة", 90),
             ("files", "عدد الملفات", 100), ("path", "المسار", 420)],
            height=13,
        )
        self.tv_dirs.bind("<Double-1>", lambda e: self.drill_selected())

        # File actions
        lbar = ttk.Frame(l_tab)
        lbar.pack(fill="x", pady=6)
        ttk.Button(lbar, text="📂 إظهار في مستكشف الملفات", command=lambda: self.open_selected(self.tv_files, select_file=True)).pack(side="right")
        ttk.Button(lbar, text="🗑 نقل إلى سلة المحذوفات", style="Danger.TButton",
                   command=lambda: self.recycle_selected(self.tv_files)).pack(side="left")
        self.tv_files = make_tree_fn(
            l_tab,
            [("name", "الملف", 280), ("size", "الحجم", 110), ("path", "المسار الكامل", 580)],
            height=13,
        )

        self._loaded_drives = False

    def on_show(self):
        if not self._loaded_drives:
            self._loaded_drives = True
            self._build_drive_buttons()

    def _build_drive_buttons(self):
        for w in self.drive_btns_frame.winfo_children():
            w.destroy()
        for d in sysinfo.disks():
            txt = f"{d['root']} ({d['percent']:.0f}%)"
            st = "Danger.TButton" if d["percent"] >= 92 else "TButton"
            ttk.Button(self.drive_btns_frame, text=txt, style=st,
                       command=lambda r=d["root"]: self.start_scan(r)).pack(side="right", padx=3)

    def pick_folder(self):
        p = filedialog.askdirectory(title="اختر مجلداً لتحليل مساحته")
        if p:
            self.start_scan(p)

    def start_scan(self, path: str):
        if not os.path.isdir(path):
            return
        self._cancel.clear()
        self.cur_path = os.path.abspath(path)
        self.stop_btn.state(["!disabled"])
        self.sum_lbl.configure(text=f"جاري فحص {self.cur_path} ...", fg=ACCENT)

        def prog(n_files, n_bytes, _cur):
            self.after(0, lambda: self.sum_lbl.configure(
                text=f"جاري فحص {self.cur_path} — {n_files:,} ملف ({util.fmt_size(n_bytes)}) ..."
            ))

        def job():
            return disk_analyzer.scan_path(self.cur_path, stop=self._cancel.is_set, progress=prog)

        def done(res):
            self.stop_btn.state(["disabled"])
            self._render(res)

        self.app.run_bg(f"تحليل {self.cur_path}", job, done)

    def stop_scan(self):
        self._cancel.set()

    def _render(self, res: dict):
        self.result = res
        parent = os.path.dirname(res["root"].rstrip("\\"))
        if parent and parent != res["root"].rstrip("\\"):
            self.up_btn.state(["!disabled"])
        else:
            self.up_btn.state(["disabled"])

        tag = " (توقف الفحص مبكراً)" if res["cancelled"] else ""
        self.sum_lbl.configure(
            text=f"{res['root']}  —  الإجمالي: {util.fmt_size(res['total_size'])}  •  "
                 f"{res['total_files']:,} ملف  •  {res['total_dirs']:,} مجلد  ({res['elapsed']:.1f} ث){tag}",
            fg=TEXT,
        )

        for w in self.cats_frame.winfo_children():
            w.destroy()
        for c in res["categories"][:6]:
            chip = tk.Label(
                self.cats_frame,
                text=f"  {c['name']}: {util.fmt_size(c['size'])} ({c['pct']:.0f}%)  ",
                bg=CARD2, fg=TEXT, font=FONT_S,
            )
            chip.pack(side="right", padx=3)

        self.tv_dirs.delete(*self.tv_dirs.get_children())
        for i, f in enumerate(res["folders"]):
            bar = "█" * max(1, int(f["pct"] / 10))
            self.tv_dirs.insert("", "end", iid=f["path"], values=(
                f["path"], f"{f['files']:,}", f"{f['pct']:.1f}% {bar}", util.fmt_size(f["size"]), f["name"],
            ))

        self.tv_files.delete(*self.tv_files.get_children())
        for f in res["files"]:
            self.tv_files.insert("", "end", iid=f["path"], values=(
                f["path"], util.fmt_size(f["size"]), f["name"],
            ))

    def go_up(self):
        if not self.cur_path:
            return
        parent = os.path.dirname(self.cur_path.rstrip("\\"))
        if parent and len(parent) == 2 and parent[1] == ":":
            parent += "\\"
        if parent and os.path.isdir(parent) and parent != self.cur_path:
            self.start_scan(parent)

    def drill_selected(self):
        sel = self.tv_dirs.selection()
        if not sel:
            return
        p = sel[0]
        if os.path.isdir(p) and p != self.cur_path:
            self.start_scan(p)

    def open_selected(self, tv: ttk.Treeview, select_file: bool = False):
        sel = tv.selection()
        if not sel:
            return
        p = sel[0]
        if not os.path.exists(p):
            return
        if select_file:
            subprocess.Popen(["explorer.exe", f"/select,{os.path.abspath(p)}"])
        else:
            os.startfile(p)

    def recycle_selected(self, tv: ttk.Treeview):
        sel = list(tv.selection())
        if not sel:
            messagebox.showinfo("PC Boost", "حدد ملفاً أو مجلداً أولاً.")
            return
        msg = "نقل العناصر التالية إلى سلة المحذوفات (يمكن استرجاعها من السلة)؟\n\n" + "\n".join(
            f"• {p}" for p in sel[:10]
        )
        if not messagebox.askyesno("تأكيد النقل لسلة المحذوفات", msg, icon="warning"):
            return

        def job():
            errs = []
            for p in sel:
                try:
                    disk_analyzer.send_to_recycle_bin(p)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{p}: {e}")
            return errs

        def done(errs):
            if errs:
                messagebox.showwarning("PC Boost", "\n".join(errs))
            if self.cur_path:
                self.start_scan(self.cur_path)

        self.app.run_bg("جاري النقل لسلة المحذوفات", job, done)


# =========================================================================== Safe App Debloater Page
class DebloaterPage(ttk.Frame):
    def __init__(self, master, app, make_tree_fn):
        super().__init__(master)
        self.app = app
        self.items: list[dict] = []
        self.only_installed = tk.BooleanVar(value=True)
        app.page_header(
            self,
            "إزالة التطبيقات غير المرغوبة (Debloater آمن)",
            "يعرض فقط التطبيقات الإضافية القابلة للإزالة بأمان (لا يمس المتجر أو الحماية أو التطبيقات الأساسية)، "
            "مع إمكانية الاستعادة في أي وقت.",
        )

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="🔄 تحديث القائمة", style="Accent.TButton", command=self.refresh).pack(side="right")
        ttk.Button(bar, text="🗑 إزالة المحدد", style="Danger.TButton", command=self.remove_selected).pack(side="right", padx=6)
        ttk.Button(bar, text="↩ استعادة / تثبيت المحدد", command=self.restore_selected).pack(side="right")
        ttk.Checkbutton(bar, text="عرض المثبتة فقط", variable=self.only_installed, style="Plain.TCheckbutton",
                        command=self._render).pack(side="left")

        self.tv = make_tree_fn(
            self,
            [("title", "التطبيق", 230), ("status", "الحالة", 95), ("level", "الأمان", 85),
             ("desc", "الوصف", 350), ("pkg", "اسم الحزمة", 230)],
            height=16,
        )
        self.tv.tag_configure("safe", foreground=GREEN)
        self.tv.tag_configure("caution", foreground=YELLOW)
        self.tv.tag_configure("off", foreground=MUTED)
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.refresh()

    def refresh(self):
        self.app.run_bg("فحص التطبيقات المثبتة", debloater.scan_installed, self._loaded)

    def _loaded(self, items):
        self.items = items
        self._render()

    def _render(self):
        self.tv.delete(*self.tv.get_children())
        only = self.only_installed.get()
        for it in self.items:
            if only and not it["installed"]:
                continue
            status = "مثبت" if it["installed"] else "غير مثبت"
            lvl = "آمن تماماً" if it["level"] == "safe" else "بحذر"
            tag = "off" if not it["installed"] else it["level"]
            self.tv.insert("", "end", iid=it["pkg"], tags=(tag,), values=(
                it["pkg"], it["desc"], lvl, status, it["title"],
            ))

    def _selected_items(self) -> list[dict]:
        by_pkg = {it["pkg"]: it for it in self.items}
        return [by_pkg[i] for i in self.tv.selection() if i in by_pkg]

    def remove_selected(self):
        sel = [it for it in self._selected_items() if it["installed"]]
        if not sel:
            messagebox.showinfo("PC Boost", "حدد تطبيقاً مثبتاً أو أكثر لإزالته.")
            return
        msg = "إزالة التطبيقات التالية لحسابك الحالي؟\n\n" + "\n".join(f"• {it['title']}" for it in sel)
        if not messagebox.askyesno("تأكيد الإزالة", msg, icon="warning"):
            return

        def job():
            errs = []
            for it in sel:
                try:
                    debloater.remove_app(it)
                except Exception as e:  # noqa: BLE001
                    errs.append(f"{it['title']}: {e}")
            return errs

        def done(errs):
            if errs:
                messagebox.showwarning("PC Boost", "\n".join(errs))
            else:
                messagebox.showinfo("PC Boost", "تمت إزالة التطبيقات المحددة بنجاح.")
            self.refresh()

        self.app.run_bg("جاري إزالة التطبيقات", job, done)

    def restore_selected(self):
        sel = self._selected_items()
        if not sel:
            messagebox.showinfo("PC Boost", "حدد تطبيقاً لاستعادته.")
            return

        def job():
            results = []
            for it in sel:
                try:
                    mode = debloater.restore_app(it)
                    results.append(f"{it['title']}: " + ("تمت الاستعادة محلياً" if mode == "local" else "تم فتح المتجر"))
                except Exception as e:  # noqa: BLE001
                    results.append(f"{it['title']}: {e}")
            return results

        def done(results):
            messagebox.showinfo("استعادة التطبيقات", "\n".join(results))
            self.refresh()

        self.app.run_bg("جاري استعادة التطبيقات", job, done)


# =========================================================================== Maintenance & Network Page
class MaintenancePage(ttk.Frame):
    def __init__(self, master, app, scrollable_cls, make_tree_fn):
        super().__init__(master)
        self.app = app
        self.adapters: list[dict] = []
        app.page_header(
            self,
            "صيانة النظام، صحة SSD، وتسريع الشبكة",
            "فحص وإصلاح ملفات Windows (SFC/DISM)، فحص صحة الأقراص وتشغيل TRIM للـ SSD، وتبديل DNS وتحسين الشبكة.",
        )

        sc = scrollable_cls(self)
        sc.pack(fill="both", expand=True)
        root = sc.inner

        # ---------------------------------- 1. Network & DNS
        _lbl(root, "🌐 الشبكة وDNS", bg=BG, font=FONT_H).pack(fill="x", pady=(4, 6))
        net = _card(root, fill="x")
        nrow1 = tk.Frame(net, bg=CARD)
        nrow1.pack(fill="x", padx=12, pady=(10, 6))
        _lbl(nrow1, "بطاقة الشبكة:", font=FONT_B).pack(side="right")
        self.ad_var = tk.StringVar()
        self.ad_cb = ttk.Combobox(nrow1, textvariable=self.ad_var, state="readonly", width=44)
        self.ad_cb.pack(side="right", padx=8)
        self.ad_cb.bind("<<ComboboxSelected>>", lambda e: self._show_cur_dns())
        ttk.Button(nrow1, text="🔄 تحديث", style="Small.TButton", command=self.load_network).pack(side="right")
        ttk.Button(nrow1, text="📶 اختبار أسرع DNS", style="Accent.TButton", command=self.bench_dns).pack(side="left")

        self.dns_cur_lbl = _lbl(net, "DNS الحالي: —", fg=MUTED, font=FONT_S)
        self.dns_cur_lbl.pack(fill="x", padx=12)

        nrow2 = tk.Frame(net, bg=CARD)
        nrow2.pack(fill="x", padx=12, pady=8)
        for key, label, servers in maintenance.DNS_PRESETS:
            short = label.split("(")[0].strip()
            ttk.Button(nrow2, text=short, style="Small.TButton",
                       command=lambda s=servers, lb=label: self.apply_dns(s, lb)).pack(side="right", padx=3)

        nrow3 = tk.Frame(net, bg=CARD)
        nrow3.pack(fill="x", padx=12, pady=(0, 10))
        ttk.Button(nrow3, text="مسح كاش DNS", command=lambda: self._run_out("مسح DNS", maintenance.flush_dns)).pack(side="right", padx=3)
        ttk.Button(nrow3, text="تحسين TCP/IP", command=lambda: self._run_out("تحسين TCP", maintenance.optimize_tcp)).pack(side="right", padx=3)
        ttk.Button(nrow3, text="إعادة ضبط الشبكة (Winsock/IP)", style="Danger.TButton", command=self.reset_net).pack(side="left")

        # ---------------------------------- 2. SSD Health & TRIM
        _lbl(root, "💿 صحة الأقراص وتحسين SSD", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        dbox = _card(root, fill="x")
        dbar = tk.Frame(dbox, bg=CARD)
        dbar.pack(fill="x", padx=12, pady=8)
        ttk.Button(dbar, text="🔄 فحص صحة الأقراص", command=self.load_disks).pack(side="right")
        ttk.Button(dbar, text="⚡ تشغيل TRIM لكل أقراص SSD", style="Accent.TButton", command=self.run_trim).pack(side="right", padx=6)
        _lbl(dbar, "TRIM يحافظ على سرعة الكتابة في NVMe/SSD ولا يقوم بإلغاء تجزئة مضرة.", fg=MUTED, font=FONT_S).pack(side="left")
        dtf = tk.Frame(dbox, bg=CARD)
        dtf.pack(fill="x", padx=12, pady=(0, 10))
        self.tv_disks = make_tree_fn(
            dtf,
            [("name", "القرص", 240), ("type", "النوع", 110), ("health", "الصحة", 95),
             ("size", "الحجم", 95), ("temp", "الحرارة", 80), ("wear", "التآكل", 80), ("hours", "ساعات العمل", 100)],
            height=5,
        )

        # ---------------------------------- 3. System Repair (SFC / DISM)
        _lbl(root, "🩺 إصلاح وصيانة ملفات النظام (SFC & DISM)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        rbox = _card(root, fill="x", pady=(0, 12))
        rbar = tk.Frame(rbox, bg=CARD)
        rbar.pack(fill="x", padx=12, pady=10)
        ttk.Button(rbar, text="1) فحص سريع (DISM CheckHealth)",
                   command=lambda: self._run_out("DISM CheckHealth", lambda: maintenance.dism_check_health()[1])).pack(side="right", padx=3)
        ttk.Button(rbar, text="2) إصلاح صورة النظام (DISM RestoreHealth)",
                   command=lambda: self._run_confirm("DISM RestoreHealth", "إصلاح صورة Windows عبر DISM (قد يستغرق عدة دقائق)؟",
                                                     lambda: maintenance.dism_restore_health()[1])).pack(side="right", padx=3)
        ttk.Button(rbar, text="3) فحص وإصلاح الملفات (SFC /scannow)", style="Accent.TButton",
                   command=lambda: self._run_confirm("SFC /scannow", "تشغيل فحص وإصلاح ملفات النظام sfc /scannow؟",
                                                     lambda: maintenance.sfc_scan()[1])).pack(side="right", padx=3)
        ttk.Button(rbar, text="تنظيف WinSxS",
                   command=lambda: self._run_confirm("تنظيف WinSxS", "تنظيف المكونات القديمة في مخزن تحديثات Windows؟",
                                                     lambda: maintenance.dism_component_cleanup()[1])).pack(side="left")

        self.out_txt = tk.Text(rbox, height=9, bg=BG, fg=TEXT, font=("Consolas", 9), bd=0,
                               highlightthickness=1, highlightbackground=BORDER, wrap="word", padx=10, pady=8)
        self.out_txt.pack(fill="x", padx=12, pady=(0, 12))
        self.out_txt.insert("end", "مخرجات أوامر الصيانة والشبكة ستظهر هنا...\n")
        self.out_txt.configure(state="disabled")

        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.load_network()
            self.load_disks()

    def _set_out(self, text: str):
        self.out_txt.configure(state="normal")
        self.out_txt.delete("1.0", "end")
        self.out_txt.insert("end", text)
        self.out_txt.see("end")
        self.out_txt.configure(state="disabled")

    def _run_out(self, label: str, fn):
        self.app.run_bg(label, fn, lambda res: self._set_out(str(res)))

    def _run_confirm(self, label: str, msg: str, fn):
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "هذه العملية تحتاج تشغيل الأداة كمسؤول.")
            return
        if messagebox.askyesno(label, msg):
            self._run_out(label, fn)

    def load_network(self):
        def done(adapters):
            self.adapters = adapters
            labels = [f"{a['name']} — {a['desc']} ({a['speed']})" for a in adapters]
            self.ad_cb["values"] = labels
            if labels:
                self.ad_cb.current(0)
                self._show_cur_dns()
            else:
                self.dns_cur_lbl.configure(text="لم يتم العثور على بطاقة شبكة متصلة.")

        self.app.run_bg("قراءة بطاقات الشبكة", maintenance.active_adapters, done)

    def _cur_adapter(self) -> dict | None:
        idx = self.ad_cb.current()
        return self.adapters[idx] if 0 <= idx < len(self.adapters) else None

    def _show_cur_dns(self):
        a = self._cur_adapter()
        if not a:
            return
        dns = ", ".join(a.get("dns") or []) or "تلقائي (DHCP)"
        self.dns_cur_lbl.configure(text=f"DNS الحالي لـ {a['name']}:  {dns}")

    def bench_dns(self):
        def done(rows):
            lines = ["نتائج اختبار سرعة استجابة خوادم DNS (الأقل هو الأسرع):"]
            for r in rows:
                ms = f"{r['ms']} ms" if r["ms"] is not None else "غير متصل"
                lines.append(f"  • {r['name']:12s} ({r['ip']:13s})  ->  {ms}")
            self._set_out("\n".join(lines))

        self.app.run_bg("اختبار سرعة DNS", maintenance.ping_dns, done)

    def apply_dns(self, servers: list[str], label: str):
        a = self._cur_adapter()
        if not a:
            messagebox.showinfo("PC Boost", "لم يتم تحديد بطاقة شبكة.")
            return
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "تغيير DNS يحتاج تشغيل الأداة كمسؤول.")
            return
        if not messagebox.askyesno("تغيير DNS", f"ضبط DNS للبطاقة «{a['name']}» على:\n{label}؟"):
            return

        def done(lbl_out):
            self._set_out(f"تم ضبط DNS لـ {a['name']} على: {lbl_out}\nوتم مسح كاش DNS.")
            self.load_network()

        self.app.run_bg("تغيير DNS", lambda: maintenance.set_dns(a["index"], servers), done)

    def reset_net(self):
        self._run_confirm(
            "إعادة ضبط الشبكة",
            "سيتم تنفيذ flushdns وwinsock reset وip reset.\nتحتاج إعادة تشغيل الجهاز بعدها. متابعة؟",
            maintenance.reset_network,
        )

    def load_disks(self):
        def done(rows):
            self.tv_disks.delete(*self.tv_disks.get_children())
            for r in rows:
                temp = f"{r['temp']}°C" if r.get("temp") is not None else "—"
                wear = f"{r['wear']}%" if r.get("wear") is not None else "—"
                hrs = f"{r['hours']:,}" if r.get("hours") is not None else "—"
                mtype = f"{r.get('media', '')} ({r.get('bus', '')})"
                self.tv_disks.insert("", "end", values=(
                    hrs, wear, temp, util.fmt_size(r.get("size")), r.get("health", ""), mtype, r.get("name", ""),
                ))

        self.app.run_bg("قراءة صحة الأقراص", maintenance.disk_health, done)

    def run_trim(self):
        self._run_confirm(
            "تشغيل SSD TRIM",
            "تشغيل TRIM لجميع الأقسام الموجودة على أقراص SSD الآن؟",
            lambda: maintenance.run_trim_all_ssds()[1],
        )


# =========================================================================== App Focus Mode Page
class FocusPage(ttk.Frame):
    def __init__(self, master, app, scrollable_cls, make_tree_fn):
        super().__init__(master)
        self.app = app
        self.apps: list[dict] = []
        self._prev_cpu_sec: float | None = None
        self._prev_ts: float | None = None
        self._tick_busy = False
        self._ncpu = max(1, os.cpu_count() or 1)

        app.page_header(
            self,
            "تركيز الطاقة على تطبيق محدد 🔥",
            "افتح أي تطبيق أو لعبة، ثم حدده هنا لتوجيه طاقة المعالج والذاكرة والقرص إليه وتخفيف برامج الخلفية مؤقتاً.",
        )

        # ---- Active Focus Banner (hidden when inactive)
        self.banner = tk.Frame(self, bg="#172554", highlightbackground=ACCENT, highlightthickness=1)
        banner_top = tk.Frame(self.banner, bg="#172554")
        banner_top.pack(fill="x", padx=14, pady=(10, 4))
        self.banner_lbl = _lbl(banner_top, "", fg="#dbeafe", bg="#172554", font=FONT_B)
        self.banner_lbl.pack(side="right")
        ttk.Button(
            banner_top,
            text="↩ إيقاف التركيز واستعادة الوضع الطبيعي",
            style="Danger.TButton",
            command=self.stop_focus,
        ).pack(side="left")

        self.banner_stats = _lbl(self.banner, "", fg="#93c5fd", bg="#172554", font=FONT_S)
        self.banner_stats.pack(fill="x", padx=14, pady=(0, 4))
        self.focus_chart = LiveChart(self.banner, color=GREEN, max_points=45, height=44, bg="#0f1b3d")
        self.focus_chart.pack(fill="x", padx=14, pady=(0, 10))

        # ---- Toolbar
        self.bar = ttk.Frame(self)
        self.bar.pack(fill="x", pady=(0, 8))
        bar = self.bar
        ttk.Button(bar, text="🔥 ركّز الطاقة على المحدد", style="Accent.TButton",
                   command=self.activate_selected).pack(side="right")
        ttk.Button(bar, text="⭐ أضف للمفضلة (تركيز تلقائي)",
                   command=self.add_selected_to_watchlist).pack(side="right", padx=6)
        ttk.Button(bar, text="🔄 تحديث القائمة", command=self.refresh_apps).pack(side="right")

        self.only_win_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            bar, text="النوافذ المفتوحة فقط", variable=self.only_win_var,
            style="Plain.TCheckbutton", command=self.refresh_apps,
        ).pack(side="right", padx=8)

        _lbl(bar, "بحث:", bg=BG, fg=MUTED, font=FONT_S).pack(side="left", padx=(6, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_apps())
        ent = tk.Entry(
            bar, textvariable=self.search_var, bg=CARD2, fg=TEXT, insertbackground=TEXT,
            relief="flat", font=FONT, width=22, justify="right",
        )
        ent.pack(side="left", ipady=4)

        # ---- Options Card
        opts = _card(self, fill="x", pady=(0, 8))
        row1 = tk.Frame(opts, bg=CARD)
        row1.pack(fill="x", padx=12, pady=(8, 4))
        _lbl(row1, "مستوى الأولوية:", font=FONT_B).pack(side="right", padx=(0, 8))
        self.prio_var = tk.StringVar(value="high")
        for key, text in (("high", "عالي (موصى به)"), ("above_normal", "فوق العادي"), ("realtime", "الوقت الحقيقي")):
            ttk.Radiobutton(row1, text=text, value=key, variable=self.prio_var).pack(side="right", padx=8)

        row2 = tk.Frame(opts, bg=CARD)
        row2.pack(fill="x", padx=12, pady=(0, 8))
        self.io_var = tk.BooleanVar(value=True)
        self.bg_var = tk.BooleanVar(value=True)
        self.ram_var = tk.BooleanVar(value=True)
        self.plan_var = tk.BooleanVar(value=True)
        self.dist_var = tk.BooleanVar(value=True)
        self.auto_rev_var = tk.BooleanVar(value=True)

        for var, label in (
            (self.io_var, "أولوية القرص + منع خفض السرعة"),
            (self.bg_var, "تخفيف برامج الخلفية"),
            (self.ram_var, "تحرير RAM للتركيز"),
            (self.plan_var, "خطة الأداء الفائق"),
            (self.dist_var, "إيقاف المشتتات (OneDrive/Gradle)"),
            (self.auto_rev_var, "إيقاف تلقائي عند إغلاق التطبيق"),
        ):
            ttk.Checkbutton(row2, text=label, variable=var).pack(side="right", padx=6)

        # ---- Watchlist Card (Auto-Focus on launch)
        wl_card = _card(self, fill="x", pady=(0, 8))
        wl_top = tk.Frame(wl_card, bg=CARD)
        wl_top.pack(fill="x", padx=12, pady=(8, 4))
        _lbl(wl_top, "⭐ مفضلة التركيز التلقائي:", font=FONT_B).pack(side="right", padx=(0, 8))
        self.wl_enabled_var = tk.BooleanVar(value=focus.load_watchlist().get("enabled", True))
        ttk.Checkbutton(
            wl_top,
            text="تفعيل التركيز تلقائياً فور فتح التطبيق (حتى أثناء التصغير)",
            variable=self.wl_enabled_var,
            command=lambda: focus.set_watchlist_enabled(self.wl_enabled_var.get()),
        ).pack(side="right", padx=6)
        self.wl_chips = tk.Frame(wl_card, bg=CARD)
        self.wl_chips.pack(fill="x", padx=12, pady=(0, 8))

        # ---- Running apps table
        self.tv = make_tree_fn(self, [
            ("name", "التطبيق", 160),
            ("title", "عنوان النافذة", 300),
            ("count", "العمليات", 70),
            ("mem", "الذاكرة", 90),
            ("prio", "الأولوية", 110),
            ("path", "المسار", 280),
        ], height=12)
        self.tv.bind("<Double-1>", lambda e: self.activate_selected())
        self.loaded = False
        self.after(2500, self._tick)

    def on_show(self):
        self._refresh_banner()
        self._render_watchlist()
        if not self.loaded:
            self.loaded = True
            self.refresh_apps()

    def _render_watchlist(self):
        wl = focus.load_watchlist()
        self.wl_enabled_var.set(bool(wl.get("enabled", True)))
        for w in self.wl_chips.winfo_children():
            w.destroy()
        apps = wl.get("apps") or []
        if not apps:
            _lbl(
                self.wl_chips,
                "لا توجد تطبيقات محفوظة بعد — حدد أي تطبيق أو لعبة من الجدول واضغط «⭐ أضف للمفضلة».",
                fg=MUTED, font=FONT_S,
            ).pack(side="right")
            return
        for name in apps:
            chip = tk.Frame(self.wl_chips, bg=CARD2, highlightbackground=BORDER, highlightthickness=1)
            chip.pack(side="right", padx=(0, 6), pady=2)
            tk.Label(chip, text=f"⭐ {name}", bg=CARD2, fg=TEXT, font=FONT_S, padx=8, pady=3).pack(side="right")
            rm = tk.Label(chip, text="✕", bg=CARD2, fg=RED, font=FONT_S, padx=6, pady=3, cursor="hand2")
            rm.pack(side="right")
            rm.bind("<Button-1>", lambda e, n=name: self.remove_from_watchlist(n))

    def add_selected_to_watchlist(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showinfo("PC Boost", "حدد التطبيق من القائمة أولاً لإضافته إلى المفضلة.")
            return
        key = sel[0]
        app_info = next((a for a in self.apps if a["key"] == key), None)
        if not app_info:
            return
        focus.add_to_watchlist(app_info["name"])
        self._render_watchlist()

    def remove_from_watchlist(self, name: str):
        focus.remove_from_watchlist(name)
        self._render_watchlist()

    def refresh_apps(self):
        only_w = self.only_win_var.get()
        self.app.run_bg("قراءة التطبيقات المفتوحة", lambda: focus.list_running_apps(only_windowed=only_w),
                        self._on_apps_loaded)

    def _on_apps_loaded(self, apps):
        self.apps = apps
        self._render_apps()
        self._refresh_banner()

    def _render_apps(self):
        q = self.search_var.get().strip().lower()
        self.tv.delete(*self.tv.get_children())
        for a in self.apps:
            if q and q not in a["name"].lower() and q not in a["title"].lower():
                continue
            self.tv.insert("", "end", iid=a["key"], values=(
                a["path"],
                a["priority_label"],
                util.fmt_size(a["mem"]),
                a["count"],
                a["title"] or "—",
                a["name"],
            ))

    def _refresh_banner(self):
        st = focus.active_focus()
        if st:
            self.banner_lbl.configure(
                text=f"🔥 وضع التركيز نشط الآن على: {st.get('display_title', st['app_name'])}  "
                     f"•  الأولوية: {st.get('priority_label', 'عالي')}  •  منذ {st.get('activated_at', '')}"
            )
            self.banner.pack(fill="x", pady=(0, 8), before=self.bar)
        else:
            self.banner.pack_forget()
            self._prev_cpu_sec = None
            self._prev_ts = None

    def activate_selected(self):
        sel = self.tv.selection()
        if not sel:
            messagebox.showinfo("PC Boost", "حدد التطبيق المفتوح من القائمة أولاً.")
            return
        key = sel[0]
        app_info = next((a for a in self.apps if a["key"] == key), None)
        if not app_info:
            return
        if self.prio_var.get() == "realtime" and not util.is_admin():
            messagebox.showwarning("PC Boost", "أولوية «الوقت الحقيقي» تتطلب تشغيل الأداة كمسؤول؛ سيتم استخدام «عالي».")

        display = f"{app_info['name']} ({app_info['title']})" if app_info["title"] else app_info["name"]

        def run():
            return focus.activate_focus(
                app_name=app_info["name"],
                display_title=display,
                priority_key=self.prio_var.get(),
                io_boost=self.io_var.get(),
                throttle_bg=self.bg_var.get(),
                trim_bg_ram=self.ram_var.get(),
                power_plan=self.plan_var.get(),
                pause_distractors=self.dist_var.get(),
            )

        def done(st):
            self._prev_cpu_sec = None
            self._prev_ts = None
            self._refresh_banner()
            self.refresh_apps()
            extra = []
            if st.get("timer_05ms"):
                extra.append("\n• مؤقت النظام: 0.5ms (أقل زمن استجابة)")
            if st.get("stopped_services"):
                extra.append(f"\n• إيقاف مؤقت: {', '.join(st['stopped_services'])}")
            messagebox.showinfo(
                "PC Boost",
                f"تم توجيه طاقة الجهاز نحو «{st['display_title']}»:\n"
                f"• عمليات معززة: {st['boosted_count']} ({st['priority_label']} + منع EcoQoS)\n"
                f"• عمليات خلفية مخففة (E-Cores / EcoQoS): {st['throttled_count']}\n"
                f"• ذاكرة RAM محررة: {util.fmt_size(st['ram_freed'])}"
                + "".join(extra),
            )

        self.app.run_bg(f"تركيز الطاقة على {app_info['name']}", run, done)

    def stop_focus(self):
        def done(res):
            self._refresh_banner()
            self.refresh_apps()
            messagebox.showinfo("PC Boost", f"تم إيقاف التركيز عن «{res['title']}» واستعادة الوضع الطبيعي.")

        self.app.run_bg("استعادة الوضع الطبيعي", focus.stop_focus, done)

    def _tick(self):
        st = focus.active_focus()
        if st and not self._tick_busy:
            self._tick_busy = True
            app_name = st["app_name"]
            auto_rev = self.auto_rev_var.get()

            def worker():
                try:
                    stats = focus.app_live_stats(app_name)
                    if stats["running"]:
                        focus.maintain_focus()
                    return stats
                except Exception:
                    return None

            def finish(stats):
                self._tick_busy = False
                if not stats:
                    return
                if not stats["running"]:
                    if auto_rev and focus.active_focus():
                        def on_auto_stop(_res):
                            self._refresh_banner()
                            self.refresh_apps()
                            util.info(f"تم إغلاق «{app_name}» — استعادة الوضع الطبيعي تلقائياً.")
                        self.app.run_bg("استعادة تلقائية بعد إغلاق التطبيق", focus.stop_focus, on_auto_stop)
                    return

                now = time.monotonic()
                cpu_pct = 0.0
                if self._prev_cpu_sec is not None and self._prev_ts is not None:
                    dt_s = max(0.1, now - self._prev_ts)
                    d_cpu = max(0.0, stats["cpu_sec"] - self._prev_cpu_sec)
                    cpu_pct = min(100.0, (d_cpu / dt_s / self._ncpu) * 100.0)
                self._prev_cpu_sec = stats["cpu_sec"]
                self._prev_ts = now

                self.banner_stats.configure(
                    text=f"العمليات النشطة: {stats['count']}  •  استهلاك RAM: {util.fmt_size(stats['mem'])}  "
                         f"•  المعالج: {cpu_pct:.1f}%  •  الأولوية: {stats['priority_label']}"
                )
                self.focus_chart.push(cpu_pct)

            def bg():
                res = worker()
                self.after(0, lambda: finish(res))

            threading.Thread(target=bg, daemon=True).start()
        self.after(2500, self._tick)
