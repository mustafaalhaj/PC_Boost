'use strict';
/* PC Boost 1.0 — pages: App Focus, Processes, Startup, Cleaner, Storage */

/* ---------------------------------------------------------------- App Focus Mode */
PAGES.push({
  id: 'focus', icon: 'focus', ar: 'تركيز الطاقة', en: 'Focus Lock', sub_ar: 'توجيه المعالج والقرص والذاكرة لتطبيق واحد فقط', sub_en: 'Dedicate CPU, I/O and RAM to a single active app',
  async render(view, alive = () => true) {
    let onlyWin = true, apps = [], selName = '';
    view.innerHTML = `<div id="f-active"></div>
      <div class="grid g2 focus-wrap">
        <div class="card rise">
          <div class="card-h">${ic('focus', 'live')}<h3>${L('التطبيقات المفتوحة', 'Running applications')}</h3>
            <span class="grow"></span>
            <label class="inline-chk">${sw(true, 'f-win')}<span>${L('بنوافذ فقط', 'Windowed')}</span></label>
            ${btn(L('تحديث', 'Refresh'), { icon: 'refresh', id: 'f-ref', cls: 'sm' })}
          </div>
          <div class="list-scroll" id="f-apps">${skeleton(6, 46)}</div>
        </div>
        <div class="card rise">
          <div class="card-h">${ic('tweaks')}<h3>${L('إعدادات التركيز والمفضلة التلقائية', 'Focus options & auto-watchlist')}</h3></div>
          <div class="f-opts" id="f-opts">
            <div class="kv"><span>${L('الأولوية', 'Priority')}</span><select id="f-prio" class="sel"></select></div>
            <label class="oc-opt"><span>${L('أولوية القرص والـ GPU العالية (I/O + Power)', 'High Disk I/O & GPU priority')}</span>${sw(true, 'f-io')}</label>
            <label class="oc-opt"><span>${L('تخفيف برامج الخلفية مؤقتاً (EcoQoS)', 'Throttle background apps (EcoQoS)')}</span>${sw(true, 'f-bg')}</label>
            <label class="oc-opt"><span>${L('تنظيف الرام للعمليات الأخرى', 'Trim RAM of other processes')}</span>${sw(true, 'f-ram')}</label>
            <label class="oc-opt"><span>${L('خطة طاقة الأداء الفائق + مؤقت 0.5ms', 'Ultimate power plan + 0.5ms timer')}</span>${sw(true, 'f-plan')}</label>
            <label class="oc-opt"><span>${L('إيقاف المشتتات (OneDrive / التورنت / Gradle)', 'Pause distractors (OneDrive / Torrent / Gradle)')}</span>${sw(true, 'f-pause')}</label>
            <div class="act-btns" style="margin-top:12px">
              ${btn(L('تفعيل التركيز على المحدد', 'Engage focus'), { icon: 'play', kind: 'primary', id: 'f-go' })}
              ${btn(L('أضف للمفضلة التلقائية', 'Add to watchlist'), { icon: 'star', id: 'f-addw' })}
            </div>
          </div>
          <div class="card-h" style="margin-top:14px">${ic('star')}<h3>${L('المفضلة التلقائية (Auto-Focus)', 'Auto-Focus Watchlist')}</h3>
            <span class="grow"></span><label class="inline-chk">${sw(true, 'f-wlon')}<span>${L('مفعّل', 'Enabled')}</span></label></div>
          <div id="f-watch" class="chips-wrap"></div>
        </div>
      </div>`;

    const actBox = $('#f-active', view), appsBox = $('#f-apps', view), prioSel = $('#f-prio', view);
    const wlonChk = $('#f-wlon', view), watchBox = $('#f-watch', view);

    const paintActive = (st, live) => {
      if (!alive() || !actBox || !actBox.isConnected) return;
      if (!st) { actBox.innerHTML = ''; return; }
      const mem = live ? fmtSize(live.mem) : '—', cnt = live ? live.count : (st.boosted_count || 0);
      actBox.innerHTML = `<div class="card banner rise"><div class="bn-ic">${ic('focus', 'live')}</div>
        <div><small>${L('التركيز نشط الآن', 'FOCUS ENGAGED')}</small><b>${esc(st.display_title || st.app_name)}</b>
        <em>${esc(st.priority_label || '')} • ${cnt} ${L('عملية', 'procs')} • RAM ${mem} • ${L('تم تخفيف', 'throttled')} ${st.throttled_count || 0}</em></div>
        ${btn(L('إيقاف التركيز واستعادة الكل', 'Disengage & restore'), { icon: 'undo', kind: 'danger', id: 'f-stop' })}</div>`;
      const stopBtn = $('#f-stop', actBox);
      if (stopBtn) stopBtn.onclick = e => busy(e.currentTarget, async () => {
        const r = await safe(api('focus_stop')); if (r && alive()) { toast(L('تمت استعادة جميع العمليات', 'All processes restored')); await load(); }
      });
      rise(actBox);
    };

    const paintWatch = wl => {
      if (!alive() || !watchBox || !watchBox.isConnected) return;
      wlonChk.checked = !!wl.enabled;
      watchBox.innerHTML = (wl.apps || []).length
        ? wl.apps.map(a => `<span class="chip ac chip-rm" data-app="${esc(a)}">${ic('star')}<b>${esc(a)}</b><em>✕</em></span>`).join('')
        : `<p class="muted">${L('أضف ألعابك أو برامجك هنا ليبدأ التركيز تلقائياً فور فتحها.', 'Add games or apps here to auto-focus whenever they launch.')}</p>`;
      $$('.chip-rm', watchBox).forEach(ch => ch.onclick = async () => {
        const r = await safe(api('focus_watch', { action: 'remove', name: ch.dataset.app })); if (r && alive()) paintWatch(r);
      });
    };

    const load = async () => {
      const d = await safe(api('focus_apps', { windowed: onlyWin }));
      if (!d || !alive() || !appsBox.isConnected) return;
      apps = d.apps || [];
      prioSel.innerHTML = (d.priorities || []).map(p => `<option value="${p.key}" ${p.key === 'high' ? 'selected' : ''}>${esc(p.label)}</option>`).join('');
      appsBox.innerHTML = apps.length ? apps.map(a => `
        <div class="row-item ${selName === a.name ? 'on' : ''}" data-name="${esc(a.name)}">
          <div class="ri-main"><b>${esc(a.title || a.name)}</b><small>${esc(a.name)}.exe • ${a.count} ${L('عملية', 'procs')}</small></div>
          <div class="ri-side"><em>${fmtSize(a.mem)}</em>${badge(a.priority_label)}</div>
        </div>`).join('') : emptyState('focus', L('لا تطبيقات متاحة', 'No matching apps'));
      $$('.row-item', appsBox).forEach(r => r.onclick = () => {
        selName = r.dataset.name;
        $$('.row-item', appsBox).forEach(x => x.classList.toggle('on', x === r));
      });
      paintWatch(d.watch || {});
      paintActive(d.active, null);
    };

    $('#f-win', view).onchange = e => { onlyWin = e.target.checked; load(); };
    $('#f-ref', view).onclick = e => busy(e.currentTarget, load);
    wlonChk.onchange = async e => { await safe(api('focus_watch', { action: 'enable', enabled: e.target.checked })); };
    $('#f-addw', view).onclick = async () => {
      if (!selName) return toast(L('حدد تطبيقاً من القائمة أولاً', 'Select an app first'), 'warn');
      const r = await safe(api('focus_watch', { action: 'add', name: selName }));
      if (r && alive()) { paintWatch(r); toast(`${selName} ★`); }
    };
    $('#f-go', view).onclick = e => busy(e.currentTarget, async () => {
      const app = apps.find(a => a.name === selName);
      if (!app) return toast(L('حدد تطبيقاً من القائمة أولاً', 'Select an app first'), 'warn');
      const r = await safe(api('focus_start', {
        name: app.name, title: app.title ? `${app.name} (${app.title})` : app.name,
        priority: prioSel.value, io: $('#f-io', view).checked, bg: $('#f-bg', view).checked,
        ram: $('#f-ram', view).checked, plan: $('#f-plan', view).checked, pause: $('#f-pause', view).checked,
      }));
      if (r && alive()) { FX.fromEl(e.currentTarget, { n: 85 }); toast(`${L('تم تركيز الطاقة على', 'Focus engaged on')} ${app.name} ✓`); await load(); }
    });
    every(2500, async () => {
      const d = await safe(api('focus_live'), true);
      if (d && d.active && alive()) paintActive(d.active, d.live);
    });
    await load();
  }
});

/* ---------------------------------------------------------------- Processes */
PAGES.push({
  id: 'process', icon: 'process', ar: 'العمليات', en: 'Processes', sub_ar: 'تجميع العمليات الثقيلة وإغلاقها بأمان مع حماية النظام', sub_en: 'Inspect heavy process groups and end safely',
  async render(view, alive = () => true) {
    let q = '', data = { groups: [], top: [], count: 0 };
    view.innerHTML = `
      <div class="toolbar rise">
        <div class="search">${ic('search')}<input id="pr-q" placeholder="${L('بحث باسم العملية…', 'Filter process…')}"></div>
        <span class="grow"></span><span class="muted" id="pr-cnt"></span>
        ${btn(L('إيقاف Gradle', 'Stop Gradle'), { icon: 'bolt', id: 'pr-gr' })}
        ${btn(L('إيقاف OneDrive', 'Pause OneDrive'), { icon: 'x', id: 'pr-od0' })}
        ${btn(L('تشغيل OneDrive', 'Start OneDrive'), { icon: 'play', id: 'pr-od1' })}
        ${btn(L('تحديث', 'Refresh'), { icon: 'refresh', kind: 'primary', id: 'pr-ref' })}
      </div>
      <div id="pr-groups" class="grid g3"></div>
      <div class="card rise" style="margin-top:12px">
        <div class="card-h">${ic('process', 'live')}<h3>${L('أعلى العمليات استهلاكاً', 'Top memory processes')}</h3></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>PID</th><th>${L('العملية', 'Process')}</th><th>${L('التصنيف', 'Category')}</th><th>CPU</th><th>RAM</th><th></th></tr></thead><tbody id="pr-tb"></tbody></table></div>
      </div>`;

    const tb = $('#pr-tb', view), cntEl = $('#pr-cnt', view), grpBox = $('#pr-groups', view);

    const paint = () => {
      if (!alive() || !tb.isConnected) return;
      const rows = (data.top || []).filter(p => !q || (p.name + p.kind).toLowerCase().includes(q));
      cntEl.textContent = `${data.count || 0} ${L('عملية', 'processes')}`;
      grpBox.innerHTML = (data.groups || []).map(g => `
        <div class="card rise" style="--c:var(--warn)">
          <div class="card-h">${ic('apps')}<h3>${esc(g.title)}</h3><span class="grow"></span>${badge(`×${g.count}`, 'warn')}</div>
          <p class="muted" style="font-size:12px;margin:4px 0 8px">${esc(g.note)}</p>
          <div class="kv"><span>${L('الذاكرة / المعالج', 'RAM / CPU')}</span><b>${fmtSize(g.mem)} • ${g.cpu}%</b></div>
          <div style="margin-top:10px">${btn(L('إغلاق المجموعة', 'End group'), { icon: 'x', kind: 'danger', cls: 'pr-gkill sm' })}</div>
        </div>`).join('');
      $$('.pr-gkill', grpBox).forEach((b, idx) => b.onclick = async () => {
        const g = data.groups[idx];
        if (!await confirmBox(g.title, `${L('إغلاق', 'Terminate')} ${g.count} ${L('عملية؟', 'processes?')}\n${g.note}`, { danger: true })) return;
        const r = await safe(api('proc_kill', { pids: g.ids }));
        if (r && alive()) { toast(`${L('تم إغلاق', 'Ended')} ${r.killed}`); load(); }
      });
      tb.innerHTML = rows.map(p => `<tr>
        <td class="mono">${p.id}</td><td><b>${esc(p.name)}</b></td><td class="muted">${esc(p.kind || '—')}</td>
        <td class="mono">${p.cpu.toFixed(1)}%</td><td class="mono">${fmtSize(p.mem)}</td>
        <td>${p.protected ? badge(L('محمي', 'SAFE'), 'ok') : `<button class="btn danger sm pr-one" data-pid="${p.id}" data-name="${esc(p.name)}">${ic('x')}</button>`}</td>
      </tr>`).join('');
      $$('.pr-one', tb).forEach(b => b.onclick = async () => {
        const pid = Number(b.dataset.pid), nm = b.dataset.name;
        if (!await confirmBox(nm, `${L('إغلاق العملية PID', 'End process PID')} ${pid}${L('؟', '?', ' ?')}`, { danger: true })) return;
        const r = await safe(api('proc_kill', { pids: [pid] }));
        if (r && alive()) { toast(`${nm} (${pid}) ✕`); load(); }
      });
      rise(view);
    };

    const load = async () => {
      if (!alive() || !tb.isConnected) return;
      tb.innerHTML = `<tr><td colspan="6">${skeleton(4, 34)}</td></tr>`;
      data = await safe(api('proc_list')) || data;
      if (!alive() || !tb.isConnected) return;
      paint();
    };
    $('#pr-q', view).oninput = e => { q = e.target.value.trim().toLowerCase(); paint(); };
    $('#pr-ref', view).onclick = e => busy(e.currentTarget, load);
    $('#pr-gr', view).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('proc_action', { action: 'gradle' })); if (r && alive()) { toast(`${L('خوادم Gradle المتوقفة:', 'Gradle stopped:')} ${r.n}`); load(); } });
    $('#pr-od0', view).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('proc_action', { action: 'onedrive_stop' })); if (r && alive()) { toast(r.ok ? L('تم إيقاف OneDrive مؤقتاً', 'OneDrive paused') : L('غير موجود', 'Not found'), r.ok ? 'ok' : 'warn'); load(); } });
    $('#pr-od1', view).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('proc_action', { action: 'onedrive_start' })); r && toast(L('تم تشغيل OneDrive', 'OneDrive started')); });
    await load();
  }
});

/* ---------------------------------------------------------------- Startup */
PAGES.push({
  id: 'startup', icon: 'startup', ar: 'بدء التشغيل', en: 'Startup Matrix', sub_ar: 'تعطيل وتفعيل برامج الإقلاع بدون حذف', sub_en: 'Enable or disable startup apps safely without deleting entries',
  async render(view, alive = () => true) {
    let items = [];
    view.innerHTML = `<div class="toolbar rise"><span class="muted" id="st-cnt"></span><span class="grow"></span>
      ${btn(L('تحديث', 'Refresh'), { icon: 'refresh', kind: 'primary', id: 'st-ref' })}</div>
      <div class="card rise"><div class="tbl-wrap"><table class="tbl"><thead><tr><th>${L('البرنامج', 'Program')}</th><th>${L('المصدر', 'Source')}</th><th>${L('الأمر', 'Command')}</th><th>${L('الحالة', 'State')}</th></tr></thead><tbody id="st-tb"></tbody></table></div></div>`;
    const tb = $('#st-tb', view), cntEl = $('#st-cnt', view);
    const load = async () => {
      if (!alive() || !tb.isConnected) return;
      tb.innerHTML = `<tr><td colspan="4">${skeleton(4, 34)}</td></tr>`;
      items = await safe(api('startup_list')) || [];
      if (!alive() || !tb.isConnected) return;
      cntEl.textContent = `${items.filter(i => i.enabled).length}/${items.length} ${L('مفعّل', 'enabled')}`;
      tb.innerHTML = items.map((it, i) => `<tr>
        <td><b>${esc(it.name)}</b> ${it.essential ? badge(L('أساسي', 'ESSENTIAL'), 'ok') : ''} ${it.admin ? badge(L('مسؤول', 'ADMIN'), 'warn') : ''}</td>
        <td class="muted">${esc(it.source)}</td><td class="mono cut" title="${esc(it.command)}">${esc(it.command)}</td>
        <td>${sw(it.enabled, `st-${i}`)}</td>
      </tr>`).join('');
      items.forEach((it, i) => {
        const inp = $(`#st-${i}`, tb);
        if (!inp) return;
        inp.onchange = async () => {
          const want = inp.checked; inp.disabled = true;
          const r = await safe(api('startup_toggle', { name: it.name, src_raw: it.src_raw, enabled: want }));
          if (!alive() || !inp.isConnected) return;
          if (!r) inp.checked = !want; else { it.enabled = want; toast(`${it.name} ${want ? '✓' : '✕'}`); }
          inp.disabled = false;
          if (cntEl.isConnected) cntEl.textContent = `${items.filter(x => x.enabled).length}/${items.length} ${L('مفعّل', 'enabled')}`;
        };
      });
    };
    $('#st-ref', view).onclick = e => busy(e.currentTarget, load);
    await load();
  }
});

/* ---------------------------------------------------------------- Cleaner */
PAGES.push({
  id: 'clean', icon: 'clean', ar: 'تنظيف النظام', en: 'Deep Cleaner', sub_ar: 'تنظيف الملفات المؤقتة وكاش المتصفحات والظلال بأمان', sub_en: 'Clean temp files, browser caches, shaders and logs safely',
  async render(view, alive = () => true) {
    let items = [];
    view.innerHTML = `<div class="toolbar rise">
        <span class="grow"></span><b class="mono" id="cl-tot" style="color:var(--ac)">0 B</b>
        ${btn(L('تحديد المستحسن', 'Select default'), { id: 'cl-def' })}
        ${btn(L('فحص الآن', 'Scan'), { icon: 'search', id: 'cl-scan' })}
        ${btn(L('تنظيف المحدد', 'Clean selected'), { icon: 'clean', kind: 'primary', id: 'cl-go' })}
      </div><div id="cl-list" class="grid g2">${skeleton(6, 86)}</div>`;
    const listBox = $('#cl-list', view), totEl = $('#cl-tot', view);
    const total = () => {
      if (!totEl.isConnected) return;
      let s = 0; items.forEach((it, i) => { if ($(`#cl-${i}`, listBox)?.checked) s += it.size || 0; });
      totEl.textContent = `${L('قابل للتحرير:', 'Reclaimable:')} ${fmtSize(s)}`;
    };
    const scan = async () => {
      if (!alive() || !listBox.isConnected) return;
      listBox.innerHTML = skeleton(6, 86);
      items = await safe(api('clean_scan')) || [];
      if (!alive() || !listBox.isConnected) return;
      listBox.innerHTML = items.map((it, i) => `
        <div class="card tw rise ${it.size ? 'on' : ''}">
          <div class="tw-main"><h4>${esc(it.title)}</h4><p>${esc(it.desc)}</p>
          <div class="tw-meta">${badge(fmtSize(it.size), it.size > 1e8 ? 'warn' : 'ac')}${badge(`${it.files} ${L('ملف', 'files')}`)}${it.admin ? badge(L('مسؤول', 'ADMIN'), 'warn') : ''}</div></div>
          <div class="tw-sw">${sw(it.default && it.size > 0, `cl-${i}`)}</div>
        </div>`).join('');
      items.forEach((_, i) => { const el = $(`#cl-${i}`, listBox); if (el) el.onchange = total; });
      total(); rise(view);
    };
    $('#cl-def', view).onclick = () => { items.forEach((it, i) => { const el = $(`#cl-${i}`, listBox); if (el) el.checked = !!it.default; }); total(); };
    $('#cl-scan', view).onclick = e => busy(e.currentTarget, scan);
    $('#cl-go', view).onclick = e => busy(e.currentTarget, async () => {
      const ids = items.filter((_, i) => $(`#cl-${i}`, listBox)?.checked).map(it => it.id);
      if (!ids.length) return toast(L('اختر هدفاً واحداً على الأقل', 'Select at least one target'), 'warn');
      if (!await confirmBox(L('تنظيف الملفات', 'Clean selected targets'), `${ids.length} ${L('أهداف محددة سيتم مسح ملفاتها المؤقتة.', 'targets will be cleaned.')}`, { danger: true, icon: 'clean' })) return;
      const r = await safe(api('clean_run', { ids }));
      if (r && alive()) { FX.fromEl(e.currentTarget, { n: 95 }); toast(`${L('تم تحرير', 'Freed')} ${fmtSize(r.freed)} (${r.files} ${L('ملف', 'files')})`); await scan(); }
    });
    await scan();
  }
});

/* ---------------------------------------------------------------- Storage (Disk Analyzer + Duplicate Finder) */
PAGES.push({
  id: 'storage', icon: 'storage', ar: 'التخزين والمكررات', en: 'Storage Map', sub_ar: 'تحليل أكبر المجلدات والملفات واكتشاف الملفات المكررة (SHA-256)', sub_en: 'Analyze largest folders/files and find exact SHA-256 duplicates',
  async render(view, alive = () => true) {
    let tab = 'disk', drives = [], curPath = 'C:\\';
    view.innerHTML = `${tabsBar([{ id: 'disk', icon: 'storage', label: L('محلل المساحة', 'Disk Analyzer') }, { id: 'dups', icon: 'copy', label: L('الملفات المكررة', 'Duplicate Finder') }], tab)}
      <div class="toolbar rise"><select id="st-drv" class="sel"></select><input id="st-path" class="inp grow" value="C:\\">
        ${btn(L('تصفح…', 'Browse…'), { icon: 'folder', id: 'st-browse' })}
        <span id="dups-sz-wrap" hidden><input id="st-minkb" class="inp" type="number" value="512" style="width:90px" title="KB"> <small class="muted">KB+</small></span>
        ${btn(L('فحص الآن', 'Scan'), { icon: 'search', kind: 'primary', id: 'st-go' })}
      </div><div id="st-body"></div>`;

    const drvSel = $('#st-drv', view), pathInp = $('#st-path', view), bodyBox = $('#st-body', view);
    const minKbInp = $('#st-minkb', view), dupsWrap = $('#dups-sz-wrap', view);

    drives = await safe(api('drives')) || [{ root: 'C:\\', label: '', percent: 0 }];
    if (!alive() || !drvSel.isConnected) return;
    drvSel.innerHTML = drives.map(d => `<option value="${esc(d.root)}">${esc(d.root)} ${esc(d.label || '')} (${Math.round(d.percent)}%)</option>`).join('');
    curPath = drives[0].root; pathInp.value = curPath;
    drvSel.onchange = e => { curPath = e.target.value; pathInp.value = curPath; };
    $('#st-browse', view).onclick = async () => { const r = await safe(api('pick_folder')); if (r && r.path && alive() && pathInp.isConnected) { curPath = r.path; pathInp.value = curPath; } };

    const scanDisk = async () => {
      if (!alive() || !bodyBox.isConnected) return;
      curPath = pathInp.value.trim() || curPath;
      bodyBox.innerHTML = skeleton(5, 52);
      const r = await safe(api('disk_scan', { path: curPath }));
      if (!alive() || !bodyBox.isConnected) return;
      if (!r) { bodyBox.innerHTML = ''; return; }
      const cats = (r.categories || []).slice(0, 6).map(c => badge(`${esc(c.name)}: ${fmtSize(c.size)} (${c.pct.toFixed(0)}%)`, 'ac')).join(' ');
      bodyBox.innerHTML = `
        <div class="card rise"><div class="card-h">${ic('storage', 'live')}<h3>${esc(r.root)}</h3><span class="grow"></span>
          <b>${fmtSize(r.total_size)}</b>&nbsp;<span class="muted">(${r.total_files} ${L('ملف', 'files')} • ${r.elapsed.toFixed(1)}s)</span></div>
          <div class="chips-wrap" style="margin-top:8px">${cats}</div></div>
        <div class="grid g2" style="margin-top:12px">
          <div class="card rise"><div class="card-h">${ic('folder')}<h3>${L('أكبر المجلدات', 'Largest folders')}</h3></div>
            <div class="tbl-wrap"><table class="tbl"><tbody>${(r.folders || []).map(f => `<tr>
              <td>${f.is_dir ? `<a class="link d-drill" data-p="${esc(f.path)}">${esc(f.name)}</a>` : esc(f.name)}</td>
              <td class="mono">${fmtSize(f.size)}</td><td style="width:90px">${bar(f.pct, 'var(--ac2)')}</td>
              <td>${f.is_dir ? `<button class="btn danger sm d-del" data-p="${esc(f.path)}">${ic('trash')}</button>` : ''}</td>
            </tr>`).join('')}</tbody></table></div></div>
          <div class="card rise"><div class="card-h">${ic('copy')}<h3>${L('أكبر الملفات', 'Largest files')}</h3></div>
            <div class="tbl-wrap"><table class="tbl"><tbody>${(r.files || []).map(f => `<tr>
              <td class="cut" title="${esc(f.path)}">${esc(f.name)}</td><td class="mono">${fmtSize(f.size)}</td>
              <td><button class="btn ghost sm d-open" data-p="${esc(f.path)}">${ic('folder')}</button>
                  <button class="btn danger sm d-del" data-p="${esc(f.path)}">${ic('trash')}</button></td>
            </tr>`).join('')}</tbody></table></div></div>
        </div>`;
      $$('.d-drill', bodyBox).forEach(a => a.onclick = () => { pathInp.value = a.dataset.p; scanDisk(); });
      $$('.d-open', bodyBox).forEach(b => b.onclick = () => api('disk_open', { path: b.dataset.p }));
      $$('.d-del', bodyBox).forEach(b => b.onclick = async () => {
        const p = b.dataset.p;
        if (!await confirmBox(L('نقل لسلة المحذوفات', 'Move to Recycle Bin'), `<p class="mono">${esc(p)}</p>`, { danger: true, icon: 'trash' })) return;
        const res = await safe(api('disk_recycle', { paths: [p] }));
        if (!alive()) return;
        if (res && res.ok) { toast(L('نُقل إلى سلة المحذوفات', 'Moved to Recycle Bin')); scanDisk(); }
        else if (res && res.errors?.length) toast(res.errors[0], 'err', 7000);
      });
      rise(view);
    };

    const scanDups = async () => {
      if (!alive() || !bodyBox.isConnected) return;
      curPath = pathInp.value.trim() || curPath;
      bodyBox.innerHTML = skeleton(5, 52);
      const r = await safe(api('dups_scan', { path: curPath, min_kb: Number(minKbInp.value || 512) }));
      if (!alive() || !bodyBox.isConnected) return;
      if (!r) { bodyBox.innerHTML = ''; return; }
      const extras = [];
      (r.groups || []).forEach(g => g.files.slice(1).forEach(p => extras.push(p)));
      bodyBox.innerHTML = `
        <div class="card rise"><div class="card-h">${ic('copy', 'live')}<h3>${(r.groups || []).length} ${L('مجموعة مكررة', 'duplicate groups')}</h3>
          <span class="grow"></span>${badge(`${L('مهدر:', 'Wasted:')} ${fmtSize(r.wasted)}`, 'warn')}
          ${extras.length ? btn(L('نقل كل النسخ الزائدة للسلة', 'Recycle all duplicates') + ` (${extras.length})`, { icon: 'trash', kind: 'danger', id: 'dup-all' }) : ''}
        </div></div>
        <div class="tw-list" style="margin-top:10px">${(r.groups || []).length ? r.groups.map(g => `<div class="card rise">
          <div class="card-h"><b class="mono">${fmtSize(g.size)}</b><span class="muted">×${g.files.length}</span><span class="grow"></span>${badge(L('مهدر:', 'Wasted:') + ' ' + fmtSize(g.wasted), 'warn')}</div>
          ${g.files.map((fp, idx) => `<div class="dup-row">${idx === 0 ? badge(L('أصلية', 'KEEP'), 'ok') : badge(L('مكررة', 'DUP'), 'hot')}
            <span class="mono cut grow" title="${esc(fp)}">${esc(fp)}</span>
            <button class="btn ghost sm d-open" data-p="${esc(fp)}">${ic('folder')}</button>
            ${idx > 0 ? `<button class="btn danger sm d-del" data-p="${esc(fp)}">${ic('trash')}</button>` : ''}</div>`).join('')}
        </div>`).join('') : emptyState('check', L('لا توجد ملفات مكررة مطابقة', 'No duplicate files found'))}</div>`;
      $$('.d-open', bodyBox).forEach(b => b.onclick = () => api('disk_open', { path: b.dataset.p }));
      $$('.d-del', bodyBox).forEach(b => b.onclick = async () => {
        if (!await confirmBox(L('نقل لسلة المحذوفات', 'Move to Recycle Bin'), `<p class="mono">${esc(b.dataset.p)}</p>`, { danger: true })) return;
        const res = await safe(api('disk_recycle', { paths: [b.dataset.p] }));
        if (res && res.ok && alive()) { toast(L('نُقل للسلة', 'Moved to Recycle Bin')); scanDups(); }
      });
      $('#dup-all', bodyBox)?.addEventListener('click', async e => busy(e.currentTarget, async () => {
        if (!await confirmBox(L('حذف النسخ الزائدة', 'Recycle extra copies'), `${extras.length} ${L('ملف مكرر سيُنقل لسلة المحذوفات مع إبقاء النسخة الأصلية.', 'duplicate files will move to Recycle Bin (originals kept).')}`, { danger: true })) return;
        const res = await safe(api('disk_recycle', { paths: extras }));
        if (res && alive()) { toast(`${res.ok} ✓`); scanDups(); }
      }));
      rise(view);
    };

    bindTabs(view, t => { tab = t; dupsWrap.hidden = t !== 'dups'; bodyBox.innerHTML = ''; });
    $('#st-go', view).onclick = e => busy(e.currentTarget, () => tab === 'disk' ? scanDisk() : scanDups());
  }
});
