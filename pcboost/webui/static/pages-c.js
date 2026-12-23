'use strict';
/* PC Boost 1.0 — pages: Network & Firewall, Apps & Updates, Health/Bench/Repair, Backup, Settings */

/* ---------------------------------------------------------------- Network & DNS & Firewall */
PAGES.push({
  id: 'network', icon: 'network', ar: 'الشبكة والـ DNS', en: 'Net Matrix', sub_ar: 'مراقب السرعة اللحظي، الجدار الناري، وأسرع DNS', sub_en: 'Live bandwidth, firewall blocker & DNS benchmark',
  async render(view, alive = () => true) {
    let tab = 'conns';
    view.innerHTML = `
      <div class="grid g2 stats" style="margin-bottom:12px">
        <div class="card stat rise" style="--c:#56b6f7"><div class="stat-h">${ic('download', 'live')}<span>${L('التحميل', 'DOWNLOAD')}</span></div><div class="stat-n"><b id="nw-dl">0 KB/s</b></div><canvas id="nwc-dl" height="58"></canvas></div>
        <div class="card stat rise" style="--c:#4fd1a5"><div class="stat-h">${ic('upload', 'live')}<span>${L('الرفع', 'UPLOAD')}</span></div><div class="stat-n"><b id="nw-ul">0 KB/s</b></div><canvas id="nwc-ul" height="58"></canvas></div>
      </div>
      ${tabsBar([
        { id: 'conns', icon: 'wifi', label: L('البرامج المتصلة', 'Active Connections') },
        { id: 'fw', icon: 'shield', label: L('الجدار الناري', 'Blocked Rules') },
        { id: 'dns', icon: 'bolt', label: L('الـ DNS و TCP/IP', 'DNS & TCP/IP') },
      ], tab)}
      <div id="nw-body" style="margin-top:10px"></div>`;

    const nwBody = $('#nw-body', view), dlEl = $('#nw-dl', view), ulEl = $('#nw-ul', view);
    const cDl = new Chart($('#nwc-dl', view), { color: '#56b6f7', auto: true, max: 131072 });
    const cUl = new Chart($('#nwc-ul', view), { color: '#4fd1a5', auto: true, max: 131072 });
    liveSub(l => {
      if (!alive() || !dlEl.isConnected) return;
      dlEl.textContent = fmtRate(l.dl); ulEl.textContent = fmtRate(l.ul);
      cDl.push(l.dl); cUl.push(l.ul);
    });

    const loadConns = async () => {
      if (!alive() || !nwBody.isConnected) return;
      nwBody.innerHTML = skeleton(4, 48);
      const rows = await safe(api('net_connections')) || [];
      if (!alive() || !nwBody.isConnected) return;
      nwBody.innerHTML = `<div class="toolbar rise"><span class="muted">${rows.length} ${L('برنامج متصل', 'connected apps')}</span><span class="grow"></span>
        ${btn(L('تحديث', 'Refresh'), { icon: 'refresh', kind: 'primary', id: 'nw-ref' })}</div>
        <div class="card rise"><div class="tbl-wrap"><table class="tbl"><thead><tr><th>${L('البرنامج', 'App')}</th><th>${L('نشط', 'Active')}</th><th>${L('المنافذ', 'Ports')}</th><th>${L('عناوين بعيدة', 'Remotes')}</th><th></th></tr></thead>
        <tbody>${rows.map((r, i) => `<tr>
          <td><b>${esc(r.name)}</b> ${r.protected ? badge(L('محمي', 'SAFE'), 'ok') : ''}</td>
          <td class="mono">${r.established}/${r.total}</td><td class="mono">${esc(r.ports)}</td><td class="mono cut">${esc(r.remotes)}</td>
          <td>${!r.protected && r.path ? `<button class="btn danger sm nw-blk" data-i="${i}">${ic('shield')} ${L('حظر', 'Block')}</button>` : ''}</td>
        </tr>`).join('')}</tbody></table></div></div>`;
      $('#nw-ref', nwBody).onclick = e => busy(e.currentTarget, loadConns);
      $$('.nw-blk', nwBody).forEach(b => b.onclick = async () => {
        const it = rows[Number(b.dataset.i)];
        if (!await confirmBox(L('حظر البرنامج', 'Block in Firewall'), `<p>${esc(it.name)}</p><p class="mono">${esc(it.path)}</p>`, { danger: true })) return;
        const r = await safe(api('net_block', { path: it.path, name: it.name }));
        if (r && alive()) toast(`${r.rule} ✓`);
      });
      rise(view);
    };

    const loadFw = async () => {
      if (!alive() || !nwBody.isConnected) return;
      nwBody.innerHTML = skeleton(3, 44);
      const rows = await safe(api('net_blocked')) || [];
      if (!alive() || !nwBody.isConnected) return;
      nwBody.innerHTML = rows.length ? `<div class="card rise"><div class="tbl-wrap"><table class="tbl">
        <thead><tr><th>${L('القاعدة', 'Rule')}</th><th>${L('الاتجاه', 'Direction')}</th><th>${L('البرنامج', 'Program')}</th><th></th></tr></thead>
        <tbody>${rows.map(r => `<tr><td class="mono">${esc(r.name)}</td><td>${esc(r.dir)}</td><td class="mono cut">${esc(r.program)}</td>
        <td><button class="btn ghost sm fw-un" data-n="${esc(r.name)}">${ic('check')} ${L('رفع الحظر', 'Unblock')}</button></td></tr>`).join('')}</tbody></table></div></div>`
        : emptyState('shield', L('لا توجد برامج محظورة بواسطة PC Boost.', 'No programs blocked by PC Boost.'));
      $$('.fw-un', nwBody).forEach(b => b.onclick = async () => {
        const r = await safe(api('net_unblock', { name: b.dataset.n })); if (r && alive()) { toast(L('تم رفع الحظر', 'Unblocked')); loadFw(); }
      });
    };

    const loadDns = async () => {
      if (!alive() || !nwBody.isConnected) return;
      nwBody.innerHTML = skeleton(3, 60);
      const d = await safe(api('net_dns')) || { adapters: [], presets: [] };
      if (!alive() || !nwBody.isConnected) return;
      nwBody.innerHTML = `<div class="grid g2">
        <div class="card rise"><div class="card-h">${ic('wifi')}<h3>${L('تغيير DNS', 'Switch DNS')}</h3></div>
          <div class="kv"><span>${L('المحول', 'Adapter')}</span><select id="dns-ad" class="sel">${(d.adapters || []).map(a => `<option value="${a.index}">${esc(a.name)} (${(a.dns || []).join(', ') || 'DHCP'})</option>`).join('')}</select></div>
          <div class="kv"><span>${L('المزود', 'Preset')}</span><select id="dns-pr" class="sel">${(d.presets || []).map(p => `<option value="${p.id}">${esc(p.title)}</option>`).join('')}</select></div>
          <div class="act-btns" style="margin-top:12px">
            ${btn(L('تطبيق DNS', 'Apply DNS'), { icon: 'check', kind: 'primary', id: 'dns-set' })}
            ${btn(L('اختبار أسرع DNS', 'Ping benchmark'), { icon: 'bolt', id: 'dns-ping' })}
          </div>
          <div id="dns-res" style="margin-top:10px"></div>
        </div>
        <div class="card rise"><div class="card-h">${ic('wrench')}<h3>${L('تحسين الشبكة', 'Network Repair')}</h3></div>
          <p class="muted" style="margin-bottom:12px">${L('مسح كاش DNS وتحسين إعدادات TCP/IP أو إعادة ضبط Winsock عند بطء أو انقطاع الشبكة.', 'Flush DNS cache, optimize TCP/IP globals, or reset Winsock.')}</p>
          <div class="act-btns">
            ${btn(L('مسح كاش DNS', 'Flush DNS'), { icon: 'clean', id: 'n-flush' })}
            ${btn(L('تحسين TCP/IP', 'Optimize TCP/IP'), { icon: 'bolt', kind: 'primary', id: 'n-tcp' })}
            ${btn(L('إعادة ضبط الشبكة', 'Reset Winsock'), { icon: 'undo', kind: 'danger', id: 'n-reset' })}
          </div>
        </div>
      </div>`;
      $('#dns-set', nwBody).onclick = e => busy(e.currentTarget, async () => {
        const r = await safe(api('net_set_dns', { index: Number($('#dns-ad', nwBody).value), preset: $('#dns-pr', nwBody).value }));
        if (r && alive()) { toast(`DNS → ${r.label} ✓`); loadDns(); }
      });
      $('#dns-ping', nwBody).onclick = e => busy(e.currentTarget, async () => {
        const rows = await safe(api('net_ping'));
        const dnsRes = $('#dns-res', nwBody);
        if (rows && alive() && dnsRes && dnsRes.isConnected) {
          dnsRes.innerHTML = rows.map((x, idx) => `<div class="kv"><span>${idx === 0 ? '★ ' : ''}${esc(x.name)} (${x.ip})</span><b>${x.ms != null ? x.ms + ' ms' : L('انتهت المهلة', 'Timeout')}</b></div>`).join('');
        }
      });
      $('#n-flush', nwBody).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('net_action', { action: 'flush' })); r && toast(L('تم مسح كاش DNS ✓', 'DNS Cache Flushed ✓')); });
      $('#n-tcp', nwBody).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('net_action', { action: 'tcp' })); r && toast(L('تم تحسين TCP/IP ✓', 'TCP/IP Optimized ✓')); });
      $('#n-reset', nwBody).onclick = e => busy(e.currentTarget, async () => {
        if (!await confirmBox(L('إعادة ضبط الشبكة', 'Reset Network'), L('سيتم إعادة ضبط Winsock وTCP/IP (يتطلب إعادة تشغيل الجهاز).', 'Resets Winsock and TCP/IP (reboot recommended).'), { danger: true })) return;
        const r = await safe(api('net_action', { action: 'reset' })); r && toast(L('تمت إعادة ضبط Winsock ✓', 'Winsock Reset ✓'));
      });
      rise(view);
    };

    const drawTab = () => tab === 'conns' ? loadConns() : tab === 'fw' ? loadFw() : loadDns();
    bindTabs(view, t => { tab = t; drawTab(); });
    await drawTab();
  }
});

/* ---------------------------------------------------------------- Apps & Updater */
PAGES.push({
  id: 'apps', icon: 'apps', ar: 'التطبيقات والتحديثات', en: 'Apps & Updates', sub_ar: 'إزالة تطبيقات Windows الإضافية بأمان + تحديث البرامج عبر winget', sub_en: 'Safe App Debloater + winget software updater',
  async render(view, alive = () => true) {
    let tab = 'debloat';
    view.innerHTML = `${tabsBar([{ id: 'debloat', icon: 'trash', label: L('إزالة التطبيقات (Debloater)', 'App Debloater') }, { id: 'upd', icon: 'download', label: L('محدّث البرامج (winget)', 'Software Updater') }], tab)}<div id="ap-body" style="margin-top:10px"></div>`;
    const apBody = $('#ap-body', view);

    const loadDebloat = async () => {
      if (!alive() || !apBody.isConnected) return;
      apBody.innerHTML = skeleton(5, 56);
      const items = await safe(api('debloat_scan')) || [];
      if (!alive() || !apBody.isConnected) return;
      apBody.innerHTML = `<div class="tw-list">${items.map(it => `<div class="card tw rise ${it.installed ? 'on' : ''}">
        <div class="tw-main"><h4>${esc(it.title)}</h4><p>${esc(it.desc)}</p>
        <div class="tw-meta">${badge(it.installed ? L('مثبت', 'INSTALLED') : L('غير مثبت', 'REMOVED'), it.installed ? 'ac' : '')}${badge(it.level === 'safe' ? L('آمن', 'Safe') : L('بحذر', 'Caution'), it.level === 'safe' ? 'ok' : 'warn')}${it.version ? badge(it.version) : ''}</div></div>
        <div class="tw-sw">${it.installed
          ? `<button class="btn danger db-rm sm" data-pkg="${esc(it.pkg)}">${ic('trash')} ${L('إزالة', 'Remove')}</button>`
          : `<button class="btn db-rs sm" data-pkg="${esc(it.pkg)}">${ic('undo')} ${L('استعادة', 'Restore')}</button>`}</div>
      </div>`).join('')}</div>`;
      $$('.db-rm', apBody).forEach(b => {
        const it = items.find(x => x.pkg === b.dataset.pkg);
        if (!it) return;
        b.onclick = () => busy(b, async () => {
          if (!await confirmBox(it.title, L('إزالة هذا التطبيق لحسابك الحالي؟ يمكنك استعادته لاحقاً.', 'Remove this app for your account? You can restore it anytime.'), { danger: true })) return;
          const r = await safe(api('debloat_run', { pkg: it.pkg, action: 'remove' })); if (r && alive()) { toast(`${it.title} ✕`); loadDebloat(); }
        });
      });
      $$('.db-rs', apBody).forEach(b => {
        const it = items.find(x => x.pkg === b.dataset.pkg);
        if (!it) return;
        b.onclick = () => busy(b, async () => {
          const r = await safe(api('debloat_run', { pkg: it.pkg, action: 'restore' }));
          if (r && alive()) { toast(r.mode === 'local' ? `${it.title} ✓` : L('تم فتح Microsoft Store', 'Opened Microsoft Store')); loadDebloat(); }
        });
      });
      rise(view);
    };

    const loadUpd = async () => {
      if (!alive() || !apBody.isConnected) return;
      apBody.innerHTML = `<div class="toolbar rise"><span class="muted" id="up-cnt">${L('جاهز للفحص', 'Ready to scan')}</span><span class="grow"></span>
        ${btn(L('فحص التحديثات', 'Scan updates'), { icon: 'search', kind: 'primary', id: 'up-scan' })}
        ${btn(L('تحديث الكل', 'Update all'), { icon: 'download', id: 'up-all' })}</div><div id="up-list"></div>`;
      const upCnt = $('#up-cnt', apBody), upList = $('#up-list', apBody);
      let rows = [];
      const scan = async () => {
        if (!alive() || !upList.isConnected) return;
        upList.innerHTML = skeleton(4, 44);
        rows = await safe(api('updates_check')) || [];
        if (!alive() || !upList.isConnected) return;
        upCnt.textContent = rows.length ? `${rows.length} ${L('تحديث متاح', 'updates available')}` : L('كل البرامج محدّثة ✓', 'All apps are up to date ✓');
        upList.innerHTML = rows.length ? `<div class="card rise"><div class="tbl-wrap"><table class="tbl">
          <thead><tr><th>${L('البرنامج', 'App')}</th><th>${L('الحالي', 'Current')}</th><th>${L('الأحدث', 'Latest')}</th><th>ID</th><th></th></tr></thead>
          <tbody>${rows.map(r => `<tr><td><b>${esc(r.name)}</b></td><td class="mono">${esc(r.version)}</td><td class="mono" style="color:var(--ac)">${esc(r.available)}</td><td class="mono cut">${esc(r.id)}</td>
          <td><button class="btn primary sm up-one" data-id="${esc(r.id)}">${ic('download')}</button></td></tr>`).join('')}</tbody></table></div></div>` : emptyState('check', L('جميع البرامج محدّثة!', 'All packages up to date!'));
        $$('.up-one', upList).forEach(b => b.onclick = () => busy(b, async () => {
          const r = await safe(api('updates_run', { ids: [b.dataset.id] })); if (r && alive()) { toast(r.ok ? L('تم التحديث ✓', 'Updated ✓') : L('فشل التحديث', 'Failed'), r.ok ? 'ok' : 'err'); scan(); }
        }));
      };
      $('#up-scan', apBody).onclick = e => busy(e.currentTarget, scan);
      $('#up-all', apBody).onclick = e => busy(e.currentTarget, async () => {
        if (!rows.length) return toast(L('لا توجد تحديثات', 'Nothing to update'), 'info');
        const r = await safe(api('updates_run', { ids: rows.map(x => x.id) })); if (r && alive()) { toast(`${L('تم تحديث', 'Updated')} ${r.ok} ✓`); scan(); }
      });
      await scan();
    };

    bindTabs(view, t => { tab = t; t === 'debloat' ? loadDebloat() : loadUpd(); });
    await loadDebloat();
  }
});

/* ---------------------------------------------------------------- Health, Benchmark & Repair */
PAGES.push({
  id: 'health', icon: 'health', ar: 'الاختبار والصيانة', en: 'Bench & Repair', sub_ar: 'اختبار سرعة القرص والمعالج، فحص صحة SSD TRIM، وDISM/SFC', sub_en: 'Speed benchmark, SSD TRIM, disk health & DISM/SFC repair',
  async render(view, alive = () => true) {
    view.innerHTML = `
      <div class="grid g2">
        <div class="card rise"><div class="card-h">${ic('gauge', 'live')}<h3>${L('اختبار السرعة الحقيقي (Benchmark)', 'Real Speed Benchmark (128 MB)')}</h3></div>
          <div class="kv"><span>${L('القرص', 'Drive')}</span><select id="bn-drv" class="sel"></select></div>
          <div class="kv"><span>${L('الوسم', 'Label')}</span><input id="bn-lbl" class="inp" value="${L('اختبار 1.1.1', 'v1.1.1 Run')}"></div>
          <div class="act-btns" style="margin-top:12px">
            ${btn(L('بدء اختبار السرعة', 'Run Benchmark'), { icon: 'play', kind: 'primary', id: 'bn-go' })}
            ${btn(L('تصدير تقرير HTML', 'Export HTML Report'), { icon: 'external', id: 'bn-rep' })}
          </div>
        </div>
        <div class="card rise"><div class="card-h">${ic('wrench', 'live')}<h3>${L('صحة الأقراص وإصلاح النظام', 'SSD Health, TRIM & Repair')}</h3></div>
          <div class="act-btns" style="flex-wrap:wrap;gap:8px;margin-top:6px">
            ${btn(L('تشغيل SSD TRIM', 'Run SSD TRIM'), { icon: 'bolt', kind: 'primary', id: 'mt-trim' })}
            ${btn(L('فحص صحة الأقراص', 'Disk Health'), { icon: 'storage', id: 'mt-dsk' })}
            ${btn('SFC /scannow', { icon: 'shield', id: 'mt-sfc' })}
            ${btn('DISM CheckHealth', { icon: 'search', id: 'mt-dc' })}
            ${btn('DISM RestoreHealth', { icon: 'wrench', id: 'mt-dr' })}
            ${btn('WinSxS Cleanup', { icon: 'clean', id: 'mt-cl' })}
          </div>
          <pre class="term-out" id="mt-out" hidden></pre>
        </div>
      </div>
      <div class="card rise" style="margin-top:12px"><div class="card-h">${ic('list')}<h3>${L('سجل اختبارات السرعة', 'Benchmark History')}</h3></div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>${L('التاريخ', 'Date')}</th><th>${L('الوسم', 'Label')}</th><th>${L('القرص', 'Drive')}</th><th>${L('كتابة', 'Write')}</th><th>${L('قراءة', 'Read')}</th><th>${L('ملفات/ث', 'Small/s')}</th><th>CPU</th></tr></thead>
        <tbody id="bn-tb"></tbody></table></div></div>`;
    const bnDrv = $('#bn-drv', view), bnTb = $('#bn-tb', view), bnLbl = $('#bn-lbl', view), mtOut = $('#mt-out', view);
    const drvs = await safe(api('drives')) || [{ root: 'C:\\' }];
    if (!alive() || !bnDrv.isConnected) return;
    bnDrv.innerHTML = drvs.map(d => `<option value="${esc(d.root)}">${esc(d.root)}</option>`).join('');
    const loadHist = async () => {
      if (!alive() || !bnTb.isConnected) return;
      const h = await safe(api('bench_history')) || [];
      if (!alive() || !bnTb.isConnected) return;
      bnTb.innerHTML = h.length ? h.map(x => `<tr><td class="mono">${esc(x.at)}</td><td><b>${esc(x.label)}</b></td><td class="mono">${esc(x.drive)}</td>
        <td class="mono" style="color:var(--ac)">${x.write_mbs} MB/s</td><td class="mono" style="color:var(--ac2)">${x.read_mbs} MB/s</td>
        <td class="mono">${x.small_fps}/s</td><td class="mono">${x.cpu_score}</td></tr>`).join('')
        : `<tr><td colspan="7" class="muted">${L('لا توجد اختبارات بعد', 'No benchmarks recorded yet')}</td></tr>`;
    };
    $('#bn-go', view).onclick = e => busy(e.currentTarget, async () => {
      const r = await safe(api('bench_run', { drive: bnDrv.value, label: bnLbl.value }));
      if (r && alive()) { FX.fromEl(e.currentTarget, { n: 80 }); toast(`${L('قراءة:', 'Read:')} ${r.read_mbs} MB/s • ${L('كتابة:', 'Write:')} ${r.write_mbs} MB/s`); loadHist(); }
    });
    $('#bn-rep', view).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('report')); r && toast(r.path); });
    const runMaint = (action, btnEl) => busy(btnEl, async () => {
      const r = await safe(api('maint_action', { action }));
      if (!r || !alive() || !mtOut.isConnected) return;
      mtOut.hidden = false;
      if (r.rows) mtOut.textContent = r.rows.map(d => `${d.name} [${d.media}/${d.bus}] — ${d.health}${d.temp != null ? ' • ' + d.temp + '°C' : ''}${d.wear != null ? ' • Wear ' + d.wear + '%' : ''}`).join('\n');
      else mtOut.textContent = r.text || 'OK';
      const maintNames = {
        trim: L('SSD TRIM', 'SSD TRIM'), disk_health: L('فحص صحة الأقراص', 'Disk Health'),
        sfc: 'SFC /scannow', dism_check: 'DISM CheckHealth', dism_restore: 'DISM RestoreHealth', dism_clean: 'WinSxS Cleanup',
      };
      toast((maintNames[action] || action.toUpperCase()) + ' ✓');
    });
    [['mt-trim', 'trim'], ['mt-dsk', 'disk_health'], ['mt-sfc', 'sfc'], ['mt-dc', 'dism_check'], ['mt-dr', 'dism_restore'], ['mt-cl', 'dism_clean']]
      .forEach(([id, act]) => $('#' + id, view).onclick = e => runMaint(act, e.currentTarget));
    await loadHist();
  }
});

/* ---------------------------------------------------------------- Backup & Rollback */
PAGES.push({
  id: 'backup', icon: 'backup', ar: 'النسخ والتراجع', en: 'Snapshot & Undo', sub_ar: 'سجل كل تعديل مع استعادة فورية ونقاط استعادة النظام', sub_en: 'Full tweak rollback journal, system restore points & profile export', bottom: true,
  async render(view, alive = () => true) {
    view.innerHTML = `<div class="toolbar rise">
        ${btn(L('نقطة استعادة', 'Restore Point'), { icon: 'shield', kind: 'primary', id: 'bk-rp' })}
        ${btn(L('تفعيل حماية النظام', 'Enable Protection'), { id: 'bk-pr' })}
        ${btn(L('تصدير الإعدادات', 'Export Profile'), { icon: 'download', id: 'bk-exp' })}
        ${btn(L('استيراد إعدادات', 'Import Profile'), { icon: 'upload', id: 'bk-imp' })}
        <input type="file" id="bk-file" accept=".json" hidden>
        ${btn(L('مجلد النسخ', 'Backups Folder'), { icon: 'folder', id: 'bk-dir' })}
        <span class="grow"></span>
        ${btn(L('تراجع عن الكل', 'Undo All'), { icon: 'undo', kind: 'danger', id: 'bk-all' })}
      </div>
      <div class="card rise"><div class="tbl-wrap"><table class="tbl"><thead><tr><th>${L('التعديل', 'Tweak')}</th><th>${L('التاريخ', 'Applied')}</th><th>${L('التغييرات', 'Changes')}</th><th>ID</th><th></th></tr></thead><tbody id="bk-tb"></tbody></table></div></div>`;
    const bkTb = $('#bk-tb', view), bkFile = $('#bk-file', view);
    let items = [];
    const load = async () => {
      if (!alive() || !bkTb.isConnected) return;
      items = await safe(api('backup_list')) || [];
      if (!alive() || !bkTb.isConnected) return;
      bkTb.innerHTML = items.length ? items.map(it => `<tr><td><b>${esc(it.title)}</b></td><td class="mono">${esc(it.when)}</td><td class="mono">${it.n}</td><td class="mono muted">${esc(it.id)}</td>
        <td><button class="btn ghost sm bk-one" data-id="${esc(it.id)}">${ic('undo')} ${L('تراجع', 'Undo')}</button></td></tr>`).join('')
        : `<tr><td colspan="5" class="muted">${L('لا توجد تعديلات مطبقة حالياً.', 'No tweaks currently applied.')}</td></tr>`;
      $$('.bk-one', bkTb).forEach(b => b.onclick = () => busy(b, async () => {
        const r = await safe(api('tweaks_undo', { ids: [b.dataset.id] })); if (r && alive()) { toast('↩ ' + b.dataset.id); load(); }
      }));
    };
    $('#bk-rp', view).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('backup_action', { action: 'restore_point' })); r && toast(r.msg, r.ok ? 'ok' : 'warn', 6000); });
    $('#bk-pr', view).onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('backup_action', { action: 'protection' })); r && toast(r.msg); });
    $('#bk-dir', view).onclick = () => api('backup_action', { action: 'open_backups' });
    $('#bk-exp', view).onclick = async () => {
      const p = await safe(api('export_profile')); if (!p) return;
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(p, null, 2)], { type: 'application/json' }));
      a.download = 'PCBoost_Profile.json'; a.click(); URL.revokeObjectURL(a.href);
    };
    $('#bk-imp', view).onclick = () => bkFile.click();
    bkFile.onchange = async e => {
      const f = e.target.files?.[0]; if (!f) return;
      try {
        const data = JSON.parse(await f.text());
        const r = await safe(api('import_profile', { tweaks: data.tweaks || [] }));
        if (r && alive()) { toast(`${r.done.length} ✓`); load(); }
      } catch (err) { toast(err.message, 'err'); }
      e.target.value = '';
    };
    $('#bk-all', view).onclick = e => busy(e.currentTarget, async () => {
      if (!items.length) return;
      if (!await confirmBox(L('تراجع عن الكل', 'Undo All'), `${items.length} ${L('تعديل سيتم إرجاعها لحالة Windows الأصلية.', 'tweaks will be rolled back.')}`, { danger: true })) return;
      const r = await safe(api('tweaks_undo', { ids: items.map(x => x.id).reverse() }));
      if (r && alive()) { toast(`${r.done.length} ↩`); load(); }
    });
    await load();
  }
});

/* ---------------------------------------------------------------- Settings & About */
PAGES.push({
  id: 'settings', icon: 'settings', ar: 'الإعدادات', en: 'Settings', sub_ar: 'التخصيص، الأتمتة الذكية، الجدولة الأسبوعية، ومعلومات المطور', sub_en: 'Appearance, automation, weekly maintenance & developer identity', bottom: true,
  async render(view, alive = () => true) {
    const st = S.state, cfg = st.settings || {}, upd = st.update_status || {};
    const auto = await safe(api('autostart'), true) || { enabled: false };
    const sch = await safe(api('sched', { action: 'status' }), true) || { exists: false };
    if (!alive() || !view.isConnected) return;
    const updInfoTxt = upd.configured
      ? `${L('الإصدار:', 'Build:')} v${esc(upd.version || st.version)} (#${upd.build || 1})${upd.local_sha ? ` • ${esc(upd.local_sha)}` : ''}${upd.last_checked ? ` • ${L('آخر فحص:', 'Checked:')} ${esc(upd.last_checked)}` : ''}`
      : L('أدخل رابط/اسم مستودع GitHub (مثال: owner/repo) لتفعيل التحديث المباشر عند إقلاع Windows.', 'Enter your GitHub repository (e.g. owner/repo) to enable automatic updates on Windows boot.');
    view.innerHTML = `<div class="grid g2">
      <div class="card rise">
        <div class="card-h">${ic('settings', 'live')}<h3>${L('المظهر واللغة والحركة', 'Theme, Language & Motion')}</h3></div>
        <div class="kv"><span>${L('المظهر', 'Theme')}</span><div class="act-btns">
          <button class="btn ${S.theme === 'dark' ? 'primary' : 'ghost'} sm" id="s-dark">${ic('moon')} ${L('داكن', 'Dark')}</button>
          <button class="btn ${S.theme === 'light' ? 'primary' : 'ghost'} sm" id="s-light">${ic('sun')} ${L('فاتح', 'Light')}</button>
        </div></div>
        <div class="kv"><span>${L('اللغة', 'Language')}</span><div class="act-btns">
          <button class="btn ${S.lang === 'en' ? 'primary' : 'ghost'} sm" id="s-en">English</button>
          <button class="btn ${S.lang === 'ar' ? 'primary' : 'ghost'} sm" id="s-ar">العربية</button>
          <button class="btn ${S.lang === 'fr' ? 'primary' : 'ghost'} sm" id="s-fr">Français</button>
        </div></div>
        <label class="oc-opt"><span>${L('تقليل المؤثرات (وضع توفير الطاقة)', 'Reduce motion')}</span>${sw(!!cfg.low_motion, 's-lm')}</label>
        <label class="oc-opt"><span>${L('التصغير إلى شريط المهام عند الإغلاق', 'Minimize to system tray on close')}</span>${sw(cfg.minimize_to_tray !== false, 's-tray')}</label>
        <label class="oc-opt"><span>${L('تشغيل تلقائي مع إقلاع Windows', 'Start automatically with Windows')}</span>${sw(!!auto.enabled, 's-boot')}</label>
      </div>
      <div class="card rise">
        <div class="card-h">${ic('bolt', 'live')}<h3>${L('الأتمتة الذكية', 'Background Automation')}</h3></div>
        <label class="oc-opt"><span>${L('تنظيف الرام تلقائياً عند الامتلاء', 'Auto RAM cleaner when full')}</span>${sw(!!cfg.auto_ram_enabled, 's-aram')}</label>
        <div class="kv"><span>${L('الحد الأدنى (%)', 'Threshold (%)')}</span><input id="s-ath" type="range" min="65" max="95" value="${cfg.auto_ram_threshold || 85}"><b class="mono" id="s-athv">${cfg.auto_ram_threshold || 85}%</b></div>
        <label class="oc-opt"><span>${L('كاشف الألعاب التلقائي', 'Auto Game Mode detector')}</span>${sw(!!cfg.auto_game_enabled, 's-agame')}</label>
        <div class="kv"><span>${L('ألعاب إضافية (.exe)', 'Custom games')}</span><input id="s-cgames" class="inp grow" value="${esc((cfg.custom_games || []).join(', '))}" placeholder="game1.exe, game2.exe"></div>
        <div class="act-btns" style="margin-top:10px">${btn(L('حفظ الأتمتة', 'Save automation'), { icon: 'check', kind: 'primary', id: 's-save' })}</div>
      </div>
      <div class="card rise">
        <div class="card-h">${ic('backup')}<h3>${L('الصيانة الأسبوعية التلقائية', 'Weekly Maintenance Scheduler')}</h3></div>
        <p class="muted" id="sc-st" style="margin:6px 0 10px">${sch.exists ? `✔ ${sch.state} • ${L('القادم:', 'Next:')} ${sch.next}` : L('غير مفعّلة (تنظيف كاش + SSD TRIM أسبوعياً).', 'Not scheduled (weekly temp clean + SSD TRIM).')}</p>
        <div class="toolbar"><select id="sc-day" class="sel">${[
            ['FRI', L('الجمعة', 'Friday')], ['SAT', L('السبت', 'Saturday')], ['SUN', L('الأحد', 'Sunday')],
            ['MON', L('الاثنين', 'Monday')], ['TUE', L('الثلاثاء', 'Tuesday')], ['WED', L('الأربعاء', 'Wednesday')], ['THU', L('الخميس', 'Thursday')],
          ].map(([v, lbl]) => `<option value="${v}">${lbl}</option>`).join('')}</select>
          <select id="sc-tm" class="sel"><option>03:00</option><option>04:00</option><option>12:00</option><option>20:00</option></select>
          ${btn(L('تفعيل', 'Enable'), { icon: 'check', kind: 'primary', id: 'sc-on' })}
          ${btn(L('إيقاف', 'Disable'), { id: 'sc-off' })}
          ${btn(L('تشغيل الآن', 'Run now'), { icon: 'play', id: 'sc-run' })}</div>
      </div>
      <div class="card rise">
        <div class="card-h">${ic('download', 'live')}<h3>${L('التحديث التلقائي من GitHub', 'GitHub Auto-Update')}</h3></div>
        <p class="muted" id="upd-st" style="margin:6px 0 8px">${updInfoTxt}</p>
        <label class="oc-opt"><span>${L('فحص وتحديث تلقائي عند إقلاع Windows فقط', 'Auto-check & update on Windows boot only')}</span>${sw(cfg.auto_update_enabled !== false, 's-aupd')}</label>
        <div class="kv"><span>${L('مستودع GitHub', 'GitHub Repo')}</span><input id="s-repo" class="inp grow" value="${esc(upd.repo || cfg.github_repo || '')}" placeholder="owner/repo"></div>
        <div class="act-btns" style="margin-top:10px">
          ${btn(L('فحص وتحديث الآن', 'Check & Update Now'), { icon: 'download', kind: 'primary', id: 's-upnow' })}
          ${btn(L('حفظ الرابط', 'Save Repo'), { icon: 'check', id: 's-reposv' })}
        </div>
      </div>
      <div class="card rise about-card" style="grid-column:1/-1">
        <img src="/brand.png" class="brand-art" alt="PC Boost" onerror="this.style.display='none'">
        <div class="about-meta">
          <h3>PC BOOST <span class="chip ac">v${esc(st.version)}</span> ${st.privileges?.length ? badge(`${L('الصلاحيات', 'Privileges')}: ${st.privileges.length} Win32`, 'ok') : ''}</h3>
          <p>${L('تطوير:', 'Engineered by')} <b>Mustafa Alhaj Mustafa</b></p>
          <div class="act-btns">
            ${btn('@mustafa.alhaj.mustafa', { icon: 'insta', kind: 'primary', id: 's-ig' })}
            ${btn(L('فتح الدليل التفاعلي', 'Open Guide'), { icon: 'external', id: 's-guide' })}
            ${btn(L('إنهاء التطبيق', 'Quit App'), { icon: 'x', kind: 'danger', id: 's-quit' })}
          </div>
        </div>
      </div>
    </div>`;

    $('#s-dark').onclick = () => setPref({ theme: 'dark' });
    $('#s-light').onclick = () => setPref({ theme: 'light' });
    $('#s-ar').onclick = () => setPref({ lang: 'ar' });
    $('#s-en').onclick = () => setPref({ lang: 'en' });
    $('#s-fr').onclick = () => setPref({ lang: 'fr' });
    $('#s-lm').onchange = e => setPref({ low_motion: e.target.checked });
    $('#s-tray').onchange = e => safe(api('save_settings', { minimize_to_tray: e.target.checked }));
    $('#s-boot').onchange = async e => {
      const r = await safe(api('autostart', { enabled: e.target.checked }));
      if (!r) e.target.checked = !e.target.checked; else toast(r.enabled ? L('التشغيل التلقائي مفعّل ✓', 'Auto-start ON ✓') : L('تم إيقاف التشغيل التلقائي', 'Auto-start OFF'));
    };
    $('#s-aupd').onchange = async e => {
      const r = await safe(api('save_settings', { auto_update_enabled: e.target.checked }));
      if (r) toast(e.target.checked ? L('التحديث التلقائي عند الإقلاع مفعّل ✓', 'Boot auto-update ON ✓') : L('تم إيقاف التحديث التلقائي', 'Boot auto-update OFF'));
    };
    $('#s-reposv').onclick = e => busy(e.currentTarget, async () => {
      const r = await safe(api('save_settings', { github_repo: $('#s-repo').value.trim() }));
      if (r) { S.state.settings = r; toast(L('تم حفظ رابط المستودع ✓', 'Repository saved ✓')); }
    });
    $('#s-upnow').onclick = e => busy(e.currentTarget, async () => {
      const repo = $('#s-repo').value.trim();
      const r = await safe(api('update_now', { repo }));
      if (!r || !alive()) return;
      if (!r.configured) return toast(r.reason || L('أدخل مستودع GitHub أولاً', 'Enter GitHub repository first'), 'warn');
      if (r.frozen_skip) return toast(L('يتطلب التحديث المباشر التشغيل عبر Python (python\\pythonw.exe main.py)', 'Live update requires running via Python (python\\pythonw.exe main.py)'), 'warn', 6000);
      if (r.applying) {
        toast(L('تم تحميل التحديث! جارٍ إعادة التشغيل تلقائياً…', 'Update downloaded! Restarting automatically…'), 'ok', 6000);
        return;
      }
      const stEl = $('#upd-st', view);
      if (stEl && r.status) stEl.textContent = `${L('الإصدار:', 'Build:')} v${r.status.version} (#${r.status.build}) • ${L('آخر فحص:', 'Checked:')} ${r.status.last_checked}`;
      toast(r.has_update ? L('يتوفر تحديث جديد', 'Update available') : L('لديك أحدث نسخة بالفعل ✓', 'Already up to date ✓'));
    });
    $('#s-ath').oninput = e => { $('#s-athv').textContent = e.target.value + '%'; };
    $('#s-save').onclick = e => busy(e.currentTarget, async () => {
      const cg = $('#s-cgames').value.split(',').map(x => x.trim()).filter(Boolean);
      const r = await safe(api('save_settings', {
        auto_ram_enabled: $('#s-aram').checked, auto_ram_threshold: Number($('#s-ath').value),
        auto_game_enabled: $('#s-agame').checked, custom_games: cg,
      }));
      if (r) toast(L('تم حفظ الإعدادات ✓', 'Settings saved ✓'));
    });
    $('#sc-on').onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('sched', { action: 'enable', day: $('#sc-day').value, time: $('#sc-tm').value })); r && toast(r.msg); });
    $('#sc-off').onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('sched', { action: 'disable' })); r && toast(L('تم إيقاف الجدولة', 'Schedule disabled')); });
    $('#sc-run').onclick = e => busy(e.currentTarget, async () => { const r = await safe(api('sched', { action: 'run' })); r && toast(`${L('تم تحرير', 'Freed')} ${fmtSize(r.freed)}`); });
    $('#s-ig').onclick = () => api('open_external', { url: st.instagram });
    $('#s-guide').onclick = () => safe(api('guide'));
    $('#s-quit').onclick = async () => { if (await confirmBox(L('إنهاء PC Boost', 'Quit PC Boost'), L('إغلاق التطبيق وإيقاف الأيقونة في شريط المهام؟', 'Close the app and stop background automation?'), { danger: true })) api('quit'); };
  }
});
