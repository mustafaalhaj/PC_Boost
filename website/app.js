'use strict';
/* PC Boost Official Website v2 — Lightweight Mobile + Desktop Runtime */

(function () {
  // 1. Mobile Navigation Drawer
  const menuBtn = document.getElementById('menuBtn');
  const mobDrawer = document.getElementById('mobDrawer');
  if (menuBtn && mobDrawer) {
    menuBtn.addEventListener('click', () => {
      const open = mobDrawer.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', String(open));
      menuBtn.textContent = open ? '✕' : '☰';
    });
    mobDrawer.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
      mobDrawer.classList.remove('open');
      menuBtn.setAttribute('aria-expanded', 'false');
      menuBtn.textContent = '☰';
    }));
  }

  // 2. Scroll Reveal (fast fallback for instant visibility)
  const reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver(entries => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target.classList.add('in');
          io.unobserve(e.target);
        }
      }
    }, { threshold: 0.06 });
    reveals.forEach(el => io.observe(el));
    setTimeout(() => reveals.forEach(el => el.classList.add('in')), 400);
  } else {
    reveals.forEach(el => el.classList.add('in'));
  }

  // 3. Copy Command Helper
  window.copyCmd = function (btn, text) {
    const orig = btn.dataset.orig || btn.textContent;
    btn.dataset.orig = orig;
    navigator.clipboard.writeText(text).then(() => {
      const lang = document.documentElement.lang;
      btn.textContent = lang === 'ar' ? 'تم النسخ ✓' : lang === 'fr' ? 'Copié ✓' : 'Copied ✓';
      setTimeout(() => { btn.textContent = orig; }, 1400);
    }).catch(() => {});
  };

  // 4. Fullscreen Lightbox with Prev/Next Gallery Navigation (loads full 2x PNG on demand)
  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lbImg');
  const lbTitle = document.getElementById('lbTitle');
  const lbPrev = document.getElementById('lbPrev');
  const lbNext = document.getElementById('lbNext');
  const lbClose = document.getElementById('lbClose');
  let lbItems = [];
  let lbIdx = 0;

  function showLb(idx) {
    if (!lbItems.length || !lbImg) return;
    lbIdx = (idx + lbItems.length) % lbItems.length;
    const it = lbItems[lbIdx];
    lbImg.src = it.full || it.src;
    lbImg.alt = it.title || '';
    if (lbTitle) lbTitle.textContent = `${it.title || ''} (${lbIdx + 1}/${lbItems.length})`;
  }

  window.openGalleryLightbox = function (items, startIdx) {
    if (!lb || !lbImg) return;
    lbItems = items;
    showLb(startIdx || 0);
    lb.classList.add('open');
    document.body.style.overflow = 'hidden';
  };

  function closeLb() {
    if (!lb) return;
    lb.classList.remove('open');
    document.body.style.overflow = '';
  }

  if (lbClose) lbClose.addEventListener('click', closeLb);
  if (lbPrev) lbPrev.addEventListener('click', e => { e.stopPropagation(); showLb(lbIdx - 1); });
  if (lbNext) lbNext.addEventListener('click', e => { e.stopPropagation(); showLb(lbIdx + 1); });
  if (lb) {
    lb.addEventListener('click', e => { if (e.target === lb || e.target.classList.contains('lb-body')) closeLb(); });
    document.addEventListener('keydown', e => {
      if (!lb.classList.contains('open')) return;
      if (e.key === 'Escape') closeLb();
      if (e.key === 'ArrowRight') showLb(lbIdx + 1);
      if (e.key === 'ArrowLeft') showLb(lbIdx - 1);
    });
  }

  // 5. Responsive Showcase Initializer (Mobile Swipe Carousel + Desktop 2-Column Viewer)
  window.initShowcase = function (shots) {
    const mobCar = document.getElementById('mobCarousel');
    const carDots = document.getElementById('carDots');
    const carPrev = document.getElementById('carPrev');
    const carNext = document.getElementById('carNext');
    const deskList = document.getElementById('deskList');
    const deskImg = document.getElementById('deskImg');
    const deskTitle = document.getElementById('deskTitle');
    const deskDesc = document.getElementById('deskDesc');
    const deskZoom = document.getElementById('deskZoom');
    let activeIdx = 0;

    if (mobCar && carDots) {
      mobCar.innerHTML = shots.map((s, i) => `
        <figure class="mob-slide">
          <div class="mob-slide-media" data-lb-idx="${i}">
            <img src="${s.sm}" srcset="${s.sm} 760w, ${s.lg} 1440w" sizes="92vw" alt="${s.title}" width="760" height="503" loading="lazy">
            <span class="zoom-badge">🔍 HD</span>
          </div>
          <figcaption class="mob-slide-cap">
            <strong>${s.title}</strong>
            <span>${s.desc}</span>
          </figcaption>
        </figure>
      `).join('');

      carDots.innerHTML = shots.map((_, i) => `<button class="car-dot ${i === 0 ? 'active' : ''}" aria-label="Slide ${i + 1}" data-dot="${i}"></button>`).join('');

      const setDot = idx => {
        activeIdx = idx;
        carDots.querySelectorAll('.car-dot').forEach((d, j) => d.classList.toggle('active', j === idx));
      };
      const scrollToIdx = idx => {
        const clamped = (idx + shots.length) % shots.length;
        const slide = mobCar.children[clamped];
        if (slide) slide.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
        setDot(clamped);
      };

      mobCar.addEventListener('scroll', () => {
        const w = mobCar.clientWidth || 1;
        const idx = Math.round(Math.abs(mobCar.scrollLeft) / w);
        setDot(Math.min(shots.length - 1, Math.max(0, idx)));
      }, { passive: true });
      carDots.querySelectorAll('.car-dot').forEach(d => d.addEventListener('click', () => scrollToIdx(Number(d.dataset.dot))));
      if (carPrev) carPrev.addEventListener('click', () => scrollToIdx(activeIdx - 1));
      if (carNext) carNext.addEventListener('click', () => scrollToIdx(activeIdx + 1));
      mobCar.querySelectorAll('[data-lb-idx]').forEach(el => {
        el.addEventListener('click', () => window.openGalleryLightbox(shots, Number(el.dataset.lbIdx)));
      });
    }

    if (deskList && deskImg) {
      deskList.innerHTML = shots.map((s, i) => `
        <button class="desk-item ${i === 0 ? 'active' : ''}" data-didx="${i}" type="button">
          <strong>${s.short}</strong>
          <span>${s.desc}</span>
        </button>
      `).join('');

      const setDesk = idx => {
        activeIdx = idx;
        const s = shots[idx];
        deskList.querySelectorAll('.desk-item').forEach((b, j) => b.classList.toggle('active', j === idx));
        deskImg.style.opacity = '0.35';
        setTimeout(() => {
          deskImg.src = s.lg;
          deskImg.alt = s.title;
          if (deskTitle) deskTitle.textContent = s.title;
          if (deskDesc) deskDesc.textContent = s.desc;
          deskImg.style.opacity = '1';
        }, 100);
      };

      deskList.querySelectorAll('.desk-item').forEach(b => b.addEventListener('click', () => setDesk(Number(b.dataset.didx))));
      if (deskZoom) deskZoom.addEventListener('click', () => window.openGalleryLightbox(shots, activeIdx));
    }

    // Wire Hero frame click to open Lightbox at index 0
    const heroFrame = document.getElementById('heroFrame');
    if (heroFrame) heroFrame.addEventListener('click', () => window.openGalleryLightbox(shots, 0));
  };

  // 6. Auto-open guide TOC on Desktop (>=1024px), keep collapsed on Mobile (<1024px)
  const tocDrawer = document.getElementById('tocDrawer');
  if (tocDrawer) {
    const syncToc = () => { tocDrawer.open = window.innerWidth >= 1024; };
    syncToc();
    window.addEventListener('resize', syncToc);
  }

  // 7. Language Switcher (EN / AR / FR)
  window.initSiteLang = function (dict, onRender) {
    const qLang = new URLSearchParams(location.search).get('lang');
    const saved = localStorage.getItem('pcb_site_lang');
    let cur = (qLang && dict[qLang]) ? qLang : (saved && dict[saved]) ? saved : 'en';

    function apply(lang) {
      cur = dict[lang] ? lang : 'en';
      localStorage.setItem('pcb_site_lang', cur);
      document.documentElement.lang = cur;
      document.documentElement.dir = cur === 'ar' ? 'rtl' : 'ltr';
      document.querySelectorAll('.lang-pill').forEach(b => b.classList.toggle('active', b.dataset.lang === cur));
      const t = dict[cur];
      document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.dataset.i18n;
        if (t[key] !== undefined) el.textContent = t[key];
      });
      if (typeof onRender === 'function') onRender(cur, t);
    }

    document.querySelectorAll('.lang-pill').forEach(b => b.addEventListener('click', () => apply(b.dataset.lang)));
    apply(cur);
  };
})();
