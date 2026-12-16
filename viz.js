/* Thư viện biểu đồ SVG thuần cho dashboard VPA 2024.
 * Theo "Guide to becoming a Data Storyteller" (Infocepts), số trong ngoặc là trang tài liệu:
 * nhãn trục nằm ngang (27); trục cột bắt đầu từ 0 (27); khoảng cách giữa cột = nửa bề rộng cột (27)
 * một màu cho cột, màu nhấn cho điểm đáng chú ý (27); không nền, không lưới thừa, có tick trục (19, 36)
 * đường liền nét, không làm mượt, có pointer đặc (30); không tô vùng trong suốt (38); histogram không khe (45)
 * dùng thanh 100% xếp chồng thay pie/donut (32); bong bóng scale theo diện tích (34); không tô màu ngưỡng lên biểu đồ (20).
 * Mọi biểu đồ vẽ theo kích thước thật của khung → co giãn cho 16:9, 4:3 và điện thoại.
 */
'use strict';
const V = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const cv = n => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim();
  const el = (tag, a = {}, p) => { const e = document.createElementNS(NS, tag); for (const k in a) if (a[k] != null) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const txt = (p, x, y, s, a = {}) => { const t = el('text', { x, y, 'font-size': 11, fill: cv('ink2'), ...a }, p); t.textContent = s; return t; };
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  // ------------------------------------------------------------ định dạng số cho mắt người (vi-VN)
  // Số đếm giữ nguyên. Giá trị hiển thị rút gọn đến 3 chữ số có nghĩa (tr.17).
  const missing = v => v == null || !isFinite(v);
  const vi3 = new Intl.NumberFormat('vi-VN', { maximumSignificantDigits: 3 });
  const sig = v => missing(v) ? '—' : vi3.format(Number(v) || 0).replace(/^-/, '−');
  const nf = (v, d = 0) => missing(v) ? '—' : Number(v).toLocaleString('vi-VN', { maximumFractionDigits: d }).replace(/^-0$/, '0').replace(/^-/, '−');
  // 999,5 nghìn làm tròn thành 1 triệu. Chọn đơn vị trước khi chia để chỉ làm tròn một lần.
  function scaleOf(a) { return a >= 999500000 ? [1e9, 'tỷ'] : a >= 999500 ? [1e6, 'tr'] : a >= 999.5 ? [1e3, 'nghìn'] : [1, '']; }
  // Giữ vị trí tham số d cho các lời gọi có đơn vị riêng trong app.js.
  function money(v, d, unit = 'USD') {
    if (missing(v)) return '—';
    const [k, s] = scaleOf(Math.abs(v));
    return `${sig(v / k)}${s ? ' ' + s : ''}${unit ? ' ' + unit : ''}`;
  }
  const qty = (v, unit = 'chai') => money(v, null, unit);
  const pct = v => missing(v) ? '—' : sig(v) + '%';
  const signed = (v, d, suf = '%') => missing(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + sig(Math.abs(v)) + suf;
  const pp = v => signed(v, null, ' điểm %');
  const days = v => missing(v) ? '—' : sig(v) + ' ngày';
  const price = v => missing(v) ? '—' : sig(v) + ' USD/chai';
  /** Giữ cùng một đơn vị trên cả trục. */
  function axisFmt(max, unit = '') {
    const [k, s] = scaleOf(Math.abs(max));
    return v => missing(v) ? '—' : sig(v / k) + (s && v !== 0 ? ' ' + s : '') + unit;
  }
  function niceMax(v) { if (v <= 0) return 1; const p = 10 ** Math.floor(Math.log10(v)); for (const m of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v * 1.02) return m * p; return 10 * p; }
  function ticks(min, max, n = 4) {
    const span = max - min || 1, raw = span / n, p = 10 ** Math.floor(Math.log10(raw));
    const step = [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw) || 10 * p;
    const out = []; for (let v = Math.ceil(min / step) * step; v <= max + step * 1e-6; v += step) out.push(+v.toFixed(10));
    return out;
  }

  // ------------------------------------------------------------ tooltip dùng chung
  let tipEl;
  function tip(e, html) {
    if (!tipEl) { tipEl = document.createElement('div'); tipEl.className = 'tip'; tipEl.setAttribute('role', 'status'); document.body.appendChild(tipEl); }
    if (!html) { tipEl.style.opacity = 0; return; }
    tipEl.innerHTML = html; tipEl.style.opacity = 1;
    const r = tipEl.getBoundingClientRect(); let x = e.clientX + 14, y = e.clientY + 14;
    if (x + r.width > innerWidth - 8) x = e.clientX - r.width - 14;
    if (y + r.height > innerHeight - 8) y = e.clientY - r.height - 14;
    tipEl.style.transform = `translate(${Math.max(4, x)}px,${Math.max(4, y)}px)`;
  }
  function hover(node, html, onClick) {
    node.addEventListener('pointermove', e => tip(e, typeof html === 'function' ? html() : html));
    node.addEventListener('pointerleave', () => tip(null));
    if (onClick) { node.style.cursor = 'pointer'; node.addEventListener('click', e => { tip(null); onClick(e); }); }
  }
  function svg(host, minH = 120) {
    host.innerHTML = '';
    const w = Math.max(160, host.clientWidth), h = Math.max(minH, host.clientHeight);
    const s = el('svg', { width: w, height: h, viewBox: `0 0 ${w} ${h}`, class: 'viz' }, host);
    return [s, w, h];
  }
  function empty(host, msg = 'Không có dữ liệu cho bộ lọc này') { host.innerHTML = `<div class="empty">${esc(msg)}</div>`; }
  const tipRow = (color, name, val) => `<div class="tr"><i style="background:${color}"></i><span>${esc(name)}</span><b>${val}</b></div>`;
  const rRect = (x, y, w, h, r) => { // thanh bo tròn 4px ở đầu dữ liệu, phẳng ở đường gốc
    r = Math.max(0, Math.min(r, Math.abs(w) / 2, Math.abs(h)));
    return `M${x},${y + h}V${y + r}Q${x},${y} ${x + r},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h}Z`;
  };
  const rRectH = (x, y, w, h, r) => { r = Math.max(0, Math.min(r, h / 2, w)); return `M${x},${y}H${x + w - r}Q${x + w},${y} ${x + w},${y + r}V${y + h - r}Q${x + w},${y + h} ${x + w - r},${y + h}H${x}Z`; };

  /** Tên trục (không xoay chữ, tr.27): trục y ghi ngang ở góc trên trái, trục x ghi ở cuối trục. */
  function axisTitles(s, { y, x }, { left, right, top, bot, w, h }) {
    if (y) txt(s, Math.max(4, left - 40), Math.max(10, top - 8), y, { 'font-size': 10.5, 'font-weight': 600, fill: cv('ink2') });
    if (x) txt(s, w - right, h - 3, x, { 'text-anchor': 'end', 'font-size': 10.5, 'font-weight': 600, fill: cv('ink2') });
  }
  function yAxis(g, x0, x1, ys, tks, fmt) {
    if (!tks.length) return;
    el('line', { x1: x0, x2: x0, y1: ys(tks.at(-1)), y2: ys(tks[0]), stroke: cv('axis'), 'stroke-width': 1 }, g);
    const base = tks.includes(0) ? 0 : tks[0]; // đường gốc: 0 nếu có trong thang, không thì đáy trục
    el('line', { x1: x0, x2: x1, y1: ys(base), y2: ys(base), stroke: cv('axis'), 'stroke-width': 1 }, g);
    for (const t of tks) {
      const y = ys(t);
      el('line', { x1: x0 - 4, x2: x0, y1: y, y2: y, stroke: cv('axis'), 'stroke-width': 1 }, g);
      txt(g, x0 - 7, y + 4, fmt(t), { 'text-anchor': 'end', 'font-size': 10.5 });
    }
  }

  // ------------------------------------------------------------ sparkline (KPI)
  function sparkline(host, values, { color = cv('s1'), hi = null } = {}) {
    host.innerHTML = '';
    const w = host.clientWidth || 120, h = host.clientHeight || 30;
    const s = el('svg', { width: w, height: h, viewBox: `0 0 ${w} ${h}` }, host);
    const vs = values.filter(v => v != null); if (vs.length < 2) return;
    const mn = Math.min(...vs), mx = Math.max(...vs), n = values.length;
    const X = i => 2 + i * (w - 4) / (n - 1), Y = v => h - 3 - (v - mn) / (mx - mn || 1) * (h - 6);
    if (hi) el('rect', { x: X(hi[0]) - 3, y: 0, width: X(hi[1]) - X(hi[0]) + 6, height: h, fill: cv('hl'), rx: 3 }, s);
    const pts = values.map((v, i) => v == null ? null : `${X(i)},${Y(v)}`).filter(Boolean);
    el('polyline', { points: pts.join(' '), fill: 'none', stroke: color, 'stroke-width': 1.75, 'stroke-linejoin': 'round' }, s);
    el('circle', { cx: X(n - 1), cy: Y(values[n - 1]), r: 2.6, fill: color }, s);
  }

  // ------------------------------------------------------------ đường / vùng theo thời gian (1 trục y)
  function lines(host, { labels, series, fmt, axis, band = null, onClick = null, ref = null, dots = null, yMin = null, yMax = null, labelW = 42, padL = 54, yTitle = null, xTitle = null }) {
    const [s, w, h] = svg(host, 110);
    const all = series.flatMap(x => x.values).filter(v => v != null);
    if (!all.length) return empty(host);
    const left = padL, right = series.length > 1 || ref ? 82 : 18, top = yTitle ? 24 : 12, bot = xTitle ? 38 : 26;
    axisTitles(s, { y: yTitle, x: xTitle }, { left, right, top, bot, w, h });
    let lo = yMin != null ? yMin : Math.min(0, ...all), hi = yMax != null ? yMax : niceMax(Math.max(...all));
    if (yMin != null && yMax == null) hi = Math.max(...all) + (Math.max(...all) - lo) * 0.15;
    const tks = ticks(lo, hi, h < 220 ? 3 : 4); lo = Math.min(lo, tks[0]); hi = Math.max(hi, tks.at(-1));
    const n = labels.length, X = i => left + (i + 0.5) * (w - left - right) / n, Y = v => top + (hi - v) / (hi - lo || 1) * (h - top - bot);
    const g = el('g', {}, s);
    if (band) el('rect', { x: X(band[0]) - (w - left - right) / n / 2, y: top, width: (band[1] - band[0] + 1) * (w - left - right) / n, height: h - top - bot, fill: cv('hl'), rx: 4 }, g);
    if (ref) for (const r of [].concat(ref)) { // vùng/ngưỡng tham chiếu (định dạng có điều kiện)
      if (r.from != null) el('rect', { x: left, width: w - left - right, y: Y(Math.min(hi, r.to)), height: Math.max(0, Y(Math.max(lo, r.from)) - Y(Math.min(hi, r.to))), fill: r.color, opacity: 0.1 }, g);
      else { el('line', { x1: left, x2: w - right, y1: Y(r.v), y2: Y(r.v), stroke: r.color || cv('ink2'), 'stroke-width': 1 }, g); txt(g, w - right + 4, Y(r.v) + 4, r.label, { 'font-size': 10 }); }
    }
    yAxis(g, left, w - right, Y, tks, axis || fmt);
    const step = Math.ceil(n / Math.max(2, Math.floor((w - left - right) / labelW)));
    labels.forEach((l, i) => { if ((i % step === 0 && n - 1 - i >= step * 0.75) || i === n - 1) txt(g, X(i), h - bot + 18, l, { 'text-anchor': 'middle' }); });
    const ends = [];
    for (const sr of series) {
      const pts = sr.values.map((v, i) => v == null ? null : [X(i), Y(v)]).filter(Boolean);
      el('polyline', { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: sr.color, 'stroke-width': 2, 'stroke-linejoin': 'miter' }, g);
      if (!dots) for (const p of pts) el('circle', { cx: p[0], cy: p[1], r: 3, fill: sr.color }, g);
      if (series.length > 1 && pts.length) ends.push({ x: pts.at(-1)[0], y: pts.at(-1)[1], name: sr.name });
    }
    // nhãn cuối đường: giãn cách tối thiểu 13px để không chồng nhau
    ends.sort((a, b) => a.y - b.y).forEach((e, i, a) => { if (i && e.y - a[i - 1].y < 13) e.y = a[i - 1].y + 13; txt(g, e.x + 8, e.y + 4, e.name, { fill: cv('ink'), 'font-weight': 600 }); });
    if (dots) series[0].values.forEach((v, i) => { if (v != null) { const c = dots(v, i); el('circle', { cx: X(i), cy: Y(v), r: c ? 4.5 : 3, fill: c || series[0].color, stroke: c ? cv('surface') : null, 'stroke-width': c ? 1.5 : null }, g); } });
    // lớp rê chuột: crosshair + tooltip
    const cross = el('line', { y1: top, y2: h - bot, stroke: cv('ink2'), 'stroke-width': 1, opacity: 0 }, g);
    const mk = series.map(sr => el('circle', { r: 4, fill: sr.color, stroke: cv('surface'), 'stroke-width': 2, opacity: 0 }, g));
    const ov = el('rect', { x: left, y: top, width: w - left - right, height: h - top - bot, fill: 'transparent' }, s);
    const idx = e => { const r = s.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, Math.floor((e.clientX - r.left - left) / ((w - left - right) / n)))); };
    ov.addEventListener('pointermove', e => {
      const i = idx(e); cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.setAttribute('opacity', 0.5);
      series.forEach((sr, j) => { const v = sr.values[i]; mk[j].setAttribute('opacity', v == null ? 0 : 1); if (v != null) { mk[j].setAttribute('cx', X(i)); mk[j].setAttribute('cy', Y(v)); } });
      tip(e, `<h4>${esc(labels[i])}</h4>` + series.map(sr => tipRow(sr.color, sr.name, fmt(sr.values[i]))).join(''));
    });
    ov.addEventListener('pointerleave', () => { tip(null); cross.setAttribute('opacity', 0); mk.forEach(m => m.setAttribute('opacity', 0)); });
    if (onClick) { ov.style.cursor = 'pointer'; ov.addEventListener('click', e => { tip(null); onClick(idx(e)); }); }
  }

  // ------------------------------------------------------------ cột phân kỳ (tăng trưởng ±)
  function diverging(host, { labels, values, fmt, onClick = null, sel = null, yTitle = null, xTitle = null }) {
    const [s, w, h] = svg(host, 110);
    const vs = values.filter(v => v != null); if (!vs.length) return empty(host);
    const m = Math.max(5, ...vs.map(Math.abs)) * 1.25, left = 40, top = yTitle ? 24 : 16, bot = xTitle ? 36 : 24;
    axisTitles(s, { y: yTitle, x: xTitle }, { left: 44, right: 8, top, bot, w, h });
    const n = labels.length, bw = (w - left - 8) / n, X = i => left + i * bw, Y = v => top + (m - v) / (2 * m) * (h - top - bot);
    yAxis(s, left, w - 8, Y, ticks(-m, m, 4).filter(t => Math.abs(t) <= m), v => signed(v, 0));
    values.forEach((v, i) => {
      txt(s, X(i) + bw / 2, h - bot + 17, labels[i], { 'text-anchor': 'middle' });
      if (v == null) return;
      const up = v >= 0, y0 = Y(0), y1 = Y(v), bh = Math.abs(y1 - y0), x = X(i) + bw / 6, ww = bw * 2 / 3;
      const d = up ? rRect(x, y1, ww, bh, 1) : rRect(x, -y1, ww, bh, 1);
      const p = el('path', { d, fill: up ? cv('pos') : cv('neg'), transform: up ? null : 'scale(1,-1)', opacity: sel != null && sel !== i ? 0.35 : 1 }, s);
      if (bw > 30) txt(s, X(i) + bw / 2, up ? y1 - 4 : y1 + 12, Math.round(v) === 0 ? '±0' : (up ? '▲' : '▼') + nf(Math.abs(v), 0), { 'text-anchor': 'middle', 'font-size': 10, fill: cv('ink') });
      hover(p, () => `<h4>${esc(labels[i])}</h4>${tipRow(up ? cv('pos') : cv('neg'), 'So tháng trước', fmt(v))}`, onClick && (() => onClick(i)));
    });
  }

  // ------------------------------------------------------------ thanh ngang xếp hạng (có cột trạng thái)
  function hbars(host, { items, fmt, color = cv('s1'), onClick = null, sel = null, status = null }) {
    const [s, w, h] = svg(host, 90);
    if (!items.length) return empty(host);
    const lw = Math.min(170, w * 0.38), right = 74 + (status ? 22 : 0), rh = Math.min(30, (h - 6) / items.length);
    const mx = Math.max(...items.map(i => i.value || 0)) || 1;
    items.forEach((it, i) => {
      const y = 3 + i * rh, bw = Math.max(1, (it.value || 0) / mx * (w - lw - right)), on = sel == null || sel === it.id;
      const g = el('g', { opacity: on ? 1 : 0.4 }, s);
      const maxC = Math.floor((lw - 12) / 6.3), lab = it.label.length > maxC ? it.label.slice(0, maxC - 1) + '…' : it.label;
      txt(g, lw - 8, y + rh / 2 + 4, lab, { 'text-anchor': 'end', fill: cv('ink'), 'font-size': 11.5 });
      el('path', { d: rRectH(lw, y + rh / 6, bw, rh * 2 / 3, 2), fill: it.color || color }, g);
      txt(g, lw + bw + 6, y + rh / 2 + 4, fmt(it.value), { fill: cv('ink'), 'font-size': 11, 'font-weight': 600 });
      if (status && it.status) { const fo = el('foreignObject', { x: w - 22, y: y + rh / 2 - 9, width: 18, height: 18 }, g); fo.innerHTML = status(it.status); }
      const hit = el('rect', { x: 0, y, width: w, height: rh, fill: 'transparent' }, g);
      hover(hit, () => `<h4>${esc(it.label)}</h4>${tipRow(it.color || color, it.name || 'Giá trị', fmt(it.value))}${it.extra || ''}`, onClick && (() => onClick(it)));
    });
  }

  // ------------------------------------------------------------ bong bóng: ma trận NCC (log x)
  function scatter(host, { points, xFmt, yFmt, xRef, yRef, onClick, sel = null, quad = [], legend = [], yTitle = null, xTitle = null }) {
    const [s, w, h] = svg(host, 200);
    if (!points.length) return empty(host);
    const left = 48, right = 14, top = yTitle ? 40 : 28, bot = xTitle ? 42 : 30;
    axisTitles(s, { y: yTitle, x: xTitle }, { left: 44, right, top, bot, w, h });
    const xs = points.map(p => Math.log10(p.x)), ys = points.map(p => p.y);
    let x0 = Math.floor(Math.min(...xs)), x1 = Math.ceil(Math.max(...xs)); if (x1 === x0) { x0 -= 1; x1 += 1; }
    let y0 = Math.min(0, ...ys), y1 = Math.max(...ys); const pad = Math.max((y1 - y0) * 0.08, y1 - y0 < 1e-9 ? 5 : 0); y0 -= pad; y1 += pad;
    let tks = ticks(y0, y1, 4); if (!tks.length) tks = [y0, y1]; y0 = Math.min(y0, tks[0]); y1 = Math.max(y1, tks.at(-1));
    const X = v => left + (Math.log10(v) - x0) / (x1 - x0 || 1) * (w - left - right), Y = v => top + (y1 - v) / (y1 - y0) * (h - top - bot);
    yAxis(s, left, w - right, Y, tks, yFmt);
    for (let e = x0; e <= x1; e++) { el('line', { x1: X(10 ** e), x2: X(10 ** e), y1: h - bot, y2: h - bot + 4, stroke: cv('axis') }, s); txt(s, X(10 ** e), h - bot + 18, xFmt(10 ** e), { 'text-anchor': 'middle' }); }
    // đường chia góc phần tư + nhãn góc
    if (xRef) el('line', { x1: X(xRef), x2: X(xRef), y1: top, y2: h - bot, stroke: cv('ink2'), opacity: 0.45 }, s);
    if (yRef != null) el('line', { x1: left, x2: w - right, y1: Y(yRef), y2: Y(yRef), stroke: cv('ink2'), opacity: 0.45 }, s);
    const qpos = [[w - right - 6, top + 14, 'end'], [left + 6, top + 14, 'start'], [left + 6, h - bot - 6, 'start'], [w - right - 6, h - bot - 6, 'end']];
    quad.forEach((q, i) => q && txt(s, qpos[i][0], qpos[i][1], q, { 'text-anchor': qpos[i][2], 'font-weight': 600, fill: cv('ink2'), 'font-size': 11 }));
    const sorted = [...points].sort((a, b) => b.r - a.r);
    for (const p of sorted) {
      const c = el('circle', { cx: X(p.x), cy: Y(p.y), r: p.r, fill: p.color, 'fill-opacity': sel == null || sel === p.id ? 0.85 : 0.15, stroke: cv('surface'), 'stroke-width': 1.5 }, s);
      if (p.ring) { c.setAttribute('stroke', cv('hi')); c.setAttribute('stroke-width', 3); }
      if (sel === p.id) { c.setAttribute('stroke', cv('ink')); c.setAttribute('stroke-width', 2); }
      hover(c, () => `<h4>${esc(p.label)}</h4>${p.tip}`, onClick && (() => onClick(p)));
    }
    // Nhãn: thử 8 vị trí quanh bong bóng, chọn vị trí đè ít nhất lên bong bóng khác và nhãn đã đặt; có viền nền để luôn đọc được
    const placed = [], circ = points.map(p => [X(p.x), Y(p.y), p.r]);
    const hitR = (bx, by, bw2, bh2, c) => { const dx = Math.max(Math.abs(c[0] - bx) - bw2, 0), dy = Math.max(Math.abs(c[1] - by) - bh2, 0); return dx * dx + dy * dy < c[2] * c[2] ? Math.min(c[2], 20) : 0; };
    const lg = el('g', { 'pointer-events': 'none' }, s);
    for (const p of points.filter(p => p.lab).sort((a, b) => (b.ring ? 1e6 : 0) + b.r - (a.ring ? 1e6 : 0) - a.r)) {
      const cx = X(p.x), cy = Y(p.y), wd = p.lab.length * 6.2, hh = 13, rr = p.r + 3;
      const cand = [[0, -rr - 4], [0, rr + 12], [rr + wd / 2 + 2, 4], [-rr - wd / 2 - 2, 4], [rr * 0.8 + wd / 2, -rr * 0.8], [-rr * 0.8 - wd / 2, -rr * 0.8], [0, -rr - 18], [0, rr + 26]];
      let best = null;
      for (const [dx, dy] of cand) {
        const lx = Math.max(left + wd / 2, Math.min(w - right - wd / 2, cx + dx)), ly = Math.max(top + 10, Math.min(h - bot - 2, cy + dy)), by = ly - 4;
        let cost = 0;
        circ.forEach(c => { if (c[0] !== cx || c[1] !== cy) cost += hitR(lx, by, wd / 2, hh / 2, c); });
        placed.forEach(q => { if (Math.abs(q[0] - lx) < (wd + q[2]) / 2 + 2 && Math.abs(q[1] - ly) < hh) cost += 100; });
        cost += Math.hypot(dx, dy) * 0.05;
        if (!best || cost < best.cost) best = { lx, ly, cost, far: Math.hypot(dx, dy) > rr + 16 };
      }
      placed.push([best.lx, best.ly, wd]);
      if (best.far) el('line', { x1: cx, y1: cy, x2: best.lx, y2: best.ly + (best.ly > cy ? -10 : 2), stroke: cv('ink2'), 'stroke-width': 0.8, opacity: 0.7 }, lg);
      txt(lg, best.lx, best.ly, p.lab, { 'text-anchor': 'middle', fill: p.ring ? cv('hiInk') : cv('ink'), 'font-size': 10.5, 'font-weight': 600, 'paint-order': 'stroke', stroke: cv('surface'), 'stroke-width': 3.5, 'stroke-linejoin': 'round' });
    }
    if (legend.length) { let lx = left; for (const [c, l] of legend) { if (c === 'ring') el('circle', { cx: lx + 5, cy: 10, r: 4.5, fill: 'none', stroke: cv('hi'), 'stroke-width': 2.5 }, s); else el('circle', { cx: lx + 5, cy: 10, r: 5, fill: c }, s); txt(s, lx + 14, 14, l, { fill: cv('ink') }); lx += 26 + l.length * 6.2; } }
  }

  // ------------------------------------------------------------ thanh 100% xếp chồng (thay pie/donut, tr.32)
  function stack100(host, { items, fmt, onClick = null, sel = null }) {
    const [s, w, h] = svg(host, 70);
    const tot = items.reduce((a, b) => a + Math.max(0, b.value), 0); if (!tot) return empty(host);
    const bh = Math.min(30, h * 0.36), y = Math.max(22, (h - bh) / 2 - 4);
    let x = 0;
    items.forEach(it => {
      const ww = Math.max(0, it.value) / tot * w, p = it.value / tot * 100;
      const g = el('g', { opacity: sel == null || sel === it.id ? 1 : 0.3 }, s);
      el('rect', { x: x + (x ? 1 : 0), y, width: Math.max(0, ww - (x ? 1 : 0)), height: bh, fill: it.color }, g);
      if (ww > 34) txt(g, x + 6, y + bh / 2 + 4, pct(p, 0), { fill: it.ink || '#fff', 'font-weight': 700, 'font-size': 12, 'pointer-events': 'none' });
      if (ww > it.label.length * 6.4 + 4) txt(g, x + (x ? 4 : 0), y - 7, it.label, { fill: cv('ink'), 'font-size': 11.5, 'font-weight': 600 });
      const hit = el('rect', { x, y: 0, width: ww, height: h, fill: 'transparent' }, g);
      hover(hit, () => `<h4>${esc(it.label)}</h4>${tipRow(it.color, 'Giá trị', fmt(it.value))}${tipRow(it.color, 'Tỷ trọng', pct(p))}`, onClick && (() => onClick(it)));
      x += ww;
    });
  }

  // ------------------------------------------------------------ bullet chart (KPI chiến lược, tr.7)
  /** bands: [[đến, mức xám 0..2]] tăng dần; value: thanh chính; marks: [[giá trị, nhãn]] vạch ngưỡng. */
  function bullet(host, { value, max, bands, marks = [], color = cv('ordInk') }) {
    host.innerHTML = '';
    const w = host.clientWidth || 140, h = host.clientHeight || 28;
    const s = el('svg', { width: w, height: h, viewBox: `0 0 ${w} ${h}` }, host);
    if (value == null) return;
    const X = v => Math.max(0, Math.min(1, v / max)) * (w - 2) + 1, bh = Math.min(14, h - 12), shades = ['#c9d1d8', '#dde3e8', '#eef1f4'];
    let a = 0;
    for (const [to, k] of bands) { el('rect', { x: X(a), y: 0, width: Math.max(0, X(to) - X(a)), height: bh, fill: shades[k] }, s); a = to; }
    el('rect', { x: X(0), y: bh * 0.3, width: Math.max(1, X(value) - X(0)), height: bh * 0.4, fill: color }, s);
    // nhãn ngưỡng: hai vạch gần nhau thì đẩy nhãn ra hai phía để không chồng chữ
    let prev = null;
    for (const [v, l] of marks) {
      el('line', { x1: X(v), x2: X(v), y1: -1, y2: bh + 1, stroke: cv('ink'), 'stroke-width': 1.5 }, s);
      const close = prev && X(v) - X(prev.v) < (prev.l.length + l.length) * 3.2 + 6;
      if (close) { prev.t.setAttribute('text-anchor', 'end'); prev.t.setAttribute('x', X(prev.v) - 2); }
      const t = txt(s, close ? X(v) + 2 : X(v), h - 1, l, { 'text-anchor': close ? 'start' : 'middle', 'font-size': 9.5 });
      prev = { v, l, t };
    }
  }

  // ------------------------------------------------------------ histogram + mốc P50/P90
  function histogram(host, { bins, color = cv('s2'), marks = [], fmtX = v => v, onClick = null, yTitle = null, xTitle = null }) {
    const [s, w, h] = svg(host, 140);
    if (!bins.length) return empty(host);
    const left = 44, right = 10, top = 22, bot = xTitle ? 36 : 24, mx = niceMax(Math.max(...bins.map(b => b.n)));
    axisTitles(s, { y: yTitle, x: xTitle }, { left: 48, right, top: 18, bot, w, h });
    const n = bins.length, bw = (w - left - right) / n, X = i => left + i * bw, Y = v => top + (mx - v) / mx * (h - top - bot);
    yAxis(s, left, w - right, Y, ticks(0, mx, 3), v => nf(v));
    bins.forEach((b, i) => {
      const p = el('rect', { x: X(i), y: Y(b.n), width: Math.max(1, bw + 0.3), height: Y(0) - Y(b.n), fill: color }, s);
      hover(p, `<h4>${fmtX(b.x)} ngày</h4>${tipRow(color, 'Số PO', nf(b.n))}`, onClick && (() => onClick(b)));
      if (i % Math.ceil(n / 12) === 0) txt(s, X(i) + bw / 2, h - bot + 16, fmtX(b.x), { 'text-anchor': 'middle' });
    });
    for (const m of marks) {
      const x = X(m.i) + bw / 2;
      el('line', { x1: x, x2: x, y1: top - 6, y2: h - bot, stroke: cv('ink'), 'stroke-width': 1.25 }, s);
      txt(s, x + 4, top - 8, m.label, { fill: cv('ink'), 'font-weight': 600, 'font-size': 10.5 });
    }
  }

  // ------------------------------------------------------------ chu trình đơn mua (thanh quy trình)
  function pipeline(host, { stages, total }) {
    const [s, w, h] = svg(host, 110);
    const sum = stages.reduce((a, b) => a + b.value, 0); if (!sum) return empty(host);
    const left = 8, right = 8, y = h * 0.42, bh = Math.min(38, h * 0.28), ramp = ['ord1', 'ord2', 'ord3', 'ord4'].map(cv);
    let x = left; const W = w - left - right;
    stages.forEach((st, i) => {
      const ww = st.value / sum * W;
      const p = el('rect', { x: x + 1, y, width: Math.max(1, ww - 2), height: bh, fill: ramp[i] }, s);
      hover(p, `<h4>${esc(st.label)}</h4>${tipRow(ramp[i], 'TB', nf(st.value, 1) + ' ngày')}`);
      const big = ww > 64;
      txt(s, x + ww / 2, y + bh / 2 + 5, nf(st.value, 1) + (big ? ' ngày' : ''), { 'text-anchor': 'middle', fill: i < 2 ? cv('ordInk') : '#fff', 'font-weight': 700, 'font-size': 12.5, 'pointer-events': 'none' });
      if (ww > st.short.length * 6.4 + 6) txt(s, x + ww / 2, y + bh + 18, st.short, { 'text-anchor': 'middle', fill: cv('ink'), 'font-size': 11 });
      el('circle', { cx: x + 1, cy: y - 12, r: 5, fill: cv('surface'), stroke: cv('ink2'), 'stroke-width': 1.5 }, s);
      if (i === 0 || ww > st.from.length * 6 + 8 && stages[i - 1].value / sum * W > st.from.length * 3.2 + 4) txt(s, Math.max(x + 1, left + 2), y - 22, st.from, { 'text-anchor': i ? 'middle' : 'start', 'font-size': 10.5 });
      x += ww;
    });
    el('circle', { cx: x - 1, cy: y - 12, r: 5, fill: cv('ink2') }, s);
    txt(s, x - 1, y - 22, 'Thanh toán', { 'text-anchor': 'end', 'font-size': 10.5 });
    el('line', { x1: left, x2: x, y1: y - 12, y2: y - 12, stroke: cv('ink2'), opacity: 0.35 }, s);
    if (total) txt(s, w - right, h - 4, total, { 'text-anchor': 'end', fill: cv('ink'), 'font-weight': 600 });
  }

  // ------------------------------------------------------------ waterfall cân đối tồn
  function waterfall(host, { steps, fmt, axis, yTitle = null, maxBar = null }) {
    const [s, w, h] = svg(host, 140);
    const left = 54, right = 8, top = yTitle ? 26 : 18, bot = 26;
    axisTitles(s, { y: yTitle }, { left, right, top, bot, w, h });
    let run = 0; const bars = steps.map(st => { const a = st.total ? 0 : run, b = st.total ? st.value : run + st.value; run = st.total ? st.value : b; return { ...st, a, b }; });
    const mx = niceMax(Math.max(...bars.map(b => Math.max(b.a, b.b))));
    const n = bars.length, bw = Math.min((w - left - right) / n, maxBar ? maxBar * 1.5 : Infinity), x0 = left + ((w - left - right) - n * bw) / 2, X = i => x0 + i * bw, Y = v => top + (mx - v) / mx * (h - top - bot);
    yAxis(s, left, w - right, Y, ticks(0, mx, 3), axis || fmt);
    bars.forEach((b, i) => {
      const c = b.total ? cv('abcA') : b.value >= 0 ? cv('seq3') : cv('neg'), y = Y(Math.max(b.a, b.b)), hh = Math.max(1.5, Math.abs(Y(b.a) - Y(b.b)));
      const p = el('rect', { x: X(i) + bw / 6, y, width: bw * 2 / 3, height: hh, fill: c }, s);
      hover(p, `<h4>${esc(b.label)}</h4>${tipRow(c, 'Số chai', (b.total ? '' : b.value >= 0 ? '+' : '') + fmt(b.value))}`);
      txt(s, X(i) + bw / 2, y - 5, (b.total ? '' : Math.abs(b.value) < 0.5 ? '±' : b.value >= 0 ? '+' : '−') + fmt(Math.abs(b.value)), { 'text-anchor': 'middle', fill: cv('ink'), 'font-weight': 600, 'font-size': 10.5 });
      txt(s, X(i) + bw / 2, h - 8, b.label, { 'text-anchor': 'middle' });
      if (i < n - 1) el('line', { x1: X(i) + bw * 5 / 6, x2: X(i + 1) + bw / 6, y1: Y(b.b), y2: Y(b.b), stroke: cv('ink2'), opacity: 0.5 }, s);
    });
  }

  // ------------------------------------------------------------ bản đồ lục giác (tile map) 80 cửa hàng
  function hexmap(host, { cells, color, fmt, onClick, sel = null, legend }) {
    const [s, w, h] = svg(host, 220);
    if (!cells.length) return empty(host);
    // xoắn ốc axial từ tâm: cửa hàng lớn nhất ở tâm
    const dirs = [[1, 0], [1, -1], [0, -1], [-1, 0], [-1, 1], [0, 1]], coords = [[0, 0]];
    for (let k = 1; coords.length < cells.length; k++) { let q = -k, r = k; for (const [dq, dr] of dirs) for (let j = 0; j < k; j++) { coords.push([q, r]); q += dq; r += dr; } }
    // xoay cho bố cục bầu dục (ngang) — vừa khung 16:9 lẫn điện thoại
    const pts = coords.slice(0, cells.length).map(([q, r]) => [Math.sqrt(3) * (q + r / 2), 1.5 * r]);
    const minX = Math.min(...pts.map(p => p[0])), maxX = Math.max(...pts.map(p => p[0])), minY = Math.min(...pts.map(p => p[1])), maxY = Math.max(...pts.map(p => p[1]));
    const legH = 30, size = Math.min((w - 16) / (maxX - minX + 2), (h - legH - 16) / (maxY - minY + 2.2));
    const ox = w / 2 - (minX + maxX) / 2 * size, oy = (h - legH) / 2 - (minY + maxY) / 2 * size + 4;
    const hexPath = (cx, cy, r) => Array.from({ length: 6 }, (_, i) => { const a = Math.PI / 180 * (60 * i - 30); return `${cx + r * Math.cos(a)},${cy + r * Math.sin(a)}`; }).join(' ');
    cells.forEach((c, i) => {
      const [px, py] = pts[i], cx = ox + px * size, cy = oy + py * size, col = color(c.value);
      const g = el('g', { opacity: sel == null || sel === c.id ? 1 : 0.35 }, s);
      el('polygon', { points: hexPath(cx, cy, size * 0.96), fill: col.fill, stroke: sel === c.id ? cv('ink') : cv('surface'), 'stroke-width': sel === c.id ? 2.5 : 1.5 }, g);
      if (size > 17) txt(g, cx, cy + 4, c.short, { 'text-anchor': 'middle', fill: col.ink, 'font-size': Math.min(11, size * 0.42), 'font-weight': 600, 'pointer-events': 'none' });
      hover(g, () => `<h4>${esc(c.label)}</h4>${c.tip}`, onClick && (() => onClick(c)));
    });
    if (legend) { // thang màu tuần tự 5 bậc
      const lw = Math.min(260, w - 20), lx = (w - lw) / 2, ly = h - 20;
      legend.steps.forEach((st, i) => { el('rect', { x: lx + i * lw / legend.steps.length, y: ly - 8, width: lw / legend.steps.length - 2, height: 8, fill: st }, s); });
      txt(s, lx, ly + 12, legend.lo, { 'font-size': 10 }); txt(s, lx + lw, ly + 12, legend.hi, { 'text-anchor': 'end', 'font-size': 10 });
    }
  }

  // ------------------------------------------------------------ treemap (squarified)
  function treemap(host, { items, fmt, color = cv('s1'), onClick = null, sel = null }) {
    const [s, w, h] = svg(host, 140);
    const data = items.filter(i => i.value > 0).sort((a, b) => b.value - a.value); if (!data.length) return empty(host);
    const tot = data.reduce((a, b) => a + b.value, 0), rects = [];
    (function squarify(list, x, y, ww, hh) {
      if (!list.length) return;
      if (list.length === 1) { rects.push({ ...list[0], x, y, w: ww, h: hh }); return; }
      const sum = list.reduce((a, b) => a + b.value, 0), short = Math.min(ww, hh);
      let row = [], best = Infinity, i = 0;
      for (; i < list.length; i++) {
        const r2 = [...row, list[i]], rs = r2.reduce((a, b) => a + b.value, 0), side = rs / sum * (ww * hh) / short;
        const worst = Math.max(...r2.map(it => { const l = it.value / rs * short; return Math.max(side / l, l / side); }));
        if (worst > best) break; best = worst; row = r2;
      }
      const rs = row.reduce((a, b) => a + b.value, 0), frac = rs / sum;
      let off = 0;
      for (const it of row) {
        const l = it.value / rs * short;
        if (ww >= hh) rects.push({ ...it, x, y: y + off, w: ww * frac, h: l }); else rects.push({ ...it, x: x + off, y, w: l, h: hh * frac });
        off += l;
      }
      if (ww >= hh) squarify(list.slice(row.length), x + ww * frac, y, ww * (1 - frac), hh); else squarify(list.slice(row.length), x, y + hh * frac, ww, hh * (1 - frac));
    })(data, 0, 0, w, h);
    for (const r of rects) {
      const g = el('g', { opacity: sel == null || sel === r.id ? 1 : 0.35 }, s);
      el('rect', { x: r.x + 1, y: r.y + 1, width: Math.max(0, r.w - 2), height: Math.max(0, r.h - 2), fill: r.color || color }, g);
      if (r.w > 56 && r.h > 30) {
        const tc = r.ink || (r.color ? cv('ink') : '#fff');
        txt(g, r.x + 7, r.y + 17, r.label.length * 6.6 > r.w - 10 ? r.label.slice(0, Math.max(3, Math.floor((r.w - 14) / 6.6))) + '…' : r.label, { fill: tc, 'font-weight': 600, 'font-size': 11.5, 'pointer-events': 'none' });
        if (r.h > 44) txt(g, r.x + 7, r.y + 32, pct(r.value / tot * 100), { fill: tc, 'font-size': 10.5, opacity: 0.9, 'pointer-events': 'none' });
      }
      hover(g, `<h4>${esc(r.label)}</h4>${tipRow(r.color || color, 'Giá trị', fmt(r.value))}${tipRow(r.color || color, 'Tỷ trọng', pct(r.value / tot * 100))}${r.extra || ''}`, onClick && (() => onClick(r)));
    }
  }

  // ------------------------------------------------------------ cột nhóm (biểu đồ của pivot)
  function grouped(host, { cats, series, fmt, axis, yTitle = null }) {
    const [s, w, h] = svg(host, 160);
    const all = series.flatMap(x => x.values).filter(v => v != null); if (!all.length) return empty(host);
    const lo = Math.min(0, ...all), hi = niceMax(Math.max(0, ...all)), left = 54, right = 8, top = series.length > 1 || yTitle ? 30 : 10, bot = 26;
    if (yTitle) txt(s, w - right, 13, yTitle, { 'text-anchor': 'end', 'font-size': 10.5, 'font-weight': 600, fill: cv('ink2') });
    const tks = ticks(lo, hi, 4), n = cats.length, gw = (w - left - right) / n, bw = Math.min(28, gw * 2 / 3 / series.length);
    const Y = v => top + (hi - v) / (hi - Math.min(lo, tks[0]) || 1) * (h - top - bot);
    yAxis(s, left, w - right, Y, tks, axis || fmt);
    cats.forEach((c, i) => {
      const x0 = left + i * gw + (gw - bw * series.length) / 2;
      series.forEach((sr, j) => {
        const v = sr.values[i]; if (v == null) return;
        const y = Y(Math.max(0, v)), hh = Math.abs(Y(0) - Y(v));
        const p = el('rect', { x: x0 + j * bw + (series.length > 1 ? 0.5 : 0), y: v >= 0 ? y : Y(0), width: Math.max(1, bw - (series.length > 1 ? 1 : 0)), height: hh, fill: sr.color }, s);
        hover(p, `<h4>${esc(c)}</h4>${tipRow(sr.color, sr.name, fmt(v))}`);
      });
      if (i % Math.ceil(n / Math.max(2, Math.floor((w - left) / 60))) === 0) txt(s, left + i * gw + gw / 2, h - 8, c.length > 14 ? c.slice(0, 12) + '…' : c, { 'text-anchor': 'middle' });
    });
    if (series.length > 1) { let lx = left; for (const sr of series) { el('rect', { x: lx, y: 4, width: 10, height: 10, fill: sr.color }, s); txt(s, lx + 14, 13, sr.name, { fill: cv('ink') }); lx += 30 + sr.name.length * 6.4; } }
  }


  // ------------------------------------------------------------ mô hình dự trữ: trục x liên tục, vạch dọc, nhãn cuối đường
  function xAxis(g, X, x0v, x1v, y, fmt, w) {
    const tk = ticks(x0v, x1v, Math.max(2, Math.min(6, Math.floor(w / 90))));
    for (const t of tk) { if (t < x0v - 1e-9) continue; el('line', { x1: X(t), x2: X(t), y1: y, y2: y + 4, stroke: cv('axis') }, g); txt(g, X(t), y + 16, fmt(t), { 'text-anchor': 'middle' }); }
  }
  // nhãn HTML (công thức MathML) đặt trong SVG qua foreignObject
  function hlabel(g, x, y, html, { anchor = 'start', fx = null, color = null } = {}) {
    const W = 170, fo = el('foreignObject', { x: anchor === 'middle' ? x - W / 2 : x, y: y - 13, width: W, height: 28, class: 'flab' }, g);
    fo.innerHTML = `<div class="flab-${anchor}"><span${fx ? ` data-fx="${fx}"` : ''}${color ? ` style="color:${color}"` : ''}>${html}</span></div>`;
    return fo;
  }
  function endLabels(g, ends, gap = 26) {
    ends.sort((a, b) => a.y - b.y).forEach((e, i, a) => { if (i && e.y - a[i - 1].y < gap) e.y = a[i - 1].y + gap; e.html ? hlabel(g, e.x + 6, e.y, e.html, { fx: e.fx }) : txt(g, e.x + 8, e.y + 4, e.name, { fill: cv('ink'), 'font-weight': 600 }); });
  }
  function vmark(g, x, top, bot, color, html, fx) {
    el('line', { x1: x, x2: x, y1: top, y2: bot, stroke: color, 'stroke-width': 1.5 }, g);
    hlabel(g, x, top - 8, html, { anchor: 'middle', fx, color });
  }
  // Đồ thị chi phí F(q): các thành phần theo lượng đặt q (trục x tuyến tính)
  function costCurve(host, { lo, hi, comps, marks = [], fmtX, fmtY, tipAt, yTitle = null, xTitle = null }) {
    const [s, w, h] = svg(host, 160);
    const left = 62, right = 100, top = 28, bot = xTitle ? 40 : 30, N = 120;
    axisTitles(s, { y: yTitle, x: xTitle }, { left: 44, right, top: 18, bot, w, h });
    const xs = Array.from({ length: N }, (_, i) => lo + (hi - lo) * i / (N - 1));
    const vals = comps.map(c => xs.map(c.f)), ymax = niceMax(Math.max(...vals.flat()));
    const tks = ticks(0, ymax, h < 220 ? 3 : 4), Y = v => top + (1 - v / tks.at(-1)) * (h - top - bot), X = q => left + (q - lo) / (hi - lo) * (w - left - right);
    const g = el('g', {}, s);
    yAxis(g, left, w - right, Y, tks, fmtY); xAxis(g, X, lo, hi, h - bot, fmtX, w - left - right);
    const ends = [];
    comps.forEach((c, j) => {
      el('polyline', { points: xs.map((q, i) => `${X(q)},${Y(vals[j][i])}`).join(' '), fill: 'none', stroke: c.color, 'stroke-width': c.bold ? 2.5 : 2 }, g);
      ends.push({ x: X(hi), y: Y(vals[j].at(-1)), name: c.name, html: c.html, fx: c.fx });
    });
    endLabels(g, ends);
    for (const m of marks) if (m.x >= lo && m.x <= hi) { vmark(g, X(m.x), top, h - bot, m.color, m.html, m.fx); if (m.y != null) el('circle', { cx: X(m.x), cy: Y(m.y), r: 4.5, fill: m.color, stroke: cv('surface'), 'stroke-width': 1.5 }, g); }
    const cross = el('line', { y1: top, y2: h - bot, stroke: cv('ink2'), opacity: 0 }, g);
    const ov = el('rect', { x: left, y: top, width: w - left - right, height: h - top - bot, fill: 'transparent' }, s);
    ov.addEventListener('pointermove', e => { const r = s.getBoundingClientRect(), x = Math.max(left, Math.min(w - right, e.clientX - r.left)), q = lo + (x - left) / (w - left - right) * (hi - lo); cross.setAttribute('x1', x); cross.setAttribute('x2', x); cross.setAttribute('opacity', 0.5); tip(e, tipAt(q)); });
    ov.addEventListener('pointerleave', () => { tip(null); cross.setAttribute('opacity', 0); });
    for (const n of s.querySelectorAll('foreignObject')) s.appendChild(n); // nhãn công thức nằm trên lớp rê chuột
  }
  // Đồ thị mức dự trữ theo thời gian (răng cưa): tiêu thụ đều, bổ sung tức thời, có dự trữ bảo hiểm
  function sawtooth(host, { q, ss, B, t, T0, fmtY, fmtT, labels, yTitle = null, xTitle = null }) {
    const [s, w, h] = svg(host, 160);
    const left = 62, right = 100, top = 34, bot = xTitle ? 40 : 30;
    axisTitles(s, { y: yTitle, x: xTitle }, { left: 44, right, top: 14, bot, w, h });
    const k = Math.max(1, Math.ceil(T0 / t - 1e-9)), tArr = k * t, tOrd = tArr - T0;
    const span = Math.max(3 * t, tArr + t), d = q / t;
    const tks = ticks(0, niceMax(ss + q), h < 220 ? 3 : 4), Y = v => top + (1 - v / tks.at(-1)) * (h - top - bot), X = x => left + x / span * (w - left - right);
    const g = el('g', {}, s);
    yAxis(g, left, w - right, Y, tks, fmtY); xAxis(g, X, 0, span, h - bot, fmtT, w - left - right);
    const pts = []; for (let c = 0; c * t < span; c++) { pts.push([c * t, ss + q]); const e = Math.min(span, (c + 1) * t); pts.push([e, ss + q - d * (e - c * t)]); }
    el('polyline', { points: pts.map(([x, y]) => `${X(x)},${Y(y)}`).join(' '), fill: 'none', stroke: cv('s1'), 'stroke-width': 2, 'stroke-linejoin': 'miter' }, g);
    const hl = (v, color, html, fx) => { el('line', { x1: left, x2: w - right, y1: Y(v), y2: Y(v), stroke: color, 'stroke-width': 1.2 }, g); return { x: w - right, y: Y(v), html, fx }; };
    const ends = [hl(B, cv('hi'), labels.B, 'B')]; if (ss > 0) ends.push(hl(ss, cv('ink2'), labels.ss, 'bh'));
    endLabels(g, ends);
    // một lần đặt hàng: đặt khi mức dự trữ chạm B, hàng về sau T₀
    const yb = h - bot - 12;
    el('circle', { cx: X(tOrd), cy: Y(B), r: 4.5, fill: cv('hi'), stroke: cv('surface'), 'stroke-width': 1.5 }, g);
    el('line', { x1: X(tOrd), x2: X(tOrd), y1: Y(B), y2: yb, stroke: cv('hi'), 'stroke-width': 1 }, g);
    el('line', { x1: X(tArr), x2: X(tArr), y1: Y(ss + q), y2: yb, stroke: cv('good'), 'stroke-width': 1 }, g);
    el('line', { x1: X(tOrd), x2: X(tArr), y1: yb, y2: yb, stroke: cv('ink'), 'stroke-width': 1.2 }, g);
    hlabel(g, (X(tOrd) + X(tArr)) / 2, yb - 11, labels.T0, { anchor: 'middle', fx: 'T0' });
    el('circle', { cx: X(tArr), cy: Y(ss + q), r: 4.5, fill: cv('good'), stroke: cv('surface'), 'stroke-width': 1.5 }, g);
    el('line', { x1: X(0), x2: X(t), y1: top - 4, y2: top - 4, stroke: cv('ink2') }, g);
    hlabel(g, X(t / 2), top - 16, labels.t, { anchor: 'middle', fx: 'to' });
    const cross = el('line', { y1: top, y2: h - bot, stroke: cv('ink2'), opacity: 0 }, g);
    const ov = el('rect', { x: left, y: top, width: w - left - right, height: h - top - bot - 18, fill: 'transparent' }, s);
    ov.addEventListener('pointermove', e => { const r = s.getBoundingClientRect(), x = Math.max(left, Math.min(w - right, e.clientX - r.left)), tm = (x - left) / (w - left - right) * span, lv = ss + q - d * (tm % t); cross.setAttribute('x1', x); cross.setAttribute('x2', x); cross.setAttribute('opacity', 0.5); tip(e, `<h4>${esc(fmtT(tm))}</h4>${tipRow(cv('s1'), 'Mức dự trữ', fmtY(lv))}`); });
    ov.addEventListener('pointerleave', () => { tip(null); cross.setAttribute('opacity', 0); });
    for (const n of s.querySelectorAll('foreignObject')) s.appendChild(n);
  }

  // ------------------------------------------------------------ chuỗi thời gian nhiều lớp: thực tế, xu hướng, MA, dự báo, khoảng 95%, điểm nhấn
  /** layers: [{ kind: 'line', name, color, values, width, dots }] hoặc [{ kind: 'range', name, color, lo, hi }].
   *  marks: [{ i, v, color, label }] (đỉnh, đáy, bất thường); connectAt: chỉ số kỳ dự báo đầu tiên; band: [i0, i1] kỳ đang chọn.
   *  Theo tài liệu: chỉ nét liền, không làm mượt, pointer đặc (tr.30); dải khoảng dự báo tô màu đặc nhạt, không trong suốt (tr.38). */
  function tsChart(host, { labels, layers, marks = [], markLegend = [], connectAt = null, band = null, fmt, axis, yTitle = null, xTitle = null, tipAt, onClick = null, onMark = null, labelW = 46 }) {
    const [s, w, h] = svg(host, 140);
    const vals = layers.flatMap(L => L.kind === 'range' ? [...L.lo, ...L.hi] : [...L.values]).filter(v => v != null && isFinite(v));
    if (!vals.length) return empty(host);
    const n = labels.length, left = 60, right = 20, bot = xTitle ? 38 : 26;
    let top = 22 + (yTitle ? 16 : 0);
    const hi0 = niceMax(Math.max(...vals)), lo0 = Math.min(0, ...vals), tks = ticks(lo0, hi0, h < 220 ? 3 : 4);
    const lo = Math.min(lo0, tks[0]), hi = Math.max(hi0, tks.at(-1)), PW = w - left - right;
    const X = i => left + (i + 0.5) * PW / n, Y = v => top + (hi - v) / (hi - lo || 1) * (h - top - bot);
    const g = el('g', {}, s);
    // chú giải (không viền, tr.19) ở hàng trên cùng; tên trục y ngay dưới
    const start = w < 520 ? 2 : left;
    let lx = start, ly = 0;
    const legItem = (draw, name) => {
      const item = el('g', {}, s);
      const t = txt(item, 0, 13, name, { fill: cv('ink'), 'font-size': 11 });
      const width = 18 + t.getComputedTextLength();
      if (lx > start && lx + width > w) { lx = start; ly += 16; top += 16; }
      draw(item);
      item.setAttribute('transform', `translate(${lx} ${ly})`);
      t.setAttribute('x', 18);
      lx += width + 12;
    };
    for (const L of layers.filter(L => L.name)) legItem(item => L.kind === 'range' ? el('rect', { x: 0, y: 4, width: 14, height: 11, fill: L.color }, item) : (el('line', { x1: 0, x2: 14, y1: 9.5, y2: 9.5, stroke: L.color, 'stroke-width': L.width || 2 }, item), el('circle', { cx: 7, cy: 9.5, r: 2.6, fill: L.color }, item)), L.name);
    for (const m of markLegend) legItem(item => el('circle', { cx: 7, cy: 9.5, r: 4.5, fill: m.color, stroke: cv('surface'), 'stroke-width': 1.2 }, item), m.name);
    axisTitles(s, { y: yTitle, x: xTitle }, { left, right, top, bot, w, h });
    if (band) el('rect', { x: X(band[0]) - PW / n / 2, y: top, width: (band[1] - band[0] + 1) * PW / n, height: h - top - bot, fill: cv('hl') }, g);
    for (const L of layers.filter(L => L.kind === 'range')) { // dải khoảng: đa giác cận trên → cận dưới, bỏ đoạn null
      let seg = [];
      const flush = () => { if (seg.length) el('polygon', { points: [...seg.map(i => `${X(i)},${Y(L.hi[i])}`), ...seg.reverse().map(i => `${X(i)},${Y(L.lo[i])}`)].join(' '), fill: L.color }, g); seg = []; };
      for (let i = 0; i < n; i++) { if (L.lo[i] != null && L.hi[i] != null) seg.push(i); else flush(); } flush();
    }
    yAxis(g, left, w - right, Y, tks, axis || fmt);
    // Đoạn nối chỉ dùng khi vẽ, giữ nguyên giá trị của hai chuỗi cho tooltip.
    if (connectAt > 0 && connectAt < n) {
      const [actual, forecast] = layers.filter(L => L.kind === 'line');
      const a = actual?.values[connectAt - 1], b = forecast?.values[connectAt];
      if (!missing(a) && !missing(b)) el('line', {
        x1: X(connectAt - 1), y1: Y(a), x2: X(connectAt), y2: Y(b),
        stroke: forecast.color, 'stroke-width': forecast.width || 2
      }, g);
    }
    const step = Math.ceil(n / Math.max(2, Math.floor(PW / labelW)));
    labels.forEach((l, i) => { if ((i % step === 0 && n - 1 - i >= step) || i === n - 1) { el('line', { x1: X(i), x2: X(i), y1: h - bot, y2: h - bot + 4, stroke: cv('axis') }, g); txt(g, X(i), h - bot + 16, l, { 'text-anchor': 'middle' }); } });
    for (const L of layers.filter(L => L.kind !== 'range')) {
      let seg = [];
      const flush = () => { if (seg.length > 1) el('polyline', { points: seg.map(p => p.join(',')).join(' '), fill: 'none', stroke: L.color, 'stroke-width': L.width || 2, 'stroke-linejoin': 'miter' }, g); seg = []; };
      L.values.forEach((v, i) => { if (v == null || !isFinite(v)) flush(); else seg.push([X(i), Y(v)]); }); flush();
      const dots = L.dots ?? n <= 40;
      L.values.forEach((v, i) => { if (v != null && isFinite(v) && (dots || i === n - 1 || L.values[i + 1] == null)) el('circle', { cx: X(i), cy: Y(v), r: dots ? 2.8 : 2.4, fill: L.color }, g); });
    }
    const placed = [];
    for (const m of marks) {
      el('circle', { cx: X(m.i), cy: Y(m.v), r: m.r || 5, fill: m.color, stroke: cv('surface'), 'stroke-width': 1.5 }, g);
      if (m.label) {
        const lw = m.label.length * 6, x = Math.min(w - lw / 2, X(m.i));
        const below = Y(m.v) + 17 < h - bot && (m.below || Y(m.v) < top + 12);
        let ly = Y(m.v) + (below ? 17 : -9);
        for (let k = 0; k < 5 && placed.some(p => Math.abs(p[0] - x) < (lw + p[2]) / 2 && Math.abs(p[1] - ly) < 12); k++) ly += below ? 12 : -12;
        ly = Math.max(top + 2, Math.min(h - bot - 3, ly)); placed.push([x, ly, lw]);
        txt(g, x, ly, m.label, { 'text-anchor': 'middle', 'font-size': 10.5, 'font-weight': 600, fill: m.ink || cv('ink'), 'pointer-events': 'none', 'paint-order': 'stroke', stroke: cv('surface'), 'stroke-width': 2 });
      }
    }
    const cross = el('line', { y1: top, y2: h - bot, stroke: cv('ink2'), 'stroke-width': 1, opacity: 0 }, g);
    const lineL = layers.filter(L => L.kind !== 'range');
    const mk = lineL.map(L => el('circle', { r: 4, fill: L.color, stroke: cv('surface'), 'stroke-width': 2, opacity: 0 }, g));
    const ov = el('rect', { x: left, y: top, width: PW, height: h - top - bot, fill: 'transparent' }, s);
    const idx = e => { const r = s.getBoundingClientRect(); return Math.max(0, Math.min(n - 1, Math.floor((e.clientX - r.left - left) / (PW / n)))); };
    const near = e => { const r = s.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, bd = 9; for (const m of marks) { const d = Math.hypot(X(m.i) - x, Y(m.v) - y); if (d < bd) { bd = d; best = m; } } return best; };
    ov.addEventListener('pointermove', e => {
      const i = idx(e); cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.setAttribute('opacity', 0.45);
      lineL.forEach((L, j) => { const v = L.values[i]; const on = v != null && isFinite(v); mk[j].setAttribute('opacity', on ? 1 : 0); if (on) { mk[j].setAttribute('cx', X(i)); mk[j].setAttribute('cy', Y(v)); } });
      ov.style.cursor = (onMark && near(e)) || onClick ? 'pointer' : 'default';
      tip(e, tipAt(i));
    });
    ov.addEventListener('pointerleave', () => { tip(null); cross.setAttribute('opacity', 0); mk.forEach(m => m.setAttribute('opacity', 0)); });
    ov.addEventListener('click', e => { const m = onMark && near(e); tip(null); if (m) onMark(m); else if (onClick) onClick(idx(e)); });
  }

  // ------------------------------------------------------------ cột dọc theo nhóm (thứ trong tuần): một màu, màu nhấn cho điểm đáng chú ý (tr.27)
  function colBars(host, { labels, values, colors, fmt, axis, yTitle = null, xTitle = null, ref = null, tipAt, onClick = null, sel = null }) {
    const [s, w, h] = svg(host, 120);
    const vs = values.filter(v => v != null); if (!vs.length) return empty(host);
    const left = 58, right = ref ? 70 : 10, top = 18 + (yTitle ? 14 : 0), bot = xTitle ? 38 : 26, n = labels.length;
    const hi = niceMax(Math.max(...vs, ref ? ref.v : 0)), tks = ticks(0, hi, h < 200 ? 3 : 4), mx = Math.max(hi, tks.at(-1));
    const bw = (w - left - right) / n, X = i => left + i * bw, Y = v => top + (mx - v) / mx * (h - top - bot);
    axisTitles(s, { y: yTitle, x: xTitle }, { left, right, top, bot, w, h });
    yAxis(s, left, w - right, Y, tks, axis || fmt);
    values.forEach((v, i) => {
      txt(s, X(i) + bw / 2, h - bot + 16, labels[i], { 'text-anchor': 'middle' });
      if (v == null) return;
      const g = el('g', { opacity: sel == null || sel === i ? 1 : 0.4 }, s);
      el('path', { d: rRect(X(i) + bw / 6, Y(v), bw * 2 / 3, Y(0) - Y(v), 2), fill: colors[i] }, g);
      const labelY = Y(v) - 5;
      const nearRef = ref && Y(ref.v) >= labelY - 11 && Y(ref.v) <= labelY + 3;
      const label = txt(g, X(i) + bw / 2, nearRef ? Y(ref.v) - 5 : labelY, fmt(v), { 'text-anchor': 'middle', 'font-size': 10.5, 'font-weight': 600, fill: cv('ink') });
      if (label.getComputedTextLength() + 4 > bw) label.remove();
      const hit = el('rect', { x: X(i), y: top, width: bw, height: h - top - bot, fill: 'transparent' }, g);
      hover(hit, () => tipAt(i), onClick && (() => onClick(i)));
    });
    if (ref) { el('line', { x1: left, x2: w - right, y1: Y(ref.v), y2: Y(ref.v), stroke: cv('ink2'), 'stroke-width': 1 }, s); txt(s, w - right + 4, Y(ref.v) + 4, ref.label, { 'font-size': 10 }); }
  }

  // ------------------------------------------------------------ hệ số tự tương quan: thanh mảnh theo độ trễ, dải ±1,96/√n
  function stems(host, { values, band, hi = () => false, xTitle = null, yTitle = null, tipAt }) {
    const [s, w, h] = svg(host, 140);
    if (!values.length) return empty(host);
    const left = 50, right = 46, top = 18 + (yTitle ? 14 : 0), bot = xTitle ? 38 : 26, n = values.length;
    const mx = Math.max(band * 1.4, ...values.map(Math.abs)), lo = Math.min(-band * 1.4, ...values), tks = ticks(lo, mx, 4);
    const y0 = Math.min(lo, tks[0]), y1 = Math.max(mx, tks.at(-1)), bw = (w - left - right) / n, X = k => left + (k + 0.5) * bw, Y = v => top + (y1 - v) / (y1 - y0) * (h - top - bot);
    axisTitles(s, { y: yTitle, x: xTitle }, { left, right, top, bot, w, h });
    yAxis(s, left, w - right, Y, tks, v => nf(v, 1));
    el('line', { x1: left, x2: w - right, y1: Y(0), y2: Y(0), stroke: cv('axis') }, s);
    for (const b of [band, -band]) el('line', { x1: left, x2: w - right, y1: Y(b), y2: Y(b), stroke: cv('ink2'), 'stroke-dasharray': '4 3' }, s);
    txt(s, w - right + 4, Y(band) + 4, '+' + nf(band, 2), { 'font-size': 10 }); txt(s, w - right + 4, Y(-band) + 4, '−' + nf(band, 2), { 'font-size': 10 });
    values.forEach((v, k) => {
      const c = hi(k) ? cv('hi') : Math.abs(v) > band ? cv('s1') : cv('seq2');
      el('line', { x1: X(k), x2: X(k), y1: Y(0), y2: Y(v), stroke: c, 'stroke-width': Math.max(2, Math.min(6, bw * 0.45)) }, s);
      if ((k + 1) % 7 === 0) txt(s, X(k), h - bot + 16, String(k + 1), { 'text-anchor': 'middle' });
      const hit = el('rect', { x: X(k) - bw / 2, y: top, width: bw, height: h - top - bot, fill: 'transparent' }, s);
      hover(hit, () => tipAt(k));
    });
  }
  // ------------------------------------------------------------ periodogram: mật độ phổ theo tần số, ghi chu kỳ tại các đỉnh
  function spectrum(host, { spec, peaks = [], xTitle = null, yTitle = null }) {
    const [s, w, h] = svg(host, 140);
    if (!spec.length) return empty(host);
    const left = 58, right = 16, top = 22 + (yTitle ? 14 : 0), bot = xTitle ? 38 : 26, n = spec.length; // spec[i] = { f, period, I }
    const mx = niceMax(Math.max(...spec.map(p => p.I))), tks = ticks(0, mx, 3), y1 = Math.max(mx, tks.at(-1));
    const fx = f => left + f / 0.5 * (w - left - right), Y = v => top + (1 - v / y1) * (h - top - bot);
    axisTitles(s, { y: yTitle, x: xTitle }, { left, right, top, bot, w, h });
    yAxis(s, left, w - right, Y, tks, v => money(v, null, ''));
    for (const f of [0, 0.1, 0.2, 0.3, 0.4, 0.5]) txt(s, fx(f), h - bot + 16, nf(f, 1), { 'text-anchor': 'middle' });
    const pts = spec.map(p => `${fx(p.f)},${Y(p.I)}`);
    el('polyline', { points: pts.join(' '), fill: 'none', stroke: cv('s1'), 'stroke-width': 1.5 }, s);
    peaks.forEach((p, j) => {
      const x = fx(p.f), y = Y(p.I);
      el('circle', { cx: x, cy: y, r: 4.5, fill: j ? cv('s3') : cv('hi'), stroke: cv('surface'), 'stroke-width': 1.5 }, s);
      txt(s, Math.min(w - right - 40, x + 8), Math.max(top + 4, y + 4), `${nf(p.period, 2)} ngày`, { 'font-weight': 600, fill: cv('ink'), 'font-size': 11, 'paint-order': 'stroke', stroke: cv('surface'), 'stroke-width': 3 });
    });
    const cross = el('line', { y1: top, y2: h - bot, stroke: cv('ink2'), opacity: 0 }, s);
    const ov = el('rect', { x: left, y: top, width: w - left - right, height: h - top - bot, fill: 'transparent' }, s);
    ov.addEventListener('pointermove', e => { const r = s.getBoundingClientRect(), x = Math.max(left, Math.min(w - right, e.clientX - r.left)), f = (x - left) / (w - left - right) * 0.5, p = spec.reduce((a, b) => Math.abs(b.f - f) < Math.abs(a.f - f) ? b : a); cross.setAttribute('x1', fx(p.f)); cross.setAttribute('x2', fx(p.f)); cross.setAttribute('opacity', 0.5); tip(e, `<h4>Chu kỳ ${nf(p.period, 2)} ngày</h4>${tipRow(cv('s1'), 'Tần số', nf(p.f, 3))}${tipRow(cv('s1'), 'Mật độ phổ', money(p.I, null, ''))}`); });
    ov.addEventListener('pointerleave', () => { tip(null); cross.setAttribute('opacity', 0); });
  }

  // ------------------------------------------------------------ lưới nhiệt hàng × cột (tháng × thứ): màu tuần tự một sắc (tr.12, 54)
  function heatgrid(host, { rows, cols, value, color, tipAt, onClick = null, selRow = null, legend = null, xTitle = null, yTitle = null }) {
    const [s, w, h] = svg(host, 140);
    const left = 44, top = 18 + (yTitle ? 14 : 0), legH = legend ? 26 : 0, bot = 4 + legH + (xTitle ? 14 : 0), right = 6;
    const cw = (w - left - right) / cols.length, ch = (h - top - bot) / rows.length;
    if (yTitle) txt(s, 4, 11, yTitle, { 'font-size': 10.5, 'font-weight': 600, fill: cv('ink2') });
    cols.forEach((c, j) => txt(s, left + (j + 0.5) * cw, top - 5, c, { 'text-anchor': 'middle', 'font-size': 10.5 }));
    rows.forEach((r, i) => {
      txt(s, left - 6, top + (i + 0.5) * ch + 4, r, { 'text-anchor': 'end', 'font-size': 10.5, fill: selRow === i ? cv('ink') : cv('ink2'), 'font-weight': selRow === i ? 700 : 400 });
      cols.forEach((_, j) => {
        const v = value(i, j), col = v == null ? { fill: cv('surface2'), ink: cv('ink2') } : color(v);
        const g = el('g', { opacity: selRow == null || selRow === i ? 1 : 0.45 }, s);
        el('rect', { x: left + j * cw + 1, y: top + i * ch + 1, width: Math.max(0, cw - 2), height: Math.max(0, ch - 2), fill: col.fill }, g);
        hover(g, () => tipAt(i, j), onClick && (() => onClick(i, j)));
      });
    });
    if (legend) {
      const lw = Math.min(240, w - left - 10), ly = h - bot + 8 + (xTitle ? 0 : 0);
      legend.steps.forEach((c, k) => el('rect', { x: left + k * lw / legend.steps.length, y: ly, width: lw / legend.steps.length - 2, height: 8, fill: c }, s));
      txt(s, left, ly + 19, legend.lo, { 'font-size': 10 }); txt(s, left + lw, ly + 19, legend.hi, { 'text-anchor': 'end', 'font-size': 10 });
    }
    if (xTitle) txt(s, w - right, h - 3, xTitle, { 'text-anchor': 'end', 'font-size': 10.5, 'font-weight': 600, fill: cv('ink2') });
  }

  // ------------------------------------------------------------ thanh ngang phân kỳ (đóng góp ± vào chênh lệch): xanh tăng, cam giảm (tr.28)
  function dbars(host, { items, fmt, onClick = null }) {
    const [s, w, h] = svg(host, 60);
    if (!items.length) return empty(host);
    const lw = Math.min(140, w * 0.37), rh = Math.min(24, (h - 4) / items.length);
    const nums = items.map(it => txt(s, w - 2, 0, fmt(it.value), { 'text-anchor': 'end', 'font-size': 10.5, 'font-weight': 600, fill: cv('ink') }));
    const vw = Math.max(...nums.map(t => t.getComputedTextLength())) + 8;
    const lo = Math.min(0, ...items.map(it => it.value)), hi = Math.max(0, ...items.map(it => it.value));
    const scale = Math.max(1, w - lw - vw) / (hi - lo || 1), x0 = lw - lo * scale;
    el('line', { x1: x0, x2: x0, y1: 0, y2: items.length * rh + 2, stroke: cv('axis') }, s);
    items.forEach((it, i) => {
      const y = 2 + i * rh, bw = Math.abs(it.value) * scale, up = it.value >= 0, g = el('g', {}, s);
      const lab = txt(g, 0, y + rh / 2 + 4, it.label, { fill: cv('ink'), 'font-size': 11 });
      let len = it.label.length;
      while (len > 0 && lab.getComputedTextLength() > lw - 6) lab.textContent = it.label.slice(0, --len) + '…';
      el('rect', { x: up ? x0 : x0 - bw, y: y + rh / 6, width: Math.max(1, bw), height: rh * 2 / 3, fill: up ? cv('pos') : cv('neg') }, g);
      nums[i].setAttribute('y', y + rh / 2 + 4);
      const hit = el('rect', { x: 0, y, width: w, height: rh, fill: 'transparent' }, g);
      hover(hit, () => it.tip || `<h4>${esc(it.label)}</h4>${tipRow(up ? cv('pos') : cv('neg'), 'Chênh lệch', fmt(it.value))}`, onClick && (() => onClick(it)));
    });
  }

  return { sig, dbars, pp, days, price, tsChart, colBars, heatgrid, cv, nf, money, qty, pct, signed, axisFmt, tip, hover, esc, empty, sparkline, bullet, lines, diverging, hbars, scatter, stack100, histogram, pipeline, waterfall, hexmap, treemap, grouped, tipRow, costCurve, sawtooth, stems, spectrum };
})();
