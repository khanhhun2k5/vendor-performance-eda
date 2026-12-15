/* Thư viện biểu đồ SVG thuần cho dashboard VPA 2024.
 * Nguyên tắc (skill dataviz): một trục y, nét mảnh, lưới mờ, nhãn trực tiếp có chọn lọc,
 * màu theo vai trò (danh mục / tuần tự / phân kỳ / trạng thái), luôn có tooltip khi rê chuột.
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
  const nf = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString('vi-VN', { minimumFractionDigits: d, maximumFractionDigits: d });
  function scaleOf(a) { return a >= 1e9 ? [1e9, 'tỷ'] : a >= 1e6 ? [1e6, 'tr'] : a >= 1e3 ? [1e3, 'nghìn'] : [1, '']; }
  /** Tiền USD → "452,1 tr USD". d = số lẻ tối đa. */
  function money(v, d = 1, unit = 'USD') {
    if (v == null || !isFinite(v)) return '—';
    const [k, s] = scaleOf(Math.abs(v)); const dd = k === 1 ? 0 : Math.abs(v / k) >= 100 ? 0 : d;
    return `${nf(v / k, dd)}${s ? ' ' + s : ''}${unit ? ' ' + unit : ''}`;
  }
  const qty = (v, unit = 'chai') => money(v, 1, unit);
  const pct = (v, d = 1) => v == null || !isFinite(v) ? '—' : nf(v, d) + '%';
  const signed = (v, d = 1, suf = '%') => v == null || !isFinite(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '±') + nf(Math.abs(v), d) + suf;
  /** Định dạng trục: dùng chung một đơn vị cho cả trục theo giá trị lớn nhất. */
  function axisFmt(max, unit = '') {
    const [k, s] = scaleOf(Math.abs(max));
    return v => { const x = v / k; return nf(x, Math.abs(max / k) < 5 && x % 1 ? 1 : 0) + (s ? ' ' + s : '') + unit; };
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

  function yAxis(g, x0, x1, ys, tks, fmt) {
    for (const t of tks) {
      const y = ys(t);
      el('line', { x1: x0, x2: x1, y1: y, y2: y, stroke: t === 0 ? cv('axis') : cv('grid'), 'stroke-width': 1 }, g);
      txt(g, x0 - 6, y + 4, fmt(t), { 'text-anchor': 'end', 'font-size': 10.5 });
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
  function lines(host, { labels, series, fmt, axis, band = null, onClick = null, ref = null, dots = null, yMin = null, yMax = null }) {
    const [s, w, h] = svg(host, 160);
    const all = series.flatMap(x => x.values).filter(v => v != null);
    if (!all.length) return empty(host);
    const left = 54, right = series.length > 1 ? 82 : 18, top = 12, bot = 26;
    let lo = yMin != null ? yMin : Math.min(0, ...all), hi = yMax != null ? yMax : niceMax(Math.max(...all));
    if (yMin != null && yMax == null) hi = Math.max(...all) + (Math.max(...all) - lo) * 0.15;
    const tks = ticks(lo, hi, h < 220 ? 3 : 4); lo = Math.min(lo, tks[0]); hi = Math.max(hi, tks.at(-1));
    const n = labels.length, X = i => left + (i + 0.5) * (w - left - right) / n, Y = v => top + (hi - v) / (hi - lo || 1) * (h - top - bot);
    const g = el('g', {}, s);
    if (band) el('rect', { x: X(band[0]) - (w - left - right) / n / 2, y: top, width: (band[1] - band[0] + 1) * (w - left - right) / n, height: h - top - bot, fill: cv('hl'), rx: 4 }, g);
    if (ref) for (const r of [].concat(ref)) { // vùng/ngưỡng tham chiếu (định dạng có điều kiện)
      if (r.from != null) el('rect', { x: left, width: w - left - right, y: Y(Math.min(hi, r.to)), height: Math.max(0, Y(Math.max(lo, r.from)) - Y(Math.min(hi, r.to))), fill: r.color, opacity: 0.1 }, g);
      else { el('line', { x1: left, x2: w - right, y1: Y(r.v), y2: Y(r.v), stroke: r.color || cv('ink2'), 'stroke-width': 1, 'stroke-dasharray': '4 3' }, g); txt(g, w - right + 4, Y(r.v) + 4, r.label, { 'font-size': 10 }); }
    }
    yAxis(g, left, w - right, Y, tks, axis || fmt);
    const step = Math.ceil(n / Math.max(2, Math.floor((w - left - right) / 42)));
    labels.forEach((l, i) => { if (i % step === 0 || i === n - 1) txt(g, X(i), h - 8, l, { 'text-anchor': 'middle' }); });
    for (const sr of series) {
      const pts = sr.values.map((v, i) => v == null ? null : [X(i), Y(v)]).filter(Boolean);
      if (sr.area) el('path', { d: `M${pts[0][0]},${Y(Math.max(lo, 0))}L${pts.map(p => p.join(',')).join('L')}L${pts.at(-1)[0]},${Y(Math.max(lo, 0))}Z`, fill: sr.color, opacity: 0.12 }, g);
      el('polyline', { points: pts.map(p => p.join(',')).join(' '), fill: 'none', stroke: sr.color, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, g);
      if (series.length > 1) { const lp = pts.at(-1); txt(g, lp[0] + 8, lp[1] + 4, sr.name, { fill: cv('ink'), 'font-weight': 600 }); }
    }
    if (dots) series[0].values.forEach((v, i) => { if (v != null) el('circle', { cx: X(i), cy: Y(v), r: 4.5, fill: dots(v, i), stroke: cv('surface'), 'stroke-width': 2 }, g); });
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
  function diverging(host, { labels, values, fmt, onClick = null, sel = null }) {
    const [s, w, h] = svg(host, 140);
    const vs = values.filter(v => v != null); if (!vs.length) return empty(host);
    const m = Math.max(5, ...vs.map(Math.abs)) * 1.25, left = 40, top = 16, bot = 24;
    const n = labels.length, bw = (w - left - 8) / n, X = i => left + i * bw, Y = v => top + (m - v) / (2 * m) * (h - top - bot);
    yAxis(s, left, w - 8, Y, ticks(-m, m, 4).filter(t => Math.abs(t) <= m), v => signed(v, 0));
    values.forEach((v, i) => {
      txt(s, X(i) + bw / 2, h - 7, labels[i], { 'text-anchor': 'middle' });
      if (v == null) return;
      const up = v >= 0, y0 = Y(0), y1 = Y(v), bh = Math.abs(y1 - y0), x = X(i) + bw * 0.2, ww = bw * 0.6;
      const d = up ? rRect(x, y1, ww, bh, 4) : rRect(x, -y1, ww, bh, 4);
      const p = el('path', { d, fill: up ? cv('pos') : cv('neg'), transform: up ? null : 'scale(1,-1)', opacity: sel != null && sel !== i ? 0.35 : 1 }, s);
      if (bw > 30) txt(s, X(i) + bw / 2, up ? y1 - 4 : y1 + 12, Math.round(v) === 0 ? '±0' : (up ? '▲' : '▼') + nf(Math.abs(v), 0), { 'text-anchor': 'middle', 'font-size': 10, fill: cv('ink') });
      hover(p, () => `<h4>${esc(labels[i])}</h4>${tipRow(up ? cv('pos') : cv('neg'), 'So tháng trước', fmt(v))}`, onClick && (() => onClick(i)));
    });
  }

  // ------------------------------------------------------------ thanh ngang xếp hạng (có cột trạng thái)
  function hbars(host, { items, fmt, color = cv('s1'), onClick = null, sel = null, status = null }) {
    const [s, w, h] = svg(host, 120);
    if (!items.length) return empty(host);
    const lw = Math.min(170, w * 0.38), right = 74 + (status ? 22 : 0), rh = Math.min(30, (h - 6) / items.length);
    const mx = Math.max(...items.map(i => i.value || 0)) || 1;
    items.forEach((it, i) => {
      const y = 3 + i * rh, bw = Math.max(1, (it.value || 0) / mx * (w - lw - right)), on = sel == null || sel === it.id;
      const g = el('g', { opacity: on ? 1 : 0.4 }, s);
      const maxC = Math.floor((lw - 12) / 6.3), lab = it.label.length > maxC ? it.label.slice(0, maxC - 1) + '…' : it.label;
      txt(g, lw - 8, y + rh / 2 + 4, lab, { 'text-anchor': 'end', fill: cv('ink'), 'font-size': 11.5 });
      el('path', { d: rRectH(lw, y + rh * 0.2, bw, rh * 0.6, 4), fill: it.color || color }, g);
      txt(g, lw + bw + 6, y + rh / 2 + 4, fmt(it.value), { fill: cv('ink'), 'font-size': 11, 'font-weight': 600 });
      if (status && it.status) { const fo = el('foreignObject', { x: w - 22, y: y + rh / 2 - 9, width: 18, height: 18 }, g); fo.innerHTML = status(it.status); }
      const hit = el('rect', { x: 0, y, width: w, height: rh, fill: 'transparent' }, g);
      hover(hit, () => `<h4>${esc(it.label)}</h4>${tipRow(it.color || color, it.name || 'Giá trị', fmt(it.value))}${it.extra || ''}`, onClick && (() => onClick(it)));
    });
  }

  // ------------------------------------------------------------ bong bóng: ma trận NCC (log x)
  function scatter(host, { points, xFmt, yFmt, xRef, yRef, onClick, sel = null, quad = [], legend = [] }) {
    const [s, w, h] = svg(host, 200);
    if (!points.length) return empty(host);
    const left = 48, right = 14, top = 28, bot = 30;
    const xs = points.map(p => Math.log10(p.x)), ys = points.map(p => p.y);
    let x0 = Math.floor(Math.min(...xs)), x1 = Math.ceil(Math.max(...xs)); if (x1 === x0) { x0 -= 1; x1 += 1; }
    let y0 = Math.min(...ys), y1 = Math.max(...ys); const pad = Math.max((y1 - y0) * 0.08, y1 - y0 < 1e-9 ? 5 : 0); y0 -= pad; y1 += pad;
    let tks = ticks(y0, y1, 4); if (!tks.length) tks = [y0, y1]; y0 = Math.min(y0, tks[0]); y1 = Math.max(y1, tks.at(-1));
    const X = v => left + (Math.log10(v) - x0) / (x1 - x0 || 1) * (w - left - right), Y = v => top + (y1 - v) / (y1 - y0) * (h - top - bot);
    yAxis(s, left, w - right, Y, tks, yFmt);
    for (let e = x0; e <= x1; e++) { el('line', { x1: X(10 ** e), x2: X(10 ** e), y1: top, y2: h - bot, stroke: cv('grid') }, s); txt(s, X(10 ** e), h - 10, xFmt(10 ** e), { 'text-anchor': 'middle' }); }
    // đường chia góc phần tư + nhãn góc
    if (xRef) el('line', { x1: X(xRef), x2: X(xRef), y1: top, y2: h - bot, stroke: cv('ink2'), 'stroke-dasharray': '4 3', opacity: 0.6 }, s);
    if (yRef != null) el('line', { x1: left, x2: w - right, y1: Y(yRef), y2: Y(yRef), stroke: cv('ink2'), 'stroke-dasharray': '4 3', opacity: 0.6 }, s);
    const qpos = [[w - right - 6, top + 14, 'end'], [left + 6, top + 14, 'start'], [left + 6, h - bot - 6, 'start'], [w - right - 6, h - bot - 6, 'end']];
    quad.forEach((q, i) => q && txt(s, qpos[i][0], qpos[i][1], q, { 'text-anchor': qpos[i][2], 'font-weight': 600, fill: cv('ink2'), 'font-size': 11 }));
    const sorted = [...points].sort((a, b) => b.r - a.r);
    for (const p of sorted) {
      const c = el('circle', { cx: X(p.x), cy: Y(p.y), r: p.r, fill: p.color, 'fill-opacity': sel == null || sel === p.id ? 0.78 : 0.15, stroke: cv('surface'), 'stroke-width': 1.5 }, s);
      if (sel === p.id) { c.setAttribute('stroke', cv('ink')); c.setAttribute('stroke-width', 2); }
      hover(c, () => `<h4>${esc(p.label)}</h4>${p.tip}`, onClick && (() => onClick(p)));
    }
    const placed = [];
    for (const p of points.filter(p => p.lab).sort((a, b) => b.r - a.r)) {
      let ly = Y(p.y) - p.r - 4; const lx = X(p.x), wd = p.lab.length * 6.2;
      for (let k = 0; k < 6 && placed.some(q => Math.abs(q[0] - lx) < (wd + q[2]) / 2 && Math.abs(q[1] - ly) < 13); k++) ly -= 13;
      placed.push([lx, ly, wd]);
      txt(s, lx, ly, p.lab, { 'text-anchor': 'middle', fill: cv('ink'), 'font-size': 10.5, 'font-weight': 600, 'pointer-events': 'none' });
    }
    if (legend.length) { let lx = left; for (const [c, l] of legend) { el('circle', { cx: lx + 5, cy: 10, r: 5, fill: c }, s); const t = txt(s, lx + 14, 14, l, { fill: cv('ink') }); lx += 26 + l.length * 6.2; void t; } }
  }

  // ------------------------------------------------------------ donut (≤ 4 phần, khe 2px)
  function donut(host, { items, fmt, center, onClick = null, sel = null }) {
    const [s, w, h] = svg(host, 120);
    const tot = items.reduce((a, b) => a + Math.max(0, b.value), 0); if (!tot) return empty(host);
    const legendW = w > 300 ? Math.min(170, w * 0.45) : 0;
    const R = Math.min((w - legendW) / 2, h / 2) - 6, r = R * 0.64, cx = (w - legendW) / 2, cy = h / 2;
    let a = -Math.PI / 2;
    items.forEach((it, i) => {
      const da = Math.max(0, it.value) / tot * Math.PI * 2, a2 = a + da, gap = 0.012;
      const p = (rad, ang) => `${cx + rad * Math.cos(ang)},${cy + rad * Math.sin(ang)}`, lg = da > Math.PI ? 1 : 0;
      const d = `M${p(R, a + gap)}A${R},${R} 0 ${lg} 1 ${p(R, a2 - gap)}L${p(r, a2 - gap)}A${r},${r} 0 ${lg} 0 ${p(r, a + gap)}Z`;
      const path = el('path', { d, fill: it.color, opacity: sel == null || sel === it.id ? 1 : 0.3 }, s);
      hover(path, () => `<h4>${esc(it.label)}</h4>${tipRow(it.color, 'Giá trị', fmt(it.value))}${tipRow(it.color, 'Tỷ trọng', pct(it.value / tot * 100))}`, onClick && (() => onClick(it)));
      if (legendW) {
        const ly = cy - items.length * 13 + i * 26 + 8;
        el('rect', { x: w - legendW + 4, y: ly - 9, width: 10, height: 10, rx: 2, fill: it.color }, s);
        txt(s, w - legendW + 20, ly, it.label, { fill: cv('ink'), 'font-size': 11.5 });
        txt(s, w - 4, ly, pct(it.value / tot * 100, 0), { 'text-anchor': 'end', fill: cv('ink'), 'font-weight': 700, 'font-size': 12 });
      }
      a = a2;
    });
    if (center) { txt(s, cx, cy + 2, center[0], { 'text-anchor': 'middle', 'font-size': Math.max(14, R * 0.3), 'font-weight': 700, fill: cv('ink') }); txt(s, cx, cy + 18, center[1], { 'text-anchor': 'middle', 'font-size': 10.5 }); }
  }

  // ------------------------------------------------------------ histogram + mốc P50/P90
  function histogram(host, { bins, color = cv('s2'), marks = [], fmtX = v => v, onClick = null }) {
    const [s, w, h] = svg(host, 140);
    if (!bins.length) return empty(host);
    const left = 44, right = 10, top = 22, bot = 24, mx = niceMax(Math.max(...bins.map(b => b.n)));
    const n = bins.length, bw = (w - left - right) / n, X = i => left + i * bw, Y = v => top + (mx - v) / mx * (h - top - bot);
    yAxis(s, left, w - right, Y, ticks(0, mx, 3), v => nf(v));
    bins.forEach((b, i) => {
      const p = el('path', { d: rRect(X(i) + 1, Y(b.n), Math.max(1, bw - 2), Y(0) - Y(b.n), 3), fill: color }, s);
      hover(p, `<h4>${fmtX(b.x)} ngày</h4>${tipRow(color, 'Số PO', nf(b.n))}`, onClick && (() => onClick(b)));
      if (i % Math.ceil(n / 12) === 0) txt(s, X(i) + bw / 2, h - 8, fmtX(b.x), { 'text-anchor': 'middle' });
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
      const p = el('rect', { x: x + 1, y, width: Math.max(1, ww - 2), height: bh, rx: 4, fill: ramp[i] }, s);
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
  function waterfall(host, { steps, fmt, axis }) {
    const [s, w, h] = svg(host, 140);
    const left = 54, right = 8, top = 18, bot = 26;
    let run = 0; const bars = steps.map(st => { const a = st.total ? 0 : run, b = st.total ? st.value : run + st.value; run = st.total ? st.value : b; return { ...st, a, b }; });
    const mx = niceMax(Math.max(...bars.map(b => Math.max(b.a, b.b))));
    const n = bars.length, bw = (w - left - right) / n, X = i => left + i * bw, Y = v => top + (mx - v) / mx * (h - top - bot);
    yAxis(s, left, w - right, Y, ticks(0, mx, 3), axis || fmt);
    bars.forEach((b, i) => {
      const c = b.total ? cv('s3') : b.value >= 0 ? cv('pos') : cv('neg'), y = Y(Math.max(b.a, b.b)), hh = Math.max(1.5, Math.abs(Y(b.a) - Y(b.b)));
      const p = el('rect', { x: X(i) + bw * 0.18, y, width: bw * 0.64, height: hh, rx: 3, fill: c }, s);
      hover(p, `<h4>${esc(b.label)}</h4>${tipRow(c, 'Số chai', (b.total ? '' : b.value >= 0 ? '+' : '') + fmt(b.value))}`);
      txt(s, X(i) + bw / 2, y - 5, (b.total ? '' : Math.abs(b.value) < 0.5 ? '±' : b.value >= 0 ? '+' : '−') + fmt(Math.abs(b.value)), { 'text-anchor': 'middle', fill: cv('ink'), 'font-weight': 600, 'font-size': 10.5 });
      txt(s, X(i) + bw / 2, h - 8, b.label, { 'text-anchor': 'middle' });
      if (i < n - 1) el('line', { x1: X(i) + bw * 0.82, x2: X(i + 1) + bw * 0.18, y1: Y(b.b), y2: Y(b.b), stroke: cv('ink2'), opacity: 0.5 }, s);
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
      legend.steps.forEach((st, i) => { el('rect', { x: lx + i * lw / legend.steps.length, y: ly - 8, width: lw / legend.steps.length - 2, height: 8, rx: 2, fill: st }, s); });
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
      el('rect', { x: r.x + 1, y: r.y + 1, width: Math.max(0, r.w - 2), height: Math.max(0, r.h - 2), rx: 4, fill: r.color || color }, g);
      if (r.w > 56 && r.h > 30) {
        const tc = r.color ? cv('ink') : '#fff';
        txt(g, r.x + 7, r.y + 17, r.label.length * 6.6 > r.w - 10 ? r.label.slice(0, Math.max(3, Math.floor((r.w - 14) / 6.6))) + '…' : r.label, { fill: tc, 'font-weight': 600, 'font-size': 11.5, 'pointer-events': 'none' });
        if (r.h > 44) txt(g, r.x + 7, r.y + 32, pct(r.value / tot * 100), { fill: tc, 'font-size': 10.5, opacity: 0.9, 'pointer-events': 'none' });
      }
      hover(g, `<h4>${esc(r.label)}</h4>${tipRow(r.color || color, 'Giá trị', fmt(r.value))}${tipRow(r.color || color, 'Tỷ trọng', pct(r.value / tot * 100))}`, onClick && (() => onClick(r)));
    }
  }

  // ------------------------------------------------------------ cột nhóm (biểu đồ của pivot)
  function grouped(host, { cats, series, fmt, axis }) {
    const [s, w, h] = svg(host, 160);
    const all = series.flatMap(x => x.values).filter(v => v != null); if (!all.length) return empty(host);
    const lo = Math.min(0, ...all), hi = niceMax(Math.max(0, ...all)), left = 54, right = 8, top = series.length > 1 ? 26 : 10, bot = 26;
    const tks = ticks(lo, hi, 4), n = cats.length, gw = (w - left - right) / n, bw = Math.min(28, gw * 0.8 / series.length);
    const Y = v => top + (hi - v) / (hi - Math.min(lo, tks[0]) || 1) * (h - top - bot);
    yAxis(s, left, w - right, Y, tks, axis || fmt);
    cats.forEach((c, i) => {
      const x0 = left + i * gw + (gw - bw * series.length) / 2;
      series.forEach((sr, j) => {
        const v = sr.values[i]; if (v == null) return;
        const y = Y(Math.max(0, v)), hh = Math.abs(Y(0) - Y(v));
        const p = el('path', { d: v >= 0 ? rRect(x0 + j * bw + 1, y, bw - 2, hh, 3) : `M${x0 + j * bw + 1},${Y(0)}h${bw - 2}v${hh}h${-(bw - 2)}Z`, fill: sr.color }, s);
        hover(p, `<h4>${esc(c)}</h4>${tipRow(sr.color, sr.name, fmt(v))}`);
      });
      if (i % Math.ceil(n / Math.max(2, Math.floor((w - left) / 60))) === 0) txt(s, left + i * gw + gw / 2, h - 8, c.length > 14 ? c.slice(0, 12) + '…' : c, { 'text-anchor': 'middle' });
    });
    if (series.length > 1) { let lx = left; for (const sr of series) { el('rect', { x: lx, y: 4, width: 10, height: 10, rx: 2, fill: sr.color }, s); txt(s, lx + 14, 13, sr.name, { fill: cv('ink') }); lx += 30 + sr.name.length * 6.4; } }
  }

  return { cv, nf, money, qty, pct, signed, axisFmt, tip, hover, esc, empty, sparkline, lines, diverging, hbars, scatter, donut, histogram, pipeline, waterfall, hexmap, treemap, grouped, tipRow };
})();
