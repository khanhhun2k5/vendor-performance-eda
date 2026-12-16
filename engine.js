/* Engine OLAP phía trình duyệt cho dashboard VPA 2024.
 * Lý thuyết: Kimball & Ross, The Data Warehouse Toolkit 3rd ed. (2013)
 *  - Drill down = thêm thuộc tính chiều vào GROUP BY (ch.2 tr.47)
 *  - Drill across = truy vấn từng fact riêng rồi ghép theo thuộc tính conformed (ch.2 tr.51, ch.4 tr.130)
 *  - Fact cộng được / bán cộng dồn / không cộng được; tỷ lệ tính từ các thành phần đã cộng (ch.2 tr.42)
 *  - Aggregate navigation: chọn cube tổng hợp nhỏ nhất trả lời được truy vấn (ch.1 tr.45, ch.2 tr.45)
 *  - Role-playing date cho accumulating snapshot đơn mua (ch.2 tr.49, ch.6 tr.194)
 */
'use strict';
const VPA = (() => {
  const D = window.VPA_DATA;
  const t0 = performance.now();

  // ------------------------------------------------------------ giải mã cột nhị phân
  function decode([type, b64]) {
    const bin = atob(b64), u = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return type === 'u8' ? u : type === 'u16' ? new Uint16Array(u.buffer) : new Int32Array(u.buffer);
  }
  function cube(src, name) {
    const col = {};
    for (const k in src.cols) col[k] = decode(src.cols[k]);
    return { name, dims: src.dims, n: src.n, col };
  }
  const FACTDATA = {};
  for (const f of ['sales', 'recv', 'inv']) {
    const fd = D.facts[f];
    FACTDATA[f] = [cube(fd.atomic, `F_${f.toUpperCase()} (atomic)`), ...fd.aggs.map(a => cube(a, a.name))];
  }

  // ------------------------------------------------------------ chiều (conformed dimensions)
  const VEND = D.dim.vendor, ABC = D.dim.vendor_abc, STORE = D.dim.store, BANDS = D.dim.band;
  const CITIES = [...new Set(STORE.map(s => s[1]))].sort();
  const cityOf = STORE.map(s => CITIES.indexOf(s[1]));
  const MONTH_LAB = k => k === 0 ? '12/2023' : k > 12 ? `${String(k - 12).padStart(2, '0')}/2025` : `T${k}`;
  const QTR_LAB = k => k === 0 ? 'Q4/2023' : k === 5 ? 'Q1/2025' : `Q${k}`;
  const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);

  // Mỗi fact đọc thuộc tính từ cột gốc (base). PO đọc từ đối tượng dòng.
  const PO_ROLE_LABEL = { om: 'Ngày đặt hàng', fm: 'Ngày nhận lô đầu', rm: 'Ngày nhận đủ', im: 'Ngày hóa đơn', pm: 'Ngày thanh toán' };
  const state = { poRole: 'om' };
  const P = { id: 0, v: 1, od: 2, fd: 3, ld: 4, idt: 5, pd: 6, lead: 7, leadF: 8, pay: 9, invLag: 10, qty: 11, dol: 12, fr: 13, nst: 14, nbr: 15, rematch: 16, appr: 17 };
  const monthKey = d => { const y = +d.slice(0, 4), m = +d.slice(5, 7); return y < 2024 ? 0 : y > 2024 ? 12 + m : m; };
  const PO = D.po.map(r => {
    const o = { r };
    o.om = monthKey(r[P.od]); o.fm = monthKey(r[P.fd]); o.rm = monthKey(r[P.ld]); o.im = monthKey(r[P.idt]); o.pm = monthKey(r[P.pd]);
    const day = s => Date.parse(s + 'T00:00:00Z') / 864e5;
    o.lag = [day(r[P.fd]) - day(r[P.od]), day(r[P.ld]) - day(r[P.fd]), day(r[P.idt]) - day(r[P.ld]), day(r[P.pd]) - day(r[P.idt])];
    o.cycle = day(r[P.pd]) - day(r[P.od]);
    return o;
  });
  const qOf = m => m === 0 ? 0 : m > 12 ? 5 : Math.ceil(m / 3);

  const ATTR = {
    q: { label: 'Quý', group: 'Thời gian', base: 'm', key: m => qOf(m), lab: QTR_LAB, members: () => range(1, 4), child: 'm', po: o => qOf(o[state.poRole]) },
    m: { label: 'Tháng', group: 'Thời gian', base: 'm', key: m => m, lab: MONTH_LAB, members: () => range(1, 12), parent: 'q', po: o => o[state.poRole] },
    city: { label: 'Thành phố', group: 'Cửa hàng', base: 's', key: s => cityOf[s], lab: k => CITIES[k], members: () => range(0, CITIES.length - 1), child: 's' },
    s: { label: 'Cửa hàng', group: 'Cửa hàng', base: 's', key: s => s, lab: k => `CH ${STORE[k][0]}: ${STORE[k][1]}`, members: () => range(0, STORE.length - 1), parent: 'city' },
    abc: { label: 'Nhóm NCC (ABC)', group: 'Nhà cung cấp', base: 'v', key: v => v === 255 ? 3 : ABC[v], lab: k => ['A: tạo 80% DT', 'B: 80–95% DT', 'C: 5% cuối', 'Chưa rõ NCC'][k], members: () => [0, 1, 2], child: 'v', po: o => ABC[o.r[P.v]] },
    v: { label: 'Nhà cung cấp', group: 'Nhà cung cấp', base: 'v', key: v => v, lab: k => k === 255 ? 'Chưa rõ NCC' : VEND[k][1], members: () => range(0, VEND.length - 1), parent: 'abc', po: o => o.r[P.v] },
    c: { label: 'Nhóm hàng', group: 'Sản phẩm', base: 'c', key: c => c, lab: k => k === 1 ? 'Rượu mạnh' : 'Rượu vang', members: () => [1, 2], child: 'b' },
    b: { label: 'Phân khúc giá', group: 'Sản phẩm', base: 'b', key: b => b, lab: k => BANDS[k].replace(/^\d\.\s*/, ''), members: () => range(0, 4), parent: 'c' },
    t: { label: 'Ảnh tồn kho', group: 'Ảnh tồn kho', base: 't', key: t => t, lab: k => k ? 'Cuối kỳ 31/12' : 'Đầu kỳ 01/01', members: () => [0, 1] },
    om: { label: 'Tháng đặt hàng', group: 'Ngày của đơn mua', po: o => o.om, lab: MONTH_LAB, members: () => range(0, 12) },
    rm: { label: 'Tháng nhận đủ', group: 'Ngày của đơn mua', po: o => o.rm, lab: MONTH_LAB, members: () => range(1, 12) },
    im: { label: 'Tháng hóa đơn', group: 'Ngày của đơn mua', po: o => o.im, lab: MONTH_LAB, members: () => range(1, 13) },
    pm: { label: 'Tháng thanh toán', group: 'Ngày của đơn mua', po: o => o.pm, lab: MONTH_LAB, members: () => range(2, 14) },
    match: { label: 'Ghép hóa đơn', group: 'Đặc điểm đơn mua', po: o => o.r[P.rematch], lab: k => k ? 'Ghép lại (sai số PO)' : 'Khớp số PO', members: () => [0, 1] },
    multi: { label: 'Số đợt giao', group: 'Đặc điểm đơn mua', po: o => o.r[P.fd] === o.r[P.ld] ? 0 : 1, lab: k => k ? 'Giao nhiều đợt' : 'Giao 1 đợt', members: () => [0, 1] },
    appr: { label: 'Duyệt hóa đơn', group: 'Đặc điểm đơn mua', po: o => o.r[P.appr], lab: k => k ? 'Đã duyệt' : 'Chưa ghi nhận', members: () => [0, 1] },
  };
  for (const k in ATTR) ATTR[k].id = k;
  const HIER = [['q', 'm'], ['city', 's'], ['abc', 'v'], ['c', 'b']];

  // ------------------------------------------------------------ fact (ma trận bus)
  const FACT = {
    sales: { label: 'Bán hàng', kind: 'Transaction fact (cuộn lên tháng)', grain: 'Tháng × Cửa hàng × NCC × Nhóm hàng × Phân khúc giá', attrs: ['q', 'm', 'city', 's', 'abc', 'v', 'c', 'b'], width: 3 },
    recv: { label: 'Nhận hàng', kind: 'Transaction fact (ngày nhận → tháng)', grain: 'Tháng × Cửa hàng × NCC × Nhóm hàng × Phân khúc giá', attrs: ['q', 'm', 'city', 's', 'abc', 'v', 'c', 'b'], width: 2 },
    inv: { label: 'Tồn kho', kind: 'Periodic snapshot (2 ảnh)', grain: 'Ảnh × Cửa hàng × NCC × Nhóm hàng × Phân khúc giá', attrs: ['t', 'city', 's', 'abc', 'v', 'c', 'b'], width: 4 },
    po: { label: 'Đơn mua', kind: 'Accumulating snapshot', grain: '1 dòng / PO, 5 mốc ngày', attrs: ['q', 'm', 'om', 'rm', 'im', 'pm', 'abc', 'v', 'match', 'multi', 'appr'] },
  };
  for (const f of ['sales', 'recv', 'inv']) FACT[f].rows = FACTDATA[f][0].n;
  FACT.po.rows = PO.length;

  // ------------------------------------------------------------ measure
  const nz = v => v ? v : null;
  const pct = (a, b) => b ? a / b * 100 : null;
  const quant = (arr, p) => { if (!arr.length) return null; const a = [...arr].sort((x, y) => x - y); const h = (a.length - 1) * p, lo = Math.floor(h); return a[lo] + (h - lo) * ((a[lo + 1] ?? a[lo]) - a[lo]); }; // nội suy tuyến tính = PERCENTILE.INC
  const MEAS = [
    // Bán hàng — cộng được
    { id: 'sd', label: 'Doanh thu', group: 'Bán hàng', unit: 'nghìn USD', facts: ['sales'], add: true, color: 'sales', f: c => c.sales[1] / 1e5 },
    { id: 'sq', label: 'SL bán', group: 'Bán hàng', unit: 'chai', facts: ['sales'], add: true, color: 'sales', f: c => c.sales[0] },
    { id: 'sx', label: 'Thuế tiêu thụ ĐB', group: 'Bán hàng', unit: 'nghìn USD', facts: ['sales'], add: true, color: 'sales', f: c => c.sales[2] / 1e5 },
    { id: 'sp', label: 'Giá bán TB / chai', group: 'Bán hàng', unit: 'USD', facts: ['sales'], dec: 2, color: 'sales', f: c => c.sales[0] ? c.sales[1] / 100 / c.sales[0] : null },
    { id: 'share', label: 'Tỷ trọng doanh thu', group: 'Bán hàng', unit: '%', facts: ['sales'], dec: 1, color: 'sales', f: (c, x) => pct(c.sales[1], x.grandSales) },
    // Nhận hàng
    { id: 'rd', label: 'Tiền mua', group: 'Nhận hàng', unit: 'nghìn USD', facts: ['recv'], add: true, color: 'purchase', f: c => c.recv[1] / 1e5 },
    { id: 'rq', label: 'SL nhận', group: 'Nhận hàng', unit: 'chai', facts: ['recv'], add: true, color: 'purchase', f: c => c.recv[0] },
    { id: 'rp', label: 'Giá mua TB / chai', group: 'Nhận hàng', unit: 'USD', facts: ['recv'], dec: 2, color: 'purchase', f: c => c.recv[0] ? c.recv[1] / 100 / c.recv[0] : null },
    // Tồn kho — bán cộng dồn theo thời gian (semi-additive)
    { id: 'iq', label: 'Tồn kho (theo ảnh)', group: 'Tồn kho', unit: 'chai', facts: ['inv'], add: true, semi: true, color: 'profit', f: (c, x) => x.t == null ? c.inv[1] : c.inv[x.t] },
    { id: 'iq0', both: true, label: 'Tồn đầu kỳ', group: 'Tồn kho', unit: 'chai', facts: ['inv'], add: true, color: 'profit', f: c => c.inv[0] },
    { id: 'iq1', both: true, label: 'Tồn cuối kỳ', group: 'Tồn kho', unit: 'chai', facts: ['inv'], add: true, color: 'profit', f: c => c.inv[1] },
    { id: 'iqa', both: true, label: 'Tồn bình quân', group: 'Tồn kho', unit: 'chai', facts: ['inv'], dec: 0, color: 'profit', f: c => (c.inv[0] + c.inv[1]) / 2 },
    { id: 'iv1', both: true, label: 'Giá trị tồn cuối (giá lẻ)', group: 'Tồn kho', unit: 'nghìn USD', facts: ['inv'], add: true, color: 'profit', f: c => c.inv[3] / 1e5 },
    { id: 'idel', both: true, label: 'Thay đổi tồn', group: 'Tồn kho', unit: '%', facts: ['inv'], dec: 1, color: 'profit', f: c => c.inv[0] ? (c.inv[1] / c.inv[0] - 1) * 100 : null },
    // Đơn mua — accumulating snapshot
    { id: 'pn', label: 'Số PO', group: 'Đơn mua', unit: 'PO', facts: ['po'], add: true, color: 'purchase', f: c => c.po.n },
    { id: 'pdol', label: 'Giá trị PO', group: 'Đơn mua', unit: 'nghìn USD', facts: ['po'], add: true, color: 'purchase', f: c => c.po.dol / 1e3 },
    { id: 'pfr', label: 'Phí vận chuyển', group: 'Đơn mua', unit: 'USD', facts: ['po'], add: true, color: 'purchase', f: c => c.po.fr },
    { id: 'pfrp', label: 'Phí VC / giá trị PO', group: 'Đơn mua', unit: '%', facts: ['po'], dec: 1, color: 'purchase', f: c => pct(c.po.fr, c.po.dol) },
    { id: 'plead', label: 'Lead time TB (nhận đủ)', group: 'Đơn mua', unit: 'ngày', facts: ['po'], dec: 1, color: 'purchase', f: c => c.po.n ? c.po.lead / c.po.n : null },
    { id: 'pp90', label: 'Lead time P90', group: 'Đơn mua', unit: 'ngày', facts: ['po'], dec: 0, color: 'purchase', f: c => quant(c.po.leads, 0.9) },
    { id: 'pleadf', label: 'Nhận lô đầu TB', group: 'Đơn mua', unit: 'ngày', facts: ['po'], dec: 1, color: 'purchase', f: c => c.po.n ? c.po.leadF / c.po.n : null },
    { id: 'ppay', label: 'Thời gian trả tiền TB', group: 'Đơn mua', unit: 'ngày', facts: ['po'], dec: 1, color: 'purchase', f: c => c.po.n ? c.po.pay / c.po.n : null },
    { id: 'pmulti', label: '% PO giao nhiều đợt', group: 'Đơn mua', unit: '%', facts: ['po'], dec: 1, color: 'purchase', f: c => pct(c.po.multi, c.po.n) },
    { id: 'prem', label: '% hóa đơn ghép lại', group: 'Đơn mua', unit: '%', facts: ['po'], dec: 1, color: 'bad', f: c => pct(c.po.rem, c.po.n) },
    // Drill-across — ghép nhiều fact qua chiều conformed
    { id: 'gp', label: 'Chênh lệch bán – mua', group: 'Drill-across', unit: 'nghìn USD', facts: ['sales', 'recv'], add: true, color: 'profit', f: c => (c.sales[1] - c.recv[1]) / 1e5 },
    { id: 'mg', label: 'Biên bán – mua', group: 'Drill-across', unit: '%', facts: ['sales', 'recv'], dec: 1, color: 'profit', f: c => c.sales[1] ? (c.sales[1] - c.recv[1]) / c.sales[1] * 100 : null },
    { id: 'st', label: 'Tỷ lệ bán / nhận', group: 'Drill-across', unit: '%', facts: ['sales', 'recv'], dec: 1, color: 'profit', f: c => pct(c.sales[0], c.recv[0]) },
    { id: 'turn', both: true, label: 'Vòng quay tồn kho (quy năm)', group: 'Drill-across', unit: 'vòng/năm', facts: ['sales', 'inv'], dec: 1, color: 'profit', f: (c, x) => { const a = (c.inv[0] + c.inv[1]) / 2; return a ? c.sales[0] * (366 / x.days) / a : null; } },
    { id: 'dos', both: true, label: 'Số ngày cung ứng', group: 'Drill-across', unit: 'ngày', facts: ['sales', 'inv'], dec: 0, color: 'profit', f: (c, x) => c.sales[0] ? c.inv[1] / (c.sales[0] / x.days) : null },
  ];
  const MEAS_BY = Object.fromEntries(MEAS.map(m => [m.id, m]));
  // Bản HTML tĩnh giữ công thức gốc. Ứng dụng phải nạp đủ các measure DAX.
  if (window.VPA_DAX_SOURCE !== undefined || window.VPA_VERSION !== undefined) {
    const ids = ['sd', 'sq', 'sx', 'sp', 'rd', 'rq', 'rp'];
    if (window.VPA_DAX?.size !== ids.length) throw new Error('Sai số lượng chỉ số DAX');
    for (const id of ids) {
      const measure = window.VPA_DAX.get(id);
      if (measure?.fact !== MEAS_BY[id].facts[0]) throw new Error('Sai bảng hoặc thiếu chỉ số DAX: ' + id);
      MEAS_BY[id].f = measure.f;
    }
  }

  // ------------------------------------------------------------ truy vấn một fact
  const lastStats = [];
  function lookupFor(attrId, set) { // bảng tra theo giá trị cột gốc → có qua bộ lọc không
    const a = ATTR[attrId], t = new Uint8Array(256);
    for (let v = 0; v < 256; v++) t[v] = set.has(a.key(v)) ? 1 : 0;
    return t;
  }
  function queryCube(fact, axis, filters) {
    const need = new Set([...axis.map(a => ATTR[a].base), ...Object.keys(filters).map(a => ATTR[a].base)]);
    const cubes = FACTDATA[fact].filter(c => [...need].every(b => c.dims.includes(b)));
    const cb = cubes.reduce((a, b) => (b.n < a.n ? b : a));
    lastStats.push({ fact, cube: cb.name, rows: cb.n, atomic: FACTDATA[fact][0].n });
    const fl = Object.entries(filters).map(([a, set]) => [cb.col[ATTR[a].base], lookupFor(a, set)]);
    const ax = axis.map(a => [cb.col[ATTR[a].base], ATTR[a].key]);
    const axTab = ax.map(([, k]) => { const t = new Uint16Array(256); for (let v = 0; v < 256; v++) t[v] = k(v); return t; });
    const W = FACT[fact].width, out = new Map();
    const q = cb.col.q, d = cb.col.d, x = cb.col.x, tcol = cb.col.t;
    outer: for (let i = 0; i < cb.n; i++) {
      for (let j = 0; j < fl.length; j++) if (!fl[j][1][fl[j][0][i]]) continue outer;
      let key = 0, mul = 1;
      for (let j = 0; j < ax.length; j++) { key += axTab[j][ax[j][0][i]] * mul; mul *= 256; }
      let acc = out.get(key);
      if (!acc) { acc = new Float64Array(W); out.set(key, acc); }
      if (fact === 'inv') { const t = tcol[i]; acc[t] += q[i]; acc[2 + t] += d[i]; }
      else { acc[0] += q[i]; acc[1] += d[i]; if (x) acc[2] += x[i]; }
    }
    return out;
  }
  function queryPO(axis, filters) {
    lastStats.push({ fact: 'po', cube: 'F_PO (accumulating)', rows: PO.length, atomic: PO.length });
    const fl = Object.entries(filters).map(([a, set]) => [ATTR[a].po, set]);
    const ax = axis.map(a => ATTR[a].po), out = new Map();
    outer: for (const o of PO) {
      for (const [g, set] of fl) if (!set.has(g(o))) continue outer;
      let key = 0, mul = 1;
      for (const g of ax) { key += g(o) * mul; mul *= 256; }
      let acc = out.get(key);
      if (!acc) { acc = { n: 0, dol: 0, fr: 0, lead: 0, leadF: 0, pay: 0, multi: 0, rem: 0, leads: [], ids: [] }; out.set(key, acc); }
      const r = o.r;
      acc.n++; acc.dol += r[P.dol]; acc.fr += r[P.fr]; acc.lead += r[P.lead]; acc.leadF += r[P.leadF]; acc.pay += r[P.pay];
      acc.multi += r[P.fd] !== r[P.ld]; acc.rem += r[P.rematch]; acc.leads.push(r[P.lead]); acc.ids.push(o);
    }
    return out;
  }
  const applicable = (fact, attrs) => attrs.filter(a => FACT[fact].attrs.includes(a));
  function query(fact, axis, filters) {
    const f = {};
    for (const a of applicable(fact, Object.keys(filters))) f[a] = filters[a];
    return fact === 'po' ? queryPO(axis, f) : queryCube(fact, axis, f);
  }
  const decodeKey = (key, n) => { const out = []; for (let i = 0; i < n; i++) { out.push(key % 256); key = Math.floor(key / 256); } return out; };
  const encodeKey = vals => vals.reduce((s, v, i) => s + v * 256 ** i, 0);

  // ------------------------------------------------------------ evaluate: drill-across nhiều fact theo cùng trục
  const DIM = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  function daysInFilter(filters) { // số ngày của kỳ lọc = giao của bộ lọc tháng và quý
    if (!filters.m && !filters.q) return 366;
    let d = 0;
    for (let k = 1; k <= 12; k++) if ((!filters.m || filters.m.has(k)) && (!filters.q || filters.q.has(Math.ceil(k / 3)))) d += DIM[k - 1];
    return d || 366;
  }
  function evaluate(axis, measIds, filters) {
    const facts = [...new Set(measIds.flatMap(id => MEAS_BY[id].facts))];
    const res = {}, na = {};
    for (const f of facts) {
      const bad = axis.filter(a => !FACT[f].attrs.includes(a));
      if (bad.length) { na[f] = bad; continue; }
      // Ảnh tồn (t) là semi-additive: không lọc fact tồn theo t, mà chọn ảnh khi tính chỉ số (ctx.t)
      if (f === 'inv' && filters.t) { const g = { ...filters }; delete g.t; res[f] = query(f, axis, g); }
      else res[f] = query(f, axis, filters);
    }
    const keys = new Set();
    for (const f in res) for (const k of res[f].keys()) keys.add(k);
    let grandSales = null;
    if (measIds.includes('share')) { const g = query('sales', [], filters).get(0); grandSales = g ? g[1] : 0; }
    const ctxBase = { grandSales, days: daysInFilter(filters) };
    const tPos = axis.indexOf('t'), tFix = filters.t && filters.t.size === 1 ? [...filters.t][0] : null;
    function value(key, id) {
      const m = MEAS_BY[id];
      for (const f of m.facts) if (na[f]) return { na: `“${na[f].map(a => ATTR[a].label).join(', ')}” không thuộc fact ${FACT[f].label}` };
      if (m.both && tPos >= 0) return { na: 'Chỉ số cần cả hai ảnh tồn (đầu và cuối kỳ): bỏ “Ảnh tồn kho” khỏi trục' };
      const cell = {};
      for (const f of m.facts) {
        cell[f] = res[f].get(key);
        if (!cell[f]) { if (f === 'po') return { v: m.add ? 0 : null }; cell[f] = new Float64Array(FACT[f].width); }
      }
      const ctx = { ...ctxBase, t: tPos >= 0 ? decodeKey(key, axis.length)[tPos] : tFix };
      const v = m.f(cell, ctx);
      return { v: v == null || !isFinite(v) ? null : v };
    }
    return { keys: [...keys], value, na, facts, raw: res };
  }
  // Bộ lọc nào bị bỏ qua vì fact không có chiều đó (để cảnh báo trên giao diện)
  function ignoredFilters(measIds, filters) {
    const facts = [...new Set(measIds.flatMap(id => MEAS_BY[id].facts))], out = [];
    for (const f of facts) { const ig = Object.keys(filters).filter(a => !FACT[f].attrs.includes(a)); if (ig.length) out.push([f, ig]); }
    return out;
  }

  // ------------------------------------------------------------ drill-through về dòng chi tiết nhất có sẵn
  function drillThrough(fact, filters, limit = 400) {
    if (fact === 'po') {
      const rows = [];
      outer: for (const o of PO) {
        for (const a in filters) if (FACT.po.attrs.includes(a) && !filters[a].has(ATTR[a].po(o))) continue outer;
        rows.push(o);
      }
      return { kind: 'po', total: rows.length, rows: rows.sort((a, b) => b.r[P.lead] - a.r[P.lead] || b.r[P.dol] - a.r[P.dol]).slice(0, limit) };
    }
    const cb = FACTDATA[fact][0], f = {};
    for (const a of applicable(fact, Object.keys(filters))) f[a] = lookupFor(a, filters[a]);
    const idx = [];
    outer: for (let i = 0; i < cb.n; i++) {
      for (const a in f) if (!f[a][cb.col[ATTR[a].base][i]]) continue outer;
      idx.push(i);
    }
    idx.sort((i, j) => cb.col.d[j] - cb.col.d[i]);
    return { kind: fact, total: idx.length, cube: cb, rows: idx.slice(0, limit) };
  }

  // ------------------------------------------------------------ chuỗi ngày (fact Bán hàng ở grain ngày, 2 cube tổng hợp)
  // Ngày cả chuỗi không có giao dịch nào → NaN (thiếu quan sát), khác với ngày NCC/cửa hàng đang lọc bán 0.
  const DAYCUBES = (D.facts.sday ? D.facts.sday.aggs : []).map(a => cube(a, a.name));
  const NDAY = 366, OPEN = new Uint8Array(NDAY);
  if (DAYCUBES[0]) for (let i = 0; i < DAYCUBES[0].n; i++) OPEN[DAYCUBES[0].col.d[i]] = 1;
  const DAY_ATTRS = ['c', 'abc', 'v', 'city', 's'];
  /** filters: như evaluate (chiều thời gian bị bỏ qua). meas: 'y' doanh thu USD | 'q' số chai.
   *  Trả { values: Float64Array(366), cube } hoặc { na: lý do } khi không cube nào trả lời được. */
  function daily(filters, meas = 'y') {
    const keys = Object.keys(filters).filter(a => filters[a]);
    const bad = keys.filter(a => !DAY_ATTRS.includes(a) && !['q', 'm'].includes(a));
    if (bad.length) return { na: `${bad.map(a => ATTR[a].label).join(', ')} không có ở grain ngày` };
    const use = keys.filter(a => DAY_ATTRS.includes(a));
    const need = new Set(use.map(a => ATTR[a].base));
    const cb = DAYCUBES.find(c => [...need].every(b => c.dims.includes(b)));
    if (!cb) return { na: 'Chưa có cube Ngày × Cửa hàng × NCC: bỏ lọc cửa hàng hoặc lọc nhà cung cấp' };
    lastStats.push({ fact: 'sday', cube: cb.name, rows: cb.n, atomic: cb.n });
    const fl = use.map(a => [cb.col[ATTR[a].base], lookupFor(a, filters[a])]);
    const out = new Float64Array(NDAY), dc = cb.col.d, m = cb.col[meas], k = meas === 'y' ? 0.01 : 1;
    outer: for (let i = 0; i < cb.n; i++) {
      for (let j = 0; j < fl.length; j++) if (!fl[j][1][fl[j][0][i]]) continue outer;
      out[dc[i]] += m[i] * k;
    }
    for (let d = 0; d < NDAY; d++) if (!OPEN[d]) out[d] = NaN;
    return { values: out, cube: cb.name };
  }
  /** Giá trị theo thuộc tính attr (v, abc, s, city, c) ở các ngày trong dayList (drill-through của một ngày bất thường).
   *  Trả { map: Map(khóa thành viên → Float64Array(dayList.length)) } hoặc { na }. */
  function dailyBy(filters, attr, dayList, meas = 'y') {
    const use = Object.keys(filters).filter(a => filters[a] && DAY_ATTRS.includes(a));
    const need = new Set([...use, attr].map(a => ATTR[a].base));
    const cb = DAYCUBES.find(c => [...need].every(b => c.dims.includes(b)));
    if (!cb) return { na: `Không có cube Ngày × ${ATTR[attr].label} với bộ lọc hiện tại` };
    const pos = new Int16Array(NDAY).fill(-1); dayList.forEach((d, i) => { if (d >= 0 && d < NDAY) pos[d] = i; });
    const fl = use.map(a => [cb.col[ATTR[a].base], lookupFor(a, filters[a])]);
    const kc = cb.col[ATTR[attr].base], kf = ATTR[attr].key, dc = cb.col.d, m = cb.col[meas], k = meas === 'y' ? 0.01 : 1, out = new Map();
    outer: for (let i = 0; i < cb.n; i++) {
      const p = pos[dc[i]]; if (p < 0) continue;
      for (let j = 0; j < fl.length; j++) if (!fl[j][1][fl[j][0][i]]) continue outer;
      const key = kf(kc[i]); let a = out.get(key);
      if (!a) { a = new Float64Array(dayList.length); out.set(key, a); }
      a[p] += m[i] * k;
    }
    return { map: out };
  }

  const loadMs = performance.now() - t0;
  return { D, ATTR, HIER, FACT, MEAS, MEAS_BY, PO, P, PO_ROLE_LABEL, state, CITIES, STORE, VEND, evaluate, query, ignoredFilters, drillThrough, decodeKey, encodeKey, lastStats, loadMs, quant, daily, dailyBy, OPEN, NDAY };
})();
