/* VPA 2024 · Dashboard hiệu quả nhà cung cấp.
 * Một mục tiêu phân tích: "NCC nào nên ưu tiên, NCC nào cần xử lý?"
 * 5 dashboard / 5 loại: Thống kê · Dòng thời gian · OLAP · Vận hành · Địa lý.
 * Dữ liệu: engine.js (cube Kimball, drill-across, semi-additive). Biểu đồ: viz.js.
 */
'use strict';
(() => {
  const E = VPA, { ATTR, VEND, STORE, CITIES, P } = E;
  const ABC = E.D.dim.vendor_abc;
  const $ = s => document.querySelector(s);
  const esc = V.esc, nf = V.nf, cv = V.cv;
  const ic = (n, cls = '') => `<svg class="ic ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n] || ''}</svg>`;
  const fillIcons = root => root.querySelectorAll('[data-ic]').forEach(e => { e.innerHTML = ic(e.dataset.ic); });
  const PUBLIC_URL = window.VPA_PUBLIC_URL || '';

  // ------------------------------------------------------------ tên dễ đọc (dữ liệu gốc viết HOA toàn bộ)
  const KEEP = new Set(['USA', 'LLC', 'LLP', 'LTD', 'US', 'NA', 'II', 'III', 'MHW', 'DBA', 'CO', 'SA', 'NV']);
  const title = s => String(s).trim().split(/\s+/).map(w => KEEP.has(w.replace(/[.,]/g, '')) ? w : w.toLowerCase().replace(/(^|[-&(/'.])(\p{L})/gu, (a, b, c) => b + c.toUpperCase())).join(' ');
  const VN = VEND.map(v => title(v[1]));
  const vName = v => v === 255 ? 'Chưa rõ NCC' : VN[v];
  const vShort = v => vName(v).replace(/\b(Inc|Corp|Co|Llc|LLC|LLP|Company|Companies|USA|Ltd|Brands?|North America|Group)\b\.?/g, '').replace(/[,\s&]+$/, '').split(' ').slice(0, 2).join(' ');
  const cityName = k => title(CITIES[k]);
  const storeName = s => `Cửa hàng ${STORE[s][0]}, ${title(STORE[s][1])}`;
  const ABCN = ['A', 'B', 'C'], ABCC = () => [cv('s1'), cv('s2'), cv('s3')];

  // ------------------------------------------------------------ trạng thái (định dạng có điều kiện; ngưỡng ghi trong DAX)
  const TH = { mg: { warn: 25, crit: 20, lab: 'Biên thấp' }, dos: { warn: 75, crit: 100, lab: 'Tồn lâu' }, pp90: { warn: 14, crit: 16, lab: 'Giao chậm' } };
  function level(id, v) {
    if (v == null) return 0;
    const t = TH[id];
    return id === 'mg' ? (v < t.crit ? 2 : v < t.warn ? 1 : 0) : id === 'pp90' ? (v >= t.crit ? 2 : v > t.warn ? 1 : 0) : (v > t.crit ? 2 : v > t.warn ? 1 : 0);
  }
  const LV = ['ok', 'warn', 'crit'], LVL = ['Ổn', 'Theo dõi', 'Cần xử lý'];
  const stHTML = (l, label = LVL[l]) => `<span class="st ${LV[l]}">${ic(LV[l])}${label ? esc(label) : ''}</span>`;

  // ------------------------------------------------------------ trạng thái ứng dụng
  const store = { get: (k, d) => { try { return JSON.parse(localStorage.getItem('vpa2.' + k)) ?? d; } catch { return d; } }, set: (k, v) => { try { localStorage.setItem('vpa2.' + k, JSON.stringify(v)); } catch { /* chế độ riêng tư */ } } };
  const S = {
    page: 'overview', q: null, c: null, abc: null, v: null, s: null, m: null, city: null,
    olap: { rows: 'abc', cols: 'q', meas: 'mg', slice: {}, stack: [], view: 'table', preset: 0 },
    geo: 'sd', alertOnly: true, opsSort: null, rot: { x: -22, y: -36 },
  };
  function F(o = {}) {
    const f = {}, add = (k, v) => { if (v != null) f[k] = new Set([v]); };
    if (!o.noTime) { add('q', S.q); add('m', S.m); }
    add('c', S.c); add('abc', S.abc); add('v', S.v); add('city', S.city);
    if (!o.noStore) add('s', S.s);
    return f;
  }
  function merge(a, b) { const f = { ...a }; for (const k in b) f[k] = f[k] ? new Set([...f[k]].filter(x => b[k].has(x))) : b[k]; return f; }
  const totals = (f, ids) => { const r = E.evaluate([], ids, f); return Object.fromEntries(ids.map(id => [id, r.value(0, id).v ?? null])); };

  // ------------------------------------------------------------ bảng NCC dùng chung (drill-across 4 fact theo chiều NCC)
  const MV = ['sd', 'rd', 'mg', 'turn', 'dos', 'pp90', 'plead', 'pn', 'iq1'];
  const poBlocked = f => ['c', 'b', 'city', 's'].filter(a => f[a]); // fact Đơn mua không có các chiều này
  const PO_NOTE = 'Đơn mua không có chiều nhóm hàng / cửa hàng';
  function vendorRows(f) {
    const R = E.evaluate(['v'], MV, f), noPO = poBlocked(f).length > 0;
    return R.keys.filter(k => k !== 255).map(k => {
      const r = { v: k, name: vName(k), abc: ABC[k] };
      for (const m of MV) r[m] = R.value(k, m).v ?? null;
      if (noPO) r.pp90 = r.plead = r.pn = null;
      r.L = { mg: level('mg', r.mg), dos: level('dos', r.dos), pp90: level('pp90', r.pp90) };
      r.level = Math.max(r.L.mg, r.L.dos, r.L.pp90);
      r.issues = Object.keys(r.L).filter(k2 => r.L[k2]).map(k2 => TH[k2].lab);
      return r;
    }).filter(r => r.sd > 0);
  }
  const watched = r => r.abc <= 1; // cảnh báo chỉ xét NCC nhóm A–B (95% doanh thu)

  // ------------------------------------------------------------ danh mục dashboard (thống kê số lượng theo loại)
  const PAGES = [
    { id: 'overview', title: 'Tổng quan', tab: 'Tổng quan', type: 'Thống kê', icon: 'overview', visuals: 8, render: pgOverview },
    { id: 'trend', title: 'Xu hướng', tab: 'Xu hướng', type: 'Dòng thời gian', icon: 'trend', visuals: 4, render: pgTrend },
    { id: 'olap', title: 'Khám phá OLAP', tab: 'OLAP', type: 'OLAP', icon: 'cube', visuals: 3, render: pgOlap },
    { id: 'ops', title: 'Vận hành', tab: 'Vận hành', type: 'Vận hành', icon: 'truck', visuals: 4, render: pgOps },
    { id: 'geo', title: 'Bản đồ cửa hàng', tab: 'Bản đồ', type: 'Địa lý', icon: 'map', visuals: 3, render: pgGeo },
  ];
  const CHART_TYPES = ['Thẻ KPI', 'Sparkline', 'Bong bóng', 'Donut', 'Thanh ngang', 'Đường/vùng', 'Cột phân kỳ', 'Đường + ngưỡng', 'Bảng điều kiện', 'Khối 3D', 'Pivot nhiệt', 'Cột nhóm', 'Quy trình', 'Histogram', 'Waterfall', 'Bản đồ lục giác', 'Treemap'];
  const SLICERS = 4;

  // ------------------------------------------------------------ DAX (đồng bộ với outputs/dashboard/powerbi/build_powerbi.py)
  const DAX = [
    ['Doanh thu', 'Bán hàng', "SUM('Bán hàng'[Doanh thu (USD)])"],
    ['Biên bán – mua', 'Drill-across', 'DIVIDE([Doanh thu] - [Tiền mua], [Doanh thu])'],
    ['Vòng quay tồn (quy năm)', 'Drill-across', 'DIVIDE([SL bán] * DIVIDE(366, [Số ngày kỳ phân tích]), [Tồn bình quân])'],
    ['Số ngày cung ứng', 'Drill-across', 'DIVIDE([Tồn cuối kỳ], DIVIDE([SL bán], [Số ngày kỳ phân tích]))'],
    ['Lead time P90', 'Đơn mua', "IF([Số PO] > 0, PERCENTILEX.INC('Đơn mua', 'Đơn mua'[Lead (ngày)], 0.9))"],
    ['Khóa quý neo', 'Tăng trưởng', "-- quý cuối có doanh thu: chọn Q3 → Q3; cả năm → Q4\nMAXX(FILTER(VALUES('Lịch'[Khóa quý]), NOT ISBLANK([Doanh thu])), 'Lịch'[Khóa quý])"],
    ['Doanh thu quý trước', 'Tăng trưởng', "VAR k = [Khóa quý neo]\nVAR kp = IF(MOD(k, 10) = 1, k - 7, k - 1)   -- 20241 → 20234\nRETURN IF(NOT ISBLANK(k),\n    CALCULATE([Doanh thu], REMOVEFILTERS('Lịch'), 'Lịch'[Khóa quý] = kp))"],
    ['Tăng trưởng QoQ', 'Tăng trưởng', 'DIVIDE([Doanh thu quý neo] - [Doanh thu quý trước], [Doanh thu quý trước])'],
    ['Doanh thu tháng trước', 'Tăng trưởng', "CALCULATE([Doanh thu], DATEADD('Lịch'[Ngày], -1, MONTH))"],
    ['Tăng trưởng MoM', 'Tăng trưởng', 'DIVIDE([Doanh thu] - [Doanh thu tháng trước], [Doanh thu tháng trước])'],
    ['Δ Biên so quý trước', 'Tăng trưởng', "VAR k = [Khóa quý neo]\nVAR kp = IF(MOD(k, 10) = 1, k - 7, k - 1)\nVAR a = CALCULATE([Biên bán – mua], REMOVEFILTERS('Lịch'), 'Lịch'[Khóa quý] = k)\nVAR b = CALCULATE([Biên bán – mua], REMOVEFILTERS('Lịch'), 'Lịch'[Khóa quý] = kp)\nRETURN IF(NOT ISBLANK(k) && NOT ISBLANK(b), a - b)"],
    ['Mức biên', 'Cảnh báo', 'SWITCH(TRUE(), ISBLANK([Biên bán – mua]), BLANK(),\n    [Biên bán – mua] < 0.20, 2,   -- cần xử lý\n    [Biên bán – mua] < 0.25, 1,   -- theo dõi\n    0)'],
    ['Mức tồn', 'Cảnh báo', 'SWITCH(TRUE(), ISBLANK([Số ngày cung ứng]), BLANK(),\n    [Số ngày cung ứng] > 100, 2,\n    [Số ngày cung ứng] > 75, 1,\n    0)'],
    ['Mức giao hàng', 'Cảnh báo', 'SWITCH(TRUE(), ISBLANK([Lead time P90]), BLANK(),\n    [Lead time P90] >= 16, 2,\n    [Lead time P90] > 14, 1,\n    0)'],
    ['Mức cảnh báo NCC', 'Cảnh báo', 'MAX(MAX([Mức biên], [Mức tồn]), [Mức giao hàng])'],
    ['Số NCC cảnh báo', 'Cảnh báo', "COUNTROWS(FILTER(\n    CALCULATETABLE(VALUES('Nhà cung cấp'[Nhà cung cấp]),\n        KEEPFILTERS(LEFT('Nhà cung cấp'[Nhóm NCC], 1) IN {\"A\", \"B\"})),\n    [Mức cảnh báo NCC] = 2)) + 0"],
    ['Màu biên', 'Định dạng có điều kiện', 'SWITCH([Mức biên], 2, "#DC3C3D", 1, "#B77D00", 0, "#0A8A1E")'],
    ['Màu cảnh báo', 'Định dạng có điều kiện', 'SWITCH([Mức cảnh báo NCC], 2, "#DC3C3D", 1, "#FBB315", 0, "#0AAC23")'],
    ['Nhãn tăng trưởng', 'Định dạng có điều kiện', 'VAR g = [Tăng trưởng QoQ]\nRETURN IF(ISBLANK(g), BLANK(), IF(g >= 0, "▲ ", "▼ ") & FORMAT(ABS(g), "0.0%"))'],
  ];

  // ============================================================ khung: menu, slicer, chip
  function renderMenu() {
    const pg = PAGES.find(p => p.id === S.page);
    $('#menu').innerHTML = PAGES.map((p, i) => `<button class="mi${p.id === S.page ? ' on' : ''}" data-pg="${p.id}" title="${esc(p.title)} (${i + 1})"><span class="mic">${ic(p.icon)}</span><b>${esc(p.title)}</b><small>${esc(p.type)}</small></button>`).join('');
    $('#tabbar').innerHTML = PAGES.map(p => `<button class="${p.id === S.page ? 'on' : ''}" data-pg="${p.id}">${ic(p.icon)}<span>${esc(p.tab)}</span></button>`).join('');
    const types = [...new Set(PAGES.map(p => p.type))], maxV = Math.max(...PAGES.map(p => p.visuals));
    $('#census').innerHTML = `<h4><span>Bộ dashboard</span><b>${PAGES.length}</b></h4>` +
      types.map(t => { const ps = PAGES.filter(p => p.type === t), v = ps.reduce((a, p) => a + p.visuals, 0); return `<div class="cr"><span>${esc(t)}</span><i class="cbar" style="width:${Math.round(v / maxV * 46)}px"></i><span>${ps.length} · ${v} visual</span></div>`; }).join('') +
      `<div class="tot"><span>${PAGES.reduce((a, p) => a + p.visuals, 0)} visual</span><span>${CHART_TYPES.length} loại biểu đồ</span><span>${SLICERS} slicer</span></div>`;
    $('#pgTitle').textContent = pg.title; $('#pgKind').textContent = pg.type; $('#pgIcon').innerHTML = ic(pg.icon);
    document.title = `${pg.title} · VPA 2024`;
  }
  const seg = (key, opts, cur) => `<div class="seg" role="group">${opts.map(([v, l]) => `<button data-set="${key}" data-val="${v}" class="${String(cur) === String(v) ? 'on' : ''}">${l}</button>`).join('')}</div>`;
  function renderSlicers() {
    $('#slicers').innerHTML =
      `<div class="sl" title="Kỳ">${ic('calendar')}${seg('q', [['', 'Cả năm'], [1, 'Q1'], [2, 'Q2'], [3, 'Q3'], [4, 'Q4']], S.q ?? '')}</div>` +
      `<div class="sl" title="Nhóm hàng">${ic('wine')}${seg('c', [['', 'Tất cả'], [1, 'Mạnh'], [2, 'Vang']], S.c ?? '')}</div>` +
      `<div class="sl" title="Nhóm NCC theo doanh thu (ABC)">${ic('layers')}${seg('abc', [['', 'Tất cả'], [0, 'A'], [1, 'B'], [2, 'C']], S.abc ?? '')}</div>` +
      `<label class="search" title="Tìm nhà cung cấp">${ic('search')}<input id="vSearch" list="vList" placeholder="Tìm nhà cung cấp" value="${S.v != null ? esc(vName(S.v)) : ''}" aria-label="Tìm nhà cung cấp">${S.v != null ? `<button data-clear="v" aria-label="Bỏ chọn">${ic('close')}</button>` : ''}</label>` +
      `<datalist id="vList">${VN.map(n => `<option value="${esc(n)}">`).join('')}</datalist>`;
    const chips = [];
    if (S.m != null) chips.push(['m', `Tháng ${S.m}`]);
    if (S.v != null) chips.push(['v', vName(S.v)]);
    if (S.city != null) chips.push(['city', cityName(S.city)]);
    if (S.s != null) chips.push(['s', storeName(S.s)]);
    $('#chips').innerHTML = chips.map(([k, l]) => `<span class="chip">${esc(l)}<button data-clear="${k}" aria-label="Bỏ lọc ${esc(l)}">${ic('close')}</button></span>`).join('');
    const n = [S.q, S.c, S.abc, S.v, S.m, S.s, S.city].filter(x => x != null).length;
    $('#fCount').hidden = !n; $('#fCount').textContent = n;
  }
  function set(k, v) {
    S[k] = v;
    if (k === 'v' && v != null) S.abc = null;
    if (k === 'm' && v != null) S.q = Math.ceil(v / 3);            // tháng thuộc quý → không thành giao rỗng
    if (k === 'q' && S.m != null && (v == null || Math.ceil(S.m / 3) !== v)) S.m = null;
    if (k === 'abc' && v != null && S.v != null && ABC[S.v] !== v) S.v = null;
    render();
  }
  const toggle = (k, v) => set(k, S[k] === v ? null : v);

  // ============================================================ card helper
  const card = (cls, icon, h, opts = {}) => `<section class="card ${cls}" ${opts.id ? `id="${opts.id}"` : ''}><header><h2>${ic(icon)}${esc(h)}</h2>${opts.hint ? `<span class="hint">${esc(opts.hint)}</span>` : ''}<div class="tools">${opts.tools || ''}${opts.dax ? `<button class="fx" data-dax="${esc(opts.dax)}" title="Xem DAX">${ic('fx')}DAX</button>` : ''}</div></header><div class="body">${opts.body || `<div class="chart ${opts.size || ''}" id="${opts.chart}"></div>`}</div></section>`;
  const usd = k => V.money(k * 1000, 1); // engine trả nghìn USD

  // ============================================================ 1. TỔNG QUAN (thống kê)
  function growthCtx() {
    const cur = S.q || 4, prev = cur - 1;
    return { cur, prev, label: S.q ? `Q${cur} so Q${prev}` : 'Q4 so Q3' };
  }
  function pgOverview(main) {
    main.innerHTML = `<div class="page" id="pg-overview"><div class="kpis" id="kpis"></div>
      ${card('ga', 'target', 'Ma trận nhà cung cấp', { chart: 'cScatter', size: 'tall', hint: 'Doanh thu × biên, cỡ = tồn', dax: 'Biên bán – mua' })}
      ${card('gb', 'layers', 'Cơ cấu ABC', { chart: 'cDonut', size: 'short' })}
      ${card('gc', 'vendor', 'Top 10 NCC', { chart: 'cTop', hint: 'Doanh thu, trạng thái', dax: 'Mức cảnh báo NCC' })}</div>`;
    const f = F(), fT = F({ noTime: true }), g = growthCtx();
    const tot = totals(f, ['sd', 'mg', 'turn', 'dos', 'pp90', 'plead']), noPO = poBlocked(f).length > 0;
    if (noPO) tot.pp90 = null;
    const qc = g.prev >= 1 ? totals(merge(fT, { q: new Set([g.cur]) }), ['sd', 'mg', 'turn', 'pp90']) : null;
    const qp = g.prev >= 1 ? totals(merge(fT, { q: new Set([g.prev]) }), ['sd', 'mg', 'turn', 'pp90']) : null;
    const mon = E.evaluate(['m'], ['sd', 'mg', 'pp90'], fT), mv = id => Array.from({ length: 12 }, (_, i) => mon.value(i + 1, id).v ?? null);
    const rows = vendorRows(f), wr = rows.filter(watched), nc = wr.filter(r => r.level === 2).length, nw = wr.filter(r => r.level === 1).length;
    const delta = (a, b, mode, d = 1) => {
      if (a == null || b == null) return `<span class="delta flat">—</span>`;
      const x = mode === 'pct' ? (a / b - 1) * 100 : a - b, good = mode === 'inv' ? x < 0 : x > 0, suf = mode === 'pct' ? '%' : mode === 'pt' ? ' điểm' : ' ngày';
      if (nf(Math.abs(x), d) === nf(0, d)) return `<span class="delta flat">= 0${suf}</span>`;
      return `<span class="delta ${good ? 'up' : 'down'}">${x >= 0 ? '▲' : '▼'} ${nf(Math.abs(x), d)}${suf}</span>`;
    };
    const hi = S.q ? [(S.q - 1) * 3, S.q * 3 - 1] : null;
    const K = [
      { id: 'kSd', icon: 'dollar', lb: 'Doanh thu', v: nf(tot.sd / 1000, 1), u: 'tr USD', g: qc && delta(qc.sd, qp.sd, 'pct'), spark: mv('sd'), color: cv('s1'), dax: 'Tăng trưởng QoQ' },
      { id: 'kMg', icon: 'percent', lb: 'Biên bán – mua', v: nf(tot.mg, 1), u: '%', g: qc && delta(qc.mg, qp.mg, 'pt'), spark: mv('mg'), color: cv('s3'), dax: 'Δ Biên so quý trước' },
      { id: 'kTurn', icon: 'turn', lb: 'Vòng quay tồn', v: nf(tot.turn, 1), u: 'vòng/năm', g: `<span>Cung ứng ${nf(tot.dos, 0)} ngày</span>`, dax: 'Vòng quay tồn (quy năm)' },
      { id: 'kLead', icon: 'clock', lb: 'Lead time P90', v: nf(tot.pp90, 1), u: noPO ? '' : 'ngày', g: noPO ? `<span title="${PO_NOTE}">Không áp dụng</span>` : qc && delta(qc.pp90, qp.pp90, 'inv', 1), spark: noPO ? null : mv('pp90'), color: cv('s2'), dax: 'Lead time P90' },
      { id: 'kAl', icon: 'alert', lb: 'NCC cần xử lý', v: nf(nc), u: `/ ${wr.length} NCC A–B`, g: `<span class="st warn">${ic('warn')}${nw} theo dõi</span>`, alert: nc > 0, bar: [wr.length - nc - nw, nw, nc], dax: 'Số NCC cảnh báo' },
    ];
    $('#kpis').innerHTML = K.map(k => `<div class="kpi${k.alert ? ' alert' : ''}" ${k.id === 'kAl' ? 'role="button" tabindex="0" data-goto="ops"' : ''}><span class="kic">${ic(k.icon)}</span><span class="lb">${k.lb}</span><button class="fx" data-dax="${esc(k.dax)}" title="Xem DAX">${ic('fx')}</button>
      <div class="v">${k.v}<small>${k.u}</small></div><div class="g">${k.g || ''}${k.g && k.spark && qc ? `<span>${g.label}</span>` : ''}${!qc && k.spark ? '<span class="delta flat">Q1: chưa có kỳ trước</span>' : ''}</div>
      ${k.bar ? `<div class="sbar sp" title="Ổn / theo dõi / cần xử lý">${k.bar.map((n, i) => `<i style="flex:${n || 0.0001};background:var(--${['good', 'warn', 'crit'][i]})"></i>`).join('')}</div>` : `<div class="sp" id="${k.id}Sp"></div>`}</div>`).join('');
    for (const k of K) if (k.spark) V.sparkline($('#' + k.id + 'Sp'), k.spark, { color: k.color, hi });

    // ma trận NCC (bong bóng, trục x log)
    const pts = rows.filter(r => r.sd >= 50 && r.mg != null && r.mg > -50 && r.mg < 90);
    const maxIq = Math.max(1, ...pts.map(r => r.iq1 || 0)), cols = ABCC();
    const top5 = new Set([...pts].sort((a, b) => b.sd - a.sd).slice(0, 5).map(r => r.v));
    const medX = E.quant(pts.map(r => r.sd * 1000), 0.5);
    V.scatter($('#cScatter'), {
      points: pts.map(r => ({
        id: r.v, x: r.sd * 1000, y: r.mg, r: 3.5 + 17 * Math.sqrt((r.iq1 || 0) / maxIq), color: cols[r.abc] || cols[2], label: r.name, lab: top5.has(r.v) ? vShort(r.v) : null,
        tip: V.tipRow(cols[r.abc], 'Doanh thu', usd(r.sd)) + V.tipRow(cols[r.abc], 'Biên', V.pct(r.mg)) + V.tipRow(cols[r.abc], 'Tồn cuối', V.qty(r.iq1)) + `<div class="note">${stHTML(r.level, r.issues.join(', ') || 'Ổn')}</div>`,
      })),
      xFmt: v => V.money(v, 0, ''), yFmt: v => nf(v, 0) + '%', xRef: medX, yRef: tot.mg, sel: S.v,
      quad: ['Ưu tiên giữ', 'Tiềm năng', 'Xem lại', 'Đàm phán giá'], legend: [[cols[0], 'Nhóm A'], [cols[1], 'Nhóm B'], [cols[2], 'Nhóm C']],
      onClick: p => toggle('v', p.id),
    });
    // donut ABC
    const fa = { ...f }; delete fa.abc;
    const ab = E.evaluate(['abc'], ['sd'], fa);
    const items = [0, 1, 2].map(k => ({ id: k, label: `Nhóm ${ABCN[k]}`, value: ab.value(k, 'sd').v || 0, color: cols[k] }));
    const tsum = items.reduce((a, b) => a + b.value, 0), focus = S.abc ?? 0;
    V.donut($('#cDonut'), { items, fmt: usd, sel: S.abc, center: [V.pct(items[focus].value / (tsum || 1) * 100, 0), `nhóm ${ABCN[focus]}`], onClick: it => toggle('abc', it.id) });
    // top 10
    const top = [...rows].sort((a, b) => b.sd - a.sd).slice(0, 10);
    V.hbars($('#cTop'), {
      items: top.map(r => ({ id: r.v, label: r.name, value: r.sd * 1000, color: cols[r.abc], status: watched(r) ? r.level + 1 : null, name: 'Doanh thu', extra: `${V.tipRow(cols[r.abc], 'Biên', V.pct(r.mg))}<div class="note">${stHTML(r.level, r.issues.join(', ') || 'Ổn')}</div>` })),
      fmt: v => V.money(v, 1), sel: S.v, onClick: it => toggle('v', it.id), status: s => stHTML(s - 1, ''),
    });
  }

  // ============================================================ 2. XU HƯỚNG (dòng thời gian)
  function pgTrend(main) {
    main.innerHTML = `<div class="page" id="pg-trend">
      ${card('ga', 'trend', 'Doanh thu và tiền mua theo tháng', { chart: 'tLine', hint: 'Bấm tháng để lọc', dax: 'Doanh thu' })}
      ${card('gb', 'bars', 'Tăng trưởng doanh thu MoM', { chart: 'tGrow', dax: 'Tăng trưởng MoM' })}
      ${card('gc', 'percent', 'Biên theo tháng', { chart: 'tMg', hint: 'Đỏ < 20%, vàng < 25%', dax: 'Mức biên' })}
      ${card('gd', 'calendar', 'So sánh quý', { body: '<div class="tbl" id="tQ"></div>', dax: 'Tăng trưởng QoQ' })}</div>`;
    const f = F({ noTime: true }), R = E.evaluate(['m'], ['sd', 'rd', 'mg'], f);
    const labs = Array.from({ length: 12 }, (_, i) => `T${i + 1}`), val = id => labs.map((_, i) => R.value(i + 1, id).v ?? null);
    const sd = val('sd').map(v => v == null ? null : v * 1000), rd = val('rd').map(v => v == null ? null : v * 1000), mg = val('mg');
    const band = S.m ? [S.m - 1, S.m - 1] : S.q ? [(S.q - 1) * 3, S.q * 3 - 1] : null;
    const mx = Math.max(...sd.filter(v => v != null), ...rd.filter(v => v != null));
    V.lines($('#tLine'), { labels: labs, series: [{ name: 'Doanh thu', color: cv('s1'), values: sd, area: true }, { name: 'Tiền mua', color: cv('s2'), values: rd }], fmt: v => V.money(v, 1), axis: V.axisFmt(mx), band, onClick: i => toggle('m', i + 1) });
    const gr = sd.map((v, i) => i === 0 || v == null || !sd[i - 1] ? null : (v / sd[i - 1] - 1) * 100);
    V.diverging($('#tGrow'), { labels: labs.slice(1), values: gr.slice(1), fmt: v => V.signed(v), sel: S.m > 1 ? S.m - 2 : null, onClick: i => toggle('m', i + 2) });
    const totMg = totals(f, ['mg']).mg;
    V.lines($('#tMg'), {
      labels: labs, series: [{ name: 'Biên', color: cv('s3'), values: mg }], fmt: v => V.pct(v), axis: v => nf(v, 0) + '%', yMin: Math.min(15, Math.floor(Math.min(...mg.filter(v => v != null)) - 2)), band,
      ref: [{ from: -100, to: 20, color: cv('crit') }, { from: 20, to: 25, color: cv('warn') }, { v: totMg, label: `TB ${nf(totMg, 1)}%`, color: cv('ink2') }],
      dots: v => cv(['good', 'warn', 'crit'][level('mg', v)]), onClick: i => toggle('m', i + 1),
    });
    // bảng quý: tăng trưởng QoQ + định dạng có điều kiện
    const Q = E.evaluate(['q'], ['sd', 'mg', 'rd'], f), qs = [1, 2, 3, 4].map(k => ({ k, sd: Q.value(k, 'sd').v, mg: Q.value(k, 'mg').v }));
    const mxq = Math.max(...qs.map(r => r.sd || 0));
    const dl = (x, suf, d = 1) => x == null ? '<span class="delta flat">—</span>' : `<span class="delta ${x >= 0 ? 'up' : 'down'}">${x >= 0 ? '▲' : '▼'} ${nf(Math.abs(x), d)}${suf}</span>`;
    $('#tQ').innerHTML = `<table><thead><tr><th>Quý</th><th class="n">Doanh thu<span class="u">USD</span></th><th class="n">QoQ</th><th class="n">Biên</th><th class="n">Δ biên</th></tr></thead><tbody>${qs.map((r, i) => {
      const p = qs[i - 1];
      return `<tr class="${S.q === r.k ? 'sel' : ''}" data-q="${r.k}"><td><b>Q${r.k}</b></td><td class="n dbar"><i style="width:${(r.sd || 0) / mxq * 100}%"></i><span>${usd(r.sd).replace(' USD', '')}</span></td><td class="n">${p && p.sd && r.sd != null ? dl((r.sd / p.sd - 1) * 100, '%') : dl(null)}</td><td class="n">${r.mg == null ? '—' : stHTML(level('mg', r.mg), V.pct(r.mg))}</td><td class="n">${p && p.mg != null && r.mg != null ? dl(r.mg - p.mg, ' đ') : dl(null)}</td></tr>`;
    }).join('')}</tbody></table>`;
    $('#tQ').querySelectorAll('tr[data-q]').forEach(tr => tr.onclick = () => toggle('q', +tr.dataset.q));
  }

  // ============================================================ 3. OLAP (khối 3D + pivot)
  const PIV_DIMS = ['q', 'm', 'abc', 'v', 'c', 'b', 'city', 's'];
  const PIV_MEAS = [['Bán – mua', ['sd', 'rd', 'gp', 'mg', 'sq', 'sp', 'st']], ['Tồn kho', ['iq1', 'turn', 'dos']], ['Đơn mua', ['pn', 'plead', 'pp90', 'pfrp']]];
  const MLAB = { sd: 'Doanh thu', rd: 'Tiền mua', gp: 'Chênh lệch bán – mua', mg: 'Biên bán – mua', sq: 'SL bán', sp: 'Giá bán TB', st: 'Tỷ lệ bán / nhận', iq1: 'Tồn cuối kỳ', turn: 'Vòng quay tồn', dos: 'Ngày cung ứng', pn: 'Số PO', plead: 'Lead time TB', pp90: 'Lead time P90', pfrp: 'Phí VC / giá trị PO' };
  const PRESETS = [
    { icon: 'percent', t: 'Biên: quý × nhóm NCC', rows: 'abc', cols: 'q', meas: 'mg' },
    { icon: 'vendor', t: 'Top NCC theo quý', rows: 'v', cols: 'q', meas: 'sd' },
    { icon: 'wine', t: 'Phân khúc × nhóm hàng', rows: 'b', cols: 'c', meas: 'sd' },
    { icon: 'turn', t: 'Vòng quay theo phân khúc', rows: 'b', cols: '', meas: 'turn' },
    { icon: 'clock', t: 'Giao chậm theo NCC', rows: 'v', cols: 'q', meas: 'pp90' },
    { icon: 'store', t: 'Thành phố × quý', rows: 'city', cols: 'q', meas: 'sd' },
  ];
  function fmtMeas(id, v) {
    if (v == null) return '—';
    const m = E.MEAS_BY[id];
    if (m.unit === 'nghìn USD') return V.money(v * 1000, 1, '');
    if (m.unit === 'chai') return V.money(v, 1, '');
    if (m.unit === '%') return nf(v, 1) + '%';
    if (m.unit === 'USD') return nf(v, 2);
    return nf(v, m.dec ?? 0);
  }
  const unitOf = id => ({ 'nghìn USD': 'USD', chai: 'chai', '%': '', USD: 'USD/chai', ngày: 'ngày', PO: 'PO', 'vòng/năm': 'vòng/năm' }[E.MEAS_BY[id].unit] || '');
  const memLab = (a, k) => a === 'v' ? vName(k) : a === 'city' ? cityName(k) : a === 's' ? storeName(k) : ATTR[a].lab(k);

  function pgOlap(main) {
    const O = S.olap;
    const measSel = `<select class="s" id="oMeas" title="Chỉ số">${PIV_MEAS.map(([g, ids]) => `<optgroup label="${g}">${ids.map(id => `<option value="${id}"${id === O.meas ? ' selected' : ''}>${MLAB[id]}</option>`).join('')}</optgroup>`).join('')}</select>`;
    const dimSel = (id, cur, none) => `<select class="s" id="${id}" title="${none ? 'Cột' : 'Hàng'}">${none ? `<option value="">— không cột —</option>` : ''}${PIV_DIMS.map(d => `<option value="${d}"${d === cur ? ' selected' : ''}>${ATTR[d].label}</option>`).join('')}</select>`;
    main.innerHTML = `<div class="page" id="pg-olap">
      ${card('ga', 'cube', 'Khối dữ liệu 3D', { hint: 'Kéo để xoay', body: `<div class="cubewrap" id="cubeWrap"><div class="cube3d" id="cube"></div></div><div class="cubebar"><div class="legend-seq" id="cubeLeg"></div><span style="flex:1"></span><button class="op" id="oClear"${Object.keys(O.slice).length ? '' : ' disabled'}>${ic('close')}Bỏ lát cắt</button></div><div class="qs" id="oPre"></div>` })}
      ${card('gb', 'table', 'Pivot', {
        tools: `${measSel}<span class="hint">Hàng</span>${dimSel('oRows', O.rows)}<span class="hint">Cột</span>${dimSel('oCols', O.cols, true)}`,
        body: `<div class="cubebar" style="padding:0 0 6px"><div class="ops">
            <button class="op" id="oSwap" title="Xoay hàng ↔ cột (X)"${O.cols ? '' : ' disabled'}>${ic('swap')}Pivot</button>
            <button class="op" id="oUp" title="Roll-up (U)"${O.stack.length ? '' : ' disabled'}>${ic('zoomOut')}Roll-up</button>
            <button class="op" id="oCsv">${ic('download')}CSV</button></div></div>
          <div class="crumbs" id="oCrumbs"></div><div class="tbl pv" id="oPivot" style="flex:0 1 auto;max-height:56%"></div><div class="chart" id="oChart" style="min-height:150px;margin-top:8px"></div>`,
      })}</div>`;
    $('#oPre').innerHTML = PRESETS.map((p, i) => `<button class="q${O.preset === i ? ' on' : ''}" data-preset="${i}">${ic(p.icon)}${esc(p.t)}</button>`).join('');
    drawCube(); drawPivot();
  }
  function cubeMeasure() { const m = E.MEAS_BY[S.olap.meas]; return m.facts.every(f => ['q', 'abc', 'c'].every(a => E.FACT[f].attrs.includes(a))) ? S.olap.meas : 'sd'; }
  function drawCube() {
    const host = $('#cubeWrap'), cube = $('#cube'); if (!host) return;
    const f = F(); delete f.q; delete f.abc; delete f.c;
    const cm = cubeMeasure(), R = E.evaluate(['q', 'abc', 'c'], [cm], f);
    const W = host.clientWidth, H = host.clientHeight, cs = Math.max(26, Math.min(64, W / 8.6, H / 6)), g = cs * 0.14, st = cs + g;
    const vals = []; for (let q = 1; q <= 4; q++) for (let a = 0; a < 3; a++) for (let c = 1; c <= 2; c++) vals.push(R.value(E.encodeKey([q, a, c]), cm).v);
    const fin = vals.filter(v => v != null), lo = Math.min(...fin), hi = Math.max(...fin);
    const ramp = [1, 2, 3, 4, 5].map(i => cv('seq' + i)), bin = v => v == null ? null : Math.min(4, Math.floor((v - lo) / (hi - lo || 1) * 5));
    const sl = S.olap.slice, inSl = (k, v) => !sl[k] || sl[k].has(v);
    let html = '';
    const face = (t, col, b) => `<div class="f" style="width:${cs}px;height:${cs}px;transform:${t};background:${col};filter:brightness(${b})"></div>`;
    let i = 0;
    for (let q = 1; q <= 4; q++) for (let a = 0; a < 3; a++) for (let c = 1; c <= 2; c++) {
      const v = vals[i++], col = v == null ? cv('surface2') : ramp[bin(v)], x = (q - 2.5) * st, y = (a - 1) * st, z = (c === 1 ? 0.5 : -0.5) * st;
      const on = inSl('q', q) && inSl('abc', a) && inSl('c', c), h = cs / 2;
      html += `<div class="cell${on ? '' : ' dim'}${Object.keys(sl).length === 3 && on ? ' pick' : ''}" data-q="${q}" data-a="${a}" data-c="${c}" style="width:${cs}px;height:${cs}px;left:${-h}px;top:${-h}px;transform:translate3d(${x}px,${y}px,${z}px)">` +
        face(`translateZ(${h}px)`, col, 1) + face(`rotateY(180deg) translateZ(${h}px)`, col, 0.8) + face(`rotateY(90deg) translateZ(${h}px)`, col, 0.84) +
        face(`rotateY(-90deg) translateZ(${h}px)`, col, 0.84) + face(`rotateX(90deg) translateZ(${h}px)`, col, 1.14) + face(`rotateX(-90deg) translateZ(${h}px)`, col, 0.7) + '</div>';
    }
    const lab = (k, v, text, tr) => `<span class="axl${sl[k] && sl[k].has(v) && sl[k].size === 1 ? ' on' : ''}" data-ax="${k}" data-v="${v}" style="transform:${tr} translate(-50%,-50%)">${text}</span>`;
    for (let q = 1; q <= 4; q++) html += lab('q', q, `Q${q}`, `translate3d(${(q - 2.5) * st}px,${1.5 * st + cs * 0.3}px,${0.5 * st + cs * 0.5}px)`);
    for (let a = 0; a < 3; a++) html += lab('abc', a, `Nhóm ${ABCN[a]}`, `translate3d(${-2.5 * st - cs * 0.55}px,${(a - 1) * st}px,${0.5 * st + cs * 0.5}px)`);
    for (let c = 1; c <= 2; c++) html += lab('c', c, c === 1 ? 'Mạnh' : 'Vang', `translate3d(${2 * st + cs * 0.55}px,${1.5 * st + cs * 0.3}px,${(c === 1 ? 0.5 : -0.5) * st}px)`);
    html += `<span class="axt" style="transform:translate3d(${-0.5 * st}px,${2.1 * st + cs * 0.3}px,${0.5 * st + cs * 0.5}px) translate(-50%,-50%)">Thời gian (quý)</span><span class="axt" style="transform:translate3d(${-2.5 * st - cs * 0.55}px,${-1.5 * st - cs * 0.2}px,${0.5 * st + cs * 0.5}px) translate(-50%,-50%)">Nhóm NCC</span><span class="axt" style="transform:translate3d(${2 * st + cs * 0.55}px,${2.1 * st + cs * 0.3}px,0) translate(-50%,-50%)">Nhóm hàng</span>`;
    cube.innerHTML = html;
    cube.style.transform = `rotateX(${S.rot.x}deg) rotateY(${S.rot.y}deg)`;
    $('#cubeLeg').innerHTML = `<span>${esc(MLAB[cm])}${cm !== S.olap.meas ? ' (khối không có chiều này)' : ''}</span><span>${fmtMeas(cm, lo)}</span>${ramp.map(c => `<i style="background:${c}"></i>`).join('')}<span>${fmtMeas(cm, hi)}</span>`;
    cube.querySelectorAll('.cell').forEach(c => {
      const q = +c.dataset.q, a = +c.dataset.a, cc = +c.dataset.c, v = R.value(E.encodeKey([q, a, cc]), cm).v;
      V.hover(c, `<h4>Q${q} · Nhóm ${ABCN[a]} · ${cc === 1 ? 'Rượu mạnh' : 'Rượu vang'}</h4>${V.tipRow(cv('s1'), MLAB[cm], (fmtMeas(cm, v) + ' ' + unitOf(cm)).trim())}<div class="note">Bấm: dice về ô này</div>`);
      c.addEventListener('click', () => { if (dragged) return; const same = sl.q && sl.q.size === 1 && sl.q.has(q) && sl.abc && sl.abc.has(a) && sl.c && sl.c.has(cc) && Object.keys(sl).length === 3; S.olap.slice = same ? {} : { q: new Set([q]), abc: new Set([a]), c: new Set([cc]) }; S.olap.stack = []; render(); });
    });
    cube.querySelectorAll('.axl').forEach(l => l.addEventListener('click', () => {
      const k = l.dataset.ax, v = +l.dataset.v, cur = sl[k];
      const ns = { ...sl }; if (cur && cur.size === 1 && cur.has(v)) delete ns[k]; else ns[k] = new Set([v]);
      S.olap.slice = ns; S.olap.stack = []; render();
    }));
  }
  let dragged = false;
  function bindCubeDrag() {
    const host = $('#cubeWrap'), cube = $('#cube'); if (!host) return;
    let p0 = null;
    host.onpointerdown = e => { p0 = { x: e.clientX, y: e.clientY, rx: S.rot.x, ry: S.rot.y }; dragged = false; cube.classList.add('drag'); };
    host.onpointermove = e => {
      if (!p0) return; const dx = e.clientX - p0.x, dy = e.clientY - p0.y;
      if (Math.abs(dx) + Math.abs(dy) > 4) dragged = true;
      S.rot.y = p0.ry + dx * 0.45; S.rot.x = Math.max(-70, Math.min(30, p0.rx - dy * 0.35));
      cube.style.transform = `rotateX(${S.rot.x}deg) rotateY(${S.rot.y}deg)`;
    };
    const up = () => { p0 = null; cube.classList.remove('drag'); setTimeout(() => { dragged = false; }, 0); };
    host.onpointerup = up; host.onpointerleave = up;
  }

  function drawPivot() {
    const O = S.olap, meas = O.meas, rows = O.rows, cols = O.cols && O.cols !== rows ? O.cols : '';
    const f = merge(F(), O.slice);
    const axis = cols ? [rows, cols] : [rows];
    const R = E.evaluate(axis, [meas], f), RR = E.evaluate([rows], [meas], f), RC = cols ? E.evaluate([cols], [meas], f) : null, RT = E.evaluate([], [meas], f);
    const ignored = E.ignoredFilters([meas], f).flatMap(([, a]) => a).filter((a, i, arr) => arr.indexOf(a) === i);
    // thứ tự hàng: chiều tự nhiên theo mã; NCC / cửa hàng / thành phố theo doanh thu, giới hạn 25
    let rk = [...new Set(R.keys.map(k => E.decodeKey(k, axis.length)[0]))];
    const big = ['v', 's', 'city'].includes(rows);
    if (big) { const ord = E.evaluate([rows], ['sd'], f); rk.sort((a, b) => (ord.value(b, 'sd').v || 0) - (ord.value(a, 'sd').v || 0)); rk = rk.slice(0, 25); } else rk.sort((a, b) => a - b);
    if (rows === 'v') rk = rk.filter(k => k !== 255);
    let ck = cols ? [...new Set(R.keys.map(k => E.decodeKey(k, 2)[1]))].sort((a, b) => a - b) : [];
    if (cols && ['v', 's', 'city'].includes(cols)) { const ord = E.evaluate([cols], ['sd'], f); ck.sort((a, b) => (ord.value(b, 'sd').v || 0) - (ord.value(a, 'sd').v || 0)); ck = ck.slice(0, 8); }
    if (rows === 'q' || rows === 'm') rk = rk.filter(k => k >= 1 && k <= 12 && (rows === 'm' || k <= 4));
    if (cols === 'q' || cols === 'm') ck = ck.filter(k => k >= 1 && k <= 12 && (cols === 'm' || k <= 4));
    const cell = (r, c) => { const x = R.value(cols ? E.encodeKey([r, c]) : r, meas); return x.na ? { na: x.na } : x; };
    const body = rk.map(r => cols ? ck.map(c => cell(r, c).v) : [cell(r).v]).flat().filter(v => v != null);
    const lo = Math.min(...body), hi = Math.max(...body), stat = TH[meas] ? meas : null;
    const heat = v => { if (v == null) return ''; const p = Math.round(8 + (v - lo) / (hi - lo || 1) * 52); return `background:color-mix(in srgb, var(--s1) ${p}%, transparent)${p > 46 ? ';color:#fff' : ''}`; };
    const td = x => x.na ? `<td class="n" title="${esc(x.na)}">n/a</td>` : `<td class="n heat" style="${heat(x.v)}">${stat && x.v != null ? stHTML(level(stat, x.v), fmtMeas(meas, x.v)) : fmtMeas(meas, x.v)}</td>`;
    const child = ATTR[rows].child && PIV_DIMS.includes(ATTR[rows].child) ? ATTR[rows].child : null;
    const head = `<tr><th class="rh">${esc(ATTR[rows].label)}</th>${cols ? ck.map(c => `<th class="n">${esc(memLab(cols, c))}</th>`).join('') : `<th class="n">${esc(MLAB[meas])}<span class="u">${unitOf(meas)}</span></th>`}${cols ? `<th class="n">Tổng</th>` : ''}</tr>`;
    const bodyH = rk.map(r => `<tr data-r="${r}"><td class="rh ${child ? 'drill' : ''}" title="${child ? 'Drill-down' : ''}">${esc(memLab(rows, r))}</td>${cols ? ck.map(c => td(cell(r, c))).join('') + `<td class="n"><b>${fmtMeas(meas, RR.value(r, meas).v)}</b></td>` : td(cell(r))}</tr>`).join('');
    const foot = `<tr><td class="rh">Tổng</td>${cols ? ck.map(c => `<td class="n">${fmtMeas(meas, RC.value(c, meas).v)}</td>`).join('') : ''}<td class="n">${fmtMeas(meas, RT.value(0, meas).v)}</td></tr>`;
    const naMsg = Object.values(R.na).length ? Object.entries(R.na).map(([fa, a]) => `${a.map(x => ATTR[x].label).join(', ')} không thuộc fact ${E.FACT[fa].label}`).join('; ') : '';
    $('#oPivot').innerHTML = rk.length ? `<table><thead>${head}</thead><tbody>${bodyH}</tbody><tfoot>${foot}</tfoot></table>` : `<div class="empty">${esc(naMsg ? naMsg + ': đổi chiều hàng/cột' : 'Không có dữ liệu cho lát cắt này')}</div>`;
    $('#oPivot').querySelectorAll('tr[data-r]').forEach(tr => tr.querySelector('.rh').onclick = () => {
      if (!child) return; const r = +tr.dataset.r;
      S.olap.stack.push({ rows, slice: S.olap.slice }); S.olap.slice = merge(S.olap.slice, { [rows]: new Set([r]) }); S.olap.rows = child; S.olap.preset = -1; render();
    });
    // đường drill + lát cắt + cảnh báo bộ lọc không áp dụng
    const parts = Object.entries(O.slice).map(([k, set]) => `${ATTR[k].label}: <b>${[...set].map(v => esc(memLab(k, v))).join(', ')}</b>`);
    $('#oCrumbs').innerHTML = `${ic('layers')}${parts.length ? parts.join(' › ') : 'Toàn khối'}${ignored.length ? ` <span class="st warn">${ic('warn')}Bỏ qua lọc: ${ignored.map(a => ATTR[a].label).join(', ')}</span>` : ''}${big && rk.length === 25 ? ' <span>(top 25)</span>' : ''}`;
    // biểu đồ của pivot
    {
      const pal = [cv('s1'), cv('s2'), cv('s3'), '#f2a600', '#ee7fac'];
      const series = cols ? ck.slice(0, 5).map((c, j) => ({ name: memLab(cols, c), color: pal[j], values: rk.map(r => cell(r, c).v ?? null) })) : [{ name: MLAB[meas], color: pal[0], values: rk.map(r => cell(r).v ?? null) }];
      requestAnimationFrame(() => V.grouped($('#oChart'), { cats: rk.map(r => memLab(rows, r)), series, fmt: v => fmtMeas(meas, v) + ' ' + unitOf(meas) }));
    }
    S._csv = [[ATTR[rows].label, ...(cols ? ck.map(c => memLab(cols, c)) : [MLAB[meas]])], ...rk.map(r => [memLab(rows, r), ...(cols ? ck.map(c => cell(r, c).v ?? '') : [cell(r).v ?? ''])])];
  }

  // ============================================================ 4. VẬN HÀNH (đơn mua, tồn, cảnh báo)
  function pgOps(main) {
    main.innerHTML = `<div class="page" id="pg-ops">
      ${card('ga', 'truck', 'Chu trình đơn mua', { chart: 'pPipe', size: 'short', hint: 'Số ngày TB mỗi chặng', dax: 'Lead time P90' })}
      ${card('gb', 'clock', 'Phân phối lead time', { chart: 'pHist', hint: 'Đặt → nhận đủ' })}
      ${card('gw', 'box', 'Cân đối tồn kho', { chart: 'pWf', hint: 'Đầu + nhận − bán = cuối', dax: 'Vòng quay tồn (quy năm)' })}
      ${card('gt', 'alert', 'Cảnh báo nhà cung cấp', { body: '<div class="tbl" id="pTbl"></div>', tools: seg('alertOnly', [['1', 'Cần chú ý'], ['0', 'Tất cả A–B']], S.alertOnly ? '1' : '0'), dax: 'Mức cảnh báo NCC' })}</div>`;
    const f = F(), noPO = poBlocked(f).length > 0, pos = noPO ? [] : E.drillThrough('po', f, 1e9).rows;
    const avg = i => pos.length ? pos.reduce((a, o) => a + o.lag[i], 0) / pos.length : 0;
    if (noPO) { V.empty($('#pPipe'), PO_NOTE); } else V.pipeline($('#pPipe'), {
      stages: [['Đặt hàng', 'Chờ lô đầu'], ['Lô đầu', 'Giao đủ'], ['Nhận đủ', 'Lập hóa đơn'], ['Hóa đơn', 'Thanh toán']].map(([from, short], i) => ({ from, short, label: `${from} → ${short.toLowerCase()}`, value: avg(i) })),
      total: pos.length ? `Tổng ${nf(pos.reduce((a, o) => a + o.cycle, 0) / pos.length, 1)} ngày, ${nf(pos.length)} PO` : '',
    });
    const leads = pos.map(o => o.r[P.lead]);
    if (leads.length) {
      const mn = Math.min(...leads), mx = Math.max(...leads), bins = Array.from({ length: mx - mn + 1 }, (_, i) => ({ x: mn + i, n: 0 }));
      leads.forEach(v => bins[v - mn].n++);
      const p50 = E.quant(leads, 0.5), p90 = E.quant(leads, 0.9);
      V.histogram($('#pHist'), { bins, marks: [{ i: Math.round(p50) - mn, label: `P50 ${nf(p50, 0)}` }, { i: Math.round(p90) - mn, label: `P90 ${nf(p90, 0)}` }] });
    } else V.empty($('#pHist'), noPO ? PO_NOTE : undefined);
    const t = totals(F({ noTime: true }), ['iq0', 'iq1', 'rq', 'sq']);
    if (t.iq0 != null) V.waterfall($('#pWf'), {
      steps: [{ label: 'Tồn đầu', value: t.iq0, total: true }, { label: 'Nhận', value: t.rq || 0 }, { label: 'Bán', value: -(t.sq || 0) }, { label: 'Chênh lệch', value: t.iq1 - t.iq0 - (t.rq || 0) + (t.sq || 0) }, { label: 'Tồn cuối', value: t.iq1, total: true }],
      fmt: v => V.money(v, 1, ''), axis: V.axisFmt(Math.max(t.iq0, t.iq1, t.iq0 + (t.rq || 0))),
    }); else V.empty($('#pWf'));
    // bảng cảnh báo: định dạng có điều kiện (icon + màu + thanh dữ liệu)
    let rows = vendorRows(f).filter(watched);
    if (S.alertOnly) rows = rows.filter(r => r.level > 0);
    const sk = S.opsSort || { k: 'level', d: -1 };
    rows.sort((a, b) => (typeof a[sk.k] === 'string' ? a[sk.k].localeCompare(b[sk.k], 'vi') : (a[sk.k] ?? -1e9) - (b[sk.k] ?? -1e9)) * sk.d || b.sd - a.sd);
    const mx = Math.max(1, ...rows.map(r => r.sd));
    const H = [['level', 'Trạng thái', ''], ['name', 'Nhà cung cấp', ''], ['abc', 'Nhóm', ''], ['sd', 'Doanh thu', 'USD'], ['mg', 'Biên', '%'], ['turn', 'Vòng quay', 'vòng/năm'], ['dos', 'Cung ứng', 'ngày'], ['pp90', 'Lead P90', 'ngày'], ['pn', 'Số PO', 'PO']];
    $('#pTbl').innerHTML = rows.length ? `<table><thead><tr>${H.map(([k, l, u]) => `<th class="${['name', 'level', 'abc'].includes(k) ? '' : 'n'}${k === 'name' ? ' rh' : ''}" data-sort="${k}">${l}${sk.k === k ? (sk.d < 0 ? ' ▼' : ' ▲') : ''}${u ? `<span class="u">${u}</span>` : ''}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr data-v="${r.v}" class="${S.v === r.v ? 'sel' : ''}">
      <td>${stHTML(r.level)}</td><td class="rh" title="${esc(r.name)}">${esc(r.name)}</td><td>${ABCN[r.abc]}</td>
      <td class="n dbar"><i style="width:${r.sd / mx * 100}%"></i><span>${usd(r.sd).replace(' USD', '')}</span></td>
      <td class="n">${stHTML(r.L.mg, V.pct(r.mg))}</td><td class="n">${nf(r.turn, 1)}</td><td class="n">${stHTML(r.L.dos, nf(r.dos, 0))}</td><td class="n">${r.pp90 == null ? '—' : stHTML(r.L.pp90, nf(r.pp90, 1))}</td><td class="n">${nf(r.pn)}</td></tr>`).join('')}</tbody></table>`
      : `<div class="empty">${stHTML(0, 'Không có NCC nào cần chú ý với bộ lọc này')}</div>`;
    $('#pTbl').querySelectorAll('th[data-sort]').forEach(th => th.onclick = () => { const k = th.dataset.sort; S.opsSort = { k, d: sk.k === k ? -sk.d : -1 }; render(); });
    $('#pTbl').querySelectorAll('tr[data-v]').forEach(tr => tr.onclick = () => toggle('v', +tr.dataset.v));
  }

  // ============================================================ 5. ĐỊA LÝ (bản đồ lục giác cửa hàng)
  function pgGeo(main) {
    const GM = { sd: ['Doanh thu', v => usd(v)], mg: ['Biên', v => V.pct(v)], turn: ['Vòng quay', v => nf(v, 1) + ' vòng/năm'] };
    main.innerHTML = `<div class="page" id="pg-geo">
      ${card('ga', 'map', 'Bản đồ 80 cửa hàng', { chart: 'gMap', size: 'tall', hint: 'Lớn nhất ở tâm, bố cục minh họa', tools: seg('geo', Object.entries(GM).map(([k, [l]]) => [k, l]), S.geo) })}
      ${card('gb', 'pin', 'Doanh thu theo thành phố', { chart: 'gTree', size: 'short' })}
      ${card('gc', 'store', 'Cửa hàng đang chọn', { body: '<div id="gDet" style="display:flex;flex-direction:column;gap:8px;flex:1;min-height:0"></div>' })}</div>`;
    const f = F({ noStore: true }), R = E.evaluate(['s'], ['sd', 'mg', 'turn', 'sq'], f);
    const rows = R.keys.map(k => ({ s: k, sd: R.value(k, 'sd').v, mg: R.value(k, 'mg').v, turn: R.value(k, 'turn').v, sq: R.value(k, 'sq').v })).filter(r => r.sd > 0).sort((a, b) => b.sd - a.sd);
    const m = S.geo, vs = rows.map(r => r[m]).filter(v => v != null).sort((a, b) => a - b);
    const qb = [0.2, 0.4, 0.6, 0.8].map(p => E.quant(vs, p)), ramp = [1, 2, 3, 4, 5].map(i => cv('seq' + i));
    const dark = document.documentElement.dataset.theme === 'dark';
    const color = v => { const b = v == null ? 0 : qb.filter(t => v > t).length; return { fill: v == null ? cv('surface2') : ramp[b], ink: (dark ? b < 3 : b >= 3) ? '#fff' : cv('ordInk') }; };
    V.hexmap($('#gMap'), {
      cells: rows.map(r => ({ id: r.s, short: String(STORE[r.s][0]), label: storeName(r.s), value: r[m], tip: V.tipRow(cv('s1'), 'Doanh thu', usd(r.sd)) + V.tipRow(cv('s3'), 'Biên', V.pct(r.mg)) + V.tipRow(cv('s2'), 'Vòng quay', nf(r.turn, 1)) })),
      color, sel: S.s, onClick: c => toggle('s', c.id), legend: { steps: ramp, lo: GM[m][1](vs[0]), hi: GM[m][1](vs.at(-1)) },
    });
    const fc = { ...f }; delete fc.city;
    const C = E.evaluate(['city'], ['sd'], fc), cs = C.keys.map(k => ({ id: k, label: cityName(k), value: (C.value(k, 'sd').v || 0) * 1000 })).sort((a, b) => b.value - a.value);
    const head = cs.slice(0, 14), rest = cs.slice(14).reduce((a, b) => a + b.value, 0);
    if (rest > 0) head.push({ id: -1, label: `Khác (${cs.length - 14})`, value: rest, color: cv('axis') });
    V.treemap($('#gTree'), { items: head, fmt: v => V.money(v, 1), sel: S.city, onClick: it => it.id >= 0 && toggle('city', it.id) });
    const sel = S.s ?? rows[0]?.s;
    if (sel == null) return V.empty($('#gDet'));
    const one = totals(merge(F({ noStore: true }), { s: new Set([sel]) }), ['sd', 'mg', 'turn', 'sq']);
    $('#gDet').innerHTML = `<b style="font-size:13.5px">${esc(storeName(sel))}${S.s == null ? ' <span class="hint">(lớn nhất)</span>' : ''}</b><div class="kv"><div><small>Doanh thu</small><b>${usd(one.sd)}</b></div><div><small>Biên</small><b>${stHTML(level('mg', one.mg), V.pct(one.mg))}</b></div><div><small>Vòng quay</small><b>${nf(one.turn, 1)}</b></div><div><small>SL bán</small><b>${V.qty(one.sq)}</b></div></div><div class="chart short" id="gTopV"></div>`;
    const TV = E.evaluate(['v'], ['sd'], merge(F({ noStore: true }), { s: new Set([sel]) }));
    const tv = TV.keys.filter(k => k !== 255).map(k => ({ id: k, label: vName(k), value: (TV.value(k, 'sd').v || 0) * 1000, color: ABCC()[ABC[k]] })).sort((a, b) => b.value - a.value).slice(0, 5);
    V.hbars($('#gTopV'), { items: tv, fmt: v => V.money(v, 1), onClick: it => toggle('v', it.id) });
  }

  // ============================================================ modal: DAX, xuất bản
  function modal(title, html) { $('#mTitle').textContent = title; $('#mBody').innerHTML = html; $('#modal').classList.add('on'); $('#mClose').focus(); }
  function showDax(focus) {
    modal('Công thức DAX (Power BI)', `<p class="hint" style="margin:0 0 10px">Measure trong bảng <b>Chỉ số</b> của <code>VPA_Dashboard.pbip</code>. Ngưỡng cảnh báo giống hệt bản web.</p>` +
      DAX.map(([n, g, c]) => `<div class="dax${n === focus ? ' hl' : ''}" data-n="${esc(n)}"><h5>${ic('fx')}${esc(n)}<span>${esc(g)}</span></h5><pre>${esc(c)}</pre></div>`).join(''));
    const t = $('#mBody').querySelector('.dax.hl'); if (t) t.scrollIntoView({ block: 'center' });
  }
  function showShare() {
    modal('Xuất bản lên web', `${PUBLIC_URL ? `<div class="link">${ic('globe')}<a href="${esc(PUBLIC_URL)}" target="_blank" rel="noopener">${esc(PUBLIC_URL)}</a></div>` : ''}
      <b>Bản web (HTML này)</b><ol class="steps"><li>Thư mục <code>outputs/dashboard/olap/</code> là trang tĩnh, không cần máy chủ.</li><li>GitHub Pages: đẩy thư mục lên repo, bật <i>Settings › Pages</i>.</li></ol>
      <b>Bản Power BI</b><ol class="steps"><li>Mở <code>VPA_Dashboard.pbip</code>, bấm <i>Refresh</i>, rồi <i>Publish</i> lên workspace.</li><li>Trên Power BI Service: <i>File › Embed report › Publish to web (public)</i>.</li><li>Dán mã nhúng hoặc đường link vào báo cáo.</li></ol>`);
  }

  // ============================================================ điều phối
  let lastPage = null;
  function render() {
    const pg = PAGES.find(p => p.id === S.page) || PAGES[0]; S.page = pg.id;
    renderMenu(); renderSlicers();
    const main = $('#main'), t0 = performance.now();
    E.lastStats.length = 0;
    pg.render(main);
    if (pg.id === 'olap') bindCubeDrag();
    if (lastPage !== pg.id) { main.scrollTop = 0; lastPage = pg.id; }
    main.dataset.ms = Math.round(performance.now() - t0);
  }
  function go(id) { if (!PAGES.some(p => p.id === id)) return; S.page = id; if (location.hash !== '#' + id) history.replaceState(null, '', '#' + id); $('#app').classList.remove('navOpen'); render(); }
  function reset() { Object.assign(S, { q: null, c: null, abc: null, v: null, s: null, m: null, city: null }); S.olap.slice = {}; S.olap.stack = []; render(); }
  function theme(t) { document.documentElement.dataset.theme = t; store.set('theme', t); document.querySelector('#btnTheme [data-ic], #btnTheme span').innerHTML = ic(t === 'dark' ? 'sun' : 'moon'); }

  document.addEventListener('click', e => {
    const t = e.target.closest('[data-pg],[data-set],[data-clear],[data-dax],[data-preset],[data-goto]');
    if (!t) return;
    if (t.dataset.pg) return go(t.dataset.pg);
    if (t.dataset.goto) return go(t.dataset.goto);
    if (t.dataset.dax) { e.stopPropagation(); return showDax(t.dataset.dax); }
    if (t.dataset.clear) { if (t.dataset.clear === 'v') S.abc = null; return set(t.dataset.clear, null); }
    if (t.dataset.preset) { const p = PRESETS[+t.dataset.preset]; Object.assign(S.olap, { rows: p.rows, cols: p.cols, meas: p.meas, preset: +t.dataset.preset, stack: [], slice: {} }); return render(); }
    const k = t.dataset.set, raw = t.dataset.val;
    if (k === 'view') { S.olap.view = raw; return render(); }
    if (k === 'alertOnly') { S.alertOnly = raw === '1'; return render(); }
    if (k === 'geo') { S.geo = raw; return render(); }
    set(k, raw === '' ? null : +raw);
  });
  document.addEventListener('change', e => {
    const id = e.target.id;
    if (id === 'vSearch') { const i = VN.findIndex(n => n.toLowerCase() === e.target.value.trim().toLowerCase()); set('v', i >= 0 ? i : null); }
    if (id === 'oMeas') { S.olap.meas = e.target.value; S.olap.preset = -1; render(); }
    if (id === 'oRows') { S.olap.rows = e.target.value; if (S.olap.cols === S.olap.rows) S.olap.cols = ''; S.olap.stack = []; S.olap.preset = -1; render(); }
    if (id === 'oCols') { S.olap.cols = e.target.value; S.olap.preset = -1; render(); }
  });
  document.addEventListener('click', e => {
    const id = e.target.closest('button')?.id;
    if (id === 'oSwap' && S.olap.cols) { [S.olap.rows, S.olap.cols] = [S.olap.cols, S.olap.rows]; S.olap.stack = []; render(); }
    if (id === 'oUp' && S.olap.stack.length) { const p = S.olap.stack.pop(); S.olap.rows = p.rows; S.olap.slice = p.slice; render(); }
    if (id === 'oClear') { S.olap.slice = {}; S.olap.stack = []; render(); }
    if (id === 'oCsv' && S._csv) {
      const csv = '﻿' + S._csv.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(',')).join('\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = 'pivot_vpa2024.csv'; a.click();
    }
  });
  $('#btnReset').onclick = reset;
  $('#btnDax').onclick = () => showDax();
  $('#btnShare').onclick = showShare;
  $('#btnTheme').onclick = () => { theme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark'); render(); };
  $('#btnCollapse').onclick = () => { if (innerWidth >= 1200) { $('#app').classList.toggle('mini'); store.set('mini', $('#app').classList.contains('mini')); } else $('#app').classList.toggle('navOpen'); render(); };
  $('#btnMenuM').onclick = () => $('#app').classList.toggle('navOpen');
  $('#btnFilt').onclick = () => $('#app').classList.toggle('filtOpen');
  $('#mClose').onclick = () => $('#modal').classList.remove('on');
  $('#modal').onclick = e => { if (e.target.id === 'modal') $('#modal').classList.remove('on'); };
  $('#main').addEventListener('click', () => $('#app').classList.remove('navOpen'));
  document.addEventListener('keydown', e => {
    if (e.target.matches('input,select,textarea')) return;
    if (e.key === 'Escape') { $('#modal').classList.remove('on'); $('#app').classList.remove('navOpen'); }
    if (e.key === 'Enter' && e.target.dataset.goto) go(e.target.dataset.goto);
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const n = +e.key; if (n >= 1 && n <= PAGES.length) go(PAGES[n - 1].id);
    if (e.key === 't') $('#btnTheme').click();
    if (e.key === 'r') reset();
    if (e.key === 'm') $('#btnCollapse').click();
    if (S.page === 'olap' && e.key === 'x') $('#oSwap')?.click();
    if (S.page === 'olap' && e.key === 'u') $('#oUp')?.click();
  });
  addEventListener('hashchange', () => go(location.hash.slice(1)));
  let rt; new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(render, 120); }).observe($('#main'));

  // khởi động
  fillIcons(document);
  if (store.get('mini', false)) $('#app').classList.add('mini');
  theme(store.get('theme', matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
  S.page = PAGES.some(p => p.id === location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
  // tự kiểm tra tổng kiểm soát với lúc dựng cube
  const chk = E.D.check, tt = totals({}, ['sd', 'rd', 'iq0', 'iq1']);
  window.VPA_SELFTEST = { sales: Math.abs(tt.sd * 1e5 - chk.sales_d) < 1, recv: Math.abs(tt.rd * 1e5 - chk.recv_d) < 1, inv0: tt.iq0 === chk.inv0_q, inv1: tt.iq1 === chk.inv1_q, po: E.PO.length === chk.po_n };
  render();
  if (document.fonts) document.fonts.ready.then(render);
})();
