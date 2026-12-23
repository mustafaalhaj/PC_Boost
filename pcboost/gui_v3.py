"""PC Boost v3.0 UI pages: NetworkMonitorPage, UpdaterPage, HardwarePage, SettingsPage."""
from __future__ import annotations

import os
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk

from . import __version__, focus, gui_v2, hardware, netmon, overclock, processes, scheduler, settings, tray, updater, util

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
FONT_NUM = (MONO, 14, "bold")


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


# =========================================================================== 1. Network Monitor Page
class NetworkMonitorPage(ttk.Frame):
    def __init__(self, master, app, make_tree_fn):
        super().__init__(master)
        self.app = app
        self.meter = netmon.NetSpeedMeter()
        self.conns: list[dict] = []
        self.blocked: list[dict] = []
        self._peak_bps = 1024 * 1024  # auto-scale starting at 1 MB/s

        app.page_header(
            self,
            "مراقب الشبكة والاتصالات الحية" if settings.is_rtl() else "Live Network Monitor & Firewall",
            "راقب سرعة التحميل والرفع لحظياً، واعرف أي برنامج متصل بالإنترنت الآن مع إمكانية إغلاقه أو حظره في الجدار الناري.",
        )

        # Live Upload / Download cards with charts
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=(0, 8))
        self.dl_card = self._speed_card(row, "⬇ التحميل (Download)", GREEN)
        self.ul_card = self._speed_card(row, "⬆ الرفع (Upload)", ACCENT)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        c_tab = ttk.Frame(nb)
        b_tab = ttk.Frame(nb)
        nb.add(c_tab, text="  🌐 البرامج المتصلة الآن  ")
        nb.add(b_tab, text="  🚫 المحظورة في الجدار الناري  ")

        # Connections tab
        bar = ttk.Frame(c_tab)
        bar.pack(fill="x", pady=6)
        ttk.Button(bar, text="🔄 تحديث الاتصالات", style="Accent.TButton", command=self.refresh_conns).pack(side="right")
        ttk.Button(bar, text="🚫 حظر بالإنترنت (Firewall)", style="Danger.TButton", command=self.block_selected).pack(side="right", padx=6)
        ttk.Button(bar, text="✖ إغلاق العملية", command=self.kill_selected).pack(side="right")
        self.tv_conns = make_tree_fn(
            c_tab,
            [("name", "البرنامج", 180), ("est", "اتصالات نشطة", 100), ("tot", "الإجمالي", 80),
             ("ports", "المنافذ", 120), ("remotes", "عناوين IP البعيدة", 240), ("path", "المسار", 280)],
            height=11,
        )

        # Blocked rules tab
        bbar = ttk.Frame(b_tab)
        bbar.pack(fill="x", pady=6)
        ttk.Button(bbar, text="🔄 تحديث القواعد", style="Accent.TButton", command=self.refresh_blocked).pack(side="right")
        ttk.Button(bbar, text="✔ رفع الحظر عن المحدد", command=self.unblock_selected).pack(side="right", padx=6)
        self.tv_blocked = make_tree_fn(
            b_tab,
            [("name", "اسم القاعدة", 260), ("dir", "الاتجاه", 100), ("prog", "البرنامج المحظور", 580)],
            height=11,
        )

        self.loaded = False
        self._tick()

    def _speed_card(self, master, title: str, color: str):
        c = _card(master, accent=color)
        c.pack(side="right", fill="both", expand=True, padx=(0, 8))
        top = tk.Frame(c, bg=CARD)
        top.pack(fill="x", padx=12, pady=(8, 0))
        _lbl(top, title, fg=MUTED, font=FONT_S).pack(side="right")
        val = _lbl(top, "0 KB/s", fg=color, font=FONT_NUM)
        val.pack(side="left")
        chart = gui_v2.LiveChart(c, color=color, height=52, bg=BG)
        chart.pack(fill="x", padx=10, pady=(4, 8))
        return {"val": val, "chart": chart}

    def _tick(self):
        try:
            dl, ul = self.meter.sample()
            self._peak_bps = max(self._peak_bps * 0.98, dl, ul, 512 * 1024)
            self.dl_card["val"].configure(text=f"{util.fmt_size(dl)}/ث")
            self.ul_card["val"].configure(text=f"{util.fmt_size(ul)}/ث")
            self.dl_card["chart"].push(min(100.0, dl * 100.0 / self._peak_bps))
            self.ul_card["chart"].push(min(100.0, ul * 100.0 / self._peak_bps))
        except Exception:
            pass
        self.after(1200, self._tick)

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.refresh_conns()
            self.refresh_blocked()

    def refresh_conns(self):
        self.app.run_bg("فحص اتصالات الشبكة", netmon.active_connections, self._render_conns)

    def _render_conns(self, rows):
        self.conns = rows
        self.tv_conns.delete(*self.tv_conns.get_children())
        for i, r in enumerate(rows):
            self.tv_conns.insert("", "end", iid=str(i), values=(
                r["path"], r["remotes"], r["ports"], r["total"], r["established"],
                r["name"] + (" (محمي)" if r["protected"] else ""),
            ))

    def refresh_blocked(self):
        self.app.run_bg("قراءة قواعد الجدار الناري", netmon.list_blocked, self._render_blocked)

    def _render_blocked(self, rows):
        self.blocked = rows
        self.tv_blocked.delete(*self.tv_blocked.get_children())
        for r in rows:
            self.tv_blocked.insert("", "end", iid=r["name"], values=(
                r.get("program", ""), r.get("dir", ""), r.get("name", ""),
            ))

    def block_selected(self):
        sel = [self.conns[int(i)] for i in self.tv_conns.selection()]
        if not sel:
            messagebox.showinfo("PC Boost", "حدد برنامجاً من القائمة أولاً.")
            return
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "حظر البرامج في الجدار الناري يحتاج صلاحيات المسؤول.")
            return
        it = sel[0]
        if not it["path"]:
            messagebox.showinfo("PC Boost", "لم يتوفر المسار التنفيذي لهذه العملية.")
            return
        if not messagebox.askyesno("تأكيد الحظر", f"حظر اتصال الإنترنت للبرنامج:\n{it['name']}\n({it['path']})؟"):
            return
        self.app.run_bg("حظر البرنامج", lambda: netmon.block_program(it["path"], it["name"]),
                        lambda r: (messagebox.showinfo("PC Boost", f"تم حظر {r} في الجدار الناري."), self.refresh_blocked()))

    def kill_selected(self):
        sel = [self.conns[int(i)] for i in self.tv_conns.selection() if not self.conns[int(i)]["protected"]]
        if not sel:
            messagebox.showinfo("PC Boost", "حدد عملية غير محمية أولاً.")
            return
        if messagebox.askyesno("تأكيد الإغلاق", "إغلاق العمليات المحددة؟"):
            self.app.run_bg("إغلاق العمليات", lambda: processes.kill([x["pid"] for x in sel]), lambda r: self.refresh_conns())

    def unblock_selected(self):
        sel = list(self.tv_blocked.selection())
        if not sel:
            return
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "يحتاج صلاحيات المسؤول.")
            return

        def job():
            for name in sel:
                netmon.unblock_rule(name)

        self.app.run_bg("رفع الحظر", job, lambda r: self.refresh_blocked())


# =========================================================================== 2. Software Updater Page (winget)
class UpdaterPage(ttk.Frame):
    def __init__(self, master, app, make_tree_fn):
        super().__init__(master)
        self.app = app
        self.items: list[dict] = []
        app.page_header(
            self,
            "محدّث البرامج الشامل (winget)" if settings.is_rtl() else "Software Updater (winget)",
            "يعرض جميع البرامج التي لها إصدار أحدث على جهازك ويحدّثها بصمت وأمان عبر Windows Package Manager.",
        )

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="🔍 فحص التحديثات", style="Accent.TButton", command=self.scan).pack(side="right")
        ttk.Button(bar, text="⬇ تحديث المحدد", command=self.upgrade_selected).pack(side="right", padx=6)
        ttk.Button(bar, text="⚡ تحديث الكل", command=self.upgrade_all).pack(side="right")
        self.count_lbl = ttk.Label(bar, text="", style="Muted.TLabel")
        self.count_lbl.pack(side="left")

        self.tv = make_tree_fn(
            self,
            [("name", "البرنامج", 300), ("ver", "الإصدار الحالي", 130), ("avail", "الإصدار الأحدث", 130),
             ("id", "المعرّف (ID)", 320), ("src", "المصدر", 90)],
            height=16,
        )
        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.scan()

    def scan(self):
        self.app.run_bg("فحص تحديثات البرامج (winget)", updater.check_updates, self._render)

    def _render(self, items):
        self.items = items
        self.tv.delete(*self.tv.get_children())
        for i, it in enumerate(items):
            self.tv.insert("", "end", iid=str(i), values=(
                it["source"], it["id"], it["available"], it["version"], it["name"],
            ))
        self.count_lbl.configure(text=f"تحديثات متاحة: {len(items)}" if items else "جميع البرامج محدّثة ✔")

    def _run_upgrades(self, selected: list[dict]):
        if not selected:
            messagebox.showinfo("PC Boost", "حدد برنامجاً أو أكثر للتحديث.")
            return
        msg = f"تحديث {len(selected)} برنامج عبر winget؟\n\n" + "\n".join(
            f"• {it['name']} ({it['version']} → {it['available']})" for it in selected[:12]
        )
        if not messagebox.askyesno("تأكيد التحديث", msg):
            return

        def job():
            ok_n, fail = 0, []
            for it in selected:
                ok, _out = updater.upgrade_package(it["id"], it["name"])
                if ok:
                    ok_n += 1
                else:
                    fail.append(it["name"])
            return ok_n, fail

        def done(res):
            ok_n, fail = res
            txt = f"تم تحديث {ok_n} برنامج بنجاح."
            if fail:
                txt += "\n\nلم يكتمل تحديث:\n" + "\n".join(f"• {x}" for x in fail)
            messagebox.showinfo("تحديث البرامج", txt)
            self.scan()

        self.app.run_bg("جاري تحديث البرامج", job, done)

    def upgrade_selected(self):
        self._run_upgrades([self.items[int(i)] for i in self.tv.selection()])

    def upgrade_all(self):
        self._run_upgrades(list(self.items))


# =========================================================================== 3. Hardware & Sensors Page
class HardwarePage(ttk.Frame):
    def __init__(self, master, app, scrollable_cls, make_tree_fn):
        super().__init__(master)
        self.app = app
        app.page_header(
            self,
            "مراقب العتاد والحرارة والبطارية" if settings.is_rtl() else "Hardware, GPU Temps & Battery",
            "حرارة واستهلاك بطاقة الرسوميات (GPU)، تفاصيل شرائح الذاكرة وسرعة XMP، اللوحة الأم، وتقرير صحة البطارية.",
        )

        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Button(bar, text="🔄 تحديث القراءات", style="Accent.TButton", command=self.refresh).pack(side="right")
        ttk.Button(bar, text="🔋 إنشاء تقرير البطارية (HTML)", command=self.battery_report).pack(side="right", padx=6)

        sc = scrollable_cls(self)
        sc.pack(fill="both", expand=True)
        root = sc.inner

        _lbl(root, "🎮 بطاقة الرسوميات (GPU)", bg=BG, font=FONT_H).pack(fill="x", pady=(4, 6))
        self.gpu_box = tk.Frame(root, bg=BG)
        self.gpu_box.pack(fill="x")

        _lbl(root, "🧩 المعالج واللوحة الأم", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        self.cpu_card = _card(root, fill="x")
        self.cpu_lbl = _lbl(self.cpu_card, "جاري القراءة...", fg=MUTED)
        self.cpu_lbl.pack(fill="x", padx=14, pady=12)

        _lbl(root, "💾 شرائح الذاكرة (RAM & XMP)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        rcard = _card(root, fill="x")
        rtf = tk.Frame(rcard, bg=CARD)
        rtf.pack(fill="x", padx=12, pady=10)
        self.tv_ram = make_tree_fn(
            rtf,
            [("slot", "المنفذ", 110), ("cap", "السعة", 90), ("ddr", "النوع", 75),
             ("clk", "السرعة الفعلية", 120), ("maker", "الشركة", 140), ("part", "الموديل", 180), ("xmp", "حالة XMP", 220)],
            height=4,
        )

        _lbl(root, "⚡ كسر السرعة الآمن وتعزيز العتاد (CPU / RAM / GPU)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        oc_card = _card(root, fill="x", pady=(0, 8))
        oc_top = tk.Frame(oc_card, bg=CARD)
        oc_top.pack(fill="x", padx=14, pady=(10, 4))
        side_s = "right" if settings.is_rtl() else "left"
        side_e = "left" if settings.is_rtl() else "right"
        anch = "e" if settings.is_rtl() else "w"
        self.oc_btn = ttk.Button(oc_top, text=settings.bi("⚡ تفعيل تعزيز CPU / RAM / GPU", "⚡ Engage Boost (CPU/RAM/GPU)", "⚡ Activer Boost (CPU/RAM/GPU)"), style="Accent.TButton", command=self.toggle_safe_oc)
        self.oc_btn.pack(side=side_e)
        self.fans_btn = ttk.Button(oc_top, text=settings.bi("❄ مراوح كرت الشاشة 100%", "❄ Max GPU Fans 100%", "❄ Ventilateurs GPU 100%"), command=self.toggle_max_fans)
        self.fans_btn.pack(side=side_e, padx=8)
        _lbl(oc_top, settings.bi("فحص تلقائي للعتاد: يرفع الأداء والتبريد مع تراجع كامل لأي تعديل.", "Hardware-aware tuning, 100% NVAPI fans & 0.5ms timer — fully reversible.", "Réglages matériel sûrs, ventilateurs 100% et timer 0,5 ms réversibles."), fg=MUTED, font=FONT_S).pack(side=side_s)

        oc_opts = tk.Frame(oc_card, bg=CARD)
        oc_opts.pack(fill="x", padx=14, pady=(2, 6))
        self.v_oc_cpu = tk.BooleanVar(value=True)
        self.v_oc_idle = tk.BooleanVar(value=False)
        self.v_oc_ram = tk.BooleanVar(value=True)
        self.v_oc_gpu = tk.BooleanVar(value=True)
        self.v_oc_gpu_clk = tk.BooleanVar(value=False)
        self.v_oc_fans = tk.BooleanVar(value=bool(hardware.active_max_fans()))
        self.v_oc_timer = tk.BooleanVar(value=overclock.active_timer_05ms())
        ttk.Checkbutton(oc_opts, text=settings.bi("المعالج: Turbo Aggressive + IdealAggressive + EPP=0 + فك الأنوية P+E", "CPU: Aggressive Turbo + IdealAggressive + EPP=0 + Unpark P/E Cores", "CPU : Turbo Aggressive + IdealAggressive + EPP=0 + Cœurs P/E"), variable=self.v_oc_cpu).pack(anchor=anch, pady=1)
        ttk.Checkbutton(oc_opts, text=settings.bi("المعالج (احترافي): منع الخمول + أولوية IRQ8 (C-States Off)", "CPU (Pro): C-States Off + IRQ8 Real-Time Clock", "CPU (Pro) : C-States Off + Priorité IRQ8"), variable=self.v_oc_idle).pack(anchor=anch, pady=1)
        ttk.Checkbutton(oc_opts, text=settings.bi("الرامات والتخزين: NoPaging + IoPageLockLimit 128MB + NTFS + NVMe + TCP Pro", "RAM & Storage: NoPaging + IoPageLockLimit 128MB + NTFS + NVMe + TCP Pro", "RAM & Stockage : NoPaging + IoPageLockLimit + NTFS + NVMe + TCP Pro"), variable=self.v_oc_ram).pack(anchor=anch, pady=1)
        ttk.Checkbutton(oc_opts, text=settings.bi("كرت الشاشة: MSI High + HAGS + PCIe ASPM Off + MMCSS + رفع الطاقة", "GPU: MSI High + HAGS + PCIe ASPM Off + MMCSS + Power Limit", "GPU : MSI High + HAGS + PCIe ASPM Off + MMCSS + Limite W"), variable=self.v_oc_gpu).pack(anchor=anch, pady=1)
        ttk.Checkbutton(oc_opts, text=settings.bi("كرت الشاشة (NVIDIA Pro): تثبيت بوست النواة والذاكرة عند القمة", "GPU (NVIDIA Pro): Lock Core & Memory Boost Clocks", "GPU (NVIDIA Pro) : Verrouiller fréquences Boost"), variable=self.v_oc_gpu_clk).pack(anchor=anch, pady=1)
        ttk.Checkbutton(oc_opts, text=settings.bi("التبريد الأقصى: رفع مراوح كرت الشاشة 100% + Active Cooling", "Max Cooling: 100% NVAPI GPU Fans + Active System Cooling", "Refroidissement Max : Ventilateurs GPU 100% + Active Cooling"), variable=self.v_oc_fans).pack(anchor=anch, pady=1)
        ttk.Checkbutton(oc_opts, text=settings.bi("مؤقت النواة الدقيق: 0.5ms استجابة فورية للإطارات", "Precision Kernel Timer: 0.5ms (NtSetTimerResolution)", "Minuterie noyau précise : 0,5 ms"), variable=self.v_oc_timer).pack(anchor=anch, pady=1)

        self.oc_lbl = _lbl(oc_card, "جاري فحص دعم المعالج والذاكرة وكرت الشاشة...", fg=TEXT)
        self.oc_lbl.pack(fill="x", padx=14, pady=(4, 12))

        _lbl(root, "🔋 البطارية", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        self.bat_card = _card(root, fill="x", pady=(0, 14))
        self.bat_lbl = _lbl(self.bat_card, "—", fg=MUTED)
        self.bat_lbl.pack(fill="x", padx=14, pady=12)

        self.loaded = False

    def on_show(self):
        if not self.loaded:
            self.loaded = True
            self.refresh()

    def refresh(self):
        def job():
            return {
                "gpus": hardware.gpu_sensors(),
                "cpu": hardware.cpu_and_board(),
                "ram": hardware.ram_modules(),
                "bat": hardware.battery_status(),
                "oc": overclock.inspect_capabilities(),
            }

        self.app.run_bg("قراءة بيانات العتاد والحساسات", job, self._render)

    def _render(self, d: dict):
        oc = d.get("oc") or {}
        if oc:
            c_info = oc["cpu"]
            g_info = oc["gpu"]
            r_info = oc["ram"]
            f_info = oc.get("fans") or {}
            st = overclock.active_safe_boost()
            fans_on = bool(hardware.active_max_fans())
            self.oc_btn.configure(text=settings.bi("↩ إيقاف التعزيز", "↩ Disengage Boost", "↩ Désactiver Boost") if st else settings.bi("⚡ تفعيل تعزيز CPU / RAM / GPU", "⚡ Engage Boost (CPU/RAM/GPU)", "⚡ Activer Boost (CPU/RAM/GPU)"))
            self.fans_btn.configure(text=settings.bi("↩ إرجاع المراوح تلقائي", "↩ Restore Auto Fans", "↩ Ventilateurs Auto") if fans_on else settings.bi("❄ مراوح كرت الشاشة 100%", "❄ Max GPU Fans 100%", "❄ Ventilateurs GPU 100%"))
            self.oc_lbl.configure(
                text=(
                    f"• {settings.bi('المعالج', 'CPU', 'CPU')} ({c_info['name']}): {'✔' if c_info['unlocked'] else '⚠ ' + settings.bi('مقفول المصنع', 'Factory Locked', 'Verrouillé')} — {c_info['note']}\n"
                    f"• {settings.bi('كرت الشاشة', 'GPU', 'GPU')} ({g_info['name']}): {g_info['note']}\n"
                    f"• {settings.bi('المراوح', 'Fans', 'Ventilateurs')}: {f_info.get('note', '—')}\n"
                    f"• {settings.bi('الذاكرة (RAM)', 'RAM', 'RAM')}: {r_info['note']}"
                )
            )
        for w in self.gpu_box.winfo_children():
            w.destroy()
        for g in d["gpus"] or [{"name": "لم يتم اكتشاف بطاقة رسوميات"}]:
            c = _card(self.gpu_box, fill="x", pady=3)
            _lbl(c, f"{g.get('name', 'GPU')}   (التعريف: {g.get('driver', '—')})", font=FONT_B).pack(
                fill="x", padx=14, pady=(10, 4))
            parts = []
            if g.get("temp_c") is not None:
                parts.append(f"🌡 الحرارة: {g['temp_c']}°C")
            if g.get("load_pct") is not None:
                parts.append(f"⚡ الاستخدام: {g['load_pct']}%")
            if g.get("vram_used_mb") is not None and g.get("vram_total_mb"):
                parts.append(f"VRAM: {g['vram_used_mb']} / {g['vram_total_mb']} MB")
            elif g.get("vram_total_mb"):
                parts.append(f"VRAM: {g['vram_total_mb']} MB")
            if g.get("fan_pct") is not None:
                parts.append(f"🌀 المروحة: {g['fan_pct']}%")
            if g.get("power_w") is not None:
                parts.append(f"🔌 الطاقة: {g['power_w']} W")
            if g.get("clock_mhz") is not None:
                parts.append(f"التردد: {g['clock_mhz']} MHz")
            if g.get("res"):
                parts.append(f"الدقة: {g['res']}")
            temp = g.get("temp_c") or 0
            col = RED if temp >= 85 else YELLOW if temp >= 75 else MUTED
            _lbl(c, "   •   ".join(parts) if parts else "—", fg=col, font=FONT_S).pack(fill="x", padx=14, pady=(0, 10))

        cpu = d.get("cpu") or {}
        self.cpu_lbl.configure(
            text=f"المعالج: {cpu.get('cpu_name', '—')}  ({cpu.get('cores', 0)} أنوية / {cpu.get('threads', 0)} مساراً — "
                 f"أقصى تردد {cpu.get('max_mhz', 0)} MHz — كاش L3: {cpu.get('l3_kb', 0) // 1024} MB)\n"
                 f"اللوحة الأم: {cpu.get('board', '—')}   •   إصدار BIOS: {cpu.get('bios', '—')}",
            fg=TEXT,
        )

        self.tv_ram.delete(*self.tv_ram.get_children())
        for r in d.get("ram") or []:
            self.tv_ram.insert("", "end", values=(
                r["xmp_note"], r["part"], r["maker"], f"{r['clock_mhz']} MHz", r["ddr"],
                util.fmt_size(r["capacity"]), r["slot"],
            ))

        bat = d.get("bat")
        if bat:
            self.bat_lbl.configure(text=f"{bat['name']} — الشحن: {bat['percent']}% ({bat['status']})", fg=GREEN)
        else:
            self.bat_lbl.configure(text="جهاز مكتبي — لا توجد بطارية متصلة.", fg=MUTED)

    def toggle_safe_oc(self):
        if overclock.active_safe_boost():
            if not util.is_admin():
                messagebox.showwarning("PC Boost", "إلغاء الرفع الآمن يحتاج تشغيل الأداة كمسؤول.")
                return
            def done(_r):
                self.refresh()
                messagebox.showinfo("PC Boost", "تم إيقاف تعزيز العتاد واستعادة الإعدادات الأصلية.")
            self.app.run_bg("إيقاف الرفع الآمن", overclock.revert_safe_boost, done)
            return

        if not util.is_admin():
            messagebox.showwarning("PC Boost", "الرفع الآمن للأداء يحتاج تشغيل الأداة كمسؤول.")
            return

        opts = {
            "cpu_turbo": bool(self.v_oc_cpu.get()),
            "cpu_no_idle": bool(self.v_oc_idle.get()),
            "ram_tuning": bool(self.v_oc_ram.get()),
            "gpu_tuning": bool(self.v_oc_gpu.get()),
            "gpu_lock_clocks": bool(self.v_oc_gpu_clk.get()),
            "max_fans": bool(self.v_oc_fans.get()),
            "timer_05ms": bool(self.v_oc_timer.get()),
        }
        if not any(opts.values()):
            messagebox.showinfo("PC Boost", settings.bi("اختر خياراً واحداً على الأقل للتطبيق.", "Select at least one boost option.", "Sélectionnez au moins une option."))
            return

        def done(st):
            self.refresh()
            messagebox.showinfo("PC Boost", "\n".join(f"• {a}" for a in st.get("actions", [])))

        self.app.run_bg(settings.bi("تطبيق تعزيز العتاد", "Applying Hardware Boost", "Application du Boost"), lambda: overclock.apply_safe_boost(**opts), done)

    def toggle_max_fans(self):
        if not util.is_admin():
            messagebox.showwarning("PC Boost", settings.bi("التحكم بالمراوح يتطلب تشغيل الأداة كمسؤول.", "Fan control requires Administrator privileges.", "Contrôle ventilateurs : droits Admin requis."))
            return
        want = not bool(hardware.active_max_fans())
        self.app.run_bg(
            settings.bi("ضبط المراوح", "Setting GPU Fans", "Réglage ventilateurs"),
            lambda: overclock.set_max_fans(want, level=100),
            lambda _r: (self.v_oc_fans.set(want), self.refresh()),
        )

    def battery_report(self):
        self.app.run_bg("إنشاء تقرير البطارية", hardware.generate_battery_report,
                        lambda p: (os.startfile(p), messagebox.showinfo("تقرير البطارية", f"تم فتح التقرير:\n{p}")))


# =========================================================================== 4. Settings & Automation Page
class SettingsPage(ttk.Frame):
    def __init__(self, master, app, scrollable_cls):
        super().__init__(master)
        self.app = app
        cfg = settings.load()

        app.page_header(
            self,
            "الإعدادات والأتمتة الذكية والتحديثات" if settings.is_rtl() else "Settings, Automation & Updates",
            "تحكّم في شريط المهام، التنظيف التلقائي للذاكرة، كاشف الألعاب التلقائي، المظهر (داكن/فاتح)، اللغة، وتحديثات GitHub.",
        )

        sc = scrollable_cls(self)
        sc.pack(fill="both", expand=True)
        root = sc.inner

        # ---------------------------------- 1. Background Automation & Tray
        _lbl(root, "🤖 الأتمتة الذكية وشريط المهام (System Tray)", bg=BG, font=FONT_H).pack(fill="x", pady=(4, 6))
        acard = _card(root, fill="x")

        anch = "e" if settings.is_rtl() else "w"
        side_s = "right" if settings.is_rtl() else "left"
        side_e = "left" if settings.is_rtl() else "right"
        self.v_autostart = tk.BooleanVar(value=focus.is_autostart_enabled())
        ttk.Checkbutton(
            acard,
            text="تشغيل PC Boost تلقائياً مع إقلاع Windows (يبقى شغالاً بعد إعادة التشغيل)",
            variable=self.v_autostart,
            command=self._toggle_autostart,
        ).pack(anchor=anch, padx=14, pady=(12, 4))

        self.v_tray = tk.BooleanVar(value=cfg.get("minimize_to_tray", True))
        ttk.Checkbutton(acard, text="تصغير الأداة إلى شريط المهام (System Tray) عند الضغط على ✕",
                        variable=self.v_tray, command=self._save_auto).pack(anchor=anch, padx=14, pady=(6, 6))

        self.v_auto_ram = tk.BooleanVar(value=cfg.get("auto_ram_enabled", False))
        ttk.Checkbutton(acard, text="تفعيل تحرير الذاكرة (RAM) تلقائياً في الخلفية",
                        variable=self.v_auto_ram, command=self._save_auto).pack(anchor=anch, padx=14, pady=4)

        rrow = tk.Frame(acard, bg=CARD)
        rrow.pack(fill="x", padx=28, pady=(0, 8))
        _lbl(rrow, "الحد الأدنى للتحرير التلقائي (%):", fg=MUTED, font=FONT_S).pack(side=side_s)
        self.v_thresh = tk.IntVar(value=int(cfg.get("auto_ram_threshold", 85)))
        self.thresh_lbl = _lbl(rrow, f"{self.v_thresh.get()}%", font=FONT_B, width=5)
        self.thresh_lbl.pack(side=side_s, padx=6)
        tk.Scale(rrow, from_=70, to=95, orient="horizontal", variable=self.v_thresh, showvalue=False,
                 bg=CARD, fg=TEXT, troughcolor=BG, highlightthickness=0, length=200,
                 command=lambda v: (self.thresh_lbl.configure(text=f"{int(float(v))}%"), self._save_auto())).pack(side=side_s)

        self.v_auto_game = tk.BooleanVar(value=cfg.get("auto_game_enabled", False))
        ttk.Checkbutton(acard, text="كاشف الألعاب التلقائي (يفعّل وضع الألعاب فور فتح لعبة ويعيد الإعدادات عند إغلاقها)",
                        variable=self.v_auto_game, command=self._save_auto).pack(anchor=anch, padx=14, pady=(6, 4))
        _lbl(acard, f"يتعرف تلقائياً على أكثر من {len(tray.KNOWN_GAMES)} لعبة شهيرة، ويمكنك إضافة ملفات .exe إضافية:",
             fg=MUTED, font=FONT_S).pack(fill="x", padx=28)

        grow = tk.Frame(acard, bg=CARD)
        grow.pack(fill="x", padx=28, pady=(4, 12))
        self.v_games = tk.StringVar(value=", ".join(cfg.get("custom_games") or []))
        ent_g = tk.Entry(grow, textvariable=self.v_games, bg=BG, fg=TEXT, insertbackground=TEXT,
                         relief="flat", highlightthickness=1, highlightbackground=BORDER, font=FONT)
        ent_g.pack(side="right", fill="x", expand=True)
        ttk.Button(grow, text="حفظ الألعاب المخصصة", style="Small.TButton", command=self._save_auto).pack(side="left", padx=(0, 8))

        # ---------------------------------- 2. Appearance & Language
        _lbl(root, "🎨 المظهر واللغة (Theme & Language)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        tcard = _card(root, fill="x")
        side_s = "right" if settings.is_rtl() else "left"
        side_e = "left" if settings.is_rtl() else "right"

        trow1 = tk.Frame(tcard, bg=CARD)
        trow1.pack(fill="x", padx=14, pady=(12, 6))
        _lbl(trow1, "المظهر:", font=FONT_B, width=10).pack(side=side_s)
        self.v_theme = tk.StringVar(value=cfg.get("theme", "dark"))
        ttk.Radiobutton(trow1, text=settings.tx("🌙 داكن (Dark)"), variable=self.v_theme, value="dark").pack(side=side_s, padx=10)
        ttk.Radiobutton(trow1, text=settings.tx("☀ فاتح (Light)"), variable=self.v_theme, value="light").pack(side=side_s, padx=10)

        trow2 = tk.Frame(tcard, bg=CARD)
        trow2.pack(fill="x", padx=14, pady=(4, 12))
        _lbl(trow2, "اللغة:", font=FONT_B, width=10).pack(side=side_s)
        self.v_lang = tk.StringVar(value=cfg.get("lang", "en"))
        ttk.Radiobutton(trow2, text="English", variable=self.v_lang, value="en").pack(side=side_s, padx=10)
        ttk.Radiobutton(trow2, text="العربية", variable=self.v_lang, value="ar").pack(side=side_s, padx=10)
        ttk.Radiobutton(trow2, text="Français", variable=self.v_lang, value="fr").pack(side=side_s, padx=10)
        ttk.Button(trow2, text=settings.tx("✔ تطبيق المظهر واللغة"), style="Accent.TButton",
                   command=self._apply_ui).pack(side=side_e)

        # ---------------------------------- 3. Weekly Auto Maintenance Scheduler
        _lbl(root, "⏰ جدول الصيانة التلقائية الأسبوعية (تنظيف كاش + SSD TRIM)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        scard = _card(root, fill="x")
        self.sched_lbl = _lbl(scard, "جاري فحص حالة الجدولة...", fg=MUTED, font=FONT_S)
        self.sched_lbl.pack(fill="x", padx=14, pady=(10, 4))
        srow = tk.Frame(scard, bg=CARD)
        srow.pack(fill="x", padx=14, pady=(2, 12))
        _lbl(srow, "اليوم:", font=FONT_B).pack(side=side_s)
        self.v_day = tk.StringVar(value="FRI")
        ttk.Combobox(srow, textvariable=self.v_day, values=[d[0] for d in scheduler.DAYS],
                     state="readonly", width=7).pack(side=side_s, padx=6)
        _lbl(srow, "الساعة:", font=FONT_B).pack(side=side_s, padx=(6, 0))
        self.v_time = tk.StringVar(value="03:00")
        ttk.Combobox(srow, textvariable=self.v_time, values=["02:00", "03:00", "04:00", "12:00", "20:00", "23:00"],
                     state="readonly", width=7).pack(side=side_s, padx=6)
        ttk.Button(srow, text="✔ تفعيل الجدولة الأسبوعية", style="Accent.TButton",
                   command=self._enable_sched).pack(side=side_s, padx=6)
        ttk.Button(srow, text="⛔ إيقاف الجدولة", command=self._disable_sched).pack(side=side_s)
        ttk.Button(srow, text="▶ تشغيل الصيانة الآن", command=self._run_maint_now).pack(side=side_e)

        # ---------------------------------- 4. GitHub Updates & About
        _lbl(root, "☁ تحديثات GitHub", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        ucard = _card(root, fill="x", pady=(0, 10))
        _lbl(ucard, f"الإصدار الحالي: PC Boost v{__version__}  •  أدخل مستودع GitHub بصيغة owner/repo لفحص التحديثات:",
             fg=MUTED, font=FONT_S).pack(fill="x", padx=14, pady=(10, 4))
        urow = tk.Frame(ucard, bg=CARD)
        urow.pack(fill="x", padx=14, pady=(0, 12))
        self.v_repo = tk.StringVar(value=cfg.get("github_repo", ""))
        tk.Entry(urow, textvariable=self.v_repo, bg=BG, fg=TEXT, insertbackground=TEXT,
                 relief="flat", highlightthickness=1, highlightbackground=BORDER, font=FONT).pack(side="right", fill="x", expand=True)
        ttk.Button(urow, text="🔍 فحص التحديثات", style="Accent.TButton", command=self._check_update).pack(side="left", padx=(0, 8))

        # ---------------------------------- 5. About Developer & Instagram
        _lbl(root, "المطوّر والهوية (Developer)", bg=BG, font=FONT_H).pack(fill="x", pady=(14, 6))
        dcard = _card(root, accent=ACCENT, fill="x", pady=(0, 16))
        drow = tk.Frame(dcard, bg=CARD)
        drow.pack(fill="x", padx=14, pady=12)
        tk.Label(
            drow,
            text=f"PC BOOST  //  v{__version__}  •  Developed by Mustafa Alhaj Mustafa",
            bg=CARD, fg=TEXT, font=(MONO, 10, "bold"), anchor="e" if settings.is_rtl() else "w",
        ).pack(side=side_s)
        insta_btn = tk.Label(
            drow,
            text="IG // @mustafa.alhaj.mustafa",
            bg=CARD2, fg=ACCENT, font=(MONO, 9, "bold"), padx=12, pady=5, cursor="hand2",
            highlightbackground=BORDER, highlightthickness=1,
        )
        insta_btn.pack(side=side_e)
        insta_btn.bind("<Button-1>", lambda e: webbrowser.open("https://www.instagram.com/mustafa.alhaj.mustafa"))

    def _toggle_autostart(self):
        want = self.v_autostart.get()

        def done(actual):
            self.v_autostart.set(bool(actual))

        self.app.run_bg("تحديث التشغيل التلقائي", lambda: focus.set_autostart(want), done)

    def _save_auto(self):
        custom = [x.strip() for x in self.v_games.get().split(",") if x.strip()]
        settings.save({
            "minimize_to_tray": bool(self.v_tray.get()),
            "auto_ram_enabled": bool(self.v_auto_ram.get()),
            "auto_ram_threshold": int(self.v_thresh.get()),
            "auto_game_enabled": bool(self.v_auto_game.get()),
            "custom_games": custom,
        })
        util.info("تم حفظ إعدادات الأتمتة.")

    def _apply_ui(self):
        self._save_auto()
        settings.save({
            "theme": self.v_theme.get(),
            "lang": self.v_lang.get(),
            "github_repo": self.v_repo.get().strip(),
        })
        self.app.request_reload()

    def _check_update(self):
        repo = self.v_repo.get().strip()
        settings.save({"github_repo": repo})

        def done(res):
            if res["has_update"]:
                if messagebox.askyesno(
                    "تحديث متوفر!",
                    f"يتوفر إصدار جديد: {res['latest']} (الحالي: {res['current']})\n\n"
                    f"{res['notes']}\n\nفتح صفحة التحميل في المتصفح؟",
                ):
                    webbrowser.open(res["url"])
            else:
                messagebox.showinfo("PC Boost", f"لديك أحدث إصدار بالفعل (v{res['current']}).")

        self.app.run_bg("فحص تحديثات GitHub", lambda: settings.check_github_update(repo), done)

    def on_show(self):
        self._refresh_sched()

    def _refresh_sched(self):
        def done(st):
            if st.get("exists"):
                self.sched_lbl.configure(
                    text=f"✔ مفعّلة ({st.get('state')})  •  التشغيل القادم: {st.get('next')}  •  آخر تشغيل: {st.get('last')}",
                    fg=GREEN,
                )
            else:
                self.sched_lbl.configure(text="غير مفعّلة حالياً — فعّلها لتنظيف الكاش وتشغيل SSD TRIM تلقائياً كل أسبوع.", fg=MUTED)

        self.app.run_bg("فحص جدول الصيانة", scheduler.get_status, done)

    def _enable_sched(self):
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "تفعيل جدول الصيانة يحتاج صلاحيات المسؤول.")
            return
        self.app.run_bg(
            "تفعيل جدول الصيانة",
            lambda: scheduler.enable_schedule(self.v_day.get(), self.v_time.get()),
            lambda msg: (messagebox.showinfo("الصيانة التلقائية", msg), self._refresh_sched()),
        )

    def _disable_sched(self):
        if not util.is_admin():
            messagebox.showwarning("PC Boost", "يحتاج صلاحيات المسؤول.")
            return
        self.app.run_bg("إيقاف جدول الصيانة", scheduler.disable_schedule,
                        lambda _: (messagebox.showinfo("الصيانة التلقائية", "تم إيقاف جدول الصيانة الأسبوعية."), self._refresh_sched()))

    def _run_maint_now(self):
        def done(res):
            messagebox.showinfo(
                "الصيانة التلقائية",
                f"تم تحرير {util.fmt_size(res['freed'])}."
                + ("\nتم تشغيل SSD TRIM بنجاح." if res["trimmed"] else ""),
            )

        self.app.run_bg("تشغيل الصيانة التلقائية", scheduler.run_auto_maintenance, done)
