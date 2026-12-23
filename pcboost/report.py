"""Export a polished, self-contained HTML System Health & Optimization Report (AR / EN / FR)."""
from __future__ import annotations

import datetime as dt
import html

from . import __version__, backup, benchmark, hardware, maintenance, settings, startup, sysinfo, util


def _esc(x) -> str:
    return html.escape(str(x if x is not None else "—"))


def generate_html_report(out_path: str | None = None) -> str:
    lang = settings.lang()
    rtl = lang == "ar"
    bi = settings.bi
    tx = settings.tx

    analysis = sysinfo.analyze()
    hs = benchmark.health_score(analysis)
    gpus = hardware.gpu_sensors()
    rams = hardware.ram_modules()
    cpu_b = hardware.cpu_and_board()
    dhealth = maintenance.disk_health()
    st_items = startup.list_items()
    journal = backup.load_journal()
    bhist = benchmark.load_history()

    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    if not out_path:
        fname = dt.datetime.now().strftime("PCBoost_Report_%Y%m%d_%H%M.html")
        out_path = str(util.DATA_DIR / fname)

    mem = analysis["memory"]
    disks_html = "".join(
        f"<tr><td><strong>{_esc(d['root'])} {_esc(d['label'])}</strong></td>"
        f"<td>{_esc(d['fs'])}</td><td>{util.fmt_size(d['total'])}</td>"
        f"<td>{util.fmt_size(d['free'])}</td>"
        f"<td style='color:{'#ef4444' if d['percent']>=92 else '#f59e0b' if d['percent']>=80 else '#22c55e'}'>"
        f"<strong>{d['percent']:.0f}%</strong></td></tr>"
        for d in analysis["disks"]
    )
    hs_rows = "".join(
        f"<div class='bar-row'><div class='bar-top'><span>{_esc(tx(name))} — <small>{_esc(note)}</small></span>"
        f"<strong>{pts} / {mx}</strong></div>"
        f"<div class='bar'><span style='width:{int(pts*100/mx)}%;background:{'#22c55e' if pts>=15 else '#f59e0b' if pts>=10 else '#ef4444'}'></span></div></div>"
        for name, pts, mx, note in hs["breakdown"]
    )
    recs_html = "".join(
        f"<li class='sev-{sev}'>{_esc(tx(txt))}</li>" for sev, txt in analysis["recommendations"]
    )
    lbl_drv = bi("التعريف", "Driver", "Pilote")
    lbl_tmp = bi("الحرارة", "Temp", "Temp.")
    lbl_use = bi("الاستخدام", "Load", "Charge")
    gpu_html = "".join(
        f"<div class='chip'><strong>{_esc(g.get('name'))}</strong> — "
        f"{lbl_drv}: {_esc(g.get('driver'))}"
        + (f" • {lbl_tmp}: {g['temp_c']}°C" if g.get("temp_c") is not None else "")
        + (f" • {lbl_use}: {g['load_pct']}%" if g.get("load_pct") is not None else "")
        + (f" • VRAM: {g['vram_used_mb']}/{g['vram_total_mb']} MB" if g.get("vram_used_mb") is not None else "")
        + "</div>"
        for g in gpus
    ) or "<p>—</p>"
    ram_html = "".join(
        f"<tr><td>{_esc(r['slot'])}</td><td>{util.fmt_size(r['capacity'])}</td><td>{_esc(r['ddr'])}</td>"
        f"<td>{r['clock_mhz']} MHz</td><td>{_esc(r['maker'])}</td><td>{_esc(tx(r['xmp_note']))}</td></tr>"
        for r in rams
    )
    tw_empty = bi("لم يتم تطبيق تعديلات عبر الأداة بعد.", "No tweaks applied via PC Boost yet.", "Aucun réglage appliqué via PC Boost.")
    tw_html = "".join(
        f"<tr><td>{_esc(tx(e.get('title', tid)))}</td><td>{_esc(e.get('applied_at'))}</td><td>{len(e.get('changes', []))}</td></tr>"
        for tid, e in journal.items()
    ) or f"<tr><td colspan='3'>{tw_empty}</td></tr>"
    bench_empty = bi("لم يتم إجراء اختبار سرعة بعد.", "No speed benchmarks recorded yet.", "Aucun test de vitesse enregistré.")
    bench_html = "".join(
        f"<tr><td>{_esc(b.get('at'))}</td><td>{_esc(b.get('label'))}</td><td>{_esc(b.get('drive'))}</td>"
        f"<td><strong>{b.get('write_mbs')} MB/s</strong></td><td><strong>{b.get('read_mbs')} MB/s</strong></td>"
        f"<td>{b.get('small_fps')}/s</td><td>{b.get('cpu_score')}</td></tr>"
        for b in bhist[:10]
    ) or f"<tr><td colspan='7'>{bench_empty}</td></tr>"

    title = bi(
        f"تقرير فحص وصحة النظام — PC Boost v{__version__}",
        f"System Health & Performance Report — PC Boost v{__version__}",
        f"Rapport de Santé & Performances — PC Boost v{__version__}",
    )
    align = "right" if rtl else "left"
    ul_pad = "0 18px 0 0" if rtl else "0 0 0 18px"
    doc = f"""<!DOCTYPE html>
<html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}">
<head>
<meta charset="UTF-8">
<title>{_esc(title)}</title>
<style>
  body{{font-family:"Segoe UI",Tahoma,sans-serif;background:#0b101b;color:#e6e9ef;margin:0;padding:28px;line-height:1.7}}
  .wrap{{max-width:1020px;margin:0 auto}}
  .head{{display:flex;justify-content:space-between;align-items:center;background:linear-gradient(135deg,#172554,#1e1b4b);border:1px solid #2b3854;border-radius:16px;padding:22px 28px;margin-bottom:20px}}
  .score{{width:98px;height:98px;border-radius:50%;border:6px solid {hs['color']};display:flex;flex-direction:column;align-items:center;justify-content:center;background:#0f1420}}
  .score b{{font-size:30px;line-height:1;color:{hs['color']}}}
  .score span{{font-size:11px;color:#93a0b8;text-align:center}}
  .card{{background:#151c2c;border:1px solid #2b3854;border-radius:14px;padding:18px 22px;margin-bottom:16px}}
  h2{{margin:0 0 12px;font-size:18px;color:#60a5fa}}
  table{{width:100%;border-collapse:collapse;font-size:13.5px}}
  th,td{{padding:9px 12px;border-bottom:1px solid #24304a;text-align:{align}}}
  th{{background:#1c2538;color:#fff}}
  .bar-row{{margin-bottom:10px}}
  .bar-top{{display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px}}
  .bar-top small{{color:#93a0b8}}
  .bar{{height:8px;background:#0b101b;border-radius:99px;overflow:hidden}}
  .bar span{{display:block;height:100%;border-radius:99px}}
  .chip{{background:#1c2538;border:1px solid #2b3854;padding:10px 14px;border-radius:10px;margin-bottom:8px;font-size:13.5px}}
  ul.recs{{padding:{ul_pad};margin:0}}
  ul.recs li{{margin-bottom:6px;font-size:14px}}
  .sev-high{{color:#fca5a5}} .sev-med{{color:#fde68a}} .sev-low{{color:#93c5fd}} .sev-ok{{color:#86efac}}
  .meta{{color:#93a0b8;font-size:13px;margin-top:4px}}
  @media print{{body{{background:#fff;color:#000}} .card,.head{{background:#fff;border-color:#ccc}}}}
</style>
</head>
<body>
<div class="wrap">
  <div class="head">
    <div>
      <h1 style="margin:0;font-size:24px">{_esc(title)}</h1>
      <div class="meta">{bi('تاريخ التقرير', 'Generated', 'Généré le')}: {ts} • {bi('النظام', 'OS', 'Système')}: {_esc(sysinfo.os_name())}</div>
      <div class="meta">{bi('المعالج', 'CPU', 'Processeur')}: {_esc(cpu_b.get('cpu_name') or sysinfo.cpu_name())} • {bi('اللوحة', 'Board', 'Carte mère')}: {_esc(cpu_b.get('board'))} • {bi('الذاكرة', 'RAM', 'RAM')}: {util.fmt_size(mem['total'])}</div>
    </div>
    <div class="score"><b>{hs['score']}</b><span>{_esc(tx(hs['grade']))}</span></div>
  </div>

  <div class="card"><h2>🏆 {bi('تفاصيل درجة صحة الجهاز', 'PC Health Score Breakdown', 'Détail du score de santé')} ({hs['score']} / 100)</h2>{hs_rows}</div>
  <div class="card"><h2>💡 {bi('التوصيات', 'Recommendations', 'Recommandations')}</h2><ul class="recs">{recs_html}</ul></div>
  <div class="card"><h2>🎮 {bi('بطاقة الرسوميات (GPU)', 'Graphics Card (GPU)', 'Carte Graphique (GPU)')}</h2>{gpu_html}</div>
  <div class="card"><h2>💾 {bi('شرائح الذاكرة (RAM & XMP)', 'RAM Modules & XMP', 'Modules RAM & XMP')}</h2>
    <table><thead><tr><th>{bi('المنفذ', 'Slot', 'Emplacement')}</th><th>{bi('السعة', 'Capacity', 'Capacité')}</th><th>{bi('النوع', 'Type', 'Type')}</th><th>{bi('السرعة', 'Speed', 'Fréquence')}</th><th>{bi('الشركة', 'Maker', 'Fabricant')}</th><th>XMP</th></tr></thead>
    <tbody>{ram_html}</tbody></table>
  </div>
  <div class="card"><h2>💿 {bi('الأقراص', 'Drives', 'Disques')} ({len(analysis['disks'])} {bi('أقسام', 'volumes', 'volumes')} • {len(dhealth)} {bi('قرص فيزيائي', 'physical', 'physiques')})</h2>
    <table><thead><tr><th>{bi('القرص', 'Drive', 'Disque')}</th><th>{bi('النظام', 'FS', 'FS')}</th><th>{bi('الإجمالي', 'Total', 'Total')}</th><th>{bi('المتاح', 'Free', 'Libre')}</th><th>{bi('المستخدم', 'Used', 'Utilisé')}</th></tr></thead>
    <tbody>{disks_html}</tbody></table>
  </div>
  <div class="card"><h2>⏱ {bi('سجل اختبارات السرعة (Benchmark قبل/بعد)', 'Speed Benchmark History (Before / After)', 'Historique des tests de vitesse')}</h2>
    <table><thead><tr><th>{bi('التاريخ', 'Date', 'Date')}</th><th>{bi('الوسم', 'Label', 'Libellé')}</th><th>{bi('القرص', 'Drive', 'Disque')}</th><th>{bi('كتابة', 'Write', 'Écriture')}</th><th>{bi('قراءة', 'Read', 'Lecture')}</th><th>{bi('ملفات صغيرة', 'Small Files', 'Petits fich.')}</th><th>CPU</th></tr></thead>
    <tbody>{bench_html}</tbody></table>
  </div>
  <div class="card"><h2>⚡ {bi('التعديلات المطبقة عبر PC Boost', 'Applied PC Boost Tweaks', 'Réglages PC Boost appliqués')} ({len(journal)}) • {bi('بدء التشغيل', 'Startup enabled', 'Démarrage actif')}: {len([s for s in st_items if s['enabled']])}</h2>
    <table><thead><tr><th>{bi('التعديل', 'Tweak', 'Réglage')}</th><th>{bi('التاريخ', 'Applied', 'Appliqué le')}</th><th>{bi('عدد التغييرات', 'Changes', 'Modifs')}</th></tr></thead>
    <tbody>{tw_html}</tbody></table>
  </div>
</div>
</body>
</html>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(doc)
    util.info(f"تم تصدير تقرير فحص النظام إلى: {out_path}")
    return out_path
