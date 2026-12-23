"""Export a polished, self-contained HTML System Health & Optimization Report."""
from __future__ import annotations

import datetime as dt
import html
import os

from . import __version__, backup, benchmark, hardware, maintenance, startup, sysinfo, util


def _esc(x) -> str:
    return html.escape(str(x if x is not None else "—"))


def generate_html_report(out_path: str | None = None) -> str:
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
        f"<div class='bar-row'><div class='bar-top'><span>{_esc(name)} — <small>{_esc(note)}</small></span>"
        f"<strong>{pts} / {mx}</strong></div>"
        f"<div class='bar'><span style='width:{int(pts*100/mx)}%;background:{'#22c55e' if pts>=15 else '#f59e0b' if pts>=10 else '#ef4444'}'></span></div></div>"
        for name, pts, mx, note in hs["breakdown"]
    )
    recs_html = "".join(
        f"<li class='sev-{sev}'>{_esc(txt)}</li>" for sev, txt in analysis["recommendations"]
    )
    gpu_html = "".join(
        f"<div class='chip'><strong>{_esc(g.get('name'))}</strong> — "
        f"التعريف: {_esc(g.get('driver'))}"
        + (f" • الحرارة: {g['temp_c']}°C" if g.get("temp_c") is not None else "")
        + (f" • الاستخدام: {g['load_pct']}%" if g.get("load_pct") is not None else "")
        + (f" • VRAM: {g['vram_used_mb']}/{g['vram_total_mb']} MB" if g.get("vram_used_mb") is not None else "")
        + "</div>"
        for g in gpus
    ) or "<p>—</p>"
    ram_html = "".join(
        f"<tr><td>{_esc(r['slot'])}</td><td>{util.fmt_size(r['capacity'])}</td><td>{_esc(r['ddr'])}</td>"
        f"<td>{r['clock_mhz']} MHz</td><td>{_esc(r['maker'])}</td><td>{_esc(r['xmp_note'])}</td></tr>"
        for r in rams
    )
    tw_html = "".join(
        f"<tr><td>{_esc(e.get('title', tid))}</td><td>{_esc(e.get('applied_at'))}</td><td>{len(e.get('changes', []))}</td></tr>"
        for tid, e in journal.items()
    ) or "<tr><td colspan='3'>لم يتم تطبيق تعديلات عبر الأداة بعد.</td></tr>"
    bench_html = "".join(
        f"<tr><td>{_esc(b.get('at'))}</td><td>{_esc(b.get('label'))}</td><td>{_esc(b.get('drive'))}</td>"
        f"<td><strong>{b.get('write_mbs')} MB/s</strong></td><td><strong>{b.get('read_mbs')} MB/s</strong></td>"
        f"<td>{b.get('small_fps')}/s</td><td>{b.get('cpu_score')}</td></tr>"
        for b in bhist[:10]
    ) or "<tr><td colspan='7'>لم يتم إجراء اختبار سرعة بعد.</td></tr>"

    doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>تقرير فحص النظام — PC Boost v{__version__}</title>
<style>
  body{{font-family:"Segoe UI",Tahoma,sans-serif;background:#0b101b;color:#e6e9ef;margin:0;padding:28px;line-height:1.7}}
  .wrap{{max-width:1020px;margin:0 auto}}
  .head{{display:flex;justify-content:space-between;align-items:center;background:linear-gradient(135deg,#172554,#1e1b4b);border:1px solid #2b3854;border-radius:16px;padding:22px 28px;margin-bottom:20px}}
  .score{{width:98px;height:98px;border-radius:50%;border:6px solid {hs['color']};display:flex;flex-direction:column;align-items:center;justify-content:center;background:#0f1420}}
  .score b{{font-size:30px;line-height:1;color:{hs['color']}}}
  .score span{{font-size:11px;color:#93a0b8}}
  .card{{background:#151c2c;border:1px solid #2b3854;border-radius:14px;padding:18px 22px;margin-bottom:16px}}
  h2{{margin:0 0 12px;font-size:18px;color:#60a5fa}}
  table{{width:100%;border-collapse:collapse;font-size:13.5px}}
  th,td{{padding:9px 12px;border-bottom:1px solid #24304a;text-align:right}}
  th{{background:#1c2538;color:#fff}}
  .bar-row{{margin-bottom:10px}}
  .bar-top{{display:flex;justify-content:space-between;font-size:13px;margin-bottom:4px}}
  .bar-top small{{color:#93a0b8}}
  .bar{{height:8px;background:#0b101b;border-radius:99px;overflow:hidden}}
  .bar span{{display:block;height:100%;border-radius:99px}}
  .chip{{background:#1c2538;border:1px solid #2b3854;padding:10px 14px;border-radius:10px;margin-bottom:8px;font-size:13.5px}}
  ul.recs{{padding:0 18px 0 0;margin:0}}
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
      <h1 style="margin:0;font-size:24px">تقرير فحص وصحة النظام — PC Boost v{__version__}</h1>
      <div class="meta">تاريخ التقرير: {ts} • النظام: {_esc(sysinfo.os_name())}</div>
      <div class="meta">المعالج: {_esc(cpu_b.get('cpu_name') or sysinfo.cpu_name())} • اللوحة: {_esc(cpu_b.get('board'))} • الذاكرة: {util.fmt_size(mem['total'])}</div>
    </div>
    <div class="score"><b>{hs['score']}</b><span>{_esc(hs['grade'])}</span></div>
  </div>

  <div class="card"><h2>🏆 تفاصيل درجة صحة الجهاز ({hs['score']} / 100)</h2>{hs_rows}</div>
  <div class="card"><h2>💡 التوصيات</h2><ul class="recs">{recs_html}</ul></div>
  <div class="card"><h2>🎮 بطاقة الرسوميات (GPU)</h2>{gpu_html}</div>
  <div class="card"><h2>💾 شرائح الذاكرة (RAM & XMP)</h2>
    <table><thead><tr><th>المنفذ</th><th>السعة</th><th>النوع</th><th>السرعة</th><th>الشركة</th><th>XMP</th></tr></thead>
    <tbody>{ram_html}</tbody></table>
  </div>
  <div class="card"><h2>💿 الأقراص ({len(analysis['disks'])} أقسام • {len(dhealth)} قرص فيزيائي)</h2>
    <table><thead><tr><th>القرص</th><th>النظام</th><th>الإجمالي</th><th>المتاح</th><th>المستخدم</th></tr></thead>
    <tbody>{disks_html}</tbody></table>
  </div>
  <div class="card"><h2>⏱ سجل اختبارات السرعة (Benchmark قبل/بعد)</h2>
    <table><thead><tr><th>التاريخ</th><th>الوسم</th><th>القرص</th><th>كتابة</th><th>قراءة</th><th>ملفات صغيرة</th><th>المعالج</th></tr></thead>
    <tbody>{bench_html}</tbody></table>
  </div>
  <div class="card"><h2>⚡ التعديلات المطبقة عبر PC Boost ({len(journal)} تعديل) • بدء التشغيل: {len([s for s in st_items if s['enabled']])} مفعّل</h2>
    <table><thead><tr><th>التعديل</th><th>التاريخ</th><th>عدد التغييرات</th></tr></thead>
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
