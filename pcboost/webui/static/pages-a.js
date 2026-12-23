'use strict';
/* PC Boost 1.0 — pages: Dashboard, Boost Modes, Tweaks, Hardware */

/* ---------------------------------------------------------------- shared: ring gauge */
function ringSVG(id, color, size = 74) {
  const r = 30, c = 2 * Math.PI * r;
  return `<svg class="ring" id="${id}" width="${size}" height="${size}" viewBox="0 0 74 74" style="--c:${color}">
    <circle class="rt" cx="37" cy="37" r="${r}"/><circle class="rv" cx="37" cy="37" r="${r}" stroke-dasharray="${c}" stroke-dashoffset="${c}"/>
    <text x="37" y="35" class="rn">0</text><text x="37" y="49" class="ru"></text></svg>`;
}
function setRing(id, pct, text, unit = '') {
  const el = $('#' + id); if (!el) return; const c = 2 * Math.PI * 30;
  $('.rv', el).style.strokeDashoffset = c * (1 - clamp(pct, 0, 100) / 100);
  $('.rn', el).textContent = text; $('.ru', el).textContent = unit;
}

/* ---------------------------------------------------------------- Orb (dashboard hero) */
class Orb {
  constructor(cv) {
    this.c = cv; this.x = cv.getContext('2d'); this.v = { cpu: 0, ram: 0, disk: 0 }; this.t = { cpu: 0, ram: 0, disk: 0 };
    this.hc = '#4fd1a5'; this.ro = new ResizeObserver(() => this.size()); this.ro.observe(cv); this.size();
    this.dots = Array.from({ length: 16 }, (_, i) => ({ a: Math.random() * 6.28, r: .38 + Math.random() * .62, s: (.15 + Math.random() * .35) * (i % 2 ? 1 : -1), z: 1 + Math.random() * 1.8 }));
    this._f = () => this.draw(); TICK.add(this._f); onLeave(() => { TICK.delete(this._f); this.ro.disconnect(); });
  }
  size() { const r = this.c.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2); this.w = r.width; this.h = r.height; this.c.width = r.width * d; this.c.height = r.height * d; this.x.setTransform(d, 0, 0, d, 0, 0); }
  draw() {
    const { x, w, h } = this; if (!w) return; const t = performance.now() / 1000;
    for (const k in this.v) this.v[k] += (this.t[k] - this.v[k]) * .06;
    x.clearRect(0, 0, w, h);
    const cx = w / 2, cy = h / 2, R = Math.min(w, h) / 2 - 8;
    const g = x.createRadialGradient(cx, cy, 0, cx, cy, R * .7);
    g.addColorStop(0, this.hc + '38'); g.addColorStop(.6, this.hc + '12'); g.addColorStop(1, this.hc + '00');
    x.fillStyle = g; x.beginPath(); x.arc(cx, cy, R * (.72 + Math.sin(t * 1.7) * .025), 0, 7); x.fill();
    /* tick ring */
    x.save(); x.translate(cx, cy); x.rotate(t * .08);
    for (let i = 0; i < 72; i++) { const a = i / 72 * 6.283, l = i % 6 ? 4 : 9; x.strokeStyle = i % 6 ? 'rgba(255,255,255,.12)' : 'rgba(255,255,255,.3)'; x.lineWidth = 1; x.beginPath(); x.moveTo(Math.cos(a) * (R + 1), Math.sin(a) * (R + 1)); x.lineTo(Math.cos(a) * (R - l), Math.sin(a) * (R - l)); x.stroke(); }
    x.restore();
    const rings = [['cpu', R - 20, '#4fd1a5'], ['ram', R - 42, '#e9b44c'], ['disk', R - 64, '#56b6f7']];
    for (const [k, r, col] of rings) {
      x.lineCap = 'round'; x.lineWidth = 11; x.strokeStyle = 'rgba(255,255,255,.07)'; x.beginPath(); x.arc(cx, cy, r, 0, 7); x.stroke();
      const a0 = -Math.PI / 2, a1 = a0 + Math.max(.02, this.v[k] / 100) * 6.283;
      x.strokeStyle = col; x.shadowColor = col; x.shadowBlur = 16; x.beginPath(); x.arc(cx, cy, r, a0, a1); x.stroke(); x.shadowBlur = 0;
      x.fillStyle = '#fff'; x.beginPath(); x.arc(cx + Math.cos(a1) * r, cy + Math.sin(a1) * r, 3.2, 0, 7); x.fill();
    }
    x.setLineDash([3, 7]); x.lineWidth = 1; x.strokeStyle = 'rgba(255,255,255,.14)'; x.beginPath(); x.arc(cx, cy, R * .4, t * -.3, t * -.3 + 6.283); x.stroke(); x.setLineDash([]);
    for (const d of this.dots) {
      d.a += d.s * .01; const rr = R * d.r, px = cx + Math.cos(d.a) * rr, py = cy + Math.sin(d.a) * rr;
      x.fillStyle = this.hc; x.globalAlpha = .55; x.beginPath(); x.arc(px, py, d.z, 0, 7); x.fill(); x.globalAlpha = 1;
    }
  }
}

/* ---------------------------------------------------------------- Dashboard */
PAGES.push({
  id: 'dash', icon: 'dash', ar: 'لوحة التحكم', en: 'Control Hub', sub_ar: 'مراقبة حيّة لكل ما يجري داخل جهازك', sub_en: 'Live telemetry of everything inside your machine',
  async render(view, alive = () => true) {
    const st = S.state;
    view.innerHTML = `
    <div class="hero">
      <div class="card orb-card rise">
        <canvas id="orb"></canvas>
        <div class="orb-center"><small>${L('صحة الجهاز', 'SYSTEM HEALTH')}</small><div class="orb-score" id="o-score">—</div><div class="orb-grade" id="o-grade">${L('جارٍ التحليل…', 'analyzing…')}</div></div>
        <div class="orb-legend"><span><i style="--c:#4fd1a5"></i>CPU <b id="ol-cpu">0%</b></span><span><i style="--c:#e9b44c"></i>RAM <b id="ol-ram">0%</b></span><span><i style="--c:#56b6f7"></i>${L('القرص', 'DISK')} <b id="ol-disk">0%</b></span></div>
      </div>
      <div class="hero-side">
        <div class="card id-card rise">
          <div class="id-row">${ic('hardware', 'live')}<div><small>${L('المعالج', 'PROCESSOR')}</small><b>${esc(st.cpu)}</b></div></div>
          <div class="id-row">${ic('apps')}<div><small>${L('النظام', 'SYSTEM')}</small><b>${esc(st.os)}</b></div></div>
          <div class="id-row">${ic('startup')}<div><small>${L('مدة التشغيل', 'UPTIME')}</small><b id="id-up">—</b></div></div>
          <div class="id-row">${ic('bolt')}<div><small>${L('خطة الطاقة', 'POWER PLAN')}</small><b id="id-plan">—</b></div></div>
        </div>
        <div class="card act-card rise">
          <button class="boost-btn" id="b-boost"><span class="bb-ring"></span><span class="bb-core">${ic('bolt', 'live')}</span><span class="bb-t">${L('تسريع فوري', 'BOOST NOW')}</span></button>
          <div class="act-col">
            <p>${L('يحرر الذاكرة ويوقف خوادم Gradle الخاملة بضغطة واحدة.', 'Frees RAM and stops idle Gradle daemons in one tap.')}</p>
            <div class="act-btns">${btn(L('تحليل', 'Analyze'), { icon: 'search', id: 'b-an' })}${btn(L('تحرير الذاكرة', 'Clean RAM'), { icon: 'ram', id: 'b-ram' })}</div>
            <div class="freed" id="freed"></div>
          </div>
        </div>
      </div>
    </div>
    <div class="grid g4 stats">
      ${[['cpu', 'process', 'CPU', '#4fd1a5'], ['ram', 'ram', 'RAM', '#e9b44c'], ['disk', 'storage', L('نشاط القرص', 'DISK I/O'), '#56b6f7'], ['net', 'network', L('الشبكة', 'NETWORK'), '#ea687c']].map(([k, i, n, c]) =>
      `<div class="card stat rise" style="--c:${c}"><div class="stat-h">${ic(i, 'live')}<span>${n}</span></div><div class="stat-n"><b id="sn-${k}">0</b><em id="su-${k}">%</em></div><canvas id="sc-${k}" height="64"></canvas><div class="stat-s" id="ss-${k}">—</div></div>`).join('')}
    </div>
    <div class="grid g2">
      <div class="card rise"><div class="card-h">${ic('warn')}<h3>${L('توصيات ذكية', 'Insights')}</h3></div><div id="recs">${skeleton(3, 46)}</div></div>
      <div class="card rise"><div class="card-h">${ic('storage')}<h3>${L('الأقراص', 'Drives')}</h3></div><div id="drives">${skeleton(3, 46)}</div></div>
    </div>
    <div class="grid g2">
      <div class="card rise"><div class="card-h">${ic('ram')}<h3>${L('أكثر البرامج استهلاكاً للذاكرة', 'Top memory consumers')}</h3></div><div id="tops">${skeleton(4, 34)}</div></div>
      <div class="card rise"><div class="card-h">${ic('health')}<h3>${L('تفاصيل الصحة', 'Health breakdown')}</h3></div><div id="hbd">${skeleton(5, 34)}</div></div>
    </div>`;
    const orb = new Orb($('#orb')); orb.t.cpu = 0;
    const charts = {
      cpu: new Chart($('#sc-cpu'), { color: '#4fd1a5' }), ram: new Chart($('#sc-ram'), { color: '#e9b44c' }),
      disk: new Chart($('#sc-disk'), { color: '#56b6f7' }), net: new Chart($('#sc-net'), { color: '#ea687c', auto: true, max: 200000 }),
    };
    let tick = 0;
    liveSub(l => {
      orb.t.cpu = l.cpu; orb.t.ram = l.ram; orb.t.disk = l.disk;
      $('#ol-cpu').textContent = l.cpu.toFixed(0) + '%'; $('#ol-ram').textContent = l.ram + '%'; $('#ol-disk').textContent = l.disk.toFixed(0) + '%';
      tween($('#sn-cpu'), l.cpu); tween($('#sn-ram'), l.ram); tween($('#sn-disk'), l.disk);
      const nv = (l.dl + l.ul); const [v, u] = fmtRate(nv).split(' ');
      $('#sn-net').textContent = v; $('#su-net').textContent = u;
      $('#ss-cpu').textContent = st.cpu.replace(/\(R\)|\(TM\)|CPU|Processor/g, '').trim();
      $('#ss-ram').textContent = `${fmtSize(l.ram_used)} / ${fmtSize(l.ram_total)}`;
      $('#ss-disk').textContent = fmtRate(l.disk_bps);
      $('#ss-net').textContent = `↓ ${fmtRate(l.dl)}   ↑ ${fmtRate(l.ul)}`;
      $('#id-up').textContent = fmtUp(l.uptime);
      charts.cpu.push(l.cpu); charts.ram.push(l.ram); charts.disk.push(l.disk); charts.net.push(nv);
    });

    const fill = a => {
      if (!alive() || !$('#o-score')) return;
      orb.hc = a.health.color; tween($('#o-score'), a.health.score); $('#o-grade').textContent = a.health.grade; $('#o-grade').style.color = a.health.color;
      $('#id-plan').textContent = a.power_plan || '—';
      const recsEl = $('#recs'), drvEl = $('#drives'), topsEl = $('#tops'), hbdEl = $('#hbd');
      if (!recsEl || !drvEl || !topsEl || !hbdEl) return;
      recsEl.innerHTML = a.recs.length ? a.recs.map(r => `<div class="rec rise" style="--c:${sevColor(r.sev)}"><i></i><p>${esc(r.text)}</p></div>`).join('') : emptyState('shield', L('كل شيء ممتاز — لا توصيات.', 'All clear — no recommendations.'));
      drvEl.innerHTML = a.disks.map(d => `<div class="drive rise"><div class="drive-h"><b>${esc(d.root)}</b><span>${esc(d.label || '')}</span><em>${fmtSize(d.free)} ${L('متاح', 'free')} / ${fmtSize(d.total)}</em></div>${bar(d.percent, d.percent >= 95 ? 'var(--hot)' : d.percent >= 88 ? 'var(--warn)' : 'var(--ac)')}</div>`).join('');
      const mx = Math.max(...a.top.map(p => p.mem), 1);
      topsEl.innerHTML = a.top.slice(0, 7).map(p => `<div class="toprow rise"><span>${esc(p.name)}</span><div>${bar(p.mem / mx * 100, 'var(--ac2)')}</div><em>${fmtSize(p.mem)}</em></div>`).join('');
      hbdEl.innerHTML = a.health.breakdown.map(b => `<div class="hb rise"><div><b>${esc(b.name)}</b><small>${esc(b.note)}</small></div><span>${b.pts}/${b.max}</span>${bar(b.pts / b.max * 100, b.pts / b.max > .7 ? 'var(--ac)' : b.pts / b.max > .45 ? 'var(--warn)' : 'var(--hot)')}</div>`).join('');
      rise(view);
    };
    const analyze = () => safe(api('analyze')).then(a => a && fill(a));
    analyze();
    $('#b-an').onclick = e => busy(e.currentTarget, async () => { $('#o-grade').textContent = L('جارٍ التحليل…', 'analyzing…'); await analyze(); });
    const showFreed = (r, from) => { Sfx(); FX.fromEl(from, { n: 70 }); $('#freed').innerHTML = `<span>${ic('check')}</span><b data-v="0" id="fz">0</b> <em>${L('تم تحريرها', 'freed')}</em>`; tween($('#fz'), r.freed, { fmt: v => fmtSize(v), dur: 1100 }); toast(L('تم تحرير ', 'Freed ') + fmtSize(r.freed), 'ok'); };
    $('#b-ram').onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('ram_clean')); r && showFreed(r, e.currentTarget); });
    $('#b-boost').onclick = e => { const b = e.currentTarget; if (b.classList.contains('busy')) return; b.classList.add('busy'); safe(api('quick_boost')).then(r => { b.classList.remove('busy'); r && showFreed(r, b); }); };
    every(20000, () => { if (!document.hidden) analyze(); });
  }
});
function Sfx() { /* reserved: audio feedback intentionally disabled */ }

/* ---------------------------------------------------------------- Boost Modes */
const MODE_ICON = { max_perf: 'shield', balanced_pro: 'gauge', fast_copy: 'transfer', gaming: 'gamepad', ultra_max: 'rocket2', extreme_turbo: 'flame' };
const MODE_COLOR = { max_perf: '#4fd1a5', balanced_pro: '#56b6f7', fast_copy: '#38bdf8', gaming: '#34d399', ultra_max: '#e9b44c', extreme_turbo: '#ea687c' };
PAGES.push({
  id: 'modes', icon: 'modes', ar: 'أوضاع التسريع', en: 'Boost Profiles', sub_ar: 'حزم متدرجة من الآمن حتى أقصى قوة وكسر سرعة ومراوح 100%', sub_en: 'Tiered boost packs from Safe to Extreme Turbo + 100% Fans',
  async render(view, alive = () => true) {
    view.innerHTML = `<div id="mbanner"></div><div class="grid g2 modes">${skeleton(6, 250)}</div>`;
    const bannerBox = $('#mbanner', view), modesBox = $('.modes', view);
    const draw = async () => {
      const d = await api('modes');
      if (!alive() || !bannerBox || !modesBox || !bannerBox.isConnected) return;
      const act = d.active;
      bannerBox.innerHTML = act ? `<div class="card banner rise"><div class="bn-ic">${ic('shield', 'live')}</div><div><small>${L('الوضع النشط', 'ACTIVE PROFILE')}</small><b>${esc(act.title)}</b><em>${esc(act.activated_at || '')} • ${(act.applied_tweaks || []).length} ${L('تعديل', 'tweaks')}${d.fans_max ? ' • ' + L('المراوح 100%', 'Fans 100%') : ''}</em></div>${btn(L('إلغاء الوضع واستعادة الحالة', 'Revert & restore'), { icon: 'undo', kind: 'danger', id: 'm-rev' })}</div>` : '';
      modesBox.innerHTML = d.modes.map(m => `
        <div class="card mode rise ${act && act.id === m.id ? 'active spin-border' : ''}" style="--c:${MODE_COLOR[m.id] || 'var(--ac)'}" data-id="${m.id}">
          <div class="mode-top"><div class="mode-ic">${ic(MODE_ICON[m.id] || 'bolt', 'live big')}</div><div class="mode-head"><h3>${esc(m.title)}</h3><div class="mode-badges">${m.admin ? badge(L('يحتاج مسؤول', 'ADMIN'), 'warn') : badge(L('بدون مسؤول', 'NO ADMIN'), 'ok')}${m.supports_fans ? badge(L('مراوح 100%', '100% FANS'), 'hot') : ''}${act && act.id === m.id ? badge(L('نشط', 'ACTIVE'), 'ac') : ''}</div></div></div>
          <p class="mode-sub">${esc(m.subtitle)}</p>
          <ul>${m.bullets.map(b => `<li>${esc(b)}</li>`).join('')}</ul>
          ${act && act.id === m.id ? '' : btn(L('تفعيل الوضع', 'Activate'), { icon: 'play', kind: 'primary', cls: 'mode-go' })}
        </div>`).join('');
      rise(view);
      $('#m-rev', view)?.addEventListener('click', e => busy(e.currentTarget, async () => {
        const ok = await confirmBox(L('إلغاء الوضع', 'Revert profile'), L('سيتم إرجاع كل التعديلات والمراوح التي طبّقها هذا الوضع.', 'Every change and fan override made by this profile will be rolled back.'), { icon: 'undo' });
        if (!ok) return; const r = await safe(api('mode_revert')); if (r && alive()) { toast(L('تمت استعادة الحالة السابقة', 'Previous state restored')); S.state.active_mode = null; await draw(); }
      }));
      $$('.mode-go', view).forEach(b => b.onclick = ev => {
        const card = b.closest('.mode'), m = d.modes.find(x => x.id === card.dataset.id);
        if (act) return toast(L('ألغِ الوضع الحالي أولاً', 'Revert the current profile first'), 'warn');
        busy(b, async () => {
          if (m.admin && !S.state.admin) return toast(L('هذا الوضع يحتاج تشغيل التطبيق كمسؤول', 'This profile needs administrator rights'), 'warn');
          let wantFans = true;
          const fansOpt = m.supports_fans ? `<label class="oc-opt" style="margin-top:12px"><span>${ic('fan', 'live')} ${L('تفعيل جميع المراوح بأقصى سرعة (100% Cooling)', 'Max all GPU/cooling fans to 100% (Recommended)')}</span>${sw(true, 'm-fans')}</label>` : '';
          const ok = await modal({
            icon: MODE_ICON[m.id] || 'bolt',
            title: m.title,
            body: `<ul class="m-list">${m.bullets.map(x => `<li>${esc(x)}</li>`).join('')}</ul>${fansOpt}`,
            ok: L('تفعيل', 'Activate'),
            onOk: el => { wantFans = $('#m-fans', el)?.checked ?? true; },
          });
          if (!ok) return;
          const r = await safe(api('mode_activate', { id: m.id, max_fans: wantFans })); if (!r) return;
          FX.fromEl(b, { n: 110, power: 9 });
          toast(`${m.title} ✓  ${L('الذاكرة المحررة', 'RAM freed')}: ${fmtSize(r.ram_freed || 0)}`);
          (r.errors || []).forEach(x => toast(x, 'warn', 7000));
          S.state.active_mode = r;
          if (alive()) await draw();
        });
      });
    };
    await draw();
  }
});

/* ---------------------------------------------------------------- Tweaks */
const TW_CAT = [{ id: 'performance', icon: 'tweaks', ar: 'الأداء', en: 'Performance' }, { id: 'privacy', icon: 'lock', ar: 'الخصوصية', en: 'Privacy' }, { id: 'services', icon: 'wrench', ar: 'الخدمات', en: 'Services' }];
const LV = { safe: ['آمن', 'Safe', 'ok'], advanced: ['متقدم', 'Advanced', 'warn'], extreme: ['احترافي', 'Pro', 'hot'] };
PAGES.push({
  id: 'tweaks', icon: 'tweaks', ar: 'التعديلات', en: 'Tweaks', sub_ar: 'تعديلات النظام — كل تعديل قابل للتراجع', sub_en: 'System tweaks — every change is reversible',
  async render(view, alive = () => true) {
    let cat = sessionStorage.getItem('pcb.twcat') || 'performance', q = '';
    view.innerHTML = `${tabsBar(TW_CAT.map(c => ({ id: c.id, icon: c.icon, label: L(c.ar, c.en) })), cat)}
      <div class="toolbar rise"><div class="search">${ic('search')}<input id="tw-q" placeholder="${L('ابحث في التعديلات…', 'Search tweaks…')}"></div><span class="grow"></span>
      <span class="muted" id="tw-count"></span>${btn(L('تطبيق المستحسن', 'Apply recommended'), { icon: 'check', kind: 'primary', id: 'tw-rec' })}</div><div id="tw-list" class="tw-list">${skeleton(6, 84)}</div>`;
    const listBox = $('#tw-list', view);
    let items = [];
    const paint = () => {
      if (!alive() || !listBox || !listBox.isConnected) return;
      const f = items.filter(t => !q || (t.title + t.desc).toLowerCase().includes(q));
      const cntEl = $('#tw-count', view);
      if (cntEl) cntEl.textContent = `${items.filter(t => t.applied).length}/${items.length} ${L('مفعّل', 'on')}`;
      let out = '';
      for (const lv of ['safe', 'advanced', 'extreme']) {
        const g = f.filter(t => t.level === lv); if (!g.length) continue;
        out += `<div class="lv-h ${LV[lv][2]}"><i></i>${L(LV[lv][0], LV[lv][1])}<small>${L(lv === 'safe' ? 'مستحسن لمعظم المستخدمين' : lv === 'advanced' ? 'اقرأ التحذير قبل التفعيل' : 'أقصى أداء وزمن استجابة', lv === 'safe' ? 'Recommended for most users' : lv === 'advanced' ? 'Read the warning first' : 'Maximum performance & latency')}</small></div>`;
        out += g.map(t => `<div class="card tw rise ${t.applied ? 'on' : ''} ${t.applicable ? '' : 'na'}" data-id="${t.id}">
          <div class="tw-main"><h4>${esc(t.title)}</h4><p>${esc(t.desc)}</p>
          <div class="tw-meta">${t.recommended ? badge(L('مستحسن', 'RECOMMENDED'), 'ac') : ''}${t.admin ? badge(L('مسؤول', 'ADMIN'), 'warn') : ''}${t.restart ? badge('↻ ' + esc(t.restart)) : ''}${!t.applicable ? badge(L('غير متاح على جهازك', 'N/A on this PC')) : ''}</div>
          ${t.warning ? `<div class="tw-warn">${ic('warn')}<span>${esc(t.warning)}</span></div>` : ''}</div>
          <div class="tw-sw">${sw(t.applied)}<small>${t.applied && !t.can_undo ? L('بلا سجل تراجع', 'no undo log') : ''}</small></div></div>`).join('');
      }
      listBox.innerHTML = out || emptyState('search', L('لا نتائج', 'No results')); rise(view);
      $$('.tw', view).forEach(card => {
        const t = items.find(x => x.id === card.dataset.id), inp = $('input', card);
        if (!t.applicable) { inp.disabled = true; return; }
        if (t.applied && !t.can_undo) inp.disabled = true;
        inp.onchange = async () => {
          const want = inp.checked; inp.disabled = true;
          try {
            if (want) {
              if (t.level !== 'safe' || t.warning) { const ok = await confirmBox(t.title, `<p>${esc(t.desc)}</p>${t.warning ? `<p class="m-warn">${esc(t.warning)}</p>` : ''}`, { danger: !!t.warning, ok: L('تفعيل', 'Enable') }); if (!ok) { inp.checked = false; return; } }
              const r = await api('tweaks_apply', { ids: [t.id] });
              if (r.errors.length) { inp.checked = false; toast(r.errors[0].error, 'err', 7000); } else { t.applied = true; t.can_undo = true; card.classList.add('on'); FX.fromEl(inp.parentElement, { n: 22, power: 4 }); toast(t.title + ' ✓' + (t.restart ? '  (' + t.restart + ')' : '')); }
            } else {
              const r = await api('tweaks_undo', { ids: [t.id] });
              if (r.errors.length) { inp.checked = true; toast(r.errors[0].error, 'err', 7000); } else { t.applied = false; card.classList.remove('on'); toast(t.title + ' ↩'); }
            }
          } catch (e) { inp.checked = !want; toast(e.message, 'err', 7000); }
          finally { inp.disabled = false; $('#tw-count').textContent = `${items.filter(x => x.applied).length}/${items.length} ${L('مفعّل', 'on')}`; }
        };
      });
    };
    const load = async () => { if (!alive() || !listBox.isConnected) return; listBox.innerHTML = skeleton(6, 84); items = await safe(api('tweaks', { cat })) || []; paint(); };
    bindTabs(view, id => { cat = id; sessionStorage.setItem('pcb.twcat', id); q = ''; $('#tw-q').value = ''; load(); });
    $('#tw-q').oninput = e => { q = e.target.value.trim().toLowerCase(); paint(); };
    $('#tw-rec').onclick = e => busy(e.currentTarget, async () => {
      const ids = items.filter(t => t.recommended && t.applicable && !t.applied && t.level !== 'extreme' && !t.warning).map(t => t.id);
      if (!ids.length) return toast(L('كل التعديلات المستحسنة مطبّقة', 'All recommended tweaks are already on'), 'info');
      if (!await confirmBox(L('تطبيق المستحسن', 'Apply recommended'), `${ids.length} ${L('تعديلاً آمناً سيُطبَّق مع نسخ احتياطي كامل.', 'safe tweaks will be applied with full backup.')}`, { icon: 'check' })) return;
      const r = await safe(api('tweaks_apply', { ids, restore_point: true })); if (!r) return;
      FX.fromEl(e.currentTarget, { n: 80 }); toast(`${r.done.length} ✓`); r.errors.forEach(x => toast(`${x.title}: ${x.error}`, 'warn', 7000)); load();
    });
    await load();
  }
});

/* ---------------------------------------------------------------- Hardware & Overclock */
PAGES.push({
  id: 'hardware', icon: 'hardware', ar: 'العتاد وكسر السرعة', en: 'Hardware & OC', sub_ar: 'المعالج والرامات وكرت الشاشة — مراقبة وتعزيز', sub_en: 'CPU, RAM & GPU — monitor and boost',
  async render(view, alive = () => true) {
    view.innerHTML = `<div class="grid g3 hw">${skeleton(3, 250)}</div><div class="grid g2 hw-pro" style="margin-top:12px"></div><div class="card oc rise" style="margin-top:12px">${skeleton(1, 220)}</div>`;
    const hwBox = $('.hw', view), proBox = $('.hw-pro', view), ocBox = $('.oc', view);
    const d = await api('hardware');
    if (!alive() || !hwBox || !ocBox || !hwBox.isConnected) return;
    const cpu = d.cpu || {}, caps = d.caps || { cpu: {}, gpu: {}, ram: {}, fans: {} }, g0 = (d.gpus || [])[0] || {};
    const cInfo = caps.cpu || {}, gInfo = caps.gpu || {}, rInfo = caps.ram || {}, fInfo = caps.fans || {};
    const fanRangeStr = () => {
      const c0 = (fInfo.coolers || [])[0];
      return c0 && c0.rpm_max ? ` (${c0.rpm_min || 0}–${c0.rpm_max} RPM)` : '';
    };
    hwBox.innerHTML = `
      <div class="card dev rise" style="--c:#4fd1a5"><div class="dev-ic">${ic('hardware', 'live big')}</div><h3>${L('المعالج', 'CPU')}</h3><b class="dev-n">${esc(cpu.cpu_name || cInfo.name || '—')}</b>
        <div class="kv"><span>${L('الأنوية', 'Cores')}</span><b>${cpu.cores || '—'} / ${cpu.threads || '—'}</b></div>
        <div class="kv"><span>${L('أقصى تردد', 'Max clock')}</span><b>${cpu.max_mhz || '—'} MHz</b></div>
        <div class="kv"><span>${L('اللوحة الأم', 'Board')}</span><b>${esc(cpu.board || '—')}</b></div>
        <div class="kv"><span>BIOS</span><b>${esc(cpu.bios || '—')}</b></div>
        <div class="kv"><span>${L('فتح المعامل', 'Unlocked')}</span><b>${cInfo.unlocked ? badge(L('نعم', 'YES'), 'ok') : badge(L('مقفول مصنعياً', 'LOCKED'), 'warn')}</b></div></div>
      <div class="card dev rise" style="--c:#ea687c"><div class="dev-ic">${ic('gpu', 'live big')}</div><h3>${L('كرت الشاشة', 'GPU')}</h3><b class="dev-n">${esc(g0.name || gInfo.name || '—')}</b>
        <div class="rings">${ringSVG('rg-t', '#e9b44c')}${ringSVG('rg-l', '#4fd1a5')}${ringSVG('rg-v', '#56b6f7')}${ringSVG('rg-p', '#ea687c')}</div>
        <div class="kv"><span>${L('التردد', 'Clock')}</span><b id="gp-clk">—</b></div><div class="kv"><span>${L('المروحة', 'Fan')}</span><b id="gp-fan">—</b></div>
        <div class="kv"><span>${L('التعريف', 'Driver')}</span><b>${esc(g0.driver || '—')}</b></div></div>
      <div class="card dev rise" style="--c:#56b6f7"><div class="dev-ic">${ic('ram', 'live big')}</div><h3>${L('الذاكرة', 'RAM')}</h3><b class="dev-n">${rInfo.total_gb || '—'} GB • ${rInfo.speed_mhz || '—'} MHz</b>
        ${(d.ram || []).map(m => `<div class="ram-mod" title="${esc(m.xmp_note || '')}"><div><b>${esc(m.slot)}</b><small>${esc(m.maker)} ${esc(m.part)}</small></div><span>${fmtSize(m.capacity)} ${esc(m.ddr)}</span><em class="${m.xmp_ok ? 'ok' : 'warn'}">${m.clock_mhz} MHz</em></div>`).join('')}
        <div class="kv"><span>XMP / EXPO</span><b>${rInfo.xmp_active ? badge(L('مفعّل', 'ACTIVE'), 'ok') : badge(L('غير مفعّل', 'OFF'), 'warn')}</b></div></div>`;
    const paintG = g => {
      if (!g || !alive() || !hwBox.isConnected) return;
      const set = (id, v, max, txt, u) => setRing(id, v / max * 100, txt, u);
      set('rg-t', g.temp_c || 0, 100, g.temp_c ?? '—', '°C'); set('rg-l', g.load_pct || 0, 100, g.load_pct ?? '—', '%');
      set('rg-v', g.vram_used_mb || 0, g.vram_total_mb || 1, g.vram_used_mb ? (g.vram_used_mb / 1024).toFixed(1) : '—', 'GB');
      set('rg-p', g.power_w || 0, gInfo.max_w || 250, g.power_w ? Math.round(g.power_w) : '—', 'W');
      const clkEl = $('#gp-clk', view), fanEl = $('#gp-fan', view);
      if (clkEl) clkEl.textContent = g.clock_mhz ? g.clock_mhz + ' MHz' : '—';
      if (fanEl) fanEl.textContent = g.fan_pct != null ? `${g.fan_pct}%${fanRangeStr()}` : '—';
      const fan = $('.ic-gpu .fan', view); if (fan) fan.style.animationDuration = (g.fan_pct ? clamp(2.2 - g.fan_pct / 55, .25, 2.2) : 1.6) + 's';
    };
    setTimeout(() => paintG(g0), 80);
    every(2000, async () => { if (!alive()) return; const g = await safe(api('gpu_live'), true); if (g && alive()) paintG(g[0]); });

    /* v1.1.0: Fan Curve, Power Limit, CPU Thermal Profiles & NVMe Health */
    const fc = d.fan_curve || { preset: 'auto' }, cpuProf = d.cpu_profile || 'balanced', disks = d.disks || [];
    const plMin = gInfo.default_w ? Math.max(50, Math.round(gInfo.default_w * 0.6)) : 50;
    const plMax = Math.round(gInfo.max_w || gInfo.default_w || 250);
    const plCur = Math.round(gInfo.current_w || gInfo.default_w || plMax);
    proBox.innerHTML = `
      <div class="card rise">
        <div class="card-h">${ic('fan', 'live')}<h3>${L('منحنى المراوح وحد طاقة الكرت (v1.1)', 'GPU Fan Curve & Power Limit')}</h3><span class="grow"></span>${badge(L('أمان حراري 85°C', 'Failsafe 85°C'), 'ok')}</div>
        <div class="kv"><span>${L('وضع المراوح (NVAPI)', 'Fan Curve Preset')}</span><div class="act-btns">
          ${[['auto', L('تلقائي', 'Auto')], ['silent', L('صامت', 'Silent')], ['balanced', L('متوازن', 'Balanced')], ['aggressive', L('هجومي', 'Aggressive')], ['max', '100%']].map(([k, lb]) =>
            `<button class="btn ${fc.preset === k ? 'primary' : 'ghost'} sm fc-btn" data-p="${k}">${lb}</button>`).join('')}
        </div></div>
        ${gInfo.vendor === 'NVIDIA' && gInfo.default_w ? `
        <div class="kv" style="margin-top:8px"><span>${L('حد الطاقة (Power Limit)', 'GPU Power Limit')}</span>
          <div class="act-btns" style="flex:1;justify-content:flex-end">
            <input id="pl-rng" type="range" min="${plMin}" max="${plMax}" value="${plCur}" style="width:130px">
            <b class="mono" id="pl-val">${plCur} W</b>
            ${btn(L('تطبيق', 'Apply'), { kind: 'primary', id: 'pl-set', cls: 'sm' })}
            ${btn(L('افتراضي', 'Reset'), { id: 'pl-rst', cls: 'sm' })}
          </div>
        </div>` : `<p class="muted" style="margin-top:8px">${L('التحكم بحد الطاقة متاح لبطاقات NVIDIA فقط.', 'Power Limit slider is available on NVIDIA GPUs.')}</p>`}
      </div>
      <div class="card rise">
        <div class="card-h">${ic('hardware', 'live')}<h3>${L('أوضاع المعالج وصحة NVMe / SSD', 'CPU Thermal Profiles & NVMe Health')}</h3></div>
        <div class="kv"><span>${L('وضع المعالج والتبريد', 'CPU Thermal Profile')}</span><div class="act-btns">
          ${[['silent', L('صامت', 'Silent')], ['balanced', L('متوازن', 'Balanced')], ['performance', L('أداء عالٍ', 'Performance')], ['max_cooling', L('تبريد أقصى', 'Max Cooling')]].map(([k, lb]) =>
            `<button class="btn ${cpuProf === k ? 'primary' : 'ghost'} sm cp-btn" data-p="${k}">${lb}</button>`).join('')}
        </div></div>
        <div style="margin-top:8px;display:flex;flex-direction:column;gap:5px">
          ${disks.length ? disks.slice(0, 4).map(dk => `<div class="ram-mod"><div><b>${esc(dk.name)}</b><small>${esc(dk.media || 'Disk')} • ${esc(dk.bus || '—')}</small></div>
            <span>${dk.temp != null ? dk.temp + '°C' : '—'}${dk.wear != null ? ' • ' + L('تآكل', 'Wear') + ' ' + dk.wear + '%' : ''}</span>
            <em class="${(dk.health || '').toLowerCase() === 'healthy' ? 'ok' : 'warn'}">${esc(dk.health || '—')}</em></div>`).join('')
            : `<p class="muted">${L('لا توجد قراءات أقراص متاحة.', 'No physical drive sensors available.')}</p>`}
        </div>
      </div>`;
    $$('.fc-btn', proBox).forEach(b => b.onclick = () => busy(b, async () => {
      if (!S.state.admin) return toast(L('يحتاج تشغيل التطبيق كمسؤول', 'Administrator rights required'), 'warn');
      const r = await safe(api('fan_curve', { preset: b.dataset.p }));
      if (r && alive()) { toast(`${L('منحنى المراوح:', 'Fan Curve:')} ${b.textContent} ✓`); rerender(); }
    }));
    $('#pl-rng', proBox)?.addEventListener('input', e => { const v = $('#pl-val', proBox); if (v) v.textContent = e.target.value + ' W'; });
    $('#pl-set', proBox)?.addEventListener('click', e => busy(e.currentTarget, async () => {
      const r = await safe(api('gpu_power', { watts: Number($('#pl-rng', proBox).value) }));
      if (r) toast(`${L('حد طاقة GPU:', 'GPU Power Limit:')} ${r.watts} W ✓`);
    }));
    $('#pl-rst', proBox)?.addEventListener('click', e => busy(e.currentTarget, async () => {
      const r = await safe(api('gpu_power', { watts: null }));
      if (r) { toast(`${L('تمت استعادة حد الطاقة الافتراضي:', 'Default Power Limit restored:')} ${r.watts} W ✓`); rerender(); }
    }));
    $$('.cp-btn', proBox).forEach(b => b.onclick = () => busy(b, async () => {
      if (!S.state.admin) return toast(L('يحتاج تشغيل التطبيق كمسؤول', 'Administrator rights required'), 'warn');
      const r = await safe(api('cpu_profile', { profile: b.dataset.p }));
      if (r && alive()) { toast(`${L('وضع المعالج:', 'CPU Profile:')} ${b.textContent} ✓`); rerender(); }
    }));

    /* overclock & cooling card */
    const act = d.oc, fansOn = !!d.fans_max;
    const opt = (id, label, on, hint = '') => `<label class="oc-opt"><span>${label}${hint ? `<small>${hint}</small>` : ''}</span>${sw(on, id)}</label>`;
    ocBox.innerHTML = `<div class="card-h">${ic('bolt', 'live')}<h3>${L('محرك كسر السرعة والتبريد الأقصى', 'Extreme Overclock & Max Cooling Engine')}</h3>
        ${act ? badge(L('نشط', 'ENGAGED'), 'ac') : ''}${fansOn ? badge(L('المراوح 100%', 'FANS 100%'), 'hot') : ''}
        <span class="grow"></span>
        ${btn(fansOn ? L('إرجاع المراوح تلقائي', 'Restore Auto Fans') : L('تشغيل المراوح 100% فوراً', 'Max All Fans 100%'), { icon: 'fan', kind: fansOn ? 'danger' : 'ghost', id: 'oc-fans', cls: 'sm' })}
      </div>
      <div class="oc-grid"><div class="oc-opts">
        ${opt('o-cpu', L('المعالج: Turbo Aggressive + EPP=0 + فك الأنوية P+E', 'CPU: Aggressive Turbo + EPP=0 + unpark P/E cores'), true)}
        ${opt('o-idle', L('المعالج (احترافي): منع الخمول + أولوية IRQ8 وتثبيت التردد', 'CPU (Pro): C-States Off + IRQ8 + lock clocks'), false, L('أعلى ثبات وتردد', 'Max sustained frequency'))}
        ${opt('o-ram', L('الرامات والتخزين: NoPaging + IoPageLockLimit + NTFS + NVMe + TCP Pro', 'RAM & I/O: NoPaging + IoPageLockLimit + NTFS + NVMe + TCP Pro'), true)}
        ${opt('o-gpu', L('الكرت: MSI High + HAGS + ASPM Off + MMCSS Max + TDR 10s + الطاقة', 'GPU: MSI High + HAGS + ASPM Off + MMCSS Max + TDR 10s + Power'), true)}
        ${opt('o-lock', L('الكرت (NVIDIA Pro): تثبيت بوست النواة والذاكرة عند القمة', 'GPU (NVIDIA Pro): lock core & memory boost clocks'), false, gInfo.can_lock_clocks ? `${gInfo.max_core_mhz} / ${gInfo.max_mem_mhz} MHz` : L('غير متاح', 'unavailable'))}
        ${opt('o-fans', L('التبريد الأقصى (100% Fans): رفع مراوح الكرت 100% + تبريد نشط للنظام', 'Max Cooling: 100% GPU Fans + Active System Cooling'), fansOn, fInfo.supported ? `${fInfo.count} ${L('مروحة جاهزة', 'fans ready')}` : L('تبريد النظام فقط', 'System cooling policy'))}
        ${opt('o-timer', L('مؤقت النواة الدقيق: 0.5ms استجابة فورية (Kernel Timer)', 'Precision Kernel Timer: 0.5ms ultra-low frame jitter'), !!d.timer_05ms)}
      </div><div class="oc-side">
        <div class="note">${ic('hardware')}<p>${esc(cInfo.note || '')}</p></div>
        <div class="note">${ic('gpu')}<p>${esc(gInfo.note || '')}</p></div>
        <div class="note">${ic('fan')}<p>${esc(fInfo.note || '')}</p></div>
        <div class="note">${ic('ram')}<p>${esc(rInfo.note || '')}</p></div>
        ${act ? `<div class="oc-done">${(act.actions || []).map(a => `<div>${ic('check')}<span>${esc(a)}</span></div>`).join('')}</div>` : ''}
        <div class="act-btns" style="margin-top:6px">
          ${act ? btn(L('إيقاف التعزيز واستعادة الإعدادات', 'Disengage & restore'), { icon: 'undo', kind: 'danger', id: 'oc-go' })
            : `${btn(L('تفعيل المحدد', 'Engage selected'), { icon: 'bolt', kind: 'primary', id: 'oc-go' })}
               ${btn(L('🔥 أقصى قوة + تبريد 100%', '🔥 Max Power + 100% Fans'), { icon: 'flame', kind: 'danger', id: 'oc-maxall' })}`}
        </div>
      </div></div>`;
    if (act) $$('.oc-opt input', ocBox).forEach(i => i.disabled = true);
    $('#oc-fans', ocBox)?.addEventListener('click', e => busy(e.currentTarget, async () => {
      if (!S.state.admin) return toast(L('يحتاج تشغيل التطبيق كمسؤول', 'Administrator rights required'), 'warn');
      const r = await safe(api('fans_max', { enable: !fansOn, level: 100 }));
      if (r) {
        FX.fromEl(e.currentTarget, { n: fansOn ? 25 : 85 });
        toast(fansOn ? L('تمت استعادة التحكم التلقائي بالمراوح', 'Fans restored to Auto') : L('تم تشغيل جميع المراوح بأقصى سرعة 100% ❄️', 'All GPU fans running at 100% ❄️'));
        if (alive()) rerender();
      }
    }));
    const runOcApply = async (btnEl, o) => {
      if (!S.state.admin) return toast(L('يحتاج تشغيل التطبيق كمسؤول', 'Administrator rights required'), 'warn');
      if (!Object.values(o).some(Boolean)) return toast(L('اختر خياراً واحداً على الأقل', 'Pick at least one option'), 'warn');
      if (!await confirmBox(L('تفعيل التعزيز الاحترافي', 'Engage Extreme Boost'), L('سيتم تطبيق التعديلات المحددة وكسر الاستجابة، ويمكن إلغاؤها واستعادة الوضع الأصلي بالكامل لاحقاً.', 'Selected boosts & cooling overrides will be applied and can be fully reverted anytime.'), { icon: 'bolt' })) return;
      const r = await safe(api('oc_apply', o));
      if (r) { FX.fromEl(btnEl, { n: 120, power: 10 }); toast(L('تم إطلاق أقصى قوة للعتاد ✓', 'Extreme hardware boost engaged ✓')); rerender(); }
    };
    const goBtn = $('#oc-go', ocBox);
    if (goBtn) goBtn.onclick = e => busy(e.currentTarget, async () => {
      if (!S.state.admin) return toast(L('يحتاج تشغيل التطبيق كمسؤول', 'Administrator rights required'), 'warn');
      if (act) { const r = await safe(api('oc_revert')); if (r) { toast(L('تمت استعادة الإعدادات الأصلية والمراوح', 'Original settings & fans restored')); rerender(); } return; }
      const o = {
        cpu_turbo: $('#o-cpu', ocBox).checked, cpu_no_idle: $('#o-idle', ocBox).checked,
        ram_tuning: $('#o-ram', ocBox).checked, gpu_tuning: $('#o-gpu', ocBox).checked,
        gpu_lock_clocks: $('#o-lock', ocBox).checked, max_fans: $('#o-fans', ocBox).checked,
        timer_05ms: $('#o-timer', ocBox).checked,
      };
      await runOcApply(e.currentTarget, o);
    });
    $('#oc-maxall', ocBox)?.addEventListener('click', e => busy(e.currentTarget, async () => {
      ['o-cpu', 'o-idle', 'o-ram', 'o-gpu', 'o-fans', 'o-timer'].forEach(id => { const el = $('#' + id, ocBox); if (el) el.checked = true; });
      const lockEl = $('#o-lock', ocBox); if (lockEl && gInfo.can_lock_clocks) lockEl.checked = true;
      await runOcApply(e.currentTarget, {
        cpu_turbo: true, cpu_no_idle: true, ram_tuning: true, gpu_tuning: true,
        gpu_lock_clocks: !!gInfo.can_lock_clocks, max_fans: true, timer_05ms: true,
      });
    }));
  }
});
