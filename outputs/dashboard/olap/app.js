/* Giao diện dashboard OLAP VPA 2024: menu, bộ lọc toàn cục, 5 trang, pivot kéo-thả, menu ngữ cảnh. */
'use strict';
(() => {
  const { ATTR, FACT, MEAS, MEAS_BY, HIER, PO, P, PO_ROLE_LABEL, evaluate, query, ignoredFilters, drillThrough, decodeKey, encodeKey, lastStats, quant } = VPA;
  const { nf, compact } = Charts;
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const TIME_ATTRS = ['q', 'm', 'om', 'rm', 'im', 'pm', 't'];
  const fmtM = (m, v) => v == null ? '—' : nf(v, m.dec ?? 0) + (m.unit === '%' ? '%' : '');
  const unitOf = m => m.unit === '%' ? '' : m.unit;

  // ================================================================ trạng thái
  const LS = k => { try { return JSON.parse(localStorage.getItem('vpa.' + k)); } catch { return null; } };
  const save = (k, v) => { try { localStorage.setItem('vpa.' + k, JSON.stringify(v)); } catch { } };
  const S = {
    page: 'overview', filters: {}, theme: LS('theme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'),
    nav: LS('nav') || 'full', filt: LS('filt') ?? true,
    ov: { meas: 'sd', by: 'm', split: '', type: 'col', top: 12, sort: { id: 'sd', dir: -1 } },
    pv: { rows: ['abc'], cols: ['q'], vals: ['sd', 'mg'], pf: {}, show: 'value', heat: true, totals: true, top: 0, sort: null, chart: 'col', chartMeas: 'sd', crumbs: [] },
    po: { by: 'v', lag: 'lead', top: 12, search: '', sort: { k: 'lead', dir: -1 }, binFilter: null },
    inv: { by: 'city', meas: 'iq', sort: { id: 'iq1', dir: -1 } },
    dq: 'all',
  };
  const PAGES = [
    { id: 'overview', ic: '◎', label: 'Tổng quan', kind: 'Chiến lược', sec: 'Theo dõi' },
    { id: 'olap', ic: '⊞', label: 'Khám phá OLAP', kind: 'Phân tích · tự phục vụ', sec: 'Phân tích' },
    { id: 'po', ic: '⇄', label: 'Đơn mua & giao nhận', kind: 'Tác nghiệp · accumulating snapshot' },
    { id: 'inv', ic: '▦', label: 'Tồn kho', kind: 'Tác nghiệp · periodic snapshot' },
    { id: 'bus', ic: '✓', label: 'Ma trận bus & chất lượng', kind: 'Quản trị dữ liệu', sec: 'Kho dữ liệu' },
  ];

  // ================================================================ bộ lọc toàn cục (slice & dice)
  const filters = () => S.filters;
  function merged(...more) {
    const out = {};
    for (const src of [S.filters, ...more]) for (const a in src) {
      const set = src[a]; if (!set || !set.size) continue;
      out[a] = out[a] ? new Set([...out[a]].filter(k => set.has(k))) : new Set(set);
    }
    return out;
  }
  function setFilter(a, keys) { if (!keys || !keys.length) delete S.filters[a]; else S.filters[a] = new Set(keys); render(); }
  function toggleFilter(a, k) {
    const s = new Set(S.filters[a] || []);
    s.has(k) ? s.delete(k) : s.add(k);
    setFilter(a, [...s]);
  }
  const memberLabel = (a, k) => ATTR[a].lab(k);

  // ================================================================ khung: menu, theme, phím tắt
  function applyShell() {
    document.documentElement.dataset.theme = S.theme;
    const app = $('#app');
    app.classList.toggle('nav-mini', S.nav === 'mini');
    app.classList.toggle('nav-hidden', S.nav === 'hidden');
    app.classList.toggle('filt-hidden', !S.filt);
    $('#btnFilt').classList.toggle('on', S.filt);
    $('#btnTheme').textContent = S.theme === 'dark' ? '☀' : '☾';
    save('theme', S.theme); save('nav', S.nav); save('filt', S.filt);
  }
  function buildMenu() {
    $('#menu').innerHTML = PAGES.map((p, i) => `${p.sec ? `<div class="sec">${p.sec}</div>` : ''}<a href="#${p.id}" data-p="${p.id}" title="${esc(p.label)} (phím ${i + 1})"><span class="ic">${p.ic}</span><span class="lbl">${esc(p.label)}</span><span class="kbd lbl">${i + 1}</span></a>`).join('');
    $('#navFoot').innerHTML = `Kỳ: 01/01–31/12/2024<br>Dữ liệu dựng: ${esc(VPA.D.built_at.slice(0, 10))}<br><span style="color:var(--warn)">⚠ Thiếu dòng bán 27/03, 24/11</span>`;
  }
  function go(p) { if (!PAGES.find(x => x.id === p)) p = 'overview'; if (S.page !== p) $('#main').scrollTop = 0; S.page = p; if (location.hash !== '#' + p) history.replaceState(null, '', '#' + p); render(); }
  const cycleNav = () => { S.nav = S.nav === 'full' ? 'mini' : S.nav === 'mini' ? 'hidden' : 'full'; applyShell(); rerenderSoon(); };

  // ================================================================ thanh lọc
  const FILTER_UI = [
    { a: 'c', label: 'Nhóm hàng', kind: 'seg' },
    { a: 'b', label: 'Phân khúc giá' }, { a: 'city', label: 'Thành phố' }, { a: 's', label: 'Cửa hàng' },
    { a: 'abc', label: 'Nhóm NCC' }, { a: 'v', label: 'Nhà cung cấp' },
  ];
  function buildFilterBar() {
    const f = $('#filt');
    f.innerHTML = `<div class="fgrp"><span>Tháng</span><div class="months" id="fMonths"></div><button class="link" data-q="all">Cả năm</button><button class="link" data-q="1">Q1</button><button class="link" data-q="2">Q2</button><button class="link" data-q="3">Q3</button><button class="link" data-q="4">Q4</button></div>
      <div class="fgrp"><span>Nhóm hàng</span><div class="seg" id="fClass"></div></div>
      ${FILTER_UI.filter(x => !x.kind).map(x => `<div class="fgrp"><span>${x.label}</span>${ddHtml('f_' + x.a)}</div>`).join('')}
      <div class="fgrp" title="Role-playing date: chọn ngày nào của đơn mua được hiểu là “Tháng”/“Quý” khi lọc và phân tích fact Đơn mua"><span>Tháng của đơn mua =</span><select class="s" id="fRole">${Object.entries(PO_ROLE_LABEL).map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select></div>`;
    f.addEventListener('click', e => {
      const q = e.target.dataset.q;
      if (q) setFilter('m', q === 'all' ? [] : [1, 2, 3].map(i => (q - 1) * 3 + i));
    });
    $('#fRole').onchange = e => { VPA.state.poRole = e.target.value; render(); };
    for (const x of FILTER_UI.filter(x => !x.kind)) bindDD($('#dd_f_' + x.a), x.a, () => S.filters[x.a], keys => setFilter(x.a, keys));
  }
  function paintFilterBar() {
    const ms = S.filters.m;
    $('#fMonths').innerHTML = Array.from({ length: 12 }, (_, i) => `<button class="${ms && ms.has(i + 1) ? 'on' : ''}" data-m="${i + 1}" title="Bấm để chọn/bỏ tháng; Shift+bấm để chọn khoảng">T${i + 1}</button>`).join('');
    $$('#fMonths button').forEach(b => b.onclick = e => {
      const m = +b.dataset.m;
      if (e.shiftKey && ms && ms.size) { const a = Math.min(...ms, m), z = Math.max(...ms, m); setFilter('m', Array.from({ length: z - a + 1 }, (_, i) => a + i)); }
      else toggleFilter('m', m);
    });
    const cs = S.filters.c;
    $('#fClass').innerHTML = [['', 'Tất cả'], [1, 'Rượu mạnh'], [2, 'Rượu vang']].map(([k, l]) => `<button class="${(k === '' && !cs) || (cs && cs.size === 1 && cs.has(k)) ? 'on' : ''}" data-k="${k}">${l}</button>`).join('');
    $$('#fClass button').forEach(b => b.onclick = () => setFilter('c', b.dataset.k ? [+b.dataset.k] : []));
    for (const x of FILTER_UI.filter(x => !x.kind)) paintDD($('#dd_f_' + x.a), x.a, S.filters[x.a], x.label);
    $('#fRole').value = VPA.state.poRole;
    // chip ở thanh trên
    const chips = Object.entries(S.filters).map(([a, set]) => {
      const labs = [...set].sort((x, y) => x - y).map(k => memberLabel(a, k));
      return `<span class="chip" title="${esc(ATTR[a].label)}: ${esc(labs.join(', '))}">${esc(ATTR[a].label)}: <b>${esc(labs.length > 2 ? labs.slice(0, 2).join(', ') + ` +${labs.length - 2}` : labs.join(', '))}</b><button data-x="${a}" title="Bỏ lọc">×</button></span>`;
    });
    $('#chips').innerHTML = chips.join('');
    $$('#chips button').forEach(b => b.onclick = () => setFilter(b.dataset.x, []));
    const n = Object.keys(S.filters).length;
    $('#fCount').hidden = !n; $('#fCount').textContent = n;
  }

  // ---------------- dropdown chọn nhiều thành viên (có tìm kiếm)
  const ddHtml = id => `<div class="dd" id="dd_${id}"><button type="button"></button><div class="ddp"><input placeholder="Tìm…"><div class="list"></div><div class="acts"><button data-act="all">Chọn tất cả hiện thấy</button><button data-act="none">Bỏ chọn</button><button data-act="ok">Xong</button></div></div></div>`;
  function paintDD(dd, a, set, label) {
    const b = dd.querySelector(':scope>button');
    b.textContent = !set || !set.size ? 'Tất cả' : set.size === 1 ? memberLabel(a, [...set][0]) : `${set.size} đã chọn`;
    b.classList.toggle('act', !!(set && set.size)); b.title = label || ATTR[a].label;
  }
  function bindDD(dd, a, getSet, onApply) {
    const btn = dd.querySelector(':scope>button'), inp = dd.querySelector('input'), list = dd.querySelector('.list');
    let draft;
    const members = () => ATTR[a].members().map(k => [k, memberLabel(a, k)]).sort((x, y) => a === 'v' || a === 'city' ? x[1].localeCompare(y[1]) : x[0] - y[0]);
    const paint = () => {
      const q = inp.value.trim().toLowerCase();
      list.innerHTML = members().filter(([, l]) => l.toLowerCase().includes(q)).map(([k, l]) => `<label><input type="checkbox" value="${k}" ${draft.has(k) ? 'checked' : ''}>${esc(l)}</label>`).join('') || '<div class="hint" style="padding:6px">Không tìm thấy</div>';
    };
    btn.onclick = e => {
      e.stopPropagation(); const open = !dd.classList.contains('open');
      $$('.dd.open').forEach(x => x.classList.remove('open'));
      if (open) { draft = new Set(getSet() || []); inp.value = ''; paint(); dd.classList.add('open'); inp.focus(); }
    };
    inp.oninput = paint;
    list.onchange = e => { const k = +e.target.value; e.target.checked ? draft.add(k) : draft.delete(k); };
    dd.querySelector('.acts').onclick = e => {
      const act = e.target.dataset.act; if (!act) return;
      if (act === 'all') { $$('input[type=checkbox]', list).forEach(c => draft.add(+c.value)); paint(); }
      if (act === 'none') { draft.clear(); paint(); }
      if (act === 'ok') { dd.classList.remove('open'); onApply([...draft]); }
    };
    dd.querySelector('.ddp').onclick = e => e.stopPropagation();
  }
  document.addEventListener('click', () => { $$('.dd.open').forEach(dd => { dd.classList.remove('open'); dd.querySelector('[data-act=ok]')?.click(); }); hideCtx(); });

  // ================================================================ menu ngữ cảnh & modal
  const ctx = $('#ctx');
  function showCtx(e, title, items) {
    e.stopPropagation();
    ctx.innerHTML = `<div class="t">${esc(title)}</div>` + items.map((it, i) => it === '-' ? '<div style="border-top:1px solid var(--line);margin:4px 0"></div>' : `<button data-i="${i}" ${it.disabled ? 'disabled title="' + esc(it.disabled) + '"' : ''}><i>${it.ic || '•'}</i>${esc(it.label)}</button>`).join('');
    ctx.style.display = 'block';
    const x = Math.min(e.clientX, innerWidth - ctx.offsetWidth - 8), y = Math.min(e.clientY, innerHeight - ctx.offsetHeight - 8);
    ctx.style.left = x + 'px'; ctx.style.top = y + 'px';
    ctx.onclick = ev => { ev.stopPropagation(); const b = ev.target.closest('button'); if (!b || b.disabled) return; hideCtx(); items[+b.dataset.i].fn(); };
  }
  function hideCtx() { ctx.style.display = 'none'; }
  function openModal(title, html, tools = '') {
    $('#mTitle').textContent = title; $('#mBody').innerHTML = html; $('#mTools').innerHTML = tools; $('#modal').classList.add('on');
  }
  const closeModal = () => $('#modal').classList.remove('on');
  $('#mClose').onclick = closeModal;
  $('#modal').onclick = e => { if (e.target.id === 'modal') closeModal(); };

  // Các hành động OLAP trên một thành viên chiều — dùng chung cho biểu đồ, bảng, pivot
  function memberActions(a, k, opt = {}) {
    const lab = memberLabel(a, k), child = ATTR[a].child, items = [];
    items.push({ ic: '⛃', label: (S.filters[a]?.has(k) ? 'Bỏ lọc ' : 'Lọc toàn trang theo ') + `“${lab}” (slice)`, fn: () => toggleFilter(a, k) });
    items.push({ ic: '⊘', label: `Loại “${lab}” khỏi phân tích (dice)`, fn: () => { const rest = ATTR[a].members().filter(x => x !== k && (!S.filters[a] || S.filters[a].has(x))); if (!rest.length) return alert('Không thể loại thành viên cuối cùng: khối sẽ rỗng.'); setFilter(a, rest); } });
    if (child) items.push({ ic: '↓', label: `Drill-down: “${lab}” → ${ATTR[child].label}`, fn: () => { opt.onDrill ? opt.onDrill(child) : null; setFilter(a, [k]); } });
    else items.push({ ic: '↓', label: 'Drill-down', disabled: 'Đây là cấp thấp nhất của phân cấp', fn: () => { } });
    if (ATTR[a].parent && opt.onRollup) items.push({ ic: '↑', label: `Roll-up lên ${ATTR[ATTR[a].parent].label}`, fn: opt.onRollup });
    items.push('-');
    for (const f of opt.facts || ['sales']) items.push({ ic: '☰', label: `Drill-through: dòng chi tiết ${FACT[f].label}`, disabled: FACT[f].attrs.includes(a) ? null : `${ATTR[a].label} không thuộc fact ${FACT[f].label}`, fn: () => showDrillThrough(f, merged({ [a]: new Set([k]) }), lab) });
    items.push({ ic: '⊞', label: 'Mở trong Khám phá OLAP', fn: () => { S.pv.rows = [child || a]; S.pv.cols = []; S.pv.pf = { [a]: new Set([k]) }; S.pv.crumbs = []; go('olap'); } });
    return items;
  }

  // ---------------- drill-through: xuống dòng chi tiết nhất đang có
  function showDrillThrough(fact, f, title) {
    const r = drillThrough(fact, f, 500);
    let head, rows, csv;
    if (r.kind === 'po') {
      head = ['Số PO', 'NCC', 'Ngày đặt', 'Nhận lô đầu', 'Nhận đủ', 'Hóa đơn', 'Thanh toán', 'Lead', 'Trả tiền', 'Giá trị (USD)', 'Phí VC', 'Ghép'];
      const arr = r.rows.map(o => { const x = o.r; return [x[P.id], VPA.VEND[x[P.v]][1], x[P.od], x[P.fd], x[P.ld], x[P.idt], x[P.pd], x[P.lead], x[P.pay], x[P.dol], x[P.fr], x[P.rematch] ? 'Ghép lại' : 'Khớp']; });
      rows = arr.map(a => `<tr class="clk" data-po="${a[0]}">${a.map((c, i) => `<td class="${[0, 7, 8, 9, 10].includes(i) ? 'n' : ''}">${esc(typeof c === 'number' && i >= 9 ? nf(c, 2) : c)}</td>`).join('')}</tr>`);
      csv = [head, ...arr];
    } else {
      const c = r.cube.col, inv = fact === 'inv';
      head = [inv ? 'Ảnh' : 'Tháng', 'Cửa hàng', 'Nhà cung cấp', 'Nhóm hàng', 'Phân khúc', inv ? 'Tồn (chai)' : 'Số lượng', inv ? 'Giá trị (USD)' : 'Thành tiền (USD)'];
      const arr = r.rows.map(i => [inv ? ATTR.t.lab(c.t[i]) : ATTR.m.lab(c.m[i]), ATTR.s.lab(c.s[i]), ATTR.v.lab(c.v[i]), ATTR.c.lab(c.c[i]), ATTR.b.lab(c.b[i]), c.q[i], c.d[i] / 100]);
      rows = arr.map(a => `<tr>${a.map((x, i) => `<td class="${i >= 5 ? 'n' : ''}">${esc(i === 5 ? nf(x) : i === 6 ? nf(x, 2) : x)}</td>`).join('')}</tr>`);
      csv = [head, ...arr];
    }
    openModal(`Drill-through · ${FACT[fact].label} · ${title}`,
      `<div class="pad" style="padding-bottom:4px"><div class="note">Hiển thị ${nf(r.rows.length)} / ${nf(r.total)} dòng ở grain chi tiết nhất của fact <b>${FACT[fact].label}</b> (${esc(FACT[fact].grain)}), sắp theo giá trị giảm dần. Bộ lọc đang áp dụng được giữ nguyên.</div></div>
       <div class="tbl"><table><tr>${head.map((h, i) => `<th class="${i >= 5 ? 'n' : ''}">${h}</th>`).join('')}</tr>${rows.join('')}</table></div>`,
      `<button class="ibtn" id="dtCsv">⇩ CSV</button>`);
    $('#dtCsv').onclick = () => downloadCsv(`drill_through_${fact}.csv`, csv);
    $$('#mBody tr[data-po]').forEach(tr => tr.onclick = () => showPO(+tr.dataset.po));
  }
  function showPO(id) {
    const o = PO.find(x => x.r[P.id] === id); if (!o) return;
    const x = o.r, steps = [['Đặt hàng', x[P.od]], ['Nhận lô đầu', x[P.fd]], ['Nhận đủ', x[P.ld]], ['Hóa đơn', x[P.idt]], ['Thanh toán', x[P.pd]]];
    const tot = o.cycle || 1;
    openModal(`Đơn mua PO ${id} · ${VPA.VEND[x[P.v]][1]}`, `<div class="pad">
      <div style="display:flex;height:34px;border-radius:8px;overflow:hidden;margin:6px 0 4px">${o.lag.map((d, i) => `<div title="${steps[i][0]} → ${steps[i + 1][0]}: ${d} ngày" style="flex:${Math.max(d, 0.4)};background:var(--s${i + 1});color:#fff;font-size:11px;display:grid;place-items:center">${d} ng</div>`).join('')}</div>
      <div style="display:flex;justify-content:space-between;font-size:11px;color:var(--muted)">${steps.map(s => `<span><b style="color:var(--ink)">${s[0]}</b><br>${esc(s[1])}</span>`).join('')}</div>
      <table style="margin-top:14px"><tr><th>Thuộc tính</th><th>Giá trị</th></tr>
      ${[['Tổng chu trình đặt → trả', tot + ' ngày'], ['Số dòng hàng / số sản phẩm', `${nf(x[P.nbr])} sản phẩm`], ['Số cửa hàng nhận', x[P.nst]], ['Số lượng', nf(x[P.qty])], ['Giá trị', nf(x[P.dol], 2) + ' USD'], ['Phí vận chuyển', nf(x[P.fr], 2) + ' USD (' + nf(x[P.fr] / x[P.dol] * 100, 2) + '%)'], ['Hóa đơn', x[P.rematch] ? 'Ghép lại theo NCC + SL + tiền (số PO trên hóa đơn bị xáo trộn)' : 'Khớp số PO'], ['Duyệt', x[P.appr] ? 'Đã duyệt' : 'Chưa ghi nhận']].map(r => `<tr><td>${r[0]}</td><td>${esc(r[1])}</td></tr>`).join('')}</table>
      <p class="hint">Mỗi PO là một dòng của accumulating snapshot: dòng được tạo khi đặt hàng và được cập nhật ở mỗi mốc (Kimball ch.6).</p></div>`);
  }
  function downloadCsv(name, rows) {
    const s = '﻿' + rows.map(r => r.map(c => { let v = String(c ?? ''); if (typeof c === 'string' && /^[=+\-@\t\r]/.test(v)) v = "'" + v; return /[",;\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v; }).join(',')).join('\n');
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([s], { type: 'text/csv' })); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }

  // ================================================================ tiện ích truy vấn cho biểu đồ/bảng
  const attrsFor = ids => Object.keys(ATTR).filter(a => ids.every(id => MEAS_BY[id].facts.every(f => FACT[f].attrs.includes(a))));
  function sortedMembers(a, keys, valOf, top, dir = -1) {
    let ks = [...keys];
    if (TIME_ATTRS.includes(a)) ks.sort((x, y) => x - y);
    else ks.sort((x, y) => dir * ((valOf(x) ?? -Infinity) - (valOf(y) ?? -Infinity)));
    if (top && !TIME_ATTRS.includes(a)) ks = ks.slice(0, top);
    return ks;
  }
  function measOptions(sel, ids = MEAS.map(m => m.id)) {
    const groups = [...new Set(ids.map(id => MEAS_BY[id].group))];
    return groups.map(g => `<optgroup label="${g}">${ids.filter(id => MEAS_BY[id].group === g).map(id => `<option value="${id}" ${id === sel ? 'selected' : ''}>${esc(MEAS_BY[id].label)}</option>`).join('')}</optgroup>`).join('');
  }
  function attrOptions(sel, list, none) {
    const groups = [...new Set(list.map(a => ATTR[a].group))];
    return (none ? `<option value="">${none}</option>` : '') + groups.map(g => `<optgroup label="${g}">${list.filter(a => ATTR[a].group === g).map(a => `<option value="${a}" ${a === sel ? 'selected' : ''}>${esc(ATTR[a].label)}</option>`).join('')}</optgroup>`).join('');
  }
  function segHtml(cur, opts) { return opts.map(([k, l, t]) => `<button data-k="${k}" class="${k === cur ? 'on' : ''}" title="${t || l}">${l}</button>`).join(''); }
  function heatBg(v, lo, hi) { if (v == null || hi <= lo) return ''; const a = 0.08 + 0.5 * (v - lo) / (hi - lo); return `background:rgba(var(--heat),${a.toFixed(3)})`; }

  // Bảng so sánh nhiều chỉ số theo một chiều (drill-across) — dùng ở Tổng quan và Tồn kho
  function compareTable(host, a, ids, sort, onSort, opt = {}) {
    const ev = evaluate([a], ids, filters());
    const valOf = (k, id) => ev.value(k, id).v;
    let keys = [...new Set(ev.keys)];
    keys.sort((x, y) => sort.id === '_lab' ? sort.dir * memberLabel(a, x).localeCompare(memberLabel(a, y)) : TIME_ATTRS.includes(a) && !sort.user ? x - y : sort.dir * ((valOf(x, sort.id) ?? -Infinity) - (valOf(y, sort.id) ?? -Infinity)));
    // Sắp theo chỉ số tỷ lệ: hạng mục có quy mô < 1% hạng mục lớn nhất bị đẩy xuống cuối và làm mờ (vẫn giữ trong bảng)
    const small = new Set(), sm = MEAS_BY[sort.id];
    if (sm && !sm.add && !TIME_ATTRS.includes(a)) {
      const sid = { sales: 'sd', recv: 'rd', inv: 'iq1', po: 'pn' }[sm.facts[0]], evs = evaluate([a], [sid], filters());
      const sz = k => evs.value(k, sid).v || 0, mx = Math.max(0, ...keys.map(sz));
      keys.forEach(k => { if (sz(k) < 0.01 * mx) small.add(k); });
      keys = [...keys.filter(k => !small.has(k)), ...keys.filter(k => small.has(k))];
    }
    const tot = evaluate([], ids, filters());
    const rng = Object.fromEntries(ids.map(id => { const vs = keys.map(k => valOf(k, id)).filter(v => v != null); return [id, [Math.min(...vs), Math.max(...vs)]]; }));
    const sel = S.filters[a];
    const head = `<tr><th class="sort" data-s="_lab">${esc(ATTR[a].label)}${sort.id === '_lab' ? `<span class="ar">${sort.dir > 0 ? '▲' : '▼'}</span>` : ''}</th>${ids.map(id => { const m = MEAS_BY[id]; return `<th class="n sort" data-s="${id}" title="${esc(m.group)} · ${esc(m.unit)}">${esc(m.label)}${unitOf(m) ? `<br><small>${esc(unitOf(m))}</small>` : ''}${sort.id === id ? `<span class="ar">${sort.dir > 0 ? '▲' : '▼'}</span>` : ''}</th>`; }).join('')}</tr>`;
    const body = keys.map(k => `<tr class="clk ${sel && sel.has(k) ? 'sel' : ''}" data-k="${k}"${small.has(k) ? ' style="opacity:.5"' : ''}><td title="${esc(memberLabel(a, k))}${small.has(k) ? ' · quy mô < 1% hạng mục lớn nhất, xếp cuối' : ''}">${esc(memberLabel(a, k))}</td>${ids.map(id => {
      const r = ev.value(k, id); if (r.na) return `<td class="na" title="${esc(r.na)}">n/a</td>`;
      return `<td class="n" style="${opt.heat !== false ? heatBg(r.v, ...rng[id]) : ''}">${fmtM(MEAS_BY[id], r.v)}</td>`;
    }).join('')}</tr>`).join('');
    const totRow = `<tr class="tot"><td>Tổng (${nf(keys.length)})</td>${ids.map(id => { const r = tot.value(0, id); return `<td class="n">${r.na ? '' : fmtM(MEAS_BY[id], r.v)}</td>`; }).join('')}</tr>`;
    host.innerHTML = `<table>${head}${body}${totRow}</table>`;
    $$('th.sort', host).forEach(th => th.onclick = () => { const id = th.dataset.s; onSort({ id, dir: sort.id === id ? -sort.dir : (id === '_lab' ? 1 : -1), user: true }); });
    $$('tr.clk', host).forEach(tr => tr.onclick = e => showCtx(e, memberLabel(a, +tr.dataset.k), memberActions(a, +tr.dataset.k, { facts: opt.facts, onDrill: opt.onDrill, onRollup: opt.onRollup })));
    return { keys, ev, csv: [[ATTR[a].label, ...ids.map(id => `${MEAS_BY[id].label} (${MEAS_BY[id].unit})`)], ...keys.map(k => [memberLabel(a, k), ...ids.map(id => ev.value(k, id).v ?? '')])] };
  }

  // ================================================================ trang 1: Tổng quan
  const KPI = [
    { id: 'sd', label: 'Doanh thu', scale: 1e3, unit: 'tr USD', dec: 1 },
    { id: 'rd', label: 'Tiền mua', scale: 1e3, unit: 'tr USD', dec: 1 },
    { id: 'gp', label: 'Chênh lệch bán – mua', scale: 1e3, unit: 'tr USD', dec: 1 },
    { id: 'mg', label: 'Biên bán – mua', unit: '%', dec: 1 },
    { id: 'turn', label: 'Vòng quay tồn', unit: 'vòng/năm', dec: 2 },
    { id: 'plead', label: 'Lead time TB', unit: 'ngày', dec: 1 },
  ];
  const KPI_NOTE = { sd: 'theo ngày bán', rd: 'theo ngày nhận hàng', gp: 'chưa trừ biến động tồn', mg: '(DT − tiền mua) ÷ DT', turn: 'SL bán ÷ tồn bình quân', plead: 'đặt → nhận đủ, theo PO' };
  let ovCsv = null;
  function renderOverview() {
    const ids = KPI.map(k => k.id), tot = evaluate([], ids, filters());
    $('#kpis').innerHTML = KPI.map(k => {
      const m = MEAS_BY[k.id], r = tot.value(0, k.id), v = r.v == null ? null : r.v / (k.scale || 1);
      return `<button class="kpi ${S.ov.meas === k.id ? 'on' : ''}" style="--c:var(--${m.color})" data-id="${k.id}" title="Bấm để phân tích chỉ số này"><div class="l">${k.label}</div><div class="v">${v == null ? '—' : nf(v, k.dec)} <small>${k.unit}</small></div><div class="d">${KPI_NOTE[k.id]}</div></button>`;
    }).join('');
    $$('#kpis .kpi').forEach(b => b.onclick = () => { S.ov.meas = b.dataset.id; S.ov.sort = { id: b.dataset.id, dir: -1 }; if (!attrsFor([S.ov.meas]).includes(S.ov.by)) S.ov.by = attrsFor([S.ov.meas])[0]; render(); });

    const m = MEAS_BY[S.ov.meas], okAttrs = attrsFor([S.ov.meas]).filter(a => a !== 't' || m.semi);
    if (!okAttrs.includes(S.ov.by)) S.ov.by = okAttrs.includes('m') ? 'm' : okAttrs[0];
    if (S.ov.split && (!okAttrs.includes(S.ov.split) || S.ov.split === S.ov.by)) S.ov.split = '';
    $('#ovMeas').innerHTML = measOptions(S.ov.meas);
    $('#ovBy').innerHTML = attrOptions(S.ov.by, okAttrs);
    $('#ovSplit').innerHTML = attrOptions(S.ov.split, okAttrs.filter(a => a !== S.ov.by && ['c', 'b', 'abc', 'q', 't', 'match', 'multi', 'appr', 'city'].includes(a)), '— không tách —');
    $('#ovType').innerHTML = segHtml(S.ov.type, [['col', '▮▮', 'Cột'], ['bar', '☰', 'Thanh ngang'], ['line', '╱', 'Đường'], ['stack', '▥', 'Cột chồng'], ['stack100', '%', 'Cột chồng 100%']]);
    $('#ovTop').innerHTML = [5, 10, 12, 20, 40, 0].map(n => `<option value="${n}" ${n === S.ov.top ? 'selected' : ''}>${n ? 'Top ' + n : 'Tất cả'}</option>`).join('');
    const a = S.ov.by, sp = S.ov.split;
    $('#ovTitle').textContent = `${m.label} theo ${ATTR[a].label.toLowerCase()}${sp ? ' · tách theo ' + ATTR[sp].label.toLowerCase() : ''}`;
    const ign = ignoredFilters([S.ov.meas], filters());
    const subHtml = () => `Đơn vị: ${esc(m.unit)} · ${m.add ? 'cộng được' : m.semi ? 'bán cộng dồn (không cộng qua thời gian)' : 'không cộng được — tính lại từ các thành phần'}` + (ign.length ? ` · <span style="color:var(--warn)">⚠ bộ lọc ${ign.map(([f, x]) => x.map(y => ATTR[y].label).join(', ') + ' không áp dụng cho ' + FACT[f].label).join('; ')}</span>` : '') + ' · bấm cột để lọc, drill-down, drill-through' + (hiddenSmall ? ` · đã ẩn ${hiddenSmall} hạng mục có quy mô < 1% hạng mục lớn nhất` : '');
    const ev1 = evaluate([a], [m.id], filters());
    // Chỉ số tỷ lệ: ẩn hạng mục quá nhỏ (< 1% hạng mục lớn nhất theo quy mô của fact) để xếp hạng không bị nhiễu
    let cand = ev1.keys, hiddenSmall = 0;
    if (!m.add && !TIME_ATTRS.includes(a)) {
      const SIZE = { sales: 'sd', recv: 'rd', inv: 'iq1', po: 'pn' }, sid = SIZE[m.facts[0]], evs = evaluate([a], [sid], filters());
      const sz = k => evs.value(k, sid).v || 0, mx = Math.max(0, ...cand.map(sz));
      const kept = cand.filter(k => sz(k) >= 0.01 * mx); hiddenSmall = cand.length - kept.length; cand = kept;
    }
    const keys = sortedMembers(a, cand, k => ev1.value(k, m.id).v, S.ov.top);
    $('#ovSub').innerHTML = subHtml();
    let series;
    if (sp) {
      const ev2 = evaluate([a, sp], [m.id], filters());
      const spKeys = [...new Set(ev2.keys.map(k => decodeKey(k, 2)[1]))].sort((x, y) => x - y);
      series = spKeys.map(s2 => ({ key: s2, label: memberLabel(sp, s2), values: keys.map(k => ev2.value(encodeKey([k, s2]), m.id).v) }));
    } else series = [{ key: m.id, label: m.label, color: `var(--${m.color})`, values: keys.map(k => ev1.value(k, m.id).v) }];
    series.forEach(z => { if (z.color && z.color.startsWith('var(')) z.color = Charts.css(z.color.slice(6, -1)); });
    const type = !sp && S.ov.type.startsWith('stack') ? 'col' : S.ov.type;
    Charts.category($('#ovChart'), {
      type: !TIME_ATTRS.includes(a) && type === 'col' && keys.length > 14 ? 'bar' : type, cats: keys.map(k => ({ key: k, label: memberLabel(a, k) })), series,
      fmt: v => fmtM(m, v), unit: unitOf(m), selected: S.filters[a],
      onClick: (c, e) => showCtx(e, c.label, memberActions(a, c.key, { facts: m.facts, onDrill: ch => { S.ov.by = ch; } })),
    });
    // bảng so sánh drill-across
    const tIds = ['sd', 'rd', 'mg', 'st', 'turn', 'iq1', 'plead'];
    const tblBy = ['t', 'om', 'rm', 'im', 'pm', 'match', 'multi', 'appr'].includes(a) ? 'v' : a;
    $('#ovTblTitle').textContent = `So sánh theo ${ATTR[tblBy].label.toLowerCase()}`;
    const res = compareTable($('#ovTable'), tblBy, tIds, S.ov.sort, s => { S.ov.sort = s; render(); }, { facts: ['sales', 'recv', 'inv', 'po'], onDrill: ch => { S.ov.by = ch; } });
    ovCsv = res.csv;
  }
  $('#ovCsv').onclick = () => ovCsv && downloadCsv('so_sanh.csv', ovCsv);
  $('#ovMeas').onchange = e => { S.ov.meas = e.target.value; S.ov.sort = { id: S.ov.sort.id, dir: -1 }; render(); };
  $('#ovBy').onchange = e => { S.ov.by = e.target.value; render(); };
  $('#ovSplit').onchange = e => { S.ov.split = e.target.value; if (S.ov.split && S.ov.type === 'col') S.ov.type = 'stack'; render(); };
  $('#ovType').onclick = e => { const k = e.target.dataset.k; if (k) { S.ov.type = k; render(); } };
  $('#ovTop').onchange = e => { S.ov.top = +e.target.value; render(); };

  // ================================================================ trang 2: Khám phá OLAP (pivot)
  const PRESETS = [
    ['— Câu hỏi mẫu (chọn để dựng khối) —'],
    ['Doanh thu, tiền mua, biên theo quý?', { rows: ['q'], cols: [], vals: ['sd', 'rd', 'gp', 'mg'] }],
    ['Tháng nào doanh thu cao nhất, theo nhóm hàng?', { rows: ['m'], cols: ['c'], vals: ['sd'], chart: 'stack' }],
    ['Nhóm NCC A/B/C chiếm bao nhiêu % doanh thu?', { rows: ['abc'], cols: [], vals: ['sd', 'share', 'mg'] }],
    ['NCC nào lớn nhưng biên thấp?', { rows: ['v'], cols: [], vals: ['sd', 'mg', 'st'], top: 20, sort: { ck: null, id: 'sd', dir: -1 } }],
    ['Biên theo phân khúc giá × nhóm hàng?', { rows: ['b'], cols: ['c'], vals: ['mg'] }],
    ['Phân khúc nào bán chạy hơn lượng nhập?', { rows: ['c', 'b'], cols: [], vals: ['rq', 'sq', 'st'] }],
    ['Doanh thu từng NCC lớn theo quý?', { rows: ['v'], cols: ['q'], vals: ['sd'], top: 10, sort: { ck: null, id: 'sd', dir: -1 }, chart: 'line' }],
    ['Cơ cấu doanh thu theo phân khúc mỗi quý (%)?', { rows: ['q'], cols: ['b'], vals: ['sd'], show: 'pctRow', chart: 'stack100' }],
    ['Thành phố nào bán nhiều nhất?', { rows: ['city'], cols: [], vals: ['sd', 'sq', 'sp'], top: 15, sort: { ck: null, id: 'sd', dir: -1 } }],
    ['Cửa hàng nào tồn tăng mạnh nhất?', { rows: ['s'], cols: ['t'], vals: ['iq'], top: 15, sort: { ck: 1, id: 'iq', dir: -1 } }],
    ['Vòng quay và số ngày cung ứng theo nhóm hàng?', { rows: ['c', 'b'], cols: [], vals: ['iqa', 'sq', 'turn', 'dos'] }],
    ['Tồn kho đầu và cuối kỳ theo nhóm NCC?', { rows: ['abc'], cols: ['t'], vals: ['iq'], chart: 'col' }],
    ['NCC nào giao hàng chậm nhất (P90)?', { rows: ['v'], cols: [], vals: ['pn', 'plead', 'pp90', 'pleadf'], top: 15, sort: { ck: null, id: 'pp90', dir: -1 } }],
    ['Lead time theo tháng đặt hàng?', { rows: ['om'], cols: [], vals: ['pn', 'plead', 'pp90'], chart: 'line' }],
    ['Tháng nào thanh toán nhiều nhất (role-playing)?', { rows: ['pm'], cols: [], vals: ['pn', 'pdol', 'ppay'] }],
    ['Hóa đơn ghép lại tập trung ở tháng nào?', { rows: ['om'], cols: ['match'], vals: ['pn'], chart: 'stack' }],
    ['Phí vận chuyển có tỷ lệ với giá trị PO?', { rows: ['abc', 'v'], cols: [], vals: ['pdol', 'pfr', 'pfrp'], top: 20 }],
    ['Tỷ lệ PO giao nhiều đợt theo nhóm NCC?', { rows: ['abc'], cols: ['multi'], vals: ['pn'], show: 'pctRow' }],
    ['Thuế tiêu thụ theo nhóm hàng và quý?', { rows: ['q'], cols: ['c'], vals: ['sx'] }],
    ['Giá bán và giá mua bình quân theo phân khúc?', { rows: ['b'], cols: [], vals: ['sp', 'rp', 'mg'] }],
    ['Doanh thu – tiền mua theo tháng (drill-across)?', { rows: ['m'], cols: [], vals: ['sd', 'rd', 'gp'], chart: 'line', chartMeas: 'gp' }],
    ['NCC nào nhập nhiều nhưng bán ít (tồn chậm)?', { rows: ['v'], cols: [], vals: ['rq', 'sq', 'st', 'turn'], top: 20, sort: { ck: null, id: 'st', dir: 1 } }],
    ['Thành phố × nhóm hàng: giá trị tồn cuối?', { rows: ['city'], cols: ['c'], vals: ['iv1'], top: 15, sort: { ck: null, id: 'iv1', dir: -1 } }],
  ];
  function applyPreset(cfg) {
    Object.assign(S.pv, { rows: [], cols: [], vals: ['sd'], pf: {}, show: 'value', top: 0, sort: null, chart: 'col', chartMeas: null, crumbs: [] }, JSON.parse(JSON.stringify(cfg)));
    S.pv.chartMeas = cfg.chartMeas || cfg.vals[0];
    render();
  }
  function buildPresets() {
    $('#preset').innerHTML = PRESETS.map((p, i) => `<option value="${i}">${i ? i + '. ' : ''}${esc(p[0])}</option>`).join('');
    $('#preset').onchange = e => { const p = PRESETS[+e.target.value]; if (p[1]) applyPreset(p[1]); e.target.value = 0; };
  }
  // ---------------- danh sách trường + kéo thả
  function renderFields() {
    const q = ($('#fldSearch').value || '').toLowerCase(), pv = S.pv, used = new Set([...pv.rows, ...pv.cols, ...Object.keys(pv.pf)]);
    const axis = [...pv.rows, ...pv.cols];
    const dimGroups = [...new Set(Object.values(ATTR).map(a => a.group))];
    let h = '<div class="fg"><div class="gh">Chiều <i>(thuộc tính để nhóm, lọc)</i></div>';
    for (const g of dimGroups) {
      const list = Object.values(ATTR).filter(a => a.group === g && a.label.toLowerCase().includes(q)); if (!list.length) continue;
      h += `<div class="sg">${g}</div>` + list.map(a => `<div class="fld dim" draggable="true" data-kind="dim" data-id="${a.id}" style="${a.parent ? 'margin-left:14px' : ''}" title="${a.parent ? 'Cấp con của ' + ATTR[a.parent].label : a.child ? 'Phân cấp: ' + a.label + ' → ' + ATTR[a.child].label : ''}"><span class="ty">◇</span>${esc(a.label)}${used.has(a.id) ? '<span class="used">●</span>' : ''}</div>`).join('');
    }
    h += '</div><div class="fg"><div class="gh">Chỉ số <i>(measure, theo fact)</i></div>';
    for (const g of [...new Set(MEAS.map(m => m.group))]) {
      const list = MEAS.filter(m => m.group === g && m.label.toLowerCase().includes(q)); if (!list.length) continue;
      h += `<div class="sg">${g}</div>` + list.map(m => {
        const bad = m.facts.flatMap(f => axis.filter(a => !FACT[f].attrs.includes(a)));
        return `<div class="fld mea ${bad.length ? 'dis' : ''}" draggable="true" data-kind="mea" data-id="${m.id}" title="${esc(m.unit)} · ${m.add ? 'cộng được' : m.semi ? 'bán cộng dồn' : 'không cộng được'}${bad.length ? ' · không phân tích được theo ' + [...new Set(bad)].map(a => ATTR[a].label).join(', ') : ''}"><span class="ty">Σ</span>${esc(m.label)}${pv.vals.includes(m.id) ? '<span class="used">●</span>' : ''}</div>`;
      }).join('');
    }
    $('#fldList').innerHTML = h + '</div>';
    $$('#fldList .fld').forEach(el => {
      el.ondragstart = e => e.dataTransfer.setData('text/plain', JSON.stringify({ kind: el.dataset.kind, id: el.dataset.id }));
      el.onclick = e => {
        const id = el.dataset.id;
        if (el.dataset.kind === 'mea') showCtx(e, MEAS_BY[id].label, [{ ic: '+', label: pv.vals.includes(id) ? 'Bỏ khỏi Giá trị' : 'Thêm vào Giá trị', fn: () => { pv.vals.includes(id) ? removeFrom('vals', id) : dropTo('vals', { kind: 'mea', id }); } }]);
        else showCtx(e, ATTR[id].label, [['rows', 'Hàng'], ['cols', 'Cột'], ['pf', 'Bộ lọc']].map(([z, l]) => ({ ic: '→', label: 'Đưa vào ' + l, fn: () => dropTo(z, { kind: 'dim', id }) })));
      };
    });
  }
  $('#fldSearch').oninput = renderFields;
  function removeFrom(zone, id) {
    const pv = S.pv;
    if (zone === 'pf') delete pv.pf[id]; else pv[zone] = pv[zone].filter(x => x !== id);
    if (zone === 'vals' && !pv.vals.length) pv.vals = ['sd'];
    pv.sort = null; render();
  }
  function dropTo(zone, item, beforeId) {
    const pv = S.pv;
    if (item.kind === 'mea' && zone !== 'vals') zone = 'vals';
    if (item.kind === 'dim' && zone === 'vals') zone = 'rows';
    if (item.kind === 'dim') {
      pv.rows = pv.rows.filter(x => x !== item.id); pv.cols = pv.cols.filter(x => x !== item.id);
      if (zone === 'pf') { if (!pv.pf[item.id]) pv.pf[item.id] = new Set(); render(); openPfPicker(item.id); return; }
      // bỏ cấp cùng phân cấp khỏi trục kia để tránh lặp
      const arr = pv[zone]; const i = beforeId ? arr.indexOf(beforeId) : -1;
      i >= 0 ? arr.splice(i, 0, item.id) : arr.push(item.id);
    } else {
      pv.vals = pv.vals.filter(x => x !== item.id);
      const i = beforeId ? pv.vals.indexOf(beforeId) : -1;
      i >= 0 ? pv.vals.splice(i, 0, item.id) : pv.vals.push(item.id);
      if (!pv.chartMeas || !pv.vals.includes(pv.chartMeas)) pv.chartMeas = pv.vals[0];
    }
    pv.sort = null; render();
  }
  function openPfPicker(a) {
    const dd = document.createElement('div'); dd.className = 'dd'; dd.innerHTML = ddHtml('pf').replace('<div class="dd" id="dd_pf">', '').replace(/<\/div>$/, '');
    dd.style.position = 'fixed'; const z = $('#zone_pf').getBoundingClientRect(); dd.style.left = z.left + 'px'; dd.style.top = z.bottom + 'px'; dd.style.zIndex = 50;
    document.body.appendChild(dd);
    bindDD(dd, a, () => S.pv.pf[a], keys => { S.pv.pf[a] = new Set(keys); dd.remove(); render(); });
    dd.querySelector(':scope>button').style.display = 'none';
    setTimeout(() => dd.querySelector(':scope>button').click(), 0);
    const obs = new MutationObserver(() => { if (!dd.classList.contains('open')) { obs.disconnect(); dd.remove(); } }); obs.observe(dd, { attributes: true });
  }
  function renderZones() {
    const pv = S.pv;
    const pill = (zone, kind, id) => {
      const lab = kind === 'dim' ? ATTR[id].label : MEAS_BY[id].label;
      const cnt = zone === 'pf' ? (pv.pf[id] && pv.pf[id].size ? `<span class="cnt">${pv.pf[id].size}</span>` : '<span class="hint">(tất cả)</span>') : '';
      return `<span class="pill ${kind}" draggable="true" data-zone="${zone}" data-kind="${kind}" data-id="${id}" title="Kéo để di chuyển · bấm để tùy chọn">${esc(lab)}${cnt}<button class="x" data-rm="${id}" title="Bỏ">×</button></span>`;
    };
    const Z = [['pf', 'Bộ lọc (slice / dice)', Object.keys(pv.pf).map(a => pill('pf', 'dim', a))], ['cols', 'Cột', pv.cols.map(a => pill('cols', 'dim', a))], ['rows', 'Hàng', pv.rows.map(a => pill('rows', 'dim', a))], ['vals', 'Giá trị (measure)', pv.vals.map(m => pill('vals', 'mea', m))]];
    $('#zones').innerHTML = Z.map(([z, l, ps]) => `<div class="zone" id="zone_${z}" data-zone="${z}"><div class="zl"><span>${l}</span></div>${ps.join('') || '<span class="hint">Kéo trường vào đây</span>'}</div>`).join('');
    $$('#zones .zone').forEach(zn => {
      zn.ondragover = e => { e.preventDefault(); zn.classList.add('over'); };
      zn.ondragleave = () => zn.classList.remove('over');
      zn.ondrop = e => {
        e.preventDefault(); zn.classList.remove('over');
        let item; try { item = JSON.parse(e.dataTransfer.getData('text/plain')); } catch { return; }
        if (item.from === 'pf' && zn.dataset.zone !== 'pf') delete pv.pf[item.id];
        const before = e.target.closest('.pill')?.dataset.id;
        dropTo(zn.dataset.zone, item, before !== item.id ? before : undefined);
      };
    });
    $$('#zones .pill').forEach(p => {
      p.ondragstart = e => e.dataTransfer.setData('text/plain', JSON.stringify({ kind: p.dataset.kind, id: p.dataset.id, from: p.dataset.zone }));
      p.onclick = e => {
        if (e.target.dataset.rm) { removeFrom(p.dataset.zone === 'vals' ? 'vals' : p.dataset.zone, e.target.dataset.rm); return; }
        const id = p.dataset.id, zone = p.dataset.zone;
        if (zone === 'pf') return openPfPicker(id);
        if (zone === 'vals') return showCtx(e, MEAS_BY[id].label, [{ ic: '◔', label: 'Vẽ chỉ số này trên biểu đồ', fn: () => { pv.chartMeas = id; render(); } }, { ic: '×', label: 'Bỏ', fn: () => removeFrom('vals', id) }]);
        const a = ATTR[id], items = [];
        if (a.child) items.push({ ic: '↓', label: `Mở rộng xuống ${ATTR[a.child].label} (drill-down)`, fn: () => { pv[zone].splice(pv[zone].indexOf(id) + 1, 0, a.child); pv.cols = zone === 'cols' ? pv.cols : pv.cols.filter(x => x !== a.child); render(); } });
        if (a.parent) items.push({ ic: '↑', label: `Thay bằng ${ATTR[a.parent].label} (roll-up)`, fn: () => { pv[zone] = pv[zone].map(x => x === id ? a.parent : x).filter((x, i, arr) => arr.indexOf(x) === i); render(); } });
        items.push({ ic: '⇄', label: `Chuyển sang ${zone === 'rows' ? 'Cột' : 'Hàng'} (pivot)`, fn: () => dropTo(zone === 'rows' ? 'cols' : 'rows', { kind: 'dim', id }) });
        items.push({ ic: '⛃', label: 'Chuyển vào Bộ lọc', fn: () => dropTo('pf', { kind: 'dim', id }) });
        items.push({ ic: '×', label: 'Bỏ khỏi khối', fn: () => removeFrom(zone, id) });
        showCtx(e, a.label, items);
      };
    });
  }
  function renderPtool() {
    const pv = S.pv;
    const canRoll = pv.crumbs.length || [...pv.rows, ...pv.cols].some(a => ATTR[a].parent);
    $('#ptool').innerHTML = `
      <button class="ibtn" id="pSwap" title="Xoay khối: đổi Hàng ↔ Cột (phím X)">⇄ Xoay hàng/cột</button>
      <button class="ibtn" id="pUp" ${canRoll ? '' : 'disabled'} title="Roll-up: lên một cấp phân cấp (phím U)">↑ Roll-up</button>
      <span class="crumb" id="pCrumb"></span>
      <span style="flex:1"></span>
      <label class="hint">Hiển thị <select class="s" id="pShow">${[['value', 'Giá trị'], ['pctGrand', '% tổng chung'], ['pctRow', '% tổng hàng'], ['pctCol', '% tổng cột']].map(([k, l]) => `<option value="${k}" ${pv.show === k ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
      <label class="hint">Hàng <select class="s" id="pTop">${[0, 5, 10, 15, 20, 30].map(n => `<option value="${n}" ${pv.top === n ? 'selected' : ''}>${n ? 'Top ' + n : 'Tất cả'}</option>`).join('')}</select></label>
      <button class="ibtn ${pv.heat ? 'on' : ''}" id="pHeat" title="Tô màu nhiệt theo giá trị">▦ Nhiệt</button>
      <button class="ibtn ${pv.totals ? 'on' : ''}" id="pTot" title="Hiện dòng/cột tổng">Σ Tổng</button>
      <button class="ibtn" id="pCsv" title="Xuất khối ra CSV">⇩ CSV</button>
      <button class="ibtn" id="pReset" title="Làm lại khối">↺</button>`;
    $('#pCrumb').innerHTML = pv.crumbs.length ? 'Đường drill: ' + pv.crumbs.map((c, i) => `<button data-i="${i}">${esc(ATTR[c.a].label)} = ${esc(memberLabel(c.a, c.k))}</button>`).join(' › ') : '<span class="hint">Bấm tiêu đề hàng/cột để drill-down, slice, drill-through · bấm đúp ô để xem dòng chi tiết</span>';
    $$('#pCrumb button').forEach(b => b.onclick = () => { while (pv.crumbs.length > +b.dataset.i) rollup(); });
    $('#pSwap').onclick = swap;
    $('#pUp').onclick = rollup;
    $('#pShow').onchange = e => { pv.show = e.target.value; render(); };
    $('#pTop').onchange = e => { pv.top = +e.target.value; render(); };
    $('#pHeat').onclick = () => { pv.heat = !pv.heat; render(); };
    $('#pTot').onclick = () => { pv.totals = !pv.totals; render(); };
    $('#pReset').onclick = () => applyPreset({ rows: ['abc'], cols: ['q'], vals: ['sd', 'mg'] });
  }
  function swap() { const pv = S.pv; [pv.rows, pv.cols] = [pv.cols, pv.rows]; pv.sort = null; render(); }
  function rollup() {
    const pv = S.pv, c = pv.crumbs.pop();
    if (c) {
      for (const z of ['rows', 'cols']) pv[z] = pv[z].map(x => x === c.child ? c.a : x);
      // khôi phục đúng bộ lọc trước khi drill (kể cả bộ lọc cấp ngoài thêm cùng lúc)
      for (const [x, prev] of Object.entries(c.prev || {})) { if (prev) pv.pf[x] = new Set(prev); else delete pv.pf[x]; }
    } else {
      for (const z of ['rows', 'cols']) { const i = pv[z].findIndex(a => ATTR[a].parent); if (i >= 0) { pv[z][i] = ATTR[pv[z][i]].parent; pv[z] = pv[z].filter((x, j, arr) => arr.indexOf(x) === j); break; } }
    }
    render();
  }
  function drillInto(zone, a, k, extra = {}) {
    const pv = S.pv, child = ATTR[a].child; if (!child) return;
    const prev = {};
    for (const x of [a, ...Object.keys(extra)]) if (!(x in prev)) prev[x] = pv.pf[x] ? [...pv.pf[x]] : null;
    pv.crumbs.push({ a, k, child, prev });
    for (const x in extra) pv.pf[x] = extra[x];
    pv.pf[a] = new Set([k]);
    pv[zone] = pv[zone].map(x => x === a ? child : x).filter((x, i, arr) => arr.indexOf(x) === i);
    render();
  }
  // ---------------- tính và vẽ khối pivot
  let pvCsv = null;
  function renderPivot() {
    const pv = S.pv, f = merged(pv.pf), R = pv.rows, Cc = pv.cols, nr = R.length, ids = pv.vals;
    const host = $('#pivot');
    const full = evaluate([...R, ...Cc], ids, f), rT = evaluate(R, ids, f), cT = evaluate(Cc, ids, f), gT = evaluate([], ids, f);
    const rowKeysSet = new Set(rT.keys), colKeysSet = new Set(cT.keys);
    for (const k of full.keys) { const parts = decodeKey(k, nr + Cc.length); rowKeysSet.add(encodeKey(parts.slice(0, nr))); colKeysSet.add(encodeKey(parts.slice(nr))); }
    if (!nr) rowKeysSet.add(0); if (!Cc.length) { colKeysSet.clear(); colKeysSet.add(0); }
    let colKeys = [...colKeysSet].sort((x, y) => { const a = decodeKey(x, Cc.length), b = decodeKey(y, Cc.length); for (let i = Cc.length - 1; i >= 0; i--) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    // sắp theo cấp ngoài trước: phần tử đầu là cấp ngoài
    colKeys.sort((x, y) => { const a = decodeKey(x, Cc.length), b = decodeKey(y, Cc.length); for (let i = 0; i < Cc.length; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; });
    const tooManyCols = colKeys.length > 40; if (tooManyCols) colKeys = colKeys.slice(0, 40);
    const fk = (rk, ck) => rk + ck * 256 ** nr;
    const cell = (rk, ck, id) => Cc.length ? full.value(fk(rk, ck), id) : (nr ? rT.value(rk, id) : gT.value(0, id));
    const rowTot = (rk, id) => nr ? rT.value(rk, id) : gT.value(0, id);
    const colTot = (ck, id) => Cc.length ? cT.value(ck, id) : gT.value(0, id);
    const show = (m, v, rk, ck) => {
      if (v == null || pv.show === 'value' || !m.add) return v;
      const base = pv.show === 'pctGrand' || (pv.show === 'pctRow' && rk == null) || (pv.show === 'pctCol' && ck == null) ? gT.value(0, m.id).v : pv.show === 'pctRow' ? rowTot(rk, m.id).v : colTot(ck, m.id).v;
      return base ? v / base * 100 : null;
    };
    const disp = (m, v) => v == null ? '—' : pv.show !== 'value' && m.add ? nf(v, 1) + '%' : fmtM(m, v);
    // sắp hàng
    let rowKeys = [...rowKeysSet];
    const nat = (x, y) => { const a = decodeKey(x, nr), b = decodeKey(y, nr); for (let i = 0; i < nr; i++) if (a[i] !== b[i]) return a[i] - b[i]; return 0; };
    if (pv.sort) {
      const { ck, id, dir } = pv.sort, val = rk => (ck == null || !Cc.length ? rowTot(rk, id) : cell(rk, ck, id)).v ?? -Infinity;
      if (nr > 1) { // giữ nhóm cấp ngoài, sắp trong nhóm
        const outer = rk => decodeKey(rk, nr)[0], outerVal = new Map();
        const o = evaluate([R[0]], [id], f); rowKeys.forEach(rk => outerVal.set(outer(rk), o.value(outer(rk), id).v ?? -Infinity));
        rowKeys.sort((x, y) => outer(x) === outer(y) ? dir * (val(x) - val(y)) : dir * (outerVal.get(outer(x)) - outerVal.get(outer(y))));
      } else rowKeys.sort((x, y) => dir * (val(x) - val(y)));
    } else rowKeys.sort(nat);
    const totalRows = rowKeys.length;
    if (pv.top) rowKeys = rowKeys.slice(0, pv.top);
    // thang màu nhiệt theo từng measure
    const rng = {};
    for (const id of ids) { let lo = Infinity, hi = -Infinity; for (const rk of rowKeys) for (const ck of colKeys) { const v = show(MEAS_BY[id], cell(rk, ck, id).v, rk, ck); if (v != null) { lo = Math.min(lo, v); hi = Math.max(hi, v); } } rng[id] = [lo, hi]; }
    // tiêu đề
    const nm = ids.length, rowHead = R.map(a => `<th rowspan="${Cc.length ? 2 : 1}">${esc(ATTR[a].label)}</th>`).join('') || `<th rowspan="${Cc.length ? 2 : 1}"></th>`;
    const sortAr = (ck, id) => pv.sort && pv.sort.id === id && (pv.sort.ck ?? null) === (ck ?? null) ? `<span class="ar">${pv.sort.dir > 0 ? '▲' : '▼'}</span>` : '';
    const mHead = (ck, id) => { const m = MEAS_BY[id]; return `<th class="n sort" data-ck="${ck ?? ''}" data-id="${id}" title="Bấm để sắp xếp · ${esc(m.unit)}">${esc(m.label)}${pv.show !== 'value' && m.add ? ' %' : unitOf(m) ? ` <small>(${esc(unitOf(m))})</small>` : ''}${sortAr(ck, id)}</th>`; };
    let head;
    if (Cc.length) {
      const cLab = ck => decodeKey(ck, Cc.length).map((k, i) => memberLabel(Cc[i], k)).join(' · ');
      head = `<tr>${rowHead}${colKeys.map(ck => `<th class="cg h" colspan="${nm}" data-ck="${ck}" style="cursor:pointer" title="Bấm để drill-down / slice">${esc(cLab(ck))}</th>`).join('')}${pv.totals ? `<th class="cg" colspan="${nm}">Tổng</th>` : ''}</tr><tr>${colKeys.map(ck => ids.map(id => mHead(ck, id)).join('')).join('')}${pv.totals ? ids.map(id => mHead(null, id)).join('') : ''}</tr>`;
    } else head = `<tr>${rowHead}${ids.map(id => mHead(null, id)).join('')}</tr>`;
    // thân
    let prev = [];
    const body = rowKeys.map(rk => {
      const parts = decodeKey(rk, nr);
      const hc = nr ? parts.map((k, i) => { const rep = prev.length && parts.slice(0, i + 1).every((x, j) => x === prev[j]) && i < nr - 1; return `<td class="h ${rep ? 'rep' : ''}" data-a="${R[i]}" data-k="${k}" title="${esc(memberLabel(R[i], k))}">${esc(memberLabel(R[i], k))}</td>`; }).join('') : '<td class="h">Tổng</td>';
      prev = parts;
      const cells = colKeys.map(ck => ids.map(id => {
        const m = MEAS_BY[id], r = cell(rk, ck, id); if (r.na) return `<td class="na" title="${esc(r.na)}">n/a</td>`;
        const v = show(m, r.v, rk, ck);
        return `<td class="n c" data-rk="${rk}" data-ck="${ck}" data-id="${id}" style="${pv.heat ? heatBg(v, ...rng[id]) : ''}">${disp(m, v)}</td>`;
      }).join('')).join('');
      const tots = pv.totals && Cc.length ? ids.map(id => { const m = MEAS_BY[id], r = rowTot(rk, id); return r.na ? '<td class="na">n/a</td>' : `<td class="n" style="font-weight:700">${disp(m, show(m, r.v, rk, null))}</td>`; }).join('') : '';
      return `<tr>${hc}${cells}${tots}</tr>`;
    }).join('');
    const totRow = pv.totals && nr ? `<tr class="tot"><td colspan="${nr}">Tổng chung${pv.top && totalRows > pv.top ? ` (cả ${nf(totalRows)} hàng)` : ''}</td>${colKeys.map(ck => ids.map(id => { const m = MEAS_BY[id], r = colTot(ck, id); return r.na ? '<td class="na">n/a</td>' : `<td class="n">${disp(m, show(m, r.v, null, ck))}</td>`; }).join('')).join('')}${Cc.length ? ids.map(id => { const m = MEAS_BY[id], r = gT.value(0, id); return `<td class="n">${r.na ? '' : disp(m, show(m, r.v, null, null))}</td>`; }).join('') : ''}</tr>` : '';
    const ign = ignoredFilters(ids, f);
    host.innerHTML = (tooManyCols ? '<div class="note warn">Chỉ hiện 40 cột đầu. Hãy đưa chiều nhiều thành viên vào Hàng hoặc thêm bộ lọc.</div>' : '') +
      (ign.length ? `<div class="note warn" style="margin-bottom:6px">⚠ ${ign.map(([fa, x]) => `Bộ lọc <b>${x.map(y => esc(ATTR[y].label)).join(', ')}</b> không áp dụng cho fact <b>${FACT[fa].label}</b> (chiều không có trong fact này).`).join(' ')}</div>` : '') +
      `<table>${head}${body}${totRow}</table>`;
    // tương tác
    $$('th.sort', host).forEach(th => th.onclick = () => { const ck = th.dataset.ck === '' ? null : +th.dataset.ck, id = th.dataset.id; pv.sort = pv.sort && pv.sort.id === id && (pv.sort.ck ?? null) === ck ? (pv.sort.dir < 0 ? { ck, id, dir: 1 } : null) : { ck, id, dir: -1 }; render(); });
    $$('td.h[data-a]', host).forEach(td => td.onclick = e => headerMenu(e, 'rows', td.dataset.a, +td.dataset.k));
    $$('th.cg.h', host).forEach(th => th.onclick = e => {
      const parts = decodeKey(+th.dataset.ck, Cc.length), i = Cc.length - 1; headerMenu(e, 'cols', Cc[i], parts[i], Object.fromEntries(Cc.slice(0, i).map((a, j) => [a, new Set([parts[j]])])));
    });
    $$('td.c', host).forEach(td => {
      const filt = () => { const rk = +td.dataset.rk, ck = +td.dataset.ck, o = {}; decodeKey(rk, nr).forEach((k, i) => o[R[i]] = new Set([k])); if (Cc.length) decodeKey(ck, Cc.length).forEach((k, i) => o[Cc[i]] = new Set([k])); return o; };
      const title = () => { const rk = +td.dataset.rk, ck = +td.dataset.ck; return [...decodeKey(rk, nr).map((k, i) => memberLabel(R[i], k)), ...(Cc.length ? decodeKey(ck, Cc.length).map((k, i) => memberLabel(Cc[i], k)) : [])].join(' · ') || 'Tổng'; };
      td.ondblclick = () => hideCtx() || showDrillThrough(MEAS_BY[td.dataset.id].facts[0], merged(pv.pf, filt()), title());
      td.onclick = e => showCtx(e, `${title()} · ${MEAS_BY[td.dataset.id].label}`, [
        ...MEAS_BY[td.dataset.id].facts.map(fa => ({ ic: '☰', label: `Drill-through: dòng chi tiết ${FACT[fa].label}`, fn: () => showDrillThrough(fa, merged(pv.pf, filt()), title()) })),
        { ic: '⛃', label: 'Lọc toàn trang theo ô này (slice)', fn: () => { const o = filt(); for (const a in o) S.filters[a] = o[a]; render(); } },
      ]);
    });
    // CSV
    pvCsv = [[...R.map(a => ATTR[a].label), ...(Cc.length ? colKeys.flatMap(ck => ids.map(id => decodeKey(ck, Cc.length).map((k, i) => memberLabel(Cc[i], k)).join(' · ') + ' | ' + MEAS_BY[id].label)) : ids.map(id => MEAS_BY[id].label))],
      ...rowKeys.map(rk => [...decodeKey(rk, nr).map((k, i) => memberLabel(R[i], k)), ...colKeys.flatMap(ck => ids.map(id => show(MEAS_BY[id], cell(rk, ck, id).v, rk, ck) ?? ''))])];
    // biểu đồ của khối
    renderPivotChart(rowKeys, colKeys, cell, show);
  }
  function headerMenu(e, zone, a, k, extra = {}) {
    const items = memberActions(a, k, { facts: [...new Set(S.pv.vals.flatMap(id => MEAS_BY[id].facts))] });
    items[0] = { ic: '⛃', label: `Chỉ giữ “${memberLabel(a, k)}” trong khối (slice)`, fn: () => { S.pv.pf[a] = new Set([k]); render(); } };
    items[1] = { ic: '⊘', label: `Loại “${memberLabel(a, k)}” khỏi khối (dice)`, fn: () => { const rest = ATTR[a].members().filter(x => x !== k && (!S.pv.pf[a] || !S.pv.pf[a].size || S.pv.pf[a].has(x))); if (!rest.length) return alert('Không thể loại thành viên cuối cùng: khối sẽ rỗng.'); S.pv.pf[a] = new Set(rest); render(); } };
    const child = ATTR[a].child;
    if (child) {
      items[2] = { ic: '↓', label: `Drill-down: “${memberLabel(a, k)}” → ${ATTR[child].label}`, fn: () => drillInto(zone, a, k, extra) };
      items.splice(3, 0, { ic: '⤓', label: `Mở rộng mọi ${ATTR[a].label.toLowerCase()} xuống ${ATTR[child].label}`, fn: () => { const z = S.pv[zone]; if (!z.includes(child)) z.splice(z.indexOf(a) + 1, 0, child); render(); } });
    }
    if (ATTR[a].parent) items.splice(3, 0, { ic: '↑', label: `Roll-up lên ${ATTR[ATTR[a].parent].label}`, fn: () => { S.pv[zone] = S.pv[zone].map(x => x === a ? ATTR[a].parent : x).filter((x, i, arr) => arr.indexOf(x) === i); render(); } });
    const tIdx = items.findIndex(it => it.label && it.label.startsWith('Mở trong'));
    if (tIdx >= 0) items[tIdx] = { ic: '⛃', label: `Lọc toàn bộ dashboard theo “${memberLabel(a, k)}”`, fn: () => toggleFilter(a, k) };
    showCtx(e, `${ATTR[a].label}: ${memberLabel(a, k)}`, items);
  }
  function renderPivotChart(rowKeys, colKeys, cell, show) {
    const pv = S.pv, R = pv.rows, Cc = pv.cols, nr = R.length;
    if (!pv.vals.includes(pv.chartMeas)) pv.chartMeas = pv.vals[0];
    const m = MEAS_BY[pv.chartMeas];
    $('#pchartTool').innerHTML = `<b style="font-size:12px">Biểu đồ của khối</b><select class="s" id="pcMeas">${pv.vals.map(id => `<option value="${id}" ${id === pv.chartMeas ? 'selected' : ''}>${esc(MEAS_BY[id].label)}</option>`).join('')}</select>
      <div class="seg" id="pcType">${segHtml(pv.chart, [['col', '▮▮', 'Cột'], ['bar', '☰', 'Thanh'], ['line', '╱', 'Đường'], ['stack', '▥', 'Chồng'], ['stack100', '%', 'Chồng 100%'], ['none', '✕', 'Ẩn biểu đồ']])}</div>
      <span class="hint">Danh mục = hàng (tối đa 30), chuỗi = cột (tối đa 10) · bấm danh mục để drill-down</span>`;
    $('#pcMeas').onchange = e => { pv.chartMeas = e.target.value; render(); };
    $('#pcType').onclick = e => { const k = e.target.dataset.k; if (k) { pv.chart = k; render(); } };
    const host = $('#pchart');
    host.style.display = pv.chart === 'none' ? 'none' : '';
    if (pv.chart === 'none') return;
    const rk = rowKeys.slice(0, 30), ck = colKeys.slice(0, 10);
    const cats = rk.map(k => ({ key: k, label: nr ? decodeKey(k, nr).map((x, i) => memberLabel(R[i], x)).join(' · ') : 'Tổng' }));
    const pal = ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'].map(Charts.css);
    const series = Cc.length ? ck.map((c, j) => ({ key: c, label: decodeKey(c, Cc.length).map((x, i) => memberLabel(Cc[i], x)).join(' · '), color: pal[j % 8], values: rk.map(r => show(m, cell(r, c, m.id).v, r, c)) }))
      : [{ key: m.id, label: m.label, color: Charts.css(m.color), values: rk.map(r => show(m, cell(r, 0, m.id).v, r, 0)) }];
    Charts.category(host, {
      type: pv.chart, cats, series, unit: pv.show !== 'value' && m.add ? '%' : unitOf(m), fmt: v => v == null ? '—' : pv.show !== 'value' && m.add ? nf(v, 1) + '%' : fmtM(m, v),
      onClick: nr ? ((c, e) => { const parts = decodeKey(c.key, nr), i = nr - 1; headerMenu(e, 'rows', R[i], parts[i], Object.fromEntries(R.slice(0, i).map((a, j) => [a, new Set([parts[j]])]))); }) : null,
    });
  }
  function renderOlap() { renderFields(); renderZones(); renderPtool(); renderPivot(); }
  document.addEventListener('click', e => { if (e.target.id === 'pCsv' && pvCsv) downloadCsv('khoi_olap.csv', pvCsv); });

  // ================================================================ trang 3: Đơn mua (accumulating snapshot)
  const LAGS = { lead: ['Lead time: đặt → nhận đủ', o => o.r[P.lead]], leadF: ['Đặt → nhận lô đầu', o => o.r[P.leadF]], pay: ['Hóa đơn → thanh toán', o => o.r[P.pay]], cycle: ['Toàn chu trình: đặt → thanh toán', o => o.cycle] };
  let poRowsCache = [];
  function poFiltered() { const r = query('po', [], filters()).get(0); return r ? r.ids : []; }
  function renderPO() {
    const rows = poFiltered(), n = rows.length;
    const avg = g => n ? rows.reduce((s, o) => s + g(o), 0) / n : null, leads = rows.map(o => o.r[P.lead]);
    const dol = rows.reduce((s, o) => s + o.r[P.dol], 0), fr = rows.reduce((s, o) => s + o.r[P.fr], 0);
    const K = [['Số PO', nf(n), `${nf(rows.filter(o => o.r[P.fd] !== o.r[P.ld]).length)} giao nhiều đợt`, 'purchase'], ['Giá trị PO', nf(dol / 1e6, 1) + ' <small>tr USD</small>', `phí VC ${nf(fr / dol * 100 || 0, 2)}%`, 'purchase'],
      ['Lead time TB', nf(avg(o => o.r[P.lead]), 1) + ' <small>ngày</small>', `P50 ${quant(leads, .5) ?? '—'} · P90 ${quant(leads, .9) ?? '—'} ngày`, 'purchase'], ['Nhận lô đầu TB', nf(avg(o => o.r[P.leadF]), 1) + ' <small>ngày</small>', 'đặt → lô hàng đầu', 'profit'],
      ['Trả tiền TB', nf(avg(o => o.r[P.pay]), 1) + ' <small>ngày</small>', 'hóa đơn → thanh toán', 'profit'], ['Hóa đơn ghép lại', nf(rows.filter(o => o.r[P.rematch]).length), 'số PO trên hóa đơn bị xáo trộn', 'bad']];
    $('#poKpis').innerHTML = K.map(([l, v, d, c]) => `<div class="kpi" style="--c:var(--${c});cursor:default"><div class="l">${l}</div><div class="v">${v}</div><div class="d">${d}</div></div>`).join('');
    // pipeline theo chiều chọn
    const by = S.po.by;
    $('#poBy').innerHTML = attrOptions(by, FACT.po.attrs);
    $('#poRole').innerHTML = Object.entries(PO_ROLE_LABEL).map(([k, v]) => `<option value="${k}" ${k === VPA.state.poRole ? 'selected' : ''}>Tháng/Quý = ${v}</option>`).join('');
    $('#poTop').innerHTML = [8, 12, 20, 0].map(x => `<option value="${x}" ${x === S.po.top ? 'selected' : ''}>${x ? 'Top ' + x : 'Tất cả'}</option>`).join('');
    const g = query('po', [by], filters());
    let keys = [...g.keys()];
    keys = sortedMembers(by, keys, k => g.get(k).n, S.po.top);
    const segs = ['Đặt → nhận lô đầu', 'Nhận lô đầu → nhận đủ', 'Nhận đủ → hóa đơn', 'Hóa đơn → thanh toán'];
    Charts.category($('#poPipe'), {
      type: 'barstack', cats: keys.map(k => ({ key: k, label: `${memberLabel(by, k)} (${nf(g.get(k).n)})` })),
      series: segs.map((s, i) => ({ key: i, label: s, values: keys.map(k => { const ids = g.get(k).ids; return ids.reduce((a, o) => a + o.lag[i], 0) / ids.length; }) })).map(z => ({ ...z, values: z.values })),
      fmt: v => nf(v, 1), unit: 'ngày', selected: S.filters[by],
      onClick: (c, e) => showCtx(e, memberLabel(by, c.key), memberActions(by, c.key, { facts: ['po'] })),
    });
    // bar stacked: chuyển sang kiểu chồng ngang
    // histogram
    const [lagLabel, lagFn] = LAGS[S.po.lag];
    $('#poLag').innerHTML = Object.entries(LAGS).map(([k, [l]]) => `<option value="${k}" ${k === S.po.lag ? 'selected' : ''}>${l}</option>`).join('');
    $('#poHistTitle').textContent = 'Phân phối · ' + lagLabel;
    const vals = rows.map(lagFn), cnt = new Map(); vals.forEach(v => cnt.set(v, (cnt.get(v) || 0) + 1));
    const lo = Math.min(...vals), hi = Math.max(...vals), bins = vals.length ? Array.from({ length: hi - lo + 1 }, (_, i) => [lo + i, cnt.get(lo + i) || 0]) : [];
    const p50 = quant(vals, .5), p90 = quant(vals, .9);
    Charts.histogram($('#poHist'), { bins, unit: 'PO', xlab: x => x + 'ng', colorOf: x => x >= p90 ? Charts.css('bad') : Charts.css('purchase'), marks: [[p50, 'P50 ' + p50, Charts.css('ink')], [p90, 'P90 ' + p90, Charts.css('bad')]], onClick: x => { S.po.binFilter = { k: S.po.lag, x }; renderPOTable(); } });
    poRowsCache = rows; renderPOTable();
  }
  function renderPOTable() {
    const q = S.po.search.trim().toLowerCase(), bf = S.po.binFilter;
    let rows = poRowsCache.filter(o => (!q || String(o.r[P.id]).includes(q) || VPA.VEND[o.r[P.v]][1].toLowerCase().includes(q)) && (!bf || LAGS[bf.k][1](o) === bf.x));
    const SK = { id: o => o.r[P.id], v: o => VPA.VEND[o.r[P.v]][1], od: o => o.r[P.od], lead: o => o.r[P.lead], leadF: o => o.r[P.leadF], pay: o => o.r[P.pay], dol: o => o.r[P.dol], frp: o => o.r[P.fr] / o.r[P.dol], nst: o => o.r[P.nst] };
    const { k, dir } = S.po.sort, g = SK[k];
    rows.sort((a, b) => { const x = g(a), y = g(b); return dir * (typeof x === 'string' ? x.localeCompare(y) : x - y); });
    const total = rows.length; rows = rows.slice(0, 200);
    const H = [['id', 'Số PO', 1], ['v', 'Nhà cung cấp'], ['od', 'Ngày đặt'], [null, 'Nhận đủ'], [null, 'Thanh toán'], ['lead', 'Lead', 1], ['leadF', 'Lô đầu', 1], ['pay', 'Trả tiền', 1], ['nst', 'Cửa hàng', 1], ['dol', 'Giá trị USD', 1], ['frp', 'Phí VC %', 1], [null, 'Hóa đơn']];
    const ig = ignoredFilters(['pn'], filters());
    $('#poTblSub').innerHTML = (ig.length ? `<span style="color:var(--warn)">⚠ Bộ lọc ${ig[0][1].map(a => esc(ATTR[a].label)).join(', ')} không áp dụng: fact Đơn mua không có chiều này ở grain 1 dòng/PO · </span>` : '') + `${nf(Math.min(200, total))} / ${nf(total)} PO theo bộ lọc${bf ? ` · đang lọc ${LAGS[bf.k][0].toLowerCase()} = ${bf.x} ngày <button class="link" id="poBf">bỏ</button>` : ''} · bấm dòng để xem dòng thời gian của PO`;
    $('#poTable').innerHTML = `<table><tr>${H.map(([key, l, n]) => `<th class="${n ? 'n' : ''} ${key ? 'sort' : ''}" data-s="${key || ''}">${l}${key === k ? `<span class="ar">${dir > 0 ? '▲' : '▼'}</span>` : ''}</th>`).join('')}</tr>${rows.map(o => { const x = o.r; return `<tr class="clk" data-po="${x[P.id]}"><td class="n">${x[P.id]}</td><td>${esc(VPA.VEND[x[P.v]][1])}</td><td>${esc(x[P.od])}</td><td>${esc(x[P.ld])}</td><td>${esc(x[P.pd])}</td><td class="n"><span class="tag ${x[P.lead] >= 13 ? 't-bad' : x[P.lead] >= 11 ? 't-warn' : 't-good'}">${x[P.lead]}</span></td><td class="n">${x[P.leadF]}</td><td class="n">${x[P.pay]}</td><td class="n">${x[P.nst]}</td><td class="n">${nf(x[P.dol], 0)}</td><td class="n">${nf(x[P.fr] / x[P.dol] * 100, 2)}</td><td>${x[P.rematch] ? '<span class="tag t-warn">ghép lại</span>' : '<span class="tag t-good">khớp</span>'}</td></tr>`; }).join('')}</table>`;
    $$('#poTable th.sort').forEach(th => th.onclick = () => { const s = th.dataset.s; S.po.sort = { k: s, dir: S.po.sort.k === s ? -S.po.sort.dir : -1 }; renderPOTable(); });
    $$('#poTable tr[data-po]').forEach(tr => tr.onclick = () => showPO(+tr.dataset.po));
    if ($('#poBf')) $('#poBf').onclick = () => { S.po.binFilter = null; renderPOTable(); };
  }
  $('#poBy').onchange = e => { S.po.by = e.target.value; render(); };
  $('#poRole').onchange = e => { VPA.state.poRole = e.target.value; render(); };
  $('#poTop').onchange = e => { S.po.top = +e.target.value; render(); };
  $('#poLag').onchange = e => { S.po.lag = e.target.value; S.po.binFilter = null; render(); };
  $('#poSearch').oninput = e => { S.po.search = e.target.value; renderPOTable(); };
  $('#poCsv').onclick = () => downloadCsv('don_mua.csv', [['PO', 'NCC', 'Ngày đặt', 'Nhận lô đầu', 'Nhận đủ', 'Hóa đơn', 'Thanh toán', 'Lead', 'Lô đầu', 'Trả tiền', 'Giá trị', 'Phí VC', 'Cửa hàng', 'Ghép lại'], ...poRowsCache.map(o => { const x = o.r; return [x[P.id], VPA.VEND[x[P.v]][1], x[P.od], x[P.fd], x[P.ld], x[P.idt], x[P.pd], x[P.lead], x[P.leadF], x[P.pay], x[P.dol], x[P.fr], x[P.nst], x[P.rematch]]; })]);

  // ================================================================ trang 4: Tồn kho (periodic snapshot)
  let invCsv = null;
  function renderInv() {
    const f = filters(), monthF = !!(f.m || f.q);
    const ev = evaluate([], ['iq0', 'iq1', 'rq', 'sq'], f), v = id => ev.value(0, id).v ?? 0;
    const b0 = v('iq0'), r = v('rq'), s = v('sq'), e1 = v('iq1'), gap = e1 - (b0 + r - s);
    const steps = [{ label: 'Tồn đầu 01/01', v: b0, kind: 'total' }, { label: 'Nhận', v: r, kind: 'up' }, { label: 'Bán', v: -s, kind: 'down' }];
    if (Math.abs(gap) > 0.5) steps.push({ label: monthF ? 'Ngoài kỳ lọc' : 'Chênh lệch', v: gap, kind: gap >= 0 ? 'up' : 'down', note: monthF ? 'Nhận/bán chỉ tính các tháng đã lọc, còn tồn là số dư cả năm' : 'Lệch kiểm kê' });
    steps.push({ label: 'Tồn cuối 31/12', v: e1, kind: 'total' });
    Charts.waterfall($('#invWf'), { steps, unit: 'chai' });
    $('#invNote').innerHTML = `<span>ℹ</span><span><b>Tồn kho là fact bán cộng dồn (semi-additive):</b> cộng được qua cửa hàng, NCC, sản phẩm nhưng <b>không cộng qua thời gian</b>. Vì vậy hai ảnh 01/01 và 31/12 luôn tách riêng, và chỉ số “Tồn kho (theo ảnh)” lấy số cuối kỳ khi không chọn ảnh (Kimball ch.4, tr.114–115). Fact tồn kho không có chiều Tháng.${monthF ? ' <b style="color:var(--warn)">Đang lọc tháng/quý: bộ lọc này chỉ tác động lên nhận và bán, không tác động lên tồn.</b>' : ''} Cân đối: ${Math.abs(gap) < 0.5 ? '<span class="tag t-good">khớp tuyệt đối</span>' : `<span class="tag t-warn">lệch ${nf(gap)} chai</span>`}</span>`;
    // biểu đồ hai ảnh theo chiều
    const by = S.inv.by, meas = S.inv.meas;
    $('#invMeas').innerHTML = [['iq', 'Số lượng tồn (chai)'], ['iv', 'Giá trị tồn (giá lẻ)']].map(([k, l]) => `<option value="${k}" ${k === meas ? 'selected' : ''}>${l}</option>`).join('');
    $('#invBarTitle').textContent = `Tồn đầu và tồn cuối theo ${ATTR[by].label.toLowerCase()}`;
    const g = query('inv', [by], f);
    let keys = sortedMembers(by, [...g.keys()], k => g.get(k)[1], 12);
    const idx = meas === 'iq' ? [0, 1] : [2, 3], sc = meas === 'iq' ? 1 : 1e5;
    Charts.category($('#invBar'), {
      type: 'bar', cats: keys.map(k => ({ key: k, label: memberLabel(by, k) })),
      series: [{ key: 0, label: 'Đầu kỳ 01/01', color: Charts.css('s5'), values: keys.map(k => g.get(k)[idx[0]] / sc) }, { key: 1, label: 'Cuối kỳ 31/12', color: Charts.css('profit'), values: keys.map(k => g.get(k)[idx[1]] / sc) }],
      fmt: v => meas === 'iq' ? nf(v) : nf(v, 0) + ' n USD', unit: meas === 'iq' ? 'chai' : '', selected: f[by],
      onClick: (c, e) => showCtx(e, c.label, memberActions(by, c.key, { facts: ['inv', 'sales'], onDrill: ch => { S.inv.by = ch; } })),
    });
    $('#invBy').innerHTML = attrOptions(by, FACT.inv.attrs.filter(a => a !== 't'));
    const res = compareTable($('#invTable'), by, ['iq0', 'iq1', 'idel', 'rq', 'sq', 'st', 'turn', 'dos', 'iv1'], S.inv.sort, s2 => { S.inv.sort = s2; render(); }, { facts: ['inv', 'sales', 'recv'], onDrill: ch => { S.inv.by = ch; }, onRollup: ATTR[by].parent ? () => { S.inv.by = ATTR[by].parent; render(); } : null });
    invCsv = res.csv;
  }
  $('#invBy').onchange = e => { S.inv.by = e.target.value; render(); };
  $('#invMeas').onchange = e => { S.inv.meas = e.target.value; render(); };
  $('#invCsv').onclick = () => invCsv && downloadCsv('ton_kho.csv', invCsv);

  // ================================================================ trang 5: Ma trận bus & chất lượng
  const BUS_DIMS = [['Thời gian', ['q', 'm'], 'm'], ['Cửa hàng', ['city', 's'], 'city'], ['Nhà cung cấp', ['abc', 'v'], 'abc'], ['Sản phẩm', ['c', 'b'], 'b'], ['Ảnh tồn kho', ['t'], 't'], ['Ngày vai trò của PO', ['om', 'rm', 'im', 'pm'], 'om'], ['Đặc điểm PO (junk)', ['match', 'multi', 'appr'], 'match']];
  const FACT_MAIN = { sales: ['sd', 'sq'], recv: ['rd', 'rq'], inv: ['iq'], po: ['pn', 'plead'] };
  const STAKE = { sales: 'Ban GĐ, Ngành hàng', recv: 'Mua hàng, Kho', inv: 'Kho, Cửa hàng', po: 'Mua hàng, Kế toán' };
  function renderBus() {
    $('#bus').innerHTML = `<table class="bus"><tr><th>Quy trình nghiệp vụ (fact)</th><th>Loại fact</th><th>Grain</th><th class="n">Số dòng</th>${BUS_DIMS.map(d => `<th>${d[0]}</th>`).join('')}<th>Người dùng chính</th></tr>${Object.entries(FACT).map(([f, x]) => `<tr><td><b>${x.label}</b></td><td>${x.kind}</td><td style="max-width:240px" title="${esc(x.grain)}">${esc(x.grain)}</td><td class="n">${nf(x.rows)}</td>${BUS_DIMS.map(([l, attrs, top]) => {
      const has = attrs.some(a => x.attrs.includes(a)), role = f === 'po' && l === 'Thời gian';
      return has ? `<td class="${role ? 'r' : 'y'}" data-f="${f}" data-a="${x.attrs.includes(top) ? top : attrs.find(a => x.attrs.includes(a))}" title="${role ? 'Role-playing: Tháng/Quý theo ngày chọn ở thanh lọc' : 'Bấm để phân tích'}">${role ? '✓ vai trò' : '✓'}</td>` : '<td style="color:var(--muted)">—</td>';
    }).join('')}<td>${STAKE[f]}</td></tr>`).join('')}</table>
    <div class="note" style="margin-top:8px"><span>ℹ</span><span>Chiều có ✓ ở nhiều hàng là <b>conformed dimension</b>: cùng khóa, cùng nhãn, nên ghép được các fact (drill-across), ví dụ biên = doanh thu − tiền mua theo NCC. Ô “—” giải thích vì sao một chỉ số hiện <b>n/a</b>: fact đó không có chiều này ở grain của nó. Sản phẩm được thu gọn (shrunken) về Nhóm hàng × Phân khúc giá. Ba cube tổng hợp cho mỗi fact giao dịch giúp truy vấn nhanh; trình duyệt tự chọn cube nhỏ nhất đủ chiều (aggregate navigation, xem thanh trạng thái).</span></div>`;
    $$('#bus td[data-f]').forEach(td => td.onclick = () => { const f = td.dataset.f, a = td.dataset.a; S.pv = { ...S.pv, rows: [a], cols: [], vals: FACT_MAIN[f], pf: {}, sort: null, crumbs: [], chartMeas: FACT_MAIN[f][0], show: 'value', top: 0 }; go('olap'); });
    // chất lượng
    $('#dqSeg').innerHTML = segHtml(S.dq, [['all', 'Tất cả'], ['Lỗi', 'Lỗi'], ['Cảnh báo', 'Cảnh báo'], ['Đạt', 'Đạt'], ['dq', 'Theo bảng']]);
    $('#dqSeg').onclick = e => { const k = e.target.dataset.k; if (k) { S.dq = k; renderBus(); } };
    const sevTag = s => `<span class="tag ${s === 'Lỗi' ? 't-bad' : s === 'Cảnh báo' ? 't-warn' : 't-good'}">${s}</span>`;
    if (S.dq === 'dq') {
      $('#dq').innerHTML = `<table><tr><th>Kiểm tra</th><th>Bảng</th><th class="n">Bị ảnh hưởng</th><th class="n">Tỷ lệ</th><th>Cách xử lý</th></tr>${VPA.D.dq.sort((a, b) => b[2] / b[3] - a[2] / a[3]).map(r => `<tr><td title="${esc(r[0])}">${esc(r[0])}</td><td>${esc(r[1])}</td><td class="n">${nf(r[2])}</td><td class="n">${nf(r[2] / r[3] * 100, 1)}%</td><td title="${esc(r[4])}">${esc(r[4])}</td></tr>`).join('')}</table>`;
    } else {
      const rows = VPA.D.dqc.filter(r => S.dq === 'all' || r[2] === S.dq);
      $('#dq').innerHTML = `<table><tr><th>Nhóm</th><th>Kiểm tra chéo giữa các file</th><th>Mức</th><th class="n">Bị ảnh hưởng</th><th>Ghi chú</th></tr>${rows.map(r => `<tr><td>${esc(r[0])}</td><td title="${esc(r[1])}">${esc(r[1])}</td><td>${sevTag(r[2])}</td><td class="n">${nf(r[3])} / ${nf(r[4])}</td><td title="${esc(r[5])}">${esc(r[5])}</td></tr>`).join('')}</table>`;
    }
    Charts.calendar($('#cal'), { days: VPA.D.calendar, onClick: m => setFilter('m', [m]) });
  }

  // ================================================================ thanh trạng thái, trợ giúp, render chung
  function renderStat(ms) {
    const by = {}; for (const s of lastStats) by[s.fact] = s;
    const cubes = Object.values(by).map(s => `${FACT[s.fact].label}: <b>${esc(s.cube)}</b> ${nf(s.rows)}${s.rows < s.atomic ? `/${nf(s.atomic)}` : ''} dòng`).join(' · ');
    $('#stat').innerHTML = `<span>Truy vấn ${nf(ms, 0)} ms</span><span title="Aggregate navigation: chọn cube nhỏ nhất đủ chiều cho truy vấn">⚙ ${cubes || '—'}</span><span style="margin-left:auto">Phím tắt: <span class="kb">1</span>–<span class="kb">5</span> trang · <span class="kb">M</span> menu · <span class="kb">F</span> lọc · <span class="kb">T</span> sáng/tối · <span class="kb">?</span> trợ giúp</span>`;
  }
  function showHelp() {
    openModal('Hướng dẫn thao tác', `<div class="pad" style="font-size:12.5px;line-height:1.55">
      <h4 style="margin:0 0 6px">Điều hướng</h4>
      <table><tr><th>Thao tác</th><th>Cách làm</th></tr>
      ${[['Chuyển trang', 'Menu trái hoặc phím 1–5'], ['Thu gọn / ẩn menu', 'Nút ⇔ dưới menu, nút ☰ hoặc phím M (đầy đủ → biểu tượng → ẩn)'], ['Ẩn / hiện thanh lọc', 'Nút ⛃ Bộ lọc hoặc phím F'], ['Sáng / tối', 'Nút ◐ hoặc phím T (lưu cho lần mở sau)'], ['Xóa mọi bộ lọc', 'Nút ↺ hoặc phím R'], ['Đóng hộp thoại', 'Esc']].map(r => `<tr><td>${r[0]}</td><td>${r[1]}</td></tr>`).join('')}</table>
      <h4 style="margin:14px 0 6px">Phép toán OLAP</h4>
      <table><tr><th>Phép</th><th>Ý nghĩa</th><th>Làm thế nào trên dashboard</th></tr>
      ${[['Slice', 'Cố định một thành viên của một chiều', 'Bấm một cột/thanh/dòng → “Lọc theo …”; hoặc chọn ở thanh lọc'], ['Dice', 'Lọc nhiều chiều, nhiều thành viên', 'Kết hợp nhiều bộ lọc; “Loại … khỏi phân tích”; ô Bộ lọc của khối OLAP'], ['Drill-down', 'Xuống cấp chi tiết hơn của phân cấp (Quý→Tháng, Thành phố→Cửa hàng, Nhóm NCC→NCC, Nhóm hàng→Phân khúc)', 'Bấm tiêu đề hàng/cột → “Drill-down”, hoặc “Mở rộng mọi …”'], ['Roll-up', 'Lên cấp tổng hợp hơn', 'Nút ↑ Roll-up, đường drill phía trên khối, hoặc bấm chip của chiều'], ['Pivot (xoay)', 'Đổi chiều giữa hàng và cột', 'Nút ⇄ Xoay hàng/cột (phím X), hoặc kéo chip từ Hàng sang Cột'], ['Drill-across', 'Ghép chỉ số của nhiều fact theo chiều chung', 'Chọn cùng lúc chỉ số Bán + Nhận + Tồn + Đơn mua; nhóm “Drill-across” trong danh sách chỉ số'], ['Drill-through', 'Xem dòng chi tiết làm nên một con số', 'Bấm đúp một ô của khối, hoặc menu ngữ cảnh → “Drill-through”'], ['Xếp hạng / Top N', 'Sắp xếp theo chỉ số, giữ N hạng mục đầu', 'Bấm tiêu đề cột chỉ số; ô “Hàng: Top N”'], ['Tỷ trọng', 'Hiển thị % tổng chung / hàng / cột', 'Ô “Hiển thị” của khối OLAP']].map(r => `<tr><td><b>${r[0]}</b></td><td style="white-space:normal">${r[1]}</td><td style="white-space:normal">${r[2]}</td></tr>`).join('')}</table>
      <p class="hint">Ô <b>n/a</b>: chỉ số thuộc một fact không có chiều đang chọn (xem trang Ma trận bus). Bộ lọc không áp dụng cho một fact sẽ được cảnh báo màu vàng.</p></div>`);
  }
  let timer;
  function rerenderSoon() { clearTimeout(timer); timer = setTimeout(render, 200); }
  function render() {
    hideCtx(); applyShell(); paintFilterBar();
    const p = PAGES.find(x => x.id === S.page);
    $$('#menu a').forEach(a => a.classList.toggle('on', a.dataset.p === S.page));
    $$('.page').forEach(pg => pg.classList.toggle('on', pg.id === 'pg-' + S.page));
    $('#pgTitle').textContent = p.label; $('#pgKind').textContent = p.kind; document.title = `${p.label} · VPA 2024`;
    lastStats.length = 0;
    const t0 = performance.now();
    try { ({ overview: renderOverview, olap: renderOlap, po: renderPO, inv: renderInv, bus: renderBus })[S.page](); }
    catch (err) { console.error(err); const old = $('#main > .render-err'); if (old) old.outerHTML = ''; $('#main').insertAdjacentHTML('afterbegin', `<div class="note warn render-err">Lỗi hiển thị: ${esc(err.message)}</div>`); }
    renderStat(performance.now() - t0);
  }

  // ================================================================ sự kiện chung
  $('#btnMenu').onclick = cycleNav;
  $('#btnMini').onclick = () => { S.nav = S.nav === 'mini' ? 'full' : 'mini'; applyShell(); rerenderSoon(); };
  $('#btnFilt').onclick = () => { S.filt = !S.filt; applyShell(); rerenderSoon(); };
  $('#btnTheme').onclick = () => { S.theme = S.theme === 'dark' ? 'light' : 'dark'; render(); };
  $('#btnReset').onclick = () => { S.filters = {}; S.po.binFilter = null; render(); };
  $('#btnHelp').onclick = showHelp;
  addEventListener('hashchange', () => go(location.hash.slice(1)));
  addEventListener('resize', rerenderSoon);
  addEventListener('keydown', e => {
    if (e.key === 'Escape') { closeModal(); hideCtx(); $$('.dd.open').forEach(d => d.classList.remove('open')); return; }
    if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key.toLowerCase();
    if (k >= '1' && k <= '5') go(PAGES[+k - 1].id);
    else if (k === 'm') cycleNav();
    else if (k === 'f') $('#btnFilt').click();
    else if (k === 't') $('#btnTheme').click();
    else if (k === 'r') $('#btnReset').click();
    else if (k === '?') showHelp();
    else if (k === 'x' && S.page === 'olap') swap();
    else if (k === 'u' && S.page === 'olap') rollup();
  });

  // ================================================================ khởi động + tự kiểm tổng
  buildMenu(); buildFilterBar(); buildPresets();
  const chk = VPA.D.check, g = evaluate([], ['sd', 'rd', 'iq0', 'iq1', 'pn'], {});
  const ok = Math.abs(g.value(0, 'sd').v * 1e5 - chk.sales_d) < 1 && Math.abs(g.value(0, 'rd').v * 1e5 - chk.recv_d) < 1 && g.value(0, 'iq0').v === chk.inv0_q && g.value(0, 'iq1').v === chk.inv1_q && (chk.po_n == null || g.value(0, 'pn').v === chk.po_n);
  if (!ok) console.warn('Tổng kiểm soát không khớp', chk);
  window.VPA_SELFTEST = ok;
  go(location.hash.slice(1) || 'overview');
})();
