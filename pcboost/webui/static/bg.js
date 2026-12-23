'use strict';
/* PC Boost 1.0 — living background (aurora + star field) and particle FX */
const BG = (() => {
  const cv = $('#bg'), ctx = cv.getContext('2d');
  const lo = document.createElement('canvas'), lx = lo.getContext('2d');   // low-res aurora layer
  let W = 0, H = 0, stars = [], shooters = [], mouse = { x: .5, y: .5, sx: .5, sy: .5 }, load = 0, loadT = 0, dark = true;
  const cols = {
    dark: ['79,209,165', '86,182,247', '129,140,248', '56,189,248', '94,234,212'],
    light: ['94,200,175', '110,185,240', '165,180,252', '125,211,252', '153,246,228'],
  };
  const blobs = Array.from({ length: 5 }, (_, i) => ({ i, px: Math.random() * 6, py: Math.random() * 6, sp: .07 + Math.random() * .06, r: .38 + Math.random() * .20 }));

  function resize() {
    W = cv.width = Math.max(1, innerWidth || 1); H = cv.height = Math.max(1, innerHeight || 1);
    lo.width = Math.max(1, Math.ceil(W / 8)); lo.height = Math.max(1, Math.ceil(H / 8));
    const n = Math.round(clamp(W * H / 9000, 60, 190));
    stars = Array.from({ length: n }, () => ({ x: Math.random(), y: Math.random(), z: .2 + Math.random() * .8, tw: Math.random() * 6.28, s: .4 + Math.random() * 1.2 }));
  }
  function refreshTheme() { dark = document.documentElement.dataset.theme !== 'light'; }
  addEventListener('resize', resize);
  addEventListener('pointermove', e => {
    if (!innerWidth || !innerHeight) return;
    mouse.x = clamp(e.clientX / innerWidth, 0, 1); mouse.y = clamp(e.clientY / innerHeight, 0, 1);
  }, { passive: true });

  function frame(t = performance.now()) {
    if (document.hidden || !W || !H) return;
    const sec = (Number.isFinite(t) ? t : performance.now()) / 1000;
    const speed = 1 + (Number.isFinite(load) ? load : 0) * 1.8;
    mouse.sx = lerp(mouse.sx, mouse.x, .04); mouse.sy = lerp(mouse.sy, mouse.y, .04);
    load = lerp(load, loadT, .03);
    /* aurora (soft calm eye-comfort render) */
    const palette = dark ? cols.dark : cols.light, lw = lo.width, lh = lo.height;
    if (!lw || !lh) return;
    lx.globalCompositeOperation = 'source-over'; lx.fillStyle = dark ? '#0c1219' : '#edf3f7'; lx.fillRect(0, 0, lw, lh);
    lx.globalCompositeOperation = dark ? 'lighter' : 'multiply';
    for (const b of blobs) {
      const x = lw * (.5 + .42 * Math.sin(sec * b.sp * speed + b.px) + (mouse.sx - .5) * .08 * (b.i + 1) / 3);
      const y = lh * (.5 + .38 * Math.cos(sec * b.sp * .8 * speed + b.py));
      const r = Math.max(lw, lh) * b.r, a = (dark ? (b.i < 2 ? .10 : .055) : (b.i < 2 ? .16 : .10)) * (1 + load * (b.i === 2 ? 0.8 : .3));
      if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isFinite(r) || r <= 0) continue;
      const g = lx.createRadialGradient(x, y, 0, x, y, r);
      g.addColorStop(0, `rgba(${palette[b.i]},${a})`); g.addColorStop(1, `rgba(${palette[b.i]},0)`);
      lx.fillStyle = g; lx.fillRect(0, 0, lw, lh);
    }
    ctx.globalCompositeOperation = 'source-over'; ctx.imageSmoothingEnabled = true; ctx.drawImage(lo, 0, 0, W, H);
    /* subtle calm stars */
    if (dark) {
      for (const s of stars) {
        s.y -= .00002 * s.z * speed; if (s.y < -.02) { s.y = 1.02; s.x = Math.random(); }
        const px = (s.x + (mouse.sx - .5) * .02 * s.z) * W, py = s.y * H;
        const a = (.14 + .28 * (.5 + .5 * Math.sin(sec * 1.1 + s.tw))) * s.z;
        ctx.fillStyle = `rgba(215,235,245,${a})`; ctx.fillRect(px, py, s.s * s.z * 1.35, s.s * s.z * 1.35);
      }
      if (Math.random() < .001 && !S.lowMotion) shooters.push({ x: Math.random() * W, y: Math.random() * H * .5, v: 6 + Math.random() * 4, life: 1 });
      shooters = shooters.filter(s => s.life > 0);
      for (const s of shooters) {
        ctx.strokeStyle = `rgba(180,235,220,${s.life * .45})`; ctx.lineWidth = 1.2; ctx.beginPath();
        ctx.moveTo(s.x, s.y); ctx.lineTo(s.x - s.v * 6, s.y - s.v * 2.4); ctx.stroke(); s.x += s.v; s.y += s.v * .4; s.life -= .02;
      }
    }
  }
  resize(); refreshTheme(); TICK.add(frame);
  return { refreshTheme, setLoad: v => { loadT = clamp(Number(v) || 0, 0, 100) / 100; } };
})();

/* ---------------------------------------------------------------- particle FX */
const FX = (() => {
  const cv = document.createElement('canvas'); cv.id = 'fx'; document.body.appendChild(cv);
  const x = cv.getContext('2d'); let P = [];
  const size = () => { cv.width = innerWidth; cv.height = innerHeight; }; size(); addEventListener('resize', size);
  function burst(px, py, { n = 46, colors = ['#4fd1a5', '#56b6f7', '#e9b44c', '#ea687c'], power = 7 } = {}) {
    if (S.lowMotion) return;
    for (let i = 0; i < n; i++) {
      const a = Math.random() * 6.283, v = power * (.35 + Math.random());
      P.push({ x: px, y: py, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 2, g: .22, life: 1, d: .012 + Math.random() * .016, s: 2 + Math.random() * 3.4, c: colors[i % colors.length] });
    }
  }
  function tick() {
    if (!P.length) { if (cv._dirty) { x.clearRect(0, 0, cv.width, cv.height); cv._dirty = false; } return; }
    x.clearRect(0, 0, cv.width, cv.height); cv._dirty = true;
    P = P.filter(p => p.life > 0);
    for (const p of P) {
      p.x += p.vx; p.y += p.vy; p.vy += p.g; p.vx *= .985; p.life -= p.d;
      x.globalAlpha = clamp(p.life, 0, 1); x.fillStyle = p.c; x.shadowColor = p.c; x.shadowBlur = 8;
      x.beginPath(); x.arc(p.x, p.y, p.s * p.life, 0, 7); x.fill();
    }
    x.globalAlpha = 1; x.shadowBlur = 0;
  }
  TICK.add(tick);
  return { burst, fromEl: (el, o) => { const r = el.getBoundingClientRect(); burst(r.left + r.width / 2, r.top + r.height / 2, o); } };
})();
