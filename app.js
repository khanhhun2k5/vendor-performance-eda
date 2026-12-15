/* VPA 2024: Dashboard hiệu quả nhà cung cấp.
 * Một mục tiêu phân tích: "NCC nào nên ưu tiên, NCC nào cần xử lý?"
 * Thiết kế theo "Guide to becoming a Data Storyteller" (Infocepts): 4 màn hình (tr.11: không quá 3–4) + 1 màn hình Tối ưu (mô hình quản lý dự trữ Wilson),
 * phân loại theo tr.6: Tổng quan = chiến lược; Phân tích (2 panel: thời gian, cửa hàng) và OLAP = phân tích; Vận hành = vận hành.
 * Mỗi báo cáo có tiêu đề là câu kết luận tính từ dữ liệu (Data story = data + visual + narrative, tr.2).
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
  const SRC_URL = 'https://www.kaggle.com/datasets/harshmadhavan/vendor-performance-analysis';
  const PUBLIC_URL = window.VPA_PUBLIC_URL || 'https://khanhhun2k5.github.io/vendor-performance-eda/';

  // ------------------------------------------------------------ tên dễ đọc (dữ liệu gốc viết HOA toàn bộ)
  const KEEP = new Set(['USA', 'LLC', 'LLP', 'LTD', 'US', 'NA', 'II', 'III', 'MHW', 'DBA', 'CO', 'SA', 'NV']);
  const title = s => String(s).trim().split(/\s+/).map(w => KEEP.has(w.replace(/[.,]/g, '')) ? w : w.toLowerCase().replace(/(^|[-&(/'.])(\p{L})/gu, (a, b, c) => b + c.toUpperCase())).join(' ');
  const VN = VEND.map(v => title(v[1]));
  const vName = v => v === 255 ? 'Chưa rõ NCC' : VN[v];
  const vShort = v => vName(v).replace(/\s*,?\s*\([^)]*\)/g, '').replace(/\b(Inc|Corp|Co|Llc|LLC|LLP|Company|Companies|USA|Ltd|Brands?|North America|Group)\b\.?/g, '').replace(/[,\s&]+$/, '').split(' ').slice(0, 2).join(' ');
  const cityName = k => title(CITIES[k]);
  const storeName = s => `Cửa hàng ${STORE[s][0]}, ${title(STORE[s][1])}`;
  const ABCN = ['A', 'B', 'C'], ABCC = () => [cv('abcA'), cv('abcB'), cv('abcC')]; // nhóm có thứ tự → sắc độ một màu (tr.34)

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
    olap: { rows: 'abc', rows2: 'c', cols: 'q', meas: 'mg', slice: {}, stack: [], view: 'table', preset: 0 },
    geo: 'sd', alertOnly: true, opsSort: null, optS: 100, optI: 25, optZ: 95, optSort: null, rot: { x: -22, y: -36 },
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

  // ------------------------------------------------------------ danh mục màn hình (primary navigation) và panel con (secondary navigation)
  const PAGES = [
    { id: 'overview', title: 'Tổng quan', tab: 'Tổng quan', type: 'Chiến lược', icon: 'overview', render: pgOverview },
    { id: 'analysis', title: 'Phân tích', tab: 'Phân tích', type: 'Phân tích', icon: 'trend', subs: [
      { id: 'trend', title: 'Theo thời gian', render: pgTrend },
      { id: 'geo', title: 'Theo cửa hàng', render: pgGeo }] },
    { id: 'olap', title: 'Khám phá OLAP', tab: 'OLAP', type: 'Phân tích', icon: 'cube', render: pgOlap },
    { id: 'ops', title: 'Vận hành', tab: 'Vận hành', type: 'Vận hành', icon: 'truck', render: pgOps },
    { id: 'opt', title: 'Tối ưu đặt hàng', tab: 'Tối ưu', type: 'Tối ưu', icon: 'target', render: pgOpt },
  ];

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

  // Info icon (tr.11): cách tính của từng chỉ số, hiện kèm DAX
  const DESC = {
    'Doanh thu': 'Tổng tiền bán lẻ trong kỳ và bộ lọc đang chọn.',
    'Biên bán – mua': '(Doanh thu − tiền mua hàng) / doanh thu. Ghép fact Bán hàng và fact Nhận hàng theo chiều NCC dùng chung (drill-across).',
    'Vòng quay tồn (quy năm)': 'Số chai bán trong kỳ, quy ra một năm, chia tồn bình quân. Càng cao hàng càng quay nhanh.',
    'Số ngày cung ứng': `Tồn cuối kỳ chia số chai bán bình quân mỗi ngày: hàng đang có đủ bán bao nhiêu ngày. Trên ${TH.dos.warn} ngày: theo dõi; trên ${TH.dos.crit} ngày: cần xử lý.`,
    'Lead time P90': `90% đơn mua được giao trong số ngày này. Trên ${TH.pp90.warn} ngày: theo dõi; từ ${TH.pp90.crit} ngày: cần xử lý.`,
    'Tăng trưởng QoQ': 'Doanh thu quý đang xem so với quý liền trước. Cả năm: so Q4 với Q3.',
    'Tăng trưởng MoM': 'Doanh thu tháng so với tháng liền trước.',
    'Δ Biên so quý trước': 'Chênh lệch biên (điểm phần trăm) giữa quý đang xem và quý liền trước.',
    'Mức biên': `Dưới ${TH.mg.crit}%: cần xử lý. Từ ${TH.mg.crit}% tới dưới ${TH.mg.warn}%: theo dõi.`,
    'Mức cảnh báo NCC': 'Mức cao nhất trong ba mức: biên, tồn kho, giao hàng.',
    'Số NCC cảnh báo': 'Số NCC nhóm A–B (95% doanh thu) có mức cảnh báo bằng 2 (cần xử lý).',
  };

  // ============================================================ khung: menu, slicer, chip, footer
  function renderMenu() {
    const pg = PAGES.find(p => p.id === S.page), cur = pg.subs ? pg.subs.find(x => x.id === S.sub) : null;
    $('#menu').innerHTML = PAGES.map((p, i) => `<button class="${p.id === S.page ? 'on' : ''}" data-pg="${p.id}" title="${esc(p.title)} (phím ${i + 1})"${p.id === S.page ? ' aria-current="page"' : ''}>${ic(p.icon)}${esc(p.title)}</button>`).join('');
    $('#tabbar').innerHTML = PAGES.map(p => `<button class="${p.id === S.page ? 'on' : ''}"${p.id === S.page ? ' aria-current="page"' : ''} data-pg="${p.id}">${ic(p.icon)}<span>${esc(p.tab)}</span></button>`).join('');
    $('#dd').innerHTML = PAGES.map(p => `<button role="menuitem" class="${p.id === S.page && !p.subs ? 'on' : ''}" data-pg="${p.id}">${ic(p.icon)}${esc(p.title)}</button>` +
      (p.subs || []).map(x => `<button role="menuitem" class="sub${p.id === S.page && x.id === S.sub ? ' on' : ''}" data-pg="${x.id}">${esc(x.title)}</button>`).join('')).join('') +
      `<hr><button role="menuitem" id="ddDax">${ic('fx')}Công thức DAX</button><button role="menuitem" id="ddShare">${ic('globe')}Chia sẻ dashboard</button>`;
    document.title = `VPA 2024: ${pg.title}${cur ? ': ' + cur.title : ''}`;
  }
  const seg = (key, opts, cur) => `<div class="seg" role="group">${opts.map(([v, l]) => `<button data-set="${key}" data-val="${v}" class="${String(cur) === String(v) ? 'on' : ''}" aria-pressed="${String(cur) === String(v)}">${l}</button>`).join('')}</div>`;
  function renderSlicers() {
    $('#slicers').innerHTML =
      `<div class="sl"><span>Kỳ</span>${seg('q', [['', 'Cả năm'], [1, 'Q1'], [2, 'Q2'], [3, 'Q3'], [4, 'Q4']], S.q ?? '')}</div>` +
      `<div class="sl"><span>Nhóm hàng</span>${seg('c', [['', 'Tất cả'], [1, 'Rượu mạnh'], [2, 'Vang']], S.c ?? '')}</div>` +
      `<div class="sl" title="Nhóm NCC theo doanh thu (phân tích ABC)"><span>Nhóm NCC</span>${seg('abc', [['', 'Tất cả'], [0, 'A'], [1, 'B'], [2, 'C']], S.abc ?? '')}</div>` +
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
    $('#btnReset').hidden = !n;
  }
  function renderFooter() {
    const d = new Date(), p2 = n => String(n).padStart(2, '0');
    $('#ftr').innerHTML = `<span>Nguồn: <a href="${SRC_URL}" target="_blank" rel="noopener">Vendor Performance Analysis (Kaggle)</a></span>` +
      `<span>Cập nhật ${p2(d.getHours())}:${p2(d.getMinutes())} ${p2(d.getDate())}/${p2(d.getMonth() + 1)}/${d.getFullYear()}</span>`;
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

  // ============================================================ report (tr.10–11)
  // Report header: dòng 1 là câu kết luận (điền sau khi tính, qua say()), dòng 2 nói biểu đồ đo gì. Info icon = cách tính. Call to action = nút đi tiếp.
  const infoBtn = name => name ? `<button class="info" data-dax="${esc(name)}" title="Cách tính: ${esc(name)}" aria-label="Cách tính ${esc(name)}">${ic('info')}</button>` : '';
  const ctaBtn = (pg, label) => `<button class="cta" data-goto="${pg}">${esc(label)}${ic('arrowR')}</button>`;
  const card = (cls, h, opts = {}) => {
    const key = opts.hid || opts.chart || '';
    return `<section class="card ${cls}${opts.hero ? ' hero' : ''}"><header><div class="hd"><h2${key ? ` id="h-${key}"` : ''}>${esc(h)}</h2>${opts.sub ? `<span class="sub">${opts.sub}</span>` : ''}</div><div class="tools">${opts.tools || ''}${opts.cta || ''}${infoBtn(opts.dax)}</div></header><div class="body">${opts.body || `<div class="chart ${opts.size || ''}" id="${opts.chart}"></div>`}</div></section>`;
  };
  const say = (key, text) => { const e = $('#h-' + key); if (e) e.textContent = text; };
  const subnav = () => {
    const pg = PAGES.find(p => p.id === 'analysis'), cur = pg.subs.find(x => x.id === S.sub) || pg.subs[0];
    return `<div class="subnav gn" role="radiogroup" aria-label="Panel phân tích">${pg.subs.map(x => `<button role="radio" aria-checked="${x.id === cur.id}" data-pg="${x.id}">${esc(x.title)}</button>`).join('')}</div>`;
  };
  const usd = k => V.money(k * 1000, 1); // engine trả nghìn USD

  // ============================================================ 1. TỔNG QUAN (dashboard chiến lược, tr.7)
  // Summary ở góc trên trái (tr.16); bullet chart, sparkline, bar chart (tr.7); tối đa 6–7 phần; ngưỡng xanh lá/đỏ kèm ▲▼ (tr.14).
  function growthCtx() {
    const cur = S.q || 4, prev = cur - 1;
    return { cur, prev, label: S.q ? `Q${cur} so Q${prev}` : 'Q4 so Q3' };
  }
  function pgOverview(main) {
    main.innerHTML = `<div class="page" id="pg-overview"><div class="kpis" id="kpis"></div>
      ${card('ga', 'Ma trận nhà cung cấp', { chart: 'cScatter', size: 'tall', dax: 'Biên bán – mua' })}
      ${card('gb', 'Cơ cấu doanh thu theo nhóm NCC', { chart: 'cAbc', size: 'short' })}
      ${card('gc', 'Top 10 nhà cung cấp', { chart: 'cTop', dax: 'Mức cảnh báo NCC', cta: ctaBtn('ops', 'Xem cảnh báo') })}</div>`;
    const f = F(), fT = F({ noTime: true }), g = growthCtx();
    const tot = totals(f, ['sd', 'mg', 'turn', 'dos', 'pp90', 'plead']), noPO = poBlocked(f).length > 0;
    if (noPO) tot.pp90 = null;
    const qc = g.prev >= 1 ? totals(merge(fT, { q: new Set([g.cur]) }), ['sd', 'mg', 'turn', 'pp90']) : null;
    const qp = g.prev >= 1 ? totals(merge(fT, { q: new Set([g.prev]) }), ['sd', 'mg', 'turn', 'pp90']) : null;
    const mon = E.evaluate(['m'], ['sd'], fT), mv = id => Array.from({ length: 12 }, (_, i) => mon.value(i + 1, id).v ?? null);
    const rows = vendorRows(f), wr = rows.filter(watched), nc = wr.filter(r => r.level === 2).length, nw = wr.filter(r => r.level === 1).length;
    const delta = (a, b, mode, d = 1) => {
      if (a == null || b == null || (mode === 'pct' && !b)) return `<span class="delta flat">—</span>`;
      const x = mode === 'pct' ? (a / b - 1) * 100 : a - b;
      if (!isFinite(x)) return `<span class="delta flat">—</span>`;
      const good = mode === 'inv' ? x < 0 : x > 0, suf = mode === 'pct' ? '%' : mode === 'pt' ? ' điểm' : ' ngày';
      if (nf(Math.abs(x), d) === nf(0, d)) return `<span class="delta flat">= 0${suf}</span>`;
      return `<span class="delta ${good ? 'up' : 'down'}">${x >= 0 ? '▲' : '▼'} ${nf(Math.abs(x), d)}${suf}</span>`;
    };
    const hi = S.q ? [(S.q - 1) * 3, S.q * 3 - 1] : null;
    const K = [
      { id: 'kAl', lb: 'NCC nhóm A–B cần xử lý', hero: true, alert: nc > 0, v: `${ic(nc ? 'crit' : 'ok')}${nf(nc)}`, u: `/ ${wr.length} NCC`, g: `${stHTML(nw ? 1 : 0, `${nw} theo dõi`)}<span class="cta">Xem danh sách${ic('arrowR')}</span>`, bar: [wr.length - nc - nw, nw, nc], dax: 'Số NCC cảnh báo' },
      { id: 'kSd', lb: 'Doanh thu', v: nf(tot.sd / 1000, 1), u: 'tr USD', cmp: true, g: qc && delta(qc.sd, qp.sd, 'pct'), spark: mv('sd'), dax: 'Tăng trưởng QoQ' },
      { id: 'kMg', lb: 'Biên bán – mua', lv: level('mg', tot.mg), v: nf(tot.mg, 1), u: '%', cmp: true, g: qc && delta(qc.mg, qp.mg, 'pt'), dax: 'Biên bán – mua',
        bullet: tot.mg == null ? null : { value: tot.mg, max: Math.max(40, tot.mg * 1.2), bands: [[TH.mg.crit, 0], [TH.mg.warn, 1], [1e9, 2]], marks: [[TH.mg.crit, TH.mg.crit + '%'], [TH.mg.warn, TH.mg.warn + '%']] } },
      { id: 'kTurn', lb: 'Vòng quay tồn', lv: level('dos', tot.dos), v: nf(tot.turn, 1), u: 'vòng/năm', g: `<span>Đủ bán <b>${nf(tot.dos, 0)}</b> ngày</span>`, dax: 'Số ngày cung ứng',
        bullet: tot.dos == null ? null : { value: tot.dos, max: Math.max(150, tot.dos * 1.2), bands: [[TH.dos.warn, 2], [TH.dos.crit, 1], [1e9, 0]], marks: [[TH.dos.warn, String(TH.dos.warn)], [TH.dos.crit, String(TH.dos.crit)]] } },
      { id: 'kLead', lb: 'Lead time P90', lv: noPO ? 0 : level('pp90', tot.pp90), v: nf(tot.pp90, 1), u: noPO ? '' : 'ngày', cmp: !noPO, g: noPO ? `<span title="${PO_NOTE}">Không áp dụng</span>` : qc && delta(qc.pp90, qp.pp90, 'inv', 1), dax: 'Lead time P90',
        bullet: noPO || tot.pp90 == null ? null : { value: tot.pp90, max: Math.max(24, tot.pp90 * 1.3), bands: [[TH.pp90.warn, 2], [TH.pp90.crit, 1], [1e9, 0]], marks: [[TH.pp90.warn, String(TH.pp90.warn)], [TH.pp90.crit, String(TH.pp90.crit)]] } },
    ];
    $('#kpis').innerHTML = K.map(k => `<div class="kpi${k.alert ? ' alert' : ''}${k.hero ? ' hero' : ''}" ${k.hero ? 'role="button" tabindex="0" data-goto="ops" title="Mở danh sách cảnh báo"' : ''}><span class="lb">${k.lb}</span>${infoBtn(k.dax)}
      <div class="v${k.lv ? ' lv' + k.lv : ''}">${k.v}<small>${k.u}</small></div>
      <div class="g">${k.cmp ? (qc ? `${k.g || ''}<span class="per">${g.label}</span>` : '<span class="delta flat">Q1: chưa có kỳ trước</span>') : (k.g || '')}</div>
      ${k.bar ? `<div class="sbar sp" title="Ổn / theo dõi / cần xử lý">${k.bar.map((n, i) => `<i style="flex:${n || 0.0001};background:var(--${['line', 'warn', 'crit'][i]})"></i>`).join('')}</div>` : `<div class="sp" id="${k.id}Sp"></div>`}</div>`).join('');
    for (const k of K) {
      if (k.spark) V.sparkline($('#' + k.id + 'Sp'), k.spark, { color: cv('s1'), hi });
      if (k.bullet) V.bullet($('#' + k.id + 'Sp'), k.bullet);
    }

    // ma trận NCC (bong bóng, trục x log). Màu nhóm A/B/C = sắc độ xanh; vòng cam = cần xử lý (highlight, tr.13)
    const pts = rows.filter(r => r.sd >= 50 && r.mg != null && r.mg > -50 && r.mg < 90);
    const maxIq = Math.max(1, ...pts.map(r => r.iq1 || 0)), cols = ABCC();
    const top5 = new Set([...pts].sort((a, b) => b.sd - a.sd).slice(0, 5).map(r => r.v));
    const hot = new Set(pts.filter(r => watched(r) && r.level === 2).sort((a, b) => b.sd - a.sd).slice(0, 3).map(r => r.v));
    const medX = E.quant(pts.map(r => r.sd * 1000), 0.5);
    V.scatter($('#cScatter'), {
      points: pts.map(r => ({
        id: r.v, x: r.sd * 1000, y: r.mg, r: 3.5 + 17 * Math.sqrt((r.iq1 || 0) / maxIq), color: cols[r.abc] || cols[2], label: r.name, lab: top5.has(r.v) || hot.has(r.v) ? vShort(r.v) : null, ring: watched(r) && r.level === 2,
        tip: V.tipRow(cols[r.abc], 'Doanh thu', usd(r.sd)) + V.tipRow(cols[r.abc], 'Biên', V.pct(r.mg)) + V.tipRow(cols[r.abc], 'Tồn cuối', V.qty(r.iq1)) + `<div class="note">${stHTML(r.level, r.issues.join(', ') || 'Ổn')}</div>`,
      })),
      xFmt: v => V.money(v, 0, ''), yFmt: v => nf(v, 0) + '%', xRef: medX, yRef: tot.mg, sel: S.v,
      quad: ['Ưu tiên giữ', 'Tiềm năng', 'Xem lại', 'Đàm phán giá'], legend: [[cols[0], 'Nhóm A'], [cols[1], 'Nhóm B'], [cols[2], 'Nhóm C'], ['ring', 'Cần xử lý']],
      onClick: p => toggle('v', p.id),
    });
    const crit = pts.filter(r => watched(r) && r.level === 2).sort((a, b) => b.sd - a.sd);
    say('cScatter', !wr.length ? 'Ma trận nhà cung cấp' : crit.length ? `Cần xử lý: ${crit.slice(0, 3).map(r => vShort(r.v)).join(', ')}${crit.length > 3 ? ` và ${crit.length - 3} NCC khác` : ''} (vòng cam)` : 'Không NCC nhóm A–B nào cần xử lý');
    // cơ cấu ABC: thanh 100% xếp chồng thay donut (tr.32)
    const fa = { ...f }; delete fa.abc;
    const ab = E.evaluate(['abc'], ['sd'], fa);
    const items = [0, 1, 2].map(k => ({ id: k, label: `Nhóm ${ABCN[k]}`, value: ab.value(k, 'sd').v || 0, color: cols[k], ink: k === 2 ? cv('ordInk') : '#fff' }));
    const tsum = items.reduce((a, b) => a + b.value, 0);
    V.stack100($('#cAbc'), { items, fmt: usd, sel: S.abc, onClick: it => toggle('abc', it.id) });
    const big = [...items].sort((a, b) => b.value - a.value)[0];
    say('cAbc', tsum ? `${big.label} tạo ${V.pct(big.value / tsum * 100, 0)} doanh thu` : 'Không có doanh thu với bộ lọc này');
    // top 10: một màu, màu nhấn cho NCC cần xử lý (tr.27)
    const top = [...rows].sort((a, b) => b.sd - a.sd).slice(0, 10);
    V.hbars($('#cTop'), {
      items: top.map(r => ({ id: r.v, label: r.name, value: r.sd * 1000, color: watched(r) && r.level === 2 ? cv('hi') : cv('s1'), status: watched(r) ? r.level + 1 : null, name: 'Doanh thu', extra: `${V.tipRow(cols[r.abc], 'Biên', V.pct(r.mg))}<div class="note">${stHTML(r.level, r.issues.join(', ') || 'Ổn')}</div>` })),
      fmt: v => V.money(v, 1), sel: S.v, onClick: it => toggle('v', it.id),
    });
    say('cTop', top.length && top[0].sd > 0 ? `${top[0].name} dẫn đầu với ${usd(top[0].sd)}` : 'Top 10 nhà cung cấp');
  }

  // ============================================================ 2. PHÂN TÍCH (dashboard phân tích, tr.8): panel "Theo thời gian"
  // Trend line, time series, deviation bar; tương tác cao; so sánh theo kỳ.
  function pgTrend(main) {
    main.innerHTML = `<div class="page" id="pg-trend">${subnav()}
      ${card('ga', 'Doanh thu và tiền mua theo tháng', { chart: 'tLine', hero: true, dax: 'Doanh thu' })}
      ${card('gb', 'Tăng trưởng doanh thu so tháng trước', { chart: 'tGrow', dax: 'Tăng trưởng MoM' })}
      ${card('gc', 'Biên theo tháng', { chart: 'tMg', dax: 'Mức biên' })}
      ${card('gd', 'So sánh quý', { hid: 'tQ', body: '<div class="tbl" id="tQ"></div>', dax: 'Tăng trưởng QoQ' })}</div>`;
    const f = F({ noTime: true }), R = E.evaluate(['m'], ['sd', 'rd', 'mg'], f);
    const labs = Array.from({ length: 12 }, (_, i) => `T${i + 1}`), val = id => labs.map((_, i) => R.value(i + 1, id).v ?? null);
    const sd = val('sd').map(v => v == null ? null : v * 1000), rd = val('rd').map(v => v == null ? null : v * 1000), mg = val('mg');
    const band = S.m ? [S.m - 1, S.m - 1] : S.q ? [(S.q - 1) * 3, S.q * 3 - 1] : null;
    const fin = sd.filter(v => v != null), mx = Math.max(...fin, ...rd.filter(v => v != null));
    V.lines($('#tLine'), { labels: labs, series: [{ name: 'Doanh thu', color: cv('s1'), values: sd }, { name: 'Tiền mua', color: cv('s2'), values: rd }], fmt: v => V.money(v, 1), axis: V.axisFmt(mx), band, onClick: i => toggle('m', i + 1) });
    if (fin.some(v => v > 0)) { const iMax = sd.indexOf(Math.max(...fin)); say('tLine', `Doanh thu cao nhất vào tháng ${iMax + 1}: ${V.money(sd[iMax], 1)}`); }
    const gr = sd.map((v, i) => i === 0 || v == null || !sd[i - 1] ? null : (v / sd[i - 1] - 1) * 100);
    V.diverging($('#tGrow'), { labels: labs.slice(1), values: gr.slice(1), fmt: v => V.signed(v), sel: S.m > 1 ? S.m - 2 : null, onClick: i => toggle('m', i + 2) });
    const nDown = gr.filter(v => v != null && v < 0).length;
    if (!fin.some(v => v > 0)) say('tGrow', 'Không có doanh thu với bộ lọc này'); else say('tGrow', nDown ? `${nDown} tháng doanh thu giảm so tháng trước` : 'Doanh thu không giảm tháng nào');
    const totMg = totals(f, ['mg']).mg, mgv = mg.filter(v => v != null);
    V.lines($('#tMg'), {
      labels: labs, series: [{ name: 'Biên', color: cv('abcA'), values: mg }], fmt: v => V.pct(v), axis: v => nf(v, 0) + '%', yMin: Math.min(15, Math.floor(Math.min(...mgv) - 2)), band,
      ref: [{ v: TH.mg.crit, label: `Ngưỡng ${TH.mg.crit}%`, color: cv('ink2') }, { v: totMg, label: `TB ${nf(totMg, 1)}%`, color: cv('axis') }],
      dots: v => v < TH.mg.crit ? cv('hi') : null, onClick: i => toggle('m', i + 1),
    });
    if (mgv.length) say('tMg', `Biên dao động từ ${V.pct(Math.min(...mgv))} đến ${V.pct(Math.max(...mgv))}`);
    // bảng quý: tăng trưởng QoQ + định dạng có điều kiện
    const Q = E.evaluate(['q'], ['sd', 'mg', 'rd'], f), qs = [1, 2, 3, 4].map(k => ({ k, sd: Q.value(k, 'sd').v, mg: Q.value(k, 'mg').v }));
    const mxq = Math.max(...qs.map(r => r.sd || 0));
    const dl = (x, suf, d = 1) => x == null ? '<span class="delta flat">—</span>' : `<span class="delta ${x >= 0 ? 'up' : 'down'}">${x >= 0 ? '▲' : '▼'} ${nf(Math.abs(x), d)}${suf}</span>`;
    $('#tQ').innerHTML = `<table><thead><tr><th>Quý</th><th class="n">Doanh thu<span class="u">USD</span></th><th class="n">QoQ</th><th class="n">Biên</th><th class="n">Δ biên<span class="u">điểm</span></th></tr></thead><tbody>${qs.map((r, i) => {
      const p = qs[i - 1];
      return `<tr class="${S.q === r.k ? 'sel' : ''}${p && p.sd && r.sd != null && r.sd < p.sd ? ' down' : ''}" data-q="${r.k}"><td><b>Q${r.k}</b></td><td class="n dbar"><i style="width:${(r.sd || 0) / mxq * 100}%"></i><span>${usd(r.sd).replace(' USD', '')}</span></td><td class="n">${p && p.sd && r.sd != null ? dl((r.sd / p.sd - 1) * 100, '%') : dl(null)}</td><td class="n">${r.mg == null ? '—' : stHTML(level('mg', r.mg), V.pct(r.mg))}</td><td class="n">${p && p.mg != null && r.mg != null ? dl(r.mg - p.mg, '') : dl(null)}</td></tr>`;
    }).join('')}</tbody></table>`;
    $('#tQ').querySelectorAll('tr[data-q]').forEach(tr => tr.onclick = () => toggle('q', +tr.dataset.q));
    const best = qs.filter(r => r.sd != null).sort((a, b) => b.sd - a.sd)[0];
    if (best && best.sd > 0) say('tQ', `Q${best.k} có doanh thu cao nhất: ${usd(best.sd)}`);
  }

  // ============================================================ 3. OLAP (khối 3D + pivot)
  const PIV_DIMS = ['q', 'm', 'abc', 'v', 'c', 'b', 'city', 's'];
  const PIV_MEAS = [['Bán – mua', ['sd', 'rd', 'gp', 'mg', 'sq', 'sp', 'st']], ['Tồn kho', ['iq1', 'turn', 'dos']], ['Đơn mua', ['pn', 'plead', 'pp90', 'pfrp']]];
  const MLAB = { sd: 'Doanh thu', rd: 'Tiền mua', gp: 'Chênh lệch bán – mua', mg: 'Biên bán – mua', sq: 'SL bán', sp: 'Giá bán TB', st: 'Tỷ lệ bán / nhận', iq1: 'Tồn cuối kỳ', turn: 'Vòng quay tồn', dos: 'Ngày cung ứng', pn: 'Số PO', plead: 'Lead time TB', pp90: 'Lead time P90', pfrp: 'Phí VC / giá trị PO' };
  const PRESETS = [
    { icon: 'percent', t: 'Biên: nhóm NCC × nhóm hàng × quý', rows: 'abc', rows2: 'c', cols: 'q', meas: 'mg' },
    { icon: 'vendor', t: 'Top NCC theo quý', rows: 'v', cols: 'q', meas: 'sd' },
    { icon: 'wine', t: 'Phân khúc × nhóm hàng × quý', rows: 'b', rows2: 'c', cols: 'q', meas: 'sd' },
    { icon: 'turn', t: 'Vòng quay theo phân khúc', rows: 'b', cols: '', meas: 'turn' },
    { icon: 'clock', t: 'Giao chậm theo NCC', rows: 'v', cols: 'q', meas: 'pp90' },
    { icon: 'store', t: 'Thành phố × nhóm hàng × quý', rows: 'city', rows2: 'c', cols: 'q', meas: 'sd' },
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
    const dimSel = (id, cur, none) => `<select class="s" id="${id}">${none ? `<option value="">—</option>` : ''}${PIV_DIMS.map(d => `<option value="${d}"${d === cur ? ' selected' : ''}>${ATTR[d].label}</option>`).join('')}</select>`;
    main.innerHTML = `<div class="page" id="pg-olap">
      ${card('ga', 'Khối dữ liệu: quý × nhóm NCC × nhóm hàng', { body: `<div class="cubewrap" id="cubeWrap"><div class="cube3d" id="cube"></div></div><div class="cubebar"><div class="legend-seq" id="cubeLeg"></div><span style="flex:1"></span><button class="op" id="oClear"${Object.keys(O.slice).length ? '' : ' disabled'}>${ic('close')}Bỏ lát cắt</button></div><div class="qs" id="oPre"></div>` })}
      ${card('gb', 'Pivot', {
        hid: 'oPivot', hero: true,
        body: `<div class="pvsel"><label>Chỉ số ${measSel}</label><label>Hàng ${dimSel('oRows', O.rows)}</label><label>× ${dimSel('oRows2', O.rows2, true)}</label><label>Cột ${dimSel('oCols', O.cols, true)}</label></div>
          <div class="cubebar" style="padding:0 0 6px"><div class="ops">
            <button class="op" id="oSwap" title="Xoay hàng ↔ cột (X)"${O.cols ? '' : ' disabled'}>${ic('swap')}Pivot</button>
            <button class="op" id="oUp" title="Roll-up (U)"${O.stack.length ? '' : ' disabled'}>${ic('zoomOut')}Roll-up</button>
            <button class="op" id="oCsv">${ic('download')}CSV</button></div></div>
          <div class="crumbs" id="oCrumbs"></div><div class="tbl pv" id="oPivot" style="flex:0 1 auto;max-height:56%"></div><div class="chart" id="oChart" style="min-height:150px;margin-top:8px"></div>`,
      })}</div>`;
    $('#oPre').innerHTML = '<b>Câu hỏi gợi ý</b>' + PRESETS.map((p, i) => `<button class="q${O.preset === i ? ' on' : ''}" data-preset="${i}">${ic('arrowR')}${esc(p.t)}</button>`).join('');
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
      V.hover(c, `<h4>Q${q}</h4>${V.tipRow(cv('surface2'), 'Nhóm NCC', ABCN[a])}${V.tipRow(cv('surface2'), 'Nhóm hàng', cc === 1 ? 'Rượu mạnh' : 'Rượu vang')}${V.tipRow(cv('s1'), MLAB[cm], (fmtMeas(cm, v) + ' ' + unitOf(cm)).trim())}<div class="note">Bấm: dice về ô này</div>`);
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

  // Pivot tối đa 3 chiều: Hàng (A) × Hàng 2 (B, lồng trong A) × Cột (C). Có dòng tổng phụ cho mỗi nhóm A.
  const GOOD_HIGH = new Set(['sd', 'gp', 'mg', 'sq', 'st', 'turn']), GOOD_LOW = new Set(['dos', 'plead', 'pp90', 'pfrp']);
  function drawPivot() {
    const O = S.olap, meas = O.meas, rows = O.rows;
    const rows2 = O.rows2 && O.rows2 !== rows ? O.rows2 : '';
    const cols = O.cols && O.cols !== rows && O.cols !== rows2 ? O.cols : '';
    const f = merge(F(), O.slice);
    const rAx = rows2 ? [rows, rows2] : [rows], axis = cols ? [...rAx, cols] : rAx;
    const R = E.evaluate(axis, [meas], f), RR = E.evaluate(rAx, [meas], f), RT = E.evaluate([], [meas], f);
    const R1 = rows2 ? E.evaluate([rows], [meas], f) : null, RC = cols ? E.evaluate([cols], [meas], f) : null, RS = rows2 && cols ? E.evaluate([rows, cols], [meas], f) : null;
    const ignored = E.ignoredFilters([meas], f).flatMap(([, a]) => a).filter((a, i, arr) => arr.indexOf(a) === i);
    const keysAt = (res, n, pos) => [...new Set(res.keys.map(k => E.decodeKey(k, n)[pos]))];
    const BIG = ['v', 's', 'city'];
    const order = (a, ks, cap) => {
      let o = ks;
      if (a === 'v') o = o.filter(k => k !== 255);
      if (a === 'q' || a === 'm') o = o.filter(k => k >= 1 && k <= (a === 'q' ? 4 : 12));
      if (!BIG.includes(a)) return o.sort((x, y) => x - y);
      const ord = E.evaluate([a], ['sd'], f);
      return o.sort((x, y) => (ord.value(y, 'sd').v || 0) - (ord.value(x, 'sd').v || 0)).slice(0, cap);
    };
    const cap1 = rows2 ? 12 : 25;
    const r1k = order(rows, keysAt(RR, rAx.length, 0), cap1);
    const r2all = rows2 ? order(rows2, keysAt(RR, 2, 1), 8) : [];
    const ck = cols ? order(cols, keysAt(R, axis.length, axis.length - 1), 8) : [];
    const has = new Set(RR.keys);
    const groups = r1k.map(r1 => ({ r1, r2s: rows2 ? r2all.filter(r2 => has.has(E.encodeKey([r1, r2]))) : [null] })).filter(g => g.r2s.length);
    const rkey = (r1, r2) => rows2 ? E.encodeKey([r1, r2]) : r1;
    const cell = (r1, r2, c) => { const x = R.value(cols ? E.encodeKey(rows2 ? [r1, r2, c] : [r1, c]) : rkey(r1, r2), meas); return x.na ? { na: x.na } : x; };
    const body = groups.flatMap(g => g.r2s.flatMap(r2 => cols ? ck.map(c => cell(g.r1, r2, c).v) : [cell(g.r1, r2).v])).filter(v => v != null);
    const lo = Math.min(...body), hi = Math.max(...body), stat = TH[meas] ? meas : null;
    // giá trị cần chú ý: ô tệ nhất theo chiều tốt/xấu của chỉ số, và mọi giá trị âm
    const worst = body.length > 2 ? (GOOD_HIGH.has(meas) ? lo : GOOD_LOW.has(meas) ? hi : null) : null;
    const heat = v => { if (v == null) return ''; const p = Math.round(8 + (v - lo) / (hi - lo || 1) * 52); return `background:color-mix(in srgb, var(--s1) ${p}%, transparent)${p > 46 ? ';color:#fff' : ''}`; };
    const flag = v => v == null ? '' : v === worst ? ' worst' : v < 0 ? ' neg' : '';
    const td = x => x.na ? `<td class="n" title="${esc(x.na)}">n/a</td>` : `<td class="n heat${flag(x.v)}" style="${flag(x.v) ? '' : heat(x.v)}">${stat && x.v != null ? stHTML(level(stat, x.v), fmtMeas(meas, x.v)) : fmtMeas(meas, x.v)}</td>`;
    const tot = v => `<td class="n tot${v != null && v < 0 ? ' neg' : ''}"><b>${fmtMeas(meas, v)}</b></td>`;
    const child = a => ATTR[a].child && PIV_DIMS.includes(ATTR[a].child) ? ATTR[a].child : null;
    const ch1 = child(rows), ch2 = rows2 ? child(rows2) : null;
    const head = `<tr><th class="rh">${esc(ATTR[rows].label)}</th>${rows2 ? `<th class="rh2">${esc(ATTR[rows2].label)}</th>` : ''}${cols ? ck.map(c => `<th class="n">${esc(memLab(cols, c))}</th>`).join('') : `<th class="n">${esc(MLAB[meas])}<span class="u">${unitOf(meas)}</span></th>`}${cols ? `<th class="n">Tổng</th>` : ''}</tr>`;
    const bodyH = groups.map(g => {
      const span = rows2 ? g.r2s.length + 1 : 1;
      const lines = g.r2s.map((r2, i) => `<tr>${i === 0 ? `<td class="rh${ch1 ? ' drill' : ''}" rowspan="${span}" data-d1="${g.r1}">${esc(memLab(rows, g.r1))}</td>` : ''}${rows2 ? `<td class="rh2${ch2 ? ' drill' : ''}" data-d1="${g.r1}" data-d2="${r2}">${esc(memLab(rows2, r2))}</td>` : ''}${cols ? ck.map(c => td(cell(g.r1, r2, c))).join('') + tot(RR.value(rkey(g.r1, r2), meas).v) : td(cell(g.r1, r2))}</tr>`).join('');
      const sub = rows2 ? `<tr class="sub"><td class="rh2">Tổng</td>${cols ? ck.map(c => tot(RS.value(E.encodeKey([g.r1, c]), meas).v)).join('') : ''}${tot(R1.value(g.r1, meas).v)}</tr>` : '';
      return lines + sub;
    }).join('');
    const foot = `<tr><td class="rh"${rows2 ? ' colspan="2"' : ''}>Tổng</td>${cols ? ck.map(c => `<td class="n">${fmtMeas(meas, RC.value(c, meas).v)}</td>`).join('') : ''}<td class="n">${fmtMeas(meas, RT.value(0, meas).v)}</td></tr>`;
    const naMsg = Object.values(R.na).length ? Object.entries(R.na).map(([fa, a]) => `${a.map(x => ATTR[x].label).join(', ')} không thuộc fact ${E.FACT[fa].label}`).join('; ') : '';
    $('#oPivot').innerHTML = groups.length ? `<table class="${rows2 ? 'nest' : ''}"><thead>${head}</thead><tbody>${bodyH}</tbody><tfoot>${foot}</tfoot></table>` : `<div class="empty">${esc(naMsg ? naMsg + ': đổi chiều hàng/cột' : 'Không có dữ liệu cho lát cắt này')}</div>`;
    // drill-down: bấm A → lát A, xuống cấp con của A; bấm B → lát A và B, xuống cấp con của B
    $('#oPivot').querySelectorAll('td[data-d1]').forEach(cellEl => cellEl.onclick = () => {
      const r1 = +cellEl.dataset.d1, isB = cellEl.dataset.d2 != null;
      const ch = isB ? ch2 : ch1; if (!ch) return;
      S.olap.stack.push({ rows, rows2: O.rows2, slice: S.olap.slice });
      if (isB) {
        S.olap.slice = merge(S.olap.slice, { [rows]: new Set([r1]), [rows2]: new Set([+cellEl.dataset.d2]) });
        S.olap.rows2 = ch === rows || ch === cols ? '' : ch;
      } else {
        S.olap.slice = merge(S.olap.slice, { [rows]: new Set([r1]) });
        S.olap.rows = ch; if (S.olap.rows2 === ch) S.olap.rows2 = '';
      }
      S.olap.preset = -1; render();
    });
    say('oPivot', `${MLAB[meas]} theo ${[rows, rows2, cols].filter(Boolean).map(a => ATTR[a].label).join(' × ')}`);
    const parts = Object.entries(O.slice).map(([k, set]) => `${ATTR[k].label}: <b>${[...set].map(v => esc(memLab(k, v))).join(', ')}</b>`);
    const capped = BIG.includes(rows) && r1k.length === cap1;
    $('#oCrumbs').innerHTML = `${ic('layers')}${parts.length ? parts.join(' › ') : 'Toàn khối'}${ignored.length ? ` <span class="st warn">${ic('warn')}Bỏ qua lọc: ${ignored.map(a => ATTR[a].label).join(', ')}</span>` : ''}${capped ? ` <span>(top ${cap1})</span>` : ''}`;
    // biểu đồ của pivot (tối đa 24 nhóm)
    {
      const pal = [cv('s1'), cv('s2'), cv('s3'), cv('s4'), cv('s5')]; // categorical (tr.13)
      const lines = groups.flatMap(g => g.r2s.map(r2 => ({ r1: g.r1, r2 }))).slice(0, 24);
      const lab = l => rows2 ? `${memLab(rows, l.r1).split(': ')[0]}: ${memLab(rows2, l.r2)}` : memLab(rows, l.r1);
      const series = cols ? ck.slice(0, 5).map((c, j) => ({ name: memLab(cols, c), color: pal[j], values: lines.map(l => cell(l.r1, l.r2, c).v ?? null) })) : [{ name: MLAB[meas], color: pal[0], values: lines.map(l => cell(l.r1, l.r2).v ?? null) }];
      requestAnimationFrame(() => V.grouped($('#oChart'), { cats: lines.map(lab), series, fmt: v => fmtMeas(meas, v) + ' ' + unitOf(meas) }));
    }
    S._csv = [[ATTR[rows].label, ...(rows2 ? [ATTR[rows2].label] : []), ...(cols ? ck.map(c => memLab(cols, c)) : [MLAB[meas]])],
      ...groups.flatMap(g => g.r2s.map(r2 => [memLab(rows, g.r1), ...(rows2 ? [memLab(rows2, r2)] : []), ...(cols ? ck.map(c => cell(g.r1, r2, c).v ?? '') : [cell(g.r1, r2).v ?? ''])]))];
  }

  // ============================================================ 4. VẬN HÀNH (dashboard vận hành, tr.9)
  // Không quá 3–4 phần; threshold grid (bảng cảnh báo); deviation (waterfall); tập trung vào giá trị bất thường.
  function pgOps(main) {
    main.innerHTML = `<div class="page" id="pg-ops">
      ${card('ga', 'Chu trình đơn mua', { chart: 'pPipe', size: 'short', dax: 'Lead time P90' })}
      ${card('gb', 'Phân phối lead time', { chart: 'pHist' })}
      ${card('gw', 'Cân đối tồn kho', { chart: 'pWf', dax: 'Vòng quay tồn (quy năm)' })}
      ${card('gt', 'Cảnh báo nhà cung cấp', { hid: 'pTbl', hero: true, body: '<div class="tbl" id="pTbl"></div>', tools: seg('alertOnly', [['1', 'Cần chú ý'], ['0', 'Tất cả A–B']], S.alertOnly ? '1' : '0'), dax: 'Mức cảnh báo NCC' })}</div>`;
    const f = F(), noPO = poBlocked(f).length > 0, pos = noPO ? [] : E.drillThrough('po', f, 1e9).rows;
    const avg = i => pos.length ? pos.reduce((a, o) => a + o.lag[i], 0) / pos.length : 0;
    if (noPO) { V.empty($('#pPipe'), PO_NOTE); } else {
      V.pipeline($('#pPipe'), {
        stages: [['Đặt hàng', 'Chờ lô đầu'], ['Lô đầu', 'Giao đủ'], ['Nhận đủ', 'Lập hóa đơn'], ['Hóa đơn', 'Thanh toán']].map(([from, short], i) => ({ from, short, label: `${from} → ${short.toLowerCase()}`, value: avg(i) })),
        total: '',
      });
      if (pos.length) say('pPipe', `Một đơn mua mất trung bình ${nf(pos.reduce((a, o) => a + o.cycle, 0) / pos.length, 1)} ngày từ đặt hàng tới thanh toán (${nf(pos.length)} PO)`);
    }
    const leads = pos.map(o => o.r[P.lead]);
    if (leads.length) {
      const mn = Math.min(...leads), mx = Math.max(...leads), bins = Array.from({ length: mx - mn + 1 }, (_, i) => ({ x: mn + i, n: 0 }));
      leads.forEach(v => bins[v - mn].n++);
      const p50 = E.quant(leads, 0.5), p90 = E.quant(leads, 0.9);
      V.histogram($('#pHist'), { bins, color: cv('s1'), marks: [{ i: Math.round(p50) - mn, label: `P50 ${nf(p50, 0)}` }, { i: Math.round(p90) - mn, label: `P90 ${nf(p90, 0)}` }] });
      say('pHist', `90% đơn mua được giao trong ${nf(p90, 0)} ngày`);
    } else V.empty($('#pHist'), noPO ? PO_NOTE : undefined);
    const t = totals(F({ noTime: true }), ['iq0', 'iq1', 'rq', 'sq']);
    if (t.iq0 != null) {
      V.waterfall($('#pWf'), {
        steps: [{ label: 'Tồn đầu', value: t.iq0, total: true }, { label: 'Nhận', value: t.rq || 0 }, { label: 'Bán', value: -(t.sq || 0) }, { label: 'Chênh lệch', value: t.iq1 - t.iq0 - (t.rq || 0) + (t.sq || 0) }, { label: 'Tồn cuối', value: t.iq1, total: true }],
        fmt: v => V.money(v, 1, ''), axis: V.axisFmt(Math.max(t.iq0, t.iq1, t.iq0 + (t.rq || 0))),
      });
      const d = t.iq1 - t.iq0;
      say('pWf', Math.abs(d) < 1 ? 'Tồn kho cuối năm bằng đầu năm' : `Tồn kho ${d > 0 ? 'tăng' : 'giảm'} ${V.qty(Math.abs(d))} trong năm`);
    } else V.empty($('#pWf'));
    // threshold grid: định dạng có điều kiện (icon + màu + thanh dữ liệu)
    const all = vendorRows(f).filter(watched), nc = all.filter(r => r.level === 2).length, nw = all.filter(r => r.level === 1).length;
    say('pTbl', nc || nw ? `${nc} NCC cần xử lý, ${nw} NCC cần theo dõi` : 'Không có NCC nhóm A–B nào vượt ngưỡng');
    let rows = S.alertOnly ? all.filter(r => r.level > 0) : all;
    const sk = S.opsSort || { k: 'level', d: -1 };
    rows.sort((a, b) => (typeof a[sk.k] === 'string' ? a[sk.k].localeCompare(b[sk.k], 'vi') : (a[sk.k] ?? -1e9) - (b[sk.k] ?? -1e9)) * sk.d || b.sd - a.sd);
    const mx = Math.max(1, ...rows.map(r => r.sd));
    const H = [['name', 'Nhà cung cấp', ''], ['abc', 'Nhóm', ''], ['level', 'Trạng thái', ''], ['sd', 'Doanh thu', 'USD'], ['mg', 'Biên', '%'], ['turn', 'Vòng quay', 'vòng/năm'], ['dos', 'Cung ứng', 'ngày'], ['pp90', 'Lead P90', 'ngày'], ['pn', 'Số PO', 'PO']];
    $('#pTbl').innerHTML = rows.length ? `<table><thead><tr>${H.map(([k, l, u]) => `<th class="${['name', 'level', 'abc'].includes(k) ? '' : 'n'}${k === 'name' ? ' rh' : ''}" data-sort="${k}">${l}${sk.k === k ? (sk.d < 0 ? ' ▼' : ' ▲') : ''}${u ? `<span class="u">${u}</span>` : ''}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr data-v="${r.v}" class="${S.v === r.v ? 'sel' : ''}${r.level === 2 ? ' crit' : ''}">
      <td class="rh" title="${esc(r.name)}">${esc(r.name)}</td><td>${ABCN[r.abc]}</td><td>${stHTML(r.level)}</td>
      <td class="n dbar"><i style="width:${r.sd / mx * 100}%"></i><span>${usd(r.sd).replace(' USD', '')}</span></td>
      <td class="n">${stHTML(r.L.mg, V.pct(r.mg))}</td><td class="n">${nf(r.turn, 1)}</td><td class="n">${stHTML(r.L.dos, nf(r.dos, 0))}</td><td class="n">${r.pp90 == null ? '—' : stHTML(r.L.pp90, nf(r.pp90, 1))}</td><td class="n">${nf(r.pn)}</td></tr>`).join('')}</tbody></table>`
      : `<div class="empty">${stHTML(0, 'Không có NCC nào cần chú ý với bộ lọc này')}</div>`;
    $('#pTbl').querySelectorAll('th[data-sort]').forEach(th => th.onclick = () => { const k = th.dataset.sort; S.opsSort = { k, d: sk.k === k ? -sk.d : -1 }; render(); });
    $('#pTbl').querySelectorAll('tr[data-v]').forEach(tr => tr.onclick = () => toggle('v', +tr.dataset.v));
  }

  // ============================================================ 5. TỐI ƯU ĐẶT HÀNG: mô hình quản lý dự trữ Wilson
  // Giáo trình Mô hình toán kinh tế (NEU; Nguyễn Quang Dong, Ngô Văn Thứ, Hoàng Đình Tuấn), chương Mô hình quản lý dự trữ:
  // tiêu thụ đều, bổ sung tức thời. Ký hiệu theo giáo trình: Q nhu cầu năm, A chi phí mỗi lần đặt, C đơn giá,
  // I hệ số chi phí dự trữ, T₀ thời gian đặt hàng. F(q) = CQ + AQ/q + ICq/2 → q* = √(2AQ/IC), n* = Q/q*, t* = 1/n*,
  // điểm đặt hàng B* = Q[T₀ − t*int(T₀/t*)]. Mở rộng ngẫu nhiên (mô hình dự trữ có bảo hiểm): D_bh = zσ_T₀.
  const OPT = { A: [50, 100, 200], I: [15, 20, 25, 30], Z: { 90: 1.2816, 95: 1.6449, 99: 2.3263 }, Y: 366 };
  let POV = null, OPTR = new Map(), OPTSEL = null;
  function poByVendor() { // gom fact Đơn mua theo NCC (cả năm 2024) một lần
    if (POV) return POV;
    POV = new Map();
    for (const o of E.PO) { const r = o.r, a = POV.get(r[P.v]) || { n: 0, q: 0, lead: 0 }; a.n++; a.q += r[P.qty]; a.lead += r[P.lead]; POV.set(r[P.v], a); }
    return POV;
  }
  function optRows() {
    const f = S.abc != null ? { abc: new Set([S.abc]) } : {};
    const R = E.evaluate(['v'], ['sq', 'rp'], f), M = E.evaluate(['v', 'm'], ['sq'], f), pv = poByVendor();
    const A = S.optS, I = S.optI / 100, z = OPT.Z[S.optZ], Yd = OPT.Y;
    return R.keys.filter(k => k !== 255 && pv.has(k)).map(k => {
      const Q = R.value(k, 'sq').v, C = R.value(k, 'rp').v, po = pv.get(k);
      if (!(Q > 0) || !(C > 0)) return null;
      const qo = Math.sqrt(2 * A * Q / (I * C)), no = Q / qo, to = 1 / no, qc = po.q / po.n, nc = po.n;
      const T0d = po.lead / po.n, T0 = T0d / Yd, kk = Math.floor(T0 / to + 1e-9), Bs = Q * (T0 - to * kk);
      const mon = Array.from({ length: 12 }, (_, j) => M.value(k + (j + 1) * 256, 'sq').v || 0), mu = mon.reduce((a, b) => a + b, 0) / 12;
      const sM = Math.sqrt(mon.reduce((a, b) => a + (b - mu) ** 2, 0) / 11), sD = sM / Math.sqrt(30.5), sT = sD * Math.sqrt(T0d), bh = z * sT;
      const Fv = q => A * Q / q + I * C * q / 2; // phần biến đổi của F(q); CQ không đổi theo q
      return { v: k, name: vName(k), abc: ABC[k], Q, C, A, I, z, qo, no, to, toD: to * Yd, qc, nc, T0d, T0, kk, Bs, sM, sD, sT, bh, B: Bs + bh, Fv, Fo: Fv(qo), Fc: Fv(qc), dF: Fv(qc) - Fv(qo) };
    }).filter(Boolean);
  }
  function tex(src, block = false) {
    if (typeof katex === 'undefined') return mathML(src, block);
    // Giữ nguyên chữ Việt trong \text để tránh KaTeX xếp chồng dấu thanh thủ công.
    const labels = [];
    const formula = src.replace(/\\text\{([^{}]*)\}/g, (_, label) => '\\text{VpagLabel' + (labels.push(label) - 1) + '}')
      .replace(/(\d),(?=\d)/g, '$1{,}').replace(/%/g, '\\%');
    try {
      return katex.renderToString(formula, { displayMode: block, throwOnError: true, trust: false })
        .replace(/VpagLabel(\d+)/g, (_, i) => esc(labels[i]));
    } catch (err) {
      console.error('Không thể hiển thị công thức', err);
      return esc(src);
    }
  }
  // Bản nhúng Power BI không kèm KaTeX dùng trình dựng MathML dự phòng.
  // Hỗ trợ: \frac{}{}, \sqrt{}, \bar{}, \text{}, \mathrm{}, _ ^, \times \sigma \sum \Delta \le \, ; phép nhân viết ×, không dùng dấu chấm giữa.
  const TSYM = { times: ['mo', '×'], sigma: ['mi', 'σ'], sum: ['mo', '∑'], Delta: ['mi', 'Δ', 1], le: ['mo', '≤'], prime: ['mo', '′'] };
  function mathML(src, block = false) {
    let i = 0;
    const ws = () => { while (src[i] === ' ') i++; };
    const raw = () => { ws(); const j = src.indexOf('}', i); const t = src.slice(i + 1, j); i = j + 1; return t; };
    const arg = () => { ws(); if (src[i] === '{') { i++; const g = seq('}'); i++; return `<mrow>${g}</mrow>`; } return atom(); };
    function atom() {
      ws(); const c = src[i];
      if (c === '{') { i++; const g = seq('}'); i++; return `<mrow>${g}</mrow>`; }
      if (c === '\\') {
        const m = /^\\([A-Za-z]+|.)/.exec(src.slice(i)); i += m[0].length; const n = m[1];
        if (n === ',') return '<mspace width="0.2em"></mspace>';
        if (n === 'frac') { const a = arg(), b = arg(); return `<mfrac>${a}${b}</mfrac>`; }
        if (n === 'sqrt') return `<msqrt>${arg()}</msqrt>`;
        if (n === 'bar') { const x = arg().replace(/^<mrow>(<mi>[^<]*<\/mi>)<\/mrow>$/, '$1'); return `<mover accent="true">${x}<mo stretchy="false">¯</mo></mover>`; }
        if (n === 'text') return `<mtext>${esc(raw())}</mtext>`;
        if (n === 'mathrm') return `<mi mathvariant="normal">${esc(raw())}</mi>`;
        const s = TSYM[n]; if (s) return `<${s[0]}${s[2] ? ' mathvariant="normal"' : ''}>${s[1]}</${s[0]}>`;
        return `<mo>${esc(n)}</mo>`;
      }
      const num = /^[0-9](?:[0-9.,]*[0-9])?/.exec(src.slice(i)); if (num) { i += num[0].length; return `<mn>${num[0]}</mn>`; }
      i++;
      if (/\p{L}/u.test(c)) return `<mi>${c}</mi>`;
      return `<mo${'()[]'.includes(c) ? ' stretchy="false"' : ''}>${esc(c === '-' ? '−' : c === '*' ? '∗' : c === "'" ? '′' : c)}</mo>`;
    }
    function seq(end) {
      let out = '';
      for (;;) {
        ws(); if (i >= src.length || src[i] === end) return out;
        let a = atom();
        for (;;) {
          ws(); const k = src[i]; if (k !== '_' && k !== '^') break; i++;
          const b = arg(); ws();
          if (k === '_' && src[i] === '^') { i++; a = `<msubsup>${a}${b}${arg()}</msubsup>`; } else a = `<${k === '_' ? 'msub' : 'msup'}>${a}${b}</${k === '_' ? 'msub' : 'msup'}>`;
        }
        out += a;
      }
    }
    return `<math${block ? ' display="block"' : ''}>${seq()}</math>`;
  }
  const n0 = v => nf(v, 0), n2 = v => nf(v, v < 10 ? 2 : v < 100 ? 1 : 0), n4 = v => nf(v, 4);
  // mỗi mục: [tên, [các dòng công thức tổng quát], dòng thế số, đơn vị, ghi chú]
  const FX = {
    Q: r => ['Nhu cầu năm', ['Q = \\sum \\text{SL bán 2024}'], `Q = ${n0(r.Q)}`, 'chai/năm', 'Fact Bán hàng'],
    C: r => ['Đơn giá', ['C = \\frac{\\text{tiền mua}}{\\text{SL nhận}}'], `C = ${n2(r.C)}`, 'USD/chai', 'Fact Nhận hàng'],
    I: r => ['Hệ số chi phí dự trữ', ['IC = \\text{chi phí giữ 1 chai trong 1 năm}'], `IC = ${nf(r.I, 2)} \\times ${n2(r.C)} = ${n2(r.I * r.C)}`, 'USD/chai/năm', 'Tham số chọn trên trang'],
    A: r => ['Chi phí mỗi lần đặt hàng', ['A = \\text{chi phí cố định của 1 đơn mua}'], `A = ${n0(r.A)}`, 'USD/lần', 'Tham số chọn trên trang. Phí vận chuyển tỷ lệ với lượng mua (khoảng 0,5% giá trị PO) nên không thuộc A'],
    T0: r => ['Thời gian đặt hàng', ['T_0 = \\text{TB}(\\text{ngày nhận đủ} - \\text{ngày đặt})'], `T_0 = \\frac{${nf(r.T0d, 1)}}{366} = ${n4(r.T0)}`, `năm (${nf(r.T0d, 1)} ngày)`, 'Fact Đơn mua'],
    sd: r => ['Độ lệch chuẩn nhu cầu ngày', ['\\sigma = \\frac{\\sigma_{\\text{tháng}}}{\\sqrt{30,5}}'], `\\sigma = \\frac{${n0(r.sM)}}{\\sqrt{30,5}} = ${n0(r.sD)}`, 'chai', '12 tháng của fact Bán hàng'],
    z: r => ['Hệ số mức phục vụ', [`P(X_{T_0} \\le B) = ${S.optZ}%`], `z = ${nf(r.z, 3)}`, '', 'X: nhu cầu trong thời gian đặt hàng, phân phối chuẩn'],
    qo: r => ['Lượng đặt hàng tối ưu', ["F'(q) = -\\frac{AQ}{q^2} + \\frac{IC}{2} = 0", 'q^{*} = \\sqrt{\\frac{2AQ}{IC}}'], `q^{*} = \\sqrt{\\frac{2 \\times ${n0(r.A)} \\times ${n0(r.Q)}}{${nf(r.I, 2)} \\times ${n2(r.C)}}} = ${n0(r.qo)}`, 'chai', ''],
    no: r => ['Số lần đặt hàng tối ưu', ['n^{*} = \\frac{Q}{q^{*}}'], `n^{*} = \\frac{${n0(r.Q)}}{${n0(r.qo)}} = ${nf(r.no, 1)}`, 'lần/năm', `Thực tế 2024: ${n0(r.nc)} lần`],
    to: r => ['Chu kỳ dự trữ', ['t^{*} = \\frac{1}{n^{*}}'], `t^{*} = \\frac{1}{${nf(r.no, 1)}} = ${n4(r.to)}`, `năm (${nf(r.toD, 1)} ngày)`, 'Khoảng cách giữa hai lần nhập hàng'],
    Bs: r => ['Điểm đặt hàng', ['B^{*} = Q\\,[T_0 - t^{*} \\times \\mathrm{int}(T_0 / t^{*})]', `\\mathrm{int}(T_0 / t^{*}) = \\mathrm{int}(${nf(r.T0 / r.to, 2)}) = ${r.kk}`], `B^{*} = ${n0(r.Q)} \\times [${n4(r.T0)} - ${n4(r.to)} \\times ${r.kk}] = ${n0(r.Bs)}`, 'chai', ''],
    bh: r => ['Dự trữ bảo hiểm', ['D_{\\text{bh}} = z\\,\\sigma\\sqrt{T_0}'], `D_{\\text{bh}} = ${nf(r.z, 3)} \\times ${n0(r.sD)} \\times \\sqrt{${nf(r.T0d, 1)}} = ${n0(r.bh)}`, 'chai', 'Mô hình dự trữ có bảo hiểm, T₀ tính bằng ngày'],
    B: r => ['Điểm đặt hàng có bảo hiểm', ['B = B^{*} + D_{\\text{bh}}'], `B = ${n0(r.Bs)} + ${n0(r.bh)} = ${n0(r.B)}`, 'chai', 'Khi tồn kho còn B chai thì đặt đơn mới'],
    F: r => ['Tổng chi phí dự trữ', ['F(q) = CQ + \\frac{AQ}{q} + \\frac{ICq}{2}', 'F(q^{*}) = CQ + \\sqrt{2AQIC}'], `\\sqrt{2AQIC} = ${n0(r.Fo)}`, 'USD/năm', 'CQ không đổi theo q nên không ảnh hưởng q*'],
    qc: r => ['Lượng đặt thực tế', ['\\bar{q} = \\frac{\\sum \\text{SL đặt}}{\\text{số PO}}'], `\\bar{q} = ${n0(r.qc)}`, `chai (${n0(r.nc)} PO)`, 'Fact Đơn mua 2024'],
    dF: r => ['Chi phí giảm được', ['\\Delta F = F(\\bar{q}) - F(q^{*})', '\\Delta F = \\frac{AQ}{\\bar{q}} + \\frac{IC\\bar{q}}{2} - \\sqrt{2AQIC}'], `\\Delta F = ${n0(r.A * r.Q / r.qc)} + ${n0(r.I * r.C * r.qc / 2)} - ${n0(r.Fo)} = ${n0(r.dF)}`, 'USD/năm', ''],
  };
  const fxHTML = (key, r) => {
    const f = FX[key] && r ? FX[key](r) : null; if (!f) return '';
    return `<div class="fx"><h4>${esc(f[0])}</h4>${f[1].map(l => `<div class="fl">${tex(l, true)}</div>`).join('')}<div class="fl sub">${tex(f[2], true)}<span class="u">${esc(f[3])}</span></div>${f[4] ? `<div class="note">${esc(f[4])}</div>` : ''}</div>`;
  };
  document.addEventListener('pointermove', e => {
    const t = e.target.closest?.('[data-fx]'); if (!t || S.page !== 'opt') return;
    const tr = t.closest('tr[data-v]'), r = tr ? OPTR.get(+tr.dataset.v) : OPTSEL;
    V.tip(e, fxHTML(t.dataset.fx, r));
  });
  document.addEventListener('pointerout', e => { if (e.target.closest?.('[data-fx]') && !e.relatedTarget?.closest?.('[data-fx]')) V.tip(null); });
  const sym = (s, fx) => `<span class="sym" data-fx="${fx}">${tex(s)}</span>`;

  function pgOpt(main) {
    const par = (key, s, label, opts, fmt) => `<div class="sl">${sym(s, s === 'z' ? 'z' : s)}<span>: ${label}</span>${seg(key, opts.map(v => [v, fmt(v)]), S[key])}</div>`;
    main.innerHTML = `<div class="page" id="pg-opt">
      <div class="optpar" role="group" aria-label="Tham số mô hình">${par('optS', 'A', 'chi phí mỗi lần đặt', OPT.A, v => '$' + v)}${par('optI', 'I', 'hệ số chi phí dự trữ', OPT.I, v => nf(v / 100, 2))}${par('optZ', 'z', 'mức phục vụ', Object.keys(OPT.Z).map(Number), v => v + '%')}</div>
      <div class="kpis" id="oKpis"></div>
      ${card('gi', 'Dữ liệu đầu vào', { hid: 'oIn', body: '<div class="tbl" id="oIn"></div>' })}
      ${card('ga', 'Đồ thị chi phí', { chart: 'oCurve' })}
      ${card('gb', 'Đồ thị mức dự trữ', { chart: 'oSaw' })}
      ${card('gt', 'Lời giải cho từng nhà cung cấp', { hid: 'oTbl', hero: true, body: '<div class="tbl" id="oTbl"></div>' })}</div>`;
    const rows = optRows(); OPTR = new Map(rows.map(r => [r.v, r]));
    if (!rows.length) { ['oCurve', 'oSaw'].forEach(id => V.empty($('#' + id))); $('#oTbl').innerHTML = $('#oIn').innerHTML = '<div class="empty">Không có dữ liệu cho bộ lọc này</div>'; $('#oKpis').innerHTML = ''; OPTSEL = null; return; }
    const r = OPTR.get(S.v) || [...rows].sort((a, b) => b.Q - a.Q)[0]; OPTSEL = r;
    const nm = vShort(r.v) || r.name;

    // lời giải của NCC đang chọn
    const K = [
      { fx: 'qo', lb: `Lượng đặt tối ưu ${tex('q^{*}')}`, hero: true, v: n0(r.qo), u: 'chai/lần', g: `<span data-fx="qc">Thực tế ${tex(`\\bar{q} = ${n0(r.qc)}`)}</span>` },
      { fx: 'no', lb: `Số lần đặt ${tex('n^{*}')}`, v: nf(r.no, 1), u: 'lần/năm', g: `<span data-fx="qc">Thực tế ${tex(`\\bar{n} = ${n0(r.nc)}`)}</span>` },
      { fx: 'to', lb: `Chu kỳ dự trữ ${tex('t^{*}')}`, v: nf(r.toD, 1), u: 'ngày', g: `<span data-fx="to">${tex(`t^{*} = ${n4(r.to)}`)} năm</span>` },
      { fx: 'B', lb: `Điểm đặt hàng ${tex('B')}`, v: n0(r.B), u: 'chai', g: `<span data-fx="Bs">${tex(`B^{*} = ${n0(r.Bs)}`)}</span><span data-fx="bh">${tex(`D_{\\text{bh}} = ${n0(r.bh)}`)}</span>` },
      { fx: 'dF', lb: `Chi phí giảm ${tex('\\Delta F')}`, v: V.money(r.dF, 1, ''), u: 'USD/năm', g: `<span data-fx="F">${tex(`\\sqrt{2AQIC} = ${n0(r.Fo)}`)}</span>` },
    ];
    $('#oKpis').innerHTML = K.map(k => `<div class="kpi${k.hero ? ' hero' : ''}"><span class="lb" data-fx="${k.fx}">${k.lb}</span><span></span><div class="v" data-fx="${k.fx}">${k.v}<small>${k.u}</small></div><div class="g">${k.g}</div><div class="sp"></div></div>`).join('');

    // dữ liệu đầu vào (ký hiệu theo giáo trình)
    const IN = [['Q', 'Q', 'Nhu cầu năm', n0(r.Q), 'chai'], ['C', 'C', 'Đơn giá', n2(r.C), 'USD'], ['I', 'I', 'Hệ số chi phí dự trữ', nf(r.I, 2), ''], ['A', 'A', 'Chi phí mỗi lần đặt', n0(r.A), 'USD'], ['T0', 'T_0', 'Thời gian đặt hàng', nf(r.T0d, 1), 'ngày'], ['sd', '\\sigma', 'Độ lệch chuẩn nhu cầu ngày', n0(r.sD), 'chai'], ['z', 'z', 'Hệ số mức phục vụ', nf(r.z, 3), '']];
    $('#oIn').innerHTML = `<table class="inp"><tbody>${IN.map(([k, s, l, v, u]) => `<tr data-fx="${k}"><td class="sym">${tex(s)}</td><td>${l}</td><td class="n"><b>${v}</b> <span class="u">${u}</span></td></tr>`).join('')}</tbody></table>`;
    say('oIn', `Đầu vào: ${nm}`);

    // đồ thị chi phí: AQ/q, ICq/2 và F(q) − CQ; tại q* hai thành phần bằng nhau
    const lo = r.qo * 0.25, hi = Math.max(r.qo * 2.6, r.qc * 1.15);
    const L = { F: tex('F(q) - CQ'), o: tex('\\frac{AQ}{q}'), h: tex('\\frac{ICq}{2}') };
    const row = (c, h, v) => `<div class="tr"><i style="background:${c}"></i><span>${h}</span><b>${V.money(v, 1)}</b></div>`;
    const tipAt = q => `<h4>${tex(`q = ${n0(q)}`)} chai</h4>${row(cv('s3'), L.o, r.A * r.Q / q)}${row(cv('s4'), L.h, r.I * r.C * q / 2)}${row(cv('s1'), L.F, r.Fv(q))}`;
    V.costCurve($('#oCurve'), {
      lo, hi, fmtX: v => V.money(v, 0, ''), fmtY: v => V.money(v, 0, ''), tipAt,
      comps: [{ html: L.F, color: cv('s1'), f: r.Fv, bold: true, fx: 'F' }, { html: L.o, color: cv('s3'), f: q => r.A * r.Q / q, fx: 'F' }, { html: L.h, color: cv('s4'), f: q => r.I * r.C * q / 2, fx: 'F' }],
      marks: [{ x: r.qo, y: r.Fo, color: cv('good'), html: tex('q^{*}'), fx: 'qo' }, { x: r.qc, y: r.Fc, color: cv('hi'), html: tex('\\bar{q}'), fx: 'qc' }],
    });
    say('oCurve', `Tại q*: chi phí đặt hàng bằng chi phí dự trữ, ${V.money(r.Fo / 2, 1)} mỗi năm`);

    // đồ thị mức dự trữ theo thời gian
    V.sawtooth($('#oSaw'), {
      q: r.qo, ss: r.bh, B: r.B, t: r.toD, T0: r.T0d, fmtY: v => V.money(v, 0, ''), fmtT: v => `${nf(v, Number.isInteger(v) ? 0 : 1)} ngày`,
      labels: { B: tex('B'), ss: tex('D_{\\text{bh}}'), T0: `${tex(`T_0 = ${nf(r.T0d, 1)}`)} ngày`, t: `${tex(`t^{*} = ${nf(r.toD, 1)}`)} ngày` },
    });
    say('oSaw', `Đặt hàng khi tồn kho còn ${n0(r.B)} chai, hàng về sau ${nf(r.T0d, 1)} ngày`);

    // bảng lời giải mọi NCC
    const sk = S.optSort || { k: 'dF', d: -1 };
    const tr = [...rows].sort((a, b) => (typeof a[sk.k] === 'string' ? a[sk.k].localeCompare(b[sk.k], 'vi') : (a[sk.k] ?? -1e9) - (b[sk.k] ?? -1e9)) * sk.d);
    const mx = Math.max(1, ...tr.map(x => x.dF)), tot = rows.reduce((a, x) => a + x.dF, 0), totC = rows.reduce((a, x) => a + x.Fc, 0);
    const Hd = [['name', 'Nhà cung cấp', '', ''], ['abc', 'Nhóm', '', ''], ['Q', 'Q', 'chai/năm', 'Q'], ['C', 'C', 'USD', 'C'], ['T0d', 'T_0', 'ngày', 'T0'], ['qc', '\\bar{q}', 'chai', 'qc'], ['qo', 'q^{*}', 'chai', 'qo'], ['nc', '\\bar{n}', 'lần', 'qc'], ['no', 'n^{*}', 'lần', 'no'], ['toD', 't^{*}', 'ngày', 'to'], ['B', 'B', 'chai', 'B'], ['dF', '\\Delta F', 'USD/năm', 'dF']];
    const cell = (x, k) => ({ Q: V.money(x.Q, 1, ''), C: n2(x.C), T0d: nf(x.T0d, 1), qc: V.money(x.qc, 1, ''), qo: `<b>${V.money(x.qo, 1, '')}</b>`, nc: n0(x.nc), no: nf(x.no, 0), toD: nf(x.toD, 1), B: V.money(x.B, 1, '') })[k];
    $('#oTbl').innerHTML = `<table><thead><tr>${Hd.map(([k, l, u, fx]) => `<th class="${['name', 'abc'].includes(k) ? '' : 'n'}${k === 'name' ? ' rh' : ''}" data-sort="${k}"${fx ? ` data-fx="${fx}"` : ''}>${fx ? tex(l) : l}${sk.k === k ? (sk.d < 0 ? ' ▼' : ' ▲') : ''}${u ? `<span class="u">${u}</span>` : ''}</th>`).join('')}</tr></thead><tbody>${tr.map(x => `<tr data-v="${x.v}" class="${r.v === x.v ? 'sel' : ''}">
      <td class="rh" title="${esc(x.name)}">${esc(x.name)}</td><td>${ABCN[x.abc] ?? '—'}</td>${['Q', 'C', 'T0d', 'qc', 'qo', 'nc', 'no', 'toD', 'B'].map(k => `<td class="n" data-fx="${Hd.find(h => h[0] === k)[3]}">${cell(x, k)}</td>`).join('')}
      <td class="n dbar" data-fx="dF"><i style="width:${Math.max(0, x.dF) / mx * 100}%"></i><span>${V.money(x.dF, 1, '')}</span></td></tr>`).join('')}</tbody></table>`;
    say('oTbl', `Đặt theo q* ở ${rows.length} NCC giảm ${V.money(tot, 1)} chi phí đặt hàng và dự trữ mỗi năm (${nf(tot / totC * 100, 0)}%)`);
    $('#oTbl').querySelectorAll('th[data-sort]').forEach(th => th.onclick = () => { const k = th.dataset.sort; S.optSort = { k, d: sk.k === k ? -sk.d : -1 }; render(); });
    $('#oTbl').querySelectorAll('tr[data-v]').forEach(t => t.onclick = () => set('v', +t.dataset.v));
  }

  // ============================================================ 2. PHÂN TÍCH: panel "Theo cửa hàng"
  // Map / image layout và heat map (tr.53–54): diện tích = doanh thu, màu tuần tự = biên.
  function pgGeo(main) {
    const GM = { sd: ['Doanh thu', v => usd(v)], mg: ['Biên', v => V.pct(v)], turn: ['Vòng quay', v => nf(v, 1) + ' vòng/năm'] };
    const m = S.geo;
    main.innerHTML = `<div class="page" id="pg-geo">${subnav()}
      ${card('ga', 'Bản đồ 80 cửa hàng', { chart: 'gMap', size: 'tall', hero: true, tools: seg('geo', Object.entries(GM).map(([k, [l]]) => [k, l]), m) })}
      ${card('gb', 'Doanh thu theo thành phố', { chart: 'gTree' })}
      ${card('gc', 'Cửa hàng đang chọn', { hid: 'gDet', body: '<div id="gDet" style="display:flex;flex-direction:column;gap:8px;flex:1;min-height:0"></div>' })}</div>`;
    const f = F({ noStore: true }), R = E.evaluate(['s'], ['sd', 'mg', 'turn', 'sq'], f);
    const rows = R.keys.map(k => ({ s: k, sd: R.value(k, 'sd').v, mg: R.value(k, 'mg').v, turn: R.value(k, 'turn').v, sq: R.value(k, 'sq').v })).filter(r => r.sd > 0).sort((a, b) => b.sd - a.sd);
    const vs = rows.map(r => r[m]).filter(v => v != null).sort((a, b) => a - b);
    const qb = [0.2, 0.4, 0.6, 0.8].map(p => E.quant(vs, p)), ramp = [1, 2, 3, 4, 5].map(i => cv('seq' + i));
    const color = v => { const b = v == null ? 0 : qb.filter(t => v > t).length; return { fill: v == null ? cv('surface2') : ramp[b], ink: b >= 3 ? '#fff' : cv('ordInk') }; };
    V.hexmap($('#gMap'), {
      cells: rows.map(r => ({ id: r.s, short: String(STORE[r.s][0]), label: storeName(r.s), value: r[m], tip: V.tipRow(ramp[3], 'Doanh thu', usd(r.sd)) + V.tipRow(ramp[3], 'Biên', V.pct(r.mg)) + V.tipRow(ramp[3], 'Vòng quay', nf(r.turn, 1)) })),
      color, sel: S.s, onClick: c => toggle('s', c.id), legend: { steps: ramp, lo: GM[m][1](vs[0]), hi: GM[m][1](vs.at(-1)) },
    });
    const bestS = rows.filter(r => r[m] != null).sort((a, b) => b[m] - a[m])[0];
    if (bestS) say('gMap', `${storeName(bestS.s)} dẫn đầu về ${GM[m][0].toLowerCase()}: ${GM[m][1](bestS[m])}`);
    const fc = { ...f }; delete fc.city;
    const C = E.evaluate(['city'], ['sd', 'mg'], fc);
    const cs = C.keys.map(k => ({ id: k, label: cityName(k), value: (C.value(k, 'sd').v || 0) * 1000, mg: C.value(k, 'mg').v })).sort((a, b) => b.value - a.value);
    const mgs = cs.map(c => c.mg).filter(v => v != null).sort((a, b) => a - b), qm = [0.2, 0.4, 0.6, 0.8].map(p => E.quant(mgs, p));
    const top14 = cs.slice(0, 14).map(c => { const b = c.mg == null ? 0 : qm.filter(t => c.mg > t).length; return { ...c, color: ramp[b], ink: b >= 3 ? '#fff' : cv('ordInk'), extra: V.tipRow(ramp[b], 'Biên', V.pct(c.mg)) }; });
    const rest = cs.slice(14).reduce((a, b) => a + b.value, 0);
    if (rest > 0) top14.push({ id: -1, label: `Khác (${cs.length - 14})`, value: rest, color: cv('grid'), ink: cv('ink') });
    V.treemap($('#gTree'), { items: top14, fmt: v => V.money(v, 1), sel: S.city, onClick: it => it.id >= 0 && toggle('city', it.id) });
    const csum = cs.reduce((a, b) => a + b.value, 0);
    if (cs.length && csum) say('gTree', `${cs[0].label} chiếm ${V.pct(cs[0].value / csum * 100, 0)} doanh thu`);
    const sel = S.s ?? rows[0]?.s;
    if (sel == null) return V.empty($('#gDet'));
    say('gDet', storeName(sel) + (S.s == null ? ' (lớn nhất)' : ''));
    const one = totals(merge(F({ noStore: true }), { s: new Set([sel]) }), ['sd', 'mg', 'turn', 'sq']);
    $('#gDet').innerHTML = `<div class="kv"><div><small>Doanh thu</small><b>${usd(one.sd)}</b></div><div><small>Biên</small><b>${stHTML(level('mg', one.mg), V.pct(one.mg))}</b></div><div><small>Vòng quay</small><b>${nf(one.turn, 1)}</b></div><div><small>SL bán</small><b>${V.qty(one.sq)}</b></div></div><div class="chart short" id="gTopV"></div>`;
    const TV = E.evaluate(['v'], ['sd'], merge(F({ noStore: true }), { s: new Set([sel]) }));
    const tv = TV.keys.filter(k => k !== 255).map(k => ({ id: k, label: vName(k), value: (TV.value(k, 'sd').v || 0) * 1000 })).sort((a, b) => b.value - a.value).slice(0, 5);
    V.hbars($('#gTopV'), { items: tv, fmt: v => V.money(v, 1), color: cv('s1'), sel: S.v, onClick: it => toggle('v', it.id) });
  }

  // ============================================================ modal: info (luồng thông tin), DAX, xuất bản
  function modal(title, html) { $('#mTitle').textContent = title; $('#mBody').innerHTML = html; $('#modal').classList.add('on'); $('#mClose').focus(); }
  const daxBlock = ([n, g, c], hl) => `<div class="dax${hl ? ' hl' : ''}" data-n="${esc(n)}"><h5>${ic('fx')}${esc(n)}<span>${esc(g)}</span></h5>${DESC[n] ? `<p>${esc(DESC[n])}</p>` : ''}<pre>${esc(c)}</pre></div>`;
  function showDax(focus) {
    const f = DAX.find(d => d[0] === focus);
    modal(f ? `Cách tính: ${focus}` : 'Công thức DAX (Power BI)', (f ? daxBlock(f, true) + '<h4>Các measure khác</h4>' : '') +
      `<p class="note" style="margin:0 0 10px">Bảng <b>Chỉ số</b> trong <code>VPA_Dashboard.pbip</code>.</p>` +
      DAX.filter(d => d !== f).map(d => daxBlock(d, false)).join(''));
  }
  function showInfo() {
    const thr = (id, txt) => `<li>${esc(TH[id].lab)}: ${txt}</li>`;
    modal('Luồng thông tin và cách đọc dashboard', `
      <h4 style="margin-top:0">Dữ liệu đi từ đâu tới đâu</h4>
      <div class="flow"><span>CSV nguồn năm 2024</span>${ic('arrowR')}<span>4 bảng fact + chiều dùng chung (Kimball)</span>${ic('arrowR')}<span>Khối OLAP tính ngay trong trình duyệt</span>${ic('arrowR')}<span>5 màn hình</span></div>
      <h4>Năm màn hình</h4>
      <table><thead><tr><th>Màn hình</th><th>Loại</th><th>Dành cho</th><th>Trả lời câu hỏi</th></tr></thead><tbody>
        <tr><td><b>Tổng quan</b></td><td>Chiến lược</td><td>Lãnh đạo</td><td>Tình hình chung; NCC nào cần xử lý</td></tr>
        <tr><td><b>Phân tích</b></td><td>Phân tích</td><td>Quản lý, kế hoạch</td><td>Diễn biến theo tháng, quý; theo cửa hàng, thành phố</td></tr>
        <tr><td><b>Khám phá OLAP</b></td><td>Phân tích</td><td>Nhà phân tích</td><td>Slice, dice, drill, pivot tự do trên khối dữ liệu</td></tr>
        <tr><td><b>Vận hành</b></td><td>Vận hành</td><td>Bộ phận mua hàng</td><td>Đơn mua chậm, tồn kho, danh sách cảnh báo</td></tr>
        <tr><td><b>Tối ưu đặt hàng</b></td><td>Tối ưu</td><td>Bộ phận mua hàng</td><td>Mô hình quản lý dự trữ Wilson: đặt bao nhiêu (q*), mấy lần (n*), khi nào (điểm đặt hàng B). Rê chuột lên ký hiệu để xem công thức</td></tr></tbody></table>
      <h4>Cách đọc màu</h4>
      <ul class="steps"><li>Xanh dương: giá trị chính. Sắc độ đậm hơn: giá trị lớn hơn hoặc nhóm quan trọng hơn (A đậm nhất).</li>
        <li>Cam: điểm cần chú ý trên biểu đồ (NCC cần xử lý, tháng giảm, biên dưới ngưỡng).</li>
        <li>Trên thẻ KPI và bảng: <span class="delta up">▲ xanh lá</span> là tốt, <span class="delta down">▼ đỏ</span> là xấu; trạng thái luôn có icon ${stHTML(0)} ${stHTML(1)} ${stHTML(2)}.</li></ul>
      <h4>Ngưỡng cảnh báo (chỉ xét NCC nhóm A–B)</h4>
      <ul class="steps">${thr('mg', `dưới ${TH.mg.warn}% theo dõi, dưới ${TH.mg.crit}% cần xử lý`)}${thr('dos', `trên ${TH.dos.warn} ngày theo dõi, trên ${TH.dos.crit} ngày cần xử lý`)}${thr('pp90', `lead time P90 trên ${TH.pp90.warn} ngày theo dõi, từ ${TH.pp90.crit} ngày cần xử lý`)}</ul>
      <p class="note">Bấm icon ${ic('info').replace('class="ic ', 'style="display:inline;width:14px;height:14px;vertical-align:-2px" class="ic ')} cạnh mỗi tiêu đề để xem cách tính và DAX.</p>
      <h4>Phím tắt</h4>
      <div class="keys"><span><kbd>1</kbd>–<kbd>5</kbd></span><span>Chuyển màn hình</span><span><kbd>M</kbd></span><span>Mở menu dashboard</span><span><kbd>I</kbd></span><span>Mở trang này</span><span><kbd>R</kbd></span><span>Xóa mọi lựa chọn</span><span><kbd>X</kbd> / <kbd>U</kbd></span><span>Pivot / roll-up (màn hình OLAP)</span><span><kbd>Esc</kbd></span><span>Đóng</span></div>`);
  }
  function showShare() {
    modal('Chia sẻ dashboard', `${PUBLIC_URL ? `<div class="link">${ic('globe')}<a href="${esc(PUBLIC_URL)}" target="_blank" rel="noopener">${esc(PUBLIC_URL)}</a></div>
      <p>Ai có liên kết cũng có thể xem và tải dữ liệu mà không cần đăng nhập. Liên kết mở trang tổng quan với bộ lọc mặc định.</p>` : 'Chưa cấu hình liên kết công khai.'}`);
  }

  // ============================================================ điều phối
  let lastPage = null;
  function render() {
    const pg = PAGES.find(p => p.id === S.page) || PAGES[0]; S.page = pg.id;
    const sub = pg.subs ? (pg.subs.find(x => x.id === S.sub) || pg.subs[0]) : null; if (sub) S.sub = sub.id;
    renderMenu(); renderSlicers();
    const main = $('#main'), t0 = performance.now();
    E.lastStats.length = 0;
    (sub || pg).render(main);
    if (pg.id === 'olap') bindCubeDrag();
    const key = pg.id + (sub ? '/' + sub.id : '');
    if (lastPage !== key) { main.scrollTop = 0; lastPage = key; }
    main.dataset.ms = Math.round(performance.now() - t0);
  }
  const closeDD = () => { $('#dd').hidden = true; $('#btnMenu').setAttribute('aria-expanded', 'false'); };
  // id màn hình hoặc id panel con ('trend', 'geo' → Phân tích)
  function go(id) {
    const host = PAGES.find(p => p.subs && p.subs.some(x => x.id === id));
    if (host) { S.page = host.id; S.sub = id; } else if (PAGES.some(p => p.id === id)) S.page = id; else return;
    const page = PAGES.find(p => p.id === S.page);
    const h = page.subs ? (S.sub || page.subs[0].id) : S.page;
    if (location.hash !== '#' + h) history.replaceState(null, '', '#' + h);
    closeDD(); $('#modal').classList.remove('on'); render();
  }
  function reset() { Object.assign(S, { q: null, c: null, abc: null, v: null, s: null, m: null, city: null }); S.olap.slice = {}; S.olap.stack = []; render(); }

  document.addEventListener('click', e => {
    const t = e.target.closest('[data-pg],[data-set],[data-clear],[data-dax],[data-preset],[data-goto]');
    if (!t) return;
    if (t.dataset.pg) return go(t.dataset.pg);
    if (t.dataset.dax) { e.stopPropagation(); return showDax(t.dataset.dax); }
    if (t.dataset.goto) return go(t.dataset.goto);
    if (t.dataset.clear) { if (t.dataset.clear === 'v') S.abc = null; return set(t.dataset.clear, null); }
    if (t.dataset.preset) { const p = PRESETS[+t.dataset.preset]; Object.assign(S.olap, { rows: p.rows, rows2: p.rows2 || '', cols: p.cols, meas: p.meas, preset: +t.dataset.preset, stack: [], slice: {} }); return render(); }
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
    if (id === 'oRows') { S.olap.rows = e.target.value; if (S.olap.cols === S.olap.rows) S.olap.cols = ''; if (S.olap.rows2 === S.olap.rows) S.olap.rows2 = ''; S.olap.stack = []; S.olap.preset = -1; render(); }
    if (id === 'oRows2') { S.olap.rows2 = e.target.value; if (S.olap.cols === S.olap.rows2) S.olap.cols = ''; S.olap.stack = []; S.olap.preset = -1; render(); }
    if (id === 'oCols') { S.olap.cols = e.target.value; if (S.olap.rows2 === S.olap.cols) S.olap.rows2 = ''; S.olap.preset = -1; render(); }
  });
  document.addEventListener('click', e => {
    const id = e.target.closest('button')?.id;
    if (id === 'oSwap' && S.olap.cols) { [S.olap.rows, S.olap.cols] = [S.olap.cols, S.olap.rows]; S.olap.stack = []; render(); }
    if (id === 'oUp' && S.olap.stack.length) { const p = S.olap.stack.pop(); S.olap.rows = p.rows; S.olap.rows2 = p.rows2 || ''; S.olap.slice = p.slice; render(); }
    if (id === 'oClear') { S.olap.slice = {}; S.olap.stack = []; render(); }
    if (id === 'ddDax') { closeDD(); showDax(); }
    if (id === 'ddShare') { closeDD(); showShare(); }
    if (id === 'oCsv' && S._csv) {
      const csv = '﻿' + S._csv.map(r => r.map(x => `"${String(x).replace(/"/g, '""')}"`).join(',')).join('\n');
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' })); a.download = 'pivot_vpa2024.csv'; a.click();
    }
  });
  $('#btnReset').onclick = reset;
  $('#btnHome').onclick = $('#btnHome2').onclick = () => go('overview');
  $('#btnInfo').onclick = () => { closeDD(); showInfo(); };
  $('#btnMenu').onclick = () => { const open = $('#dd').hidden; $('#dd').hidden = !open; $('#btnMenu').setAttribute('aria-expanded', String(open)); };
  document.addEventListener('pointerdown', e => { if (!$('#dd').hidden && !e.target.closest('#dd,#btnMenu')) closeDD(); });
  $('#btnFilt').onclick = () => $('#app').classList.toggle('filtOpen');
  $('#mClose').onclick = () => $('#modal').classList.remove('on');
  $('#modal').onclick = e => { if (e.target.id === 'modal') $('#modal').classList.remove('on'); };
  document.addEventListener('keydown', e => {
    if (e.target.matches('input,select,textarea')) return;
    if (e.key === 'Escape') { $('#modal').classList.remove('on'); closeDD(); }
    if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.goto) { e.preventDefault(); go(e.target.dataset.goto); }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const n = +e.key; if (n >= 1 && n <= PAGES.length) go(PAGES[n - 1].id);
    if (e.key === 'r') reset();
    if (e.key === 'm') $('#btnMenu').click();
    if (e.key === 'i') showInfo();
    if (S.page === 'olap' && e.key === 'x') $('#oSwap')?.click();
    if (S.page === 'olap' && e.key === 'u') $('#oUp')?.click();
  });
  addEventListener('hashchange', () => go(location.hash.slice(1)));
  let rt; new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(render, 120); }).observe($('#main'));

  // khởi động
  fillIcons(document);
  renderFooter();
  { const h0 = location.hash.slice(1), host = PAGES.find(p => p.subs && p.subs.some(x => x.id === h0)); if (host) { S.page = host.id; S.sub = h0; } else if (PAGES.some(p => p.id === h0)) S.page = h0; }
  // tự kiểm tra tổng kiểm soát với lúc dựng cube
  const chk = E.D.check, tt = totals({}, ['sd', 'rd', 'iq0', 'iq1']);
  window.VPA_SELFTEST = { sales: Math.abs(tt.sd * 1e5 - chk.sales_d) < 1, recv: Math.abs(tt.rd * 1e5 - chk.recv_d) < 1, inv0: tt.iq0 === chk.inv0_q, inv1: tt.iq1 === chk.inv1_q, po: E.PO.length === chk.po_n };
  render();
  if (document.fonts) document.fonts.ready.then(render);
})();
