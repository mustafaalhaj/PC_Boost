'use strict';
/* PC Boost 1.0 — boot sequence, heartbeat & live telemetry loop */
(async function boot() {
  const logoBox = $('#boot-logo');
  if (logoBox) logoBox.innerHTML = logoSVG(64);
  const line = $('#boot-line');
  try {
    if (line) line.textContent = 'connecting core telemetry…';
    const st = await api('state');
    S.state = st;
    applyPrefs();
    if (line) line.textContent = `PC BOOST v${st.version}  •  @mustafa.alhaj.mustafa`;

    buildDock();
    const qPage = new URLSearchParams(location.search).get('page');
    const startPage = qPage || sessionStorage.getItem('pcb.page') || 'dash';
    S.page = null;

    const firstLive = safe(api('live'), true);
    await go(PAGES.some(p => p.id === startPage) ? startPage : 'dash');
    const lv = await firstLive;
    if (lv) {
      S.live = lv;
      paintTop(lv);
      BG.setLoad(lv.cpu);
      S.subs.forEach(fn => { try { fn(lv); } catch (e) { } });
    }
    paintTerm();
    pollLog();
  } catch (e) {
    if (line) line.textContent = e.message || 'Boot failed';
    return;
  }

  await sleep(450);
  $('#boot')?.classList.add('done');
  $('#app').hidden = false;
  requestAnimationFrame(() => $('#app').classList.add('ready'));
  setTimeout(() => $('#boot')?.remove(), 600);

  setInterval(async () => {
    if (document.hidden) return;
    const lv = await safe(api('live'), true);
    if (!lv) return;
    S.live = lv;
    paintTop(lv);
    BG.setLoad(lv.cpu);
    S.subs.forEach(fn => { try { fn(lv); } catch (e) { } });
  }, 1200);

  setInterval(() => { if (!document.hidden) pollLog(); }, 2000);
  setInterval(() => api('ping').catch(() => {}), 3000);
  addEventListener('beforeunload', () => navigator.sendBeacon('/api/bye', '{}'));
})();
