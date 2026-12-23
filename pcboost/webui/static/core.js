'use strict';
/* PC Boost 1.0 — core runtime: api, i18n, router, components */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const sleep = ms => new Promise(r => setTimeout(r, ms));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
function html(str) { const t = document.createElement('template'); t.innerHTML = str.trim(); return t.content.firstElementChild; }

const S = { state: null, live: null, lang: 'en', theme: 'dark', page: null, target: null, nav: 0, cleanups: [], subs: new Set(), busy: 0, lowMotion: false };
const PAGES = [];
const L = (ar, en, fr) => (S.lang === 'ar' ? ar : S.lang === 'fr' ? (fr || (typeof FR_UI !== 'undefined' && FR_UI[en]) || en) : en);

/* ---------------------------------------------------------------- formatting */
function fmtSize(n) {
  n = Number(n) || 0; const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0;
  while (Math.abs(n) >= 1024 && i < 4) { n /= 1024; i++; }
  return (i < 2 ? n.toFixed(0) : n.toFixed(1)) + ' ' + u[i];
}
const fmtRate = b => fmtSize(b) + '/s';
function fmtUp(s) {
  s = Math.floor(s || 0); const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
  return d ? `${d}${L('ي', 'd')} ${h}${L('س', 'h')}` : `${h}${L('س', 'h')} ${m}${L('د', 'm')}`;
}
const sevColor = s => ({ high: 'var(--hot)', med: 'var(--warn)', low: 'var(--ac2)', ok: 'var(--ac)' }[s] || 'var(--ac2)');

/* ---------------------------------------------------------------- api */
async function api(name, args = {}, opt = {}) {
  let r;
  try {
    r = await fetch('/api/call/' + name, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-PCB': '1' }, body: JSON.stringify(args) });
  } catch (e) { throw new Error(L('انقطع الاتصال بمحرك التطبيق', 'Lost connection to the app engine')); }
  let j = await r.json();
  while (j.job || j.pending) {
    await sleep(420);
    const jid = j.job || opt._jid; opt._jid = jid;
    const pr = await fetch('/api/job/' + jid); j = await pr.json();
  }
  if (!j.ok) throw new Error(j.error || 'Error');
  return j.data;
}
/* wrapper: show error toast, return undefined on failure */
async function safe(p, quiet = false) {
  try { return await p; } catch (e) { if (!quiet) toast(e.message, 'err', 6500); return undefined; }
}

/* ---------------------------------------------------------------- motion helpers */
function tween(el, to, { dur = 900, dec = 0, fmt = null } = {}) {
  if (!el) return;
  to = Number(to) || 0;
  const from = Number(el.dataset.v ?? 0); el.dataset.v = to;
  if (S.lowMotion || from === to) { el.textContent = fmt ? fmt(to) : to.toFixed(dec); return; }
  const t0 = performance.now(); el._tw = t0;
  const step = now => {
    if (el._tw !== t0) return;
    const p = clamp((now - t0) / dur, 0, 1), e = 1 - Math.pow(1 - p, 3), v = lerp(from, to, e);
    el.textContent = fmt ? fmt(v) : v.toFixed(dec);
    if (p < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}
function rise(root = $('#view')) {
  $$('.rise:not(.risen)', root).forEach((e, i) => { e.style.setProperty('--i', Math.min(i, 14)); e.classList.add('risen'); });
}
function every(ms, fn) { const id = setInterval(fn, ms); S.cleanups.push(() => clearInterval(id)); return id; }
function onLeave(fn) { S.cleanups.push(fn); }
function runCleanups() { S.cleanups.splice(0).forEach(f => { try { f(); } catch (e) { } }); S.subs.clear(); }
function liveSub(fn) { S.subs.add(fn); if (S.live) fn(S.live); onLeave(() => S.subs.delete(fn)); }

/* ---------------------------------------------------------------- toasts / modal */
function toast(msg, kind = 'ok', ms = 3800) {
  const icon = { ok: 'check', warn: 'warn', err: 'x', info: 'bolt' }[kind] || 'bolt';
  const t = html(`<div class="toast ${kind}"><span class="ti">${ic(icon)}</span><span class="tm">${esc(msg)}</span></div>`);
  const root = $('#toasts'); root.appendChild(t);
  requestAnimationFrame(() => t.classList.add('show'));
  const kill = () => { t.classList.remove('show'); setTimeout(() => t.remove(), 400); };
  setTimeout(kill, ms); t.onclick = kill;
}
function modal({ title, body = '', ok, cancel, danger = false, icon = 'bolt', wide = false, onOk = null }) {
  return new Promise(res => {
    const m = html(`<div class="scrim"><div class="modal ${danger ? 'danger' : ''} ${wide ? 'wide' : ''}" role="dialog">
      <div class="m-ic">${ic(danger ? 'warn' : icon)}</div><h3>${esc(title)}</h3><div class="m-body">${body}</div>
      <div class="m-act">${cancel === false ? '' : `<button class="btn ghost" data-r="0">${esc(cancel || L('إلغاء', 'Cancel'))}</button>`}
      <button class="btn ${danger ? 'danger' : 'primary'}" data-r="1">${esc(ok || L('تأكيد', 'Confirm'))}</button></div></div></div>`);
    const done = v => { if (v && typeof onOk === 'function') { try { onOk(m); } catch (e) { } } m.classList.remove('show'); setTimeout(() => m.remove(), 280); document.removeEventListener('keydown', key); res(v); };
    const key = e => { if (e.key === 'Escape') done(false); };
    document.addEventListener('keydown', key);
    m.onclick = e => { if (e.target === m) done(false); };
    $$('[data-r]', m).forEach(b => b.onclick = () => done(b.dataset.r === '1'));
    $('#modal-root').appendChild(m); requestAnimationFrame(() => m.classList.add('show'));
    setTimeout(() => $('[data-r="1"]', m)?.focus(), 60);
  });
}
const confirmBox = (title, body, opt = {}) => modal({ title, body, ...opt });

async function busy(btn, fn) {
  if (btn.classList.contains('busy')) return;
  btn.classList.add('busy'); btn.disabled = true;
  try { return await fn(); } finally { btn.classList.remove('busy'); btn.disabled = false; }
}

/* ---------------------------------------------------------------- small components */
const btn = (label, { icon = '', kind = 'ghost', id = '', cls = '' } = {}) =>
  `<button class="btn ${kind} ${cls}" ${id ? `id="${id}"` : ''}>${icon ? ic(icon) : ''}<span>${label}</span></button>`;
const badge = (txt, kind = '') => `<span class="chip ${kind}">${txt}</span>`;
const sw = (on = false, id = '') => `<label class="sw"><input type="checkbox" ${id ? `id="${id}"` : ''} ${on ? 'checked' : ''}><i></i></label>`;
function sectionTitle(icon, text, extra = '') { return `<div class="sec rise"><span class="sec-ic">${ic(icon)}</span><h2>${text}</h2>${extra}</div>`; }
function skeleton(n = 4, h = 74) { return Array.from({ length: n }, () => `<div class="skel" style="height:${h}px"></div>`).join(''); }
function emptyState(icon, text) { return `<div class="empty rise">${ic(icon)}<p>${text}</p></div>`; }
function bar(pct, color = 'var(--ac)') { return `<div class="bar"><i style="width:${clamp(pct, 0, 100)}%;--c:${color}"></i></div>`; }
function tabsBar(items, cur) { return `<div class="tabs rise">${items.map(t => `<button class="tab ${t.id === cur ? 'on' : ''}" data-tab="${t.id}">${t.icon ? ic(t.icon) : ''}<span>${t.label}</span></button>`).join('')}<i class="tab-ink"></i></div>`; }
function bindTabs(root, onChange) {
  const bar = $('.tabs', root); if (!bar) return;
  const ink = $('.tab-ink', bar);
  const place = () => {
    const on = $('.tab.on', bar);
    if (on && ink) {
      ink.style.width = on.offsetWidth + 'px';
      ink.style.transform = `translateX(${on.offsetLeft}px)`;
    }
  };
  place(); requestAnimationFrame(place); setTimeout(place, 120);
  const ro = new ResizeObserver(place); ro.observe(bar); onLeave(() => ro.disconnect());
  $$('.tab', bar).forEach(b => b.onclick = () => { $$('.tab', bar).forEach(x => x.classList.toggle('on', x === b)); place(); onChange(b.dataset.tab); });
}

/* ---------------------------------------------------------------- live chart (canvas) */
class Chart {
  constructor(canvas, { color = '#4fd1a5', n = 54, max = 100, auto = false, fmt = v => v.toFixed(0) } = {}) {
    this.c = canvas; this.x = canvas.getContext('2d'); this.color = color; this.n = n; this.max = max; this.auto = auto; this.fmt = fmt;
    this.d = Array(n).fill(0); this.t0 = performance.now(); this.step = 1200;
    this.ro = new ResizeObserver(() => this.size()); this.ro.observe(canvas); this.size();
    this._f = () => this.draw(); TICK.add(this._f);
    onLeave(() => this.destroy());
  }
  size() { const r = this.c.getBoundingClientRect(), d = Math.min(devicePixelRatio || 1, 2); this.w = r.width; this.h = r.height; this.c.width = r.width * d; this.c.height = r.height * d; this.x.setTransform(d, 0, 0, d, 0, 0); }
  push(v) { this.d.push(Number(v) || 0); if (this.d.length > this.n) this.d.shift(); this.t0 = performance.now(); }
  destroy() { TICK.delete(this._f); this.ro.disconnect(); }
  draw() {
    const { x, w, h } = this; if (!w || !h) return;
    x.clearRect(0, 0, w, h);
    const mx = this.auto ? Math.max(this.max, ...this.d) * 1.15 || 1 : this.max;
    const p = clamp((performance.now() - this.t0) / this.step, 0, 1), sx = (w - 6) / (this.n - 2);
    x.strokeStyle = 'rgba(255,255,255,.06)'; x.lineWidth = 1; x.setLineDash([2, 5]);
    for (let i = 1; i < 4; i++) { const y = h * i / 4; x.beginPath(); x.moveTo(0, y); x.lineTo(w, y); x.stroke(); }
    x.setLineDash([]);
    const pts = this.d.map((v, i) => [(i - 1 + p) * sx, h - 6 - (h - 14) * clamp(v / mx, 0, 1)]);
    x.beginPath(); x.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1]; x.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); }
    const l = pts[pts.length - 1]; x.lineTo(l[0], l[1]);
    const g = x.createLinearGradient(0, 0, 0, h); g.addColorStop(0, this.color + '66'); g.addColorStop(1, this.color + '00');
    x.save(); x.lineTo(l[0], h); x.lineTo(pts[0][0], h); x.closePath(); x.fillStyle = g; x.fill(); x.restore();
    x.beginPath(); x.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1]; x.quadraticCurveTo(a[0], a[1], (a[0] + b[0]) / 2, (a[1] + b[1]) / 2); }
    x.lineTo(l[0], l[1]); x.strokeStyle = this.color; x.lineWidth = 2; x.shadowColor = this.color; x.shadowBlur = 10; x.stroke(); x.shadowBlur = 0;
    const pulse = 3.4 + Math.sin(performance.now() / 260) * 1.2;
    x.beginPath(); x.arc(l[0], l[1], pulse + 3, 0, 7); x.fillStyle = this.color + '33'; x.fill();
    x.beginPath(); x.arc(l[0], l[1], 3, 0, 7); x.fillStyle = this.color; x.fill();
  }
}

/* shared animation ticker (pauses when the window is hidden) */
const TICK = new Set();
(function loop(t = performance.now()) { if (!document.hidden) TICK.forEach(f => f(t)); requestAnimationFrame(loop); })();

/* ---------------------------------------------------------------- spotlight + ripple */
document.addEventListener('pointermove', e => {
  const c = e.target.closest?.('.card, .dock-i, .mode');
  if (c) { const r = c.getBoundingClientRect(); c.style.setProperty('--mx', (e.clientX - r.left) + 'px'); c.style.setProperty('--my', (e.clientY - r.top) + 'px'); }
}, { passive: true });
document.addEventListener('pointerdown', e => {
  const b = e.target.closest?.('.btn'); if (!b) return;
  const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height) * 2;
  const rp = document.createElement('i'); rp.className = 'ripple';
  rp.style.cssText = `width:${s}px;height:${s}px;left:${e.clientX - r.left - s / 2}px;top:${e.clientY - r.top - s / 2}px`;
  b.appendChild(rp); setTimeout(() => rp.remove(), 650);
});

/* ---------------------------------------------------------------- router */
async function go(id, force = false) {
  const page = PAGES.find(p => p.id === id); if (!page) return;
  if (!force && S.target === id) return;
  S.target = id;
  const navId = ++S.nav;
  const view = $('#view');
  view.classList.add('out'); await sleep(S.lowMotion ? 0 : 150);
  if (navId !== S.nav) return;
  runCleanups();
  S.page = id; sessionStorage.setItem('pcb.page', id);
  view.className = ''; view.innerHTML = ''; view.scrollTop = 0;
  updateDock(); renderTop();
  view.classList.add('in');
  try { await page.render(view, () => navId === S.nav && S.page === id); }
  catch (e) {
    if (navId !== S.nav) return;
    console.error(e);
    view.innerHTML = `<div class="card err-card">${ic('warn')}<p>${esc(e.message)}</p></div>`;
  }
  if (navId === S.nav) rise(view);
}
function rerender() { const id = S.page || 'dash'; S.target = null; S.page = null; go(id, true); }

/* ---------------------------------------------------------------- dock + topbar */
function buildDock() {
  const dock = $('#dock');
  const top = PAGES.filter(p => !p.bottom), bot = PAGES.filter(p => p.bottom);
  const item = p => `<button class="dock-i" data-go="${p.id}" aria-label="${esc(L(p.ar, p.en))}"><span class="dock-ic">${ic(p.icon)}</span><span class="dock-l">${L(p.ar, p.en)}</span></button>`;
  dock.innerHTML = `<div class="dock-logo" title="PC Boost">${logoSVG(40)}</div><div class="dock-scroll"><i class="dock-blob"></i>${top.map(item).join('')}</div><div class="dock-bot">${bot.map(item).join('')}</div>`;
  $$('.dock-i', dock).forEach(b => b.onclick = () => go(b.dataset.go));
  updateDock(true);
}
function updateDock(instant) {
  const blob = $('.dock-blob'); if (!blob) return;
  $$('.dock-i').forEach(b => b.classList.toggle('on', b.dataset.go === S.page));
  const on = $(`.dock-i[data-go="${S.page}"]`); if (!on) return;
  const sc = $('.dock-scroll'), bot = on.closest('.dock-bot');
  if (bot) { blob.style.opacity = 0; return; }
  blob.style.opacity = 1;
  if (instant) blob.style.transition = 'none';
  blob.style.transform = `translateY(${on.offsetTop}px)`;
  if (instant) { blob.offsetHeight; blob.style.transition = ''; }
  on.scrollIntoView({ block: 'nearest', behavior: instant ? 'auto' : 'smooth' });
}
function renderTop() {
  const p = PAGES.find(x => x.id === S.page) || PAGES[0], st = S.state || {};
  const nextLang = { en: 'ar', ar: 'fr', fr: 'en' }[S.lang] || 'en';
  const langTag = { en: 'EN', ar: 'ع', fr: 'FR' }[S.lang] || 'EN';
  $('#topbar').innerHTML = `
    <div class="tb-title"><span class="tb-ic">${ic(p.icon, 'live')}</span><div><h1>${L(p.ar, p.en)}</h1><p>${L(p.sub_ar, p.sub_en)}</p></div></div>
    <div class="tb-chips">
      <div class="chip-live" id="tk-cpu"><b>CPU</b><span>—</span></div>
      <div class="chip-live" id="tk-ram"><b>RAM</b><span>—</span></div>
      <div class="chip-live" id="tk-net"><b>NET</b><span>—</span></div>
      <span class="sep"></span>
      <button class="chip ${st.admin ? 'ok' : 'warn'} chip-btn" id="tb-admin" title="${st.admin ? '' : L('اضغط للترقية لمسؤول', 'Click to elevate')}"><i class="dot"></i>${st.admin ? L('مسؤول', 'ADMIN') : L('وضع محدود', 'LIMITED')}</button>
      <button class="icon-btn" id="tb-ig" title="Instagram">${ic('insta')}</button>
      <button class="icon-btn lang-pill" id="tb-lang" title="EN / العربية / Français">${ic('lang')}<span>${langTag}</span></button>
      <button class="icon-btn" id="tb-theme" title="${L('المظهر', 'Theme')}">${ic(S.theme === 'dark' ? 'moon' : 'sun')}</button>
    </div>`;
  $('#tb-ig').onclick = () => api('open_external', { url: S.state.instagram });
  $('#tb-lang').onclick = () => setPref({ lang: nextLang });
  $('#tb-theme').onclick = () => setPref({ theme: S.theme === 'dark' ? 'light' : 'dark' });
  const ad = $('#tb-admin'); if (!S.state.admin) ad.onclick = async () => {
    if (await confirmBox(L('الترقية لمسؤول', 'Elevate to Admin'), L('سيُعاد تشغيل PC Boost بصلاحيات المسؤول لفتح كل الميزات.', 'PC Boost will restart with administrator rights to unlock every feature.'), { icon: 'lock', ok: L('ترقية', 'Elevate') })) {
      const r = await safe(api('elevate')); if (r) { document.body.innerHTML = `<div class="boot-line" style="margin:40vh auto;text-align:center">${L('جارٍ إعادة التشغيل…', 'Restarting…')}</div>`; }
    }
  };
  if (S.live) paintTop(S.live);
}
function paintTop(l) {
  const set = (id, v) => { const e = $('#' + id + ' span'); if (e) e.textContent = v; };
  set('tk-cpu', l.cpu.toFixed(0) + '%'); set('tk-ram', l.ram + '%'); set('tk-net', '↓' + fmtRate(l.dl));
}
async function setPref(p) {
  const langChanged = !!(p && p.lang && p.lang !== S.lang);
  await safe(api('save_settings', p));
  const st = await api('state'); S.state = st; applyPrefs();
  buildDock(); renderTop(); rerender();
  if (langChanged) {
    TERM.seq = 0; TERM.lines = [];
    paintTerm(); pollLog();
  }
}
function applyPrefs() {
  const st = S.state; S.lang = st.lang; S.theme = st.theme; S.lowMotion = !!st.settings.low_motion;
  document.documentElement.lang = S.lang; document.documentElement.dir = S.lang === 'ar' ? 'rtl' : 'ltr';
  document.documentElement.dataset.theme = S.theme; document.body.classList.toggle('low', S.lowMotion);
  window.BG && BG.refreshTheme();
}

/* ---------------------------------------------------------------- terminal footer */
const TERM = { seq: 0, lines: [] };
async function pollLog() {
  try {
    const r = await api('log', { since: TERM.seq }); TERM.seq = r.seq;
    if (r.items.length) { TERM.lines.push(...r.items); TERM.lines = TERM.lines.slice(-60); paintTerm(); }
  } catch (e) { }
}
function paintTerm() {
  const bar = $('#termbar'); const last = TERM.lines.slice(-3);
  bar.innerHTML = `<span class="term-dot"></span>` + (last.length ? last.map((l, i) => `<span class="tl ${l.lvl >= 40 ? 'e' : l.lvl >= 30 ? 'w' : ''} ${i === last.length - 1 ? 'new' : ''}"><em>${l.t}</em>${esc(l.msg)}</span>`).join('') : `<span class="tl"><em>--:--</em>${L('النظام جاهز', 'system ready')}</span>`);
}
