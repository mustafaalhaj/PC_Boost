'use strict';
/* PC Boost Official Website — Shared Lightweight Runtime (Scroll Reveal, Lightbox, Copy, Language & Showcase) */

(function () {
  // 1. Mobile nav menu toggle
  const menuBtn = document.getElementById('menuBtn');
  const navLinks = document.getElementById('navLinks');
  if (menuBtn && navLinks) {
    menuBtn.addEventListener('click', () => {
      const open = navLinks.classList.toggle('open');
      menuBtn.setAttribute('aria-expanded', String(open));
    });
    navLinks.querySelectorAll('a').forEach(a => a.addEventListener('click', () => navLinks.classList.remove('open')));
  }

  // 2. Scroll reveal via IntersectionObserver (fallback immediate visibility)
  const reveals = document.querySelectorAll('.reveal');
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          e.target.classList.add('in');
          io.unobserve(e.target);
        }
      }
    }, { threshold: 0.08, rootMargin: '0px 0px -30px 0px' });
    reveals.forEach(el => io.observe(el));
    // Ensure above-the-fold and headless renders are always revealed quickly
    setTimeout(() => reveals.forEach(el => el.classList.add('in')), 450);
  } else {
    reveals.forEach(el => el.classList.add('in'));
  }

  // 3. Lightbox zoom for any image with [data-zoom]
  const lb = document.getElementById('lightbox');
  const lbImg = document.getElementById('lbImg');
  window.openLightbox = function (src, alt) {
    if (!lb || !lbImg) return;
    lbImg.src = src;
    lbImg.alt = alt || '';
    lb.classList.add('open');
  };
  if (lb) {
    lb.addEventListener('click', () => lb.classList.remove('open'));
    document.addEventListener('keydown', e => { if (e.key === 'Escape') lb.classList.remove('open'); });
  }
  document.addEventListener('click', e => {
    const img = e.target.closest?.('[data-zoom]');
    if (img) window.openLightbox(img.src, img.alt);
  });

  // 4. Copy command helper
  window.copyCmd = function (btn, text) {
    const orig = btn.dataset.orig || btn.textContent;
    btn.dataset.orig = orig;
    navigator.clipboard.writeText(text).then(() => {
      const lang = document.documentElement.lang;
      btn.textContent = lang === 'ar' ? 'تم النسخ ✓' : lang === 'fr' ? 'Copié ✓' : 'Copied ✓';
      setTimeout(() => { btn.textContent = orig; }, 1400);
    }).catch(() => {});
  };

  // 5. Interactive Screenshot Showcase tabs on index.html
  const tabs = document.querySelectorAll('.shot-tab');
  const stageImg = document.getElementById('shotImg');
  const stageTitle = document.getElementById('shotTitle');
  const stageDesc = document.getElementById('shotDesc');
  if (tabs.length && stageImg) {
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        tabs.forEach(t => {
          t.classList.remove('active');
          t.setAttribute('aria-selected', 'false');
        });
        tab.classList.add('active');
        tab.setAttribute('aria-selected', 'true');
        stageImg.style.opacity = '0.25';
        setTimeout(() => {
          stageImg.src = tab.dataset.src;
          stageImg.alt = tab.dataset.title;
          if (stageTitle) stageTitle.textContent = tab.dataset.title;
          if (stageDesc) stageDesc.textContent = tab.dataset.desc;
          stageImg.style.opacity = '1';
        }, 120);
      });
    });
  }

  // 6. Lightweight EN / AR / FR language switcher for landing page (data-i18n)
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

    document.querySelectorAll('.lang-pill').forEach(b => {
      b.addEventListener('click', () => apply(b.dataset.lang));
    });
    apply(cur);
  };
})();
