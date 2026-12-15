/* Thư viện biểu đồ SVG nhỏ, không phụ thuộc thư viện ngoài, đọc màu từ CSS variables (đổi theo theme). */
'use strict';
const Charts = (() => {
  const NS = 'http://www.w3.org/2000/svg';
  const css = n => getComputedStyle(document.documentElement).getPropertyValue('--' + n).trim();
  const el = (tag, a = {}, p) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); if (p) p.appendChild(e); return e; };
  const txt = (p, x, y, s, a = {}) => { const t = el('text', Object.assign({ x, y, 'font-size': 10.5, fill: css('muted') }, a), p); t.textContent = s; return t; };
  const nf = (v, d = 0) => v == null ? '—' : Number(v).toLocaleString('vi-VN', { minimumFractionDigits: d, maximumFractionDigits: d });
  const compact = v => { const a = Math.abs(v); return a >= 1e9 ? nf(v / 1e9, 1) + ' tỷ' : a >= 1e6 ? nf(v / 1e6, 1) + ' tr' : a >= 1e4 ? nf(v / 1e3, 0) + ' n' : nf(v, a < 10 && v % 1 ? 1 : 0); };
  function niceMax(v) { if (v <= 0) return 1; const p = 10 ** Math.floor(Math.log10(v)); for (const m of [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (m * p >= v * 1.02) return m * p; return 10 * p; }
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const SERIES = () => ['s1', 's2', 's3', 's4', 's5', 's6', 's7', 's8'].map(css);

  // tooltip dùng chung
  let tip;
  function tooltip(e, html) {
    if (!tip) { tip = document.createElement('div'); tip.className = 'tip'; document.body.appendChild(tip); }
    if (!html) { tip.style.display = 'none'; return; }
    tip.innerHTML = html; tip.style.display = 'block';
    const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(e.clientY + 12, innerHeight - tip.offsetHeight - 8);
    tip.style.left = x + 'px'; tip.style.top = y + 'px';
  }
  function hover(node, html, onClick) {
    node.style.cursor = onClick ? 'pointer' : 'default';
    node.addEventListener('mousemove', e => tooltip(e, html));
    node.addEventListener('mouseleave', () => tooltip(null, null));
    if (onClick) node.addEventListener('click', e => { tooltip(null, null); onClick(e); });
  }
  function svgOf(host) {
    host.innerHTML = '';
    const r = host.getBoundingClientRect(), W = Math.max(200, r.width), H = Math.max(120, r.height);
    const s = el('svg', { viewBox: `0 0 ${W} ${H}`, width: W, height: H, role: 'img' }, host);
    return [s, W, H];
  }
  function empty(host, msg) { host.innerHTML = `<div class="empty">${msg}</div>`; }

  /* Biểu đồ phân loại: type = col | bar | line | stack | stack100
     spec: {cats:[{key,label}], series:[{key,label,color?,values:[]}], fmt, unit, onClick(cat,e), selected:Set, ref:{v,label}} */
  function category(host, spec) {
    const { cats, series } = spec;
    if (!cats.length || !series.length) return empty(host, 'Không có dữ liệu cho lựa chọn hiện tại');
    const type = spec.type || 'col', [s, W, H] = svgOf(host), fmt = spec.fmt || compact, pal = SERIES();
    const colorOf = (z, i) => z.color || pal[i % pal.length];
    const stacked = type === 'stack' || type === 'stack100' || type === 'barstack';
    const tot = cats.map((_, i) => series.reduce((a, z) => a + Math.max(0, z.values[i] || 0), 0));
    const val = (z, i) => type === 'stack100' ? (tot[i] ? (z.values[i] || 0) / tot[i] * 100 : 0) : z.values[i];
    const all = stacked ? cats.map((_, i) => type === 'stack100' ? 100 : tot[i]) : series.flatMap(z => z.values.filter(v => v != null));
    const hasNeg = !stacked && all.some(v => v < 0);
    let mx = niceMax(Math.max(0, ...all)), mn = hasNeg ? -niceMax(-Math.min(...all)) : 0;
    if (type === 'stack100') mx = 100;
    const horiz = type === 'bar' || type === 'barstack';
    const legendH = series.length > 1 ? 18 : 0;
    if (series.length > 1) {
      let lx = 4;
      series.forEach((z, i) => { el('rect', { x: lx, y: 3, width: 10, height: 10, rx: 2, fill: colorOf(z, i) }, s); const t = txt(s, lx + 14, 12, z.label); lx += 22 + Math.min(150, z.label.length * 6.2); t.setAttribute('fill', css('ink')); });
    }
    const fmtAxis = v => type === 'stack100' ? nf(v) + '%' : compact(v);
    const isSel = c => spec.selected && spec.selected.size && spec.selected.has(c.key);
    const dim = c => spec.selected && spec.selected.size && !spec.selected.has(c.key) ? 0.35 : 1;
    const tipOf = (c, i) => `<b>${esc(c.label)}</b>` + series.map((z, j) => `<div><i style="background:${colorOf(z, j)}"></i>${esc(z.label)}: <b>${fmt(z.values[i])}</b>${spec.unit ? ' ' + spec.unit : ''}${type === 'stack100' ? ` (${nf(val(z, i), 1)}%)` : ''}</div>`).join('') + (spec.onClick ? '<small>Bấm để lọc / drill-down</small>' : '');
    if (horiz) {
      const maxLab = Math.min(190, Math.max(...cats.map(c => c.label.length)) * 6.1 + 10);
      const l = maxLab, r = 62, t = legendH + 4, b = 16, w = W - l - r, rh = (H - t - b) / cats.length;
      const X = v => l + w * (v - mn) / (mx - mn);
      for (let k = 0; k <= 4; k++) { const v = mn + (mx - mn) * k / 4, x = X(v); el('line', { x1: x, x2: x, y1: t, y2: H - b, stroke: css('grid'), 'stroke-dasharray': k ? '2 3' : '' }, s); txt(s, x, H - 3, fmtAxis(v), { 'text-anchor': 'middle' }); }
      cats.forEach((c, i) => {
        const y = t + i * rh, g = el('g', { opacity: dim(c) }, s);
        const lab = c.label.length > 30 ? c.label.slice(0, 29) + '…' : c.label;
        txt(g, l - 6, y + rh / 2 + 4, lab, { 'text-anchor': 'end', fill: css('ink'), 'font-weight': isSel(c) ? 700 : 400 });
        const bh = Math.min(22, rh * 0.7) / (stacked ? 1 : series.length);
        let acc = 0;
        series.forEach((z, j) => {
          const v = val(z, i); if (v == null) return;
          const x0 = stacked ? X(acc) : X(Math.min(0, v)), x1 = stacked ? X(acc + v) : X(Math.max(0, v));
          el('rect', { x: x0, y: y + (rh - (stacked ? bh : bh * series.length)) / 2 + (stacked ? 0 : j * bh), width: Math.max(0.5, x1 - x0), height: bh - 1, rx: 2, fill: colorOf(z, j) }, g);
          if (stacked) acc += v;
        });
        if (!stacked && series.length === 1) txt(g, X(Math.max(0, series[0].values[i] || 0)) + 4, y + rh / 2 + 4, fmt(series[0].values[i]), { fill: css('ink') });
        const hit = el('rect', { x: 0, y, width: W, height: rh, fill: 'transparent' }, g);
        hover(hit, tipOf(c, i), spec.onClick && (e => spec.onClick(c, e)));
      });
      if (spec.ref) { const x = X(spec.ref.v); el('line', { x1: x, x2: x, y1: t, y2: H - b, stroke: css('sales'), 'stroke-width': 1.5, 'stroke-dasharray': '5 3' }, s); }
      return;
    }
    const l = 46, r = 10, t = legendH + 8, b = 30, w = W - l - r, h = H - t - b;
    const Y = v => t + h - h * (v - mn) / (mx - mn);
    for (let k = 0; k <= 4; k++) { const v = mn + (mx - mn) * k / 4, y = Y(v); el('line', { x1: l, x2: l + w, y1: y, y2: y, stroke: css('grid'), 'stroke-dasharray': v ? '2 3' : '' }, s); txt(s, l - 5, y + 3.5, fmtAxis(v), { 'text-anchor': 'end' }); }
    const g = w / cats.length, every = Math.ceil(cats.length / Math.max(1, Math.floor(w / 58)));
    cats.forEach((c, i) => {
      const gx = l + g * i, grp = el('g', { opacity: dim(c) }, s);
      if (i % every === 0) { const mc = Math.max(3, Math.floor(g * every / 7.2) - 1); const lab = c.label.length > mc ? c.label.slice(0, mc - 1) + '…' : c.label; txt(grp, gx + g / 2, H - b + 14, lab, { 'text-anchor': 'middle', fill: isSel(c) ? css('ink') : css('muted'), 'font-weight': isSel(c) ? 700 : 400 }); }
      if (type !== 'line') {
        let acc = 0; const bw = stacked ? Math.min(46, g * 0.66) : Math.min(26, g * 0.74 / series.length);
        series.forEach((z, j) => {
          const v = val(z, i); if (v == null) return;
          const y0 = stacked ? Y(acc + v) : Y(Math.max(0, v)), y1 = stacked ? Y(acc) : Y(Math.min(0, v));
          const x = stacked ? gx + g / 2 - bw / 2 : gx + g / 2 - bw * series.length / 2 + j * bw;
          el('rect', { x, y: y0, width: Math.max(1, bw - 1.5), height: Math.max(0.5, y1 - y0), rx: 2, fill: colorOf(z, j) }, grp);
          if (stacked) acc += v;
        });
      }
      const hit = el('rect', { x: gx, y: t, width: g, height: h + 16, fill: 'transparent' }, grp);
      hover(hit, tipOf(c, i), spec.onClick && (e => spec.onClick(c, e)));
    });
    if (type === 'line') series.forEach((z, j) => {
      const pts = z.values.map((v, i) => v == null ? null : [l + g * i + g / 2, Y(v)]);
      const path = pts.reduce((a, p, i) => p ? a + (a && pts[i - 1] ? 'L' : 'M') + p[0] + ' ' + p[1] : a, '');
      const pe = el('path', { d: path, fill: 'none', stroke: colorOf(z, j), 'stroke-width': 2.2 }, s); pe.style.pointerEvents = 'none';
      pts.forEach(p => { if (p) { const c = el('circle', { cx: p[0], cy: p[1], r: 3, fill: colorOf(z, j) }, s); c.style.pointerEvents = 'none'; } });
    });
    if (spec.ref) { const y = Y(spec.ref.v); el('line', { x1: l, x2: l + w, y1: y, y2: y, stroke: css('bad'), 'stroke-dasharray': '5 3' }, s); txt(s, l + w - 2, y - 4, spec.ref.label, { 'text-anchor': 'end', fill: css('bad') }); }
  }

  /* Histogram: bins [[x,count]], marks [[x,label,color]], colorOf(x) */
  function histogram(host, spec) {
    const [s, W, H] = svgOf(host), l = 42, r = 8, t = 10, b = 26, w = W - l - r, h = H - t - b, bins = spec.bins;
    if (!bins.length) return empty(host, 'Không có dữ liệu');
    const mx = niceMax(Math.max(...bins.map(x => x[1]))), g = w / bins.length, Y = v => t + h - h * v / mx;
    for (let k = 0; k <= 4; k++) { const y = Y(mx * k / 4); el('line', { x1: l, x2: l + w, y1: y, y2: y, stroke: css('grid'), 'stroke-dasharray': k ? '2 3' : '' }, s); txt(s, l - 5, y + 3.5, compact(mx * k / 4), { 'text-anchor': 'end' }); }
    const every = Math.ceil(bins.length / Math.max(1, Math.floor(w / 34)));
    bins.forEach(([x, c], i) => {
      const r2 = el('rect', { x: l + g * i + 0.8, y: Y(c), width: Math.max(1, g - 1.6), height: t + h - Y(c), fill: spec.colorOf ? spec.colorOf(x) : css('purchase'), rx: 1.5 }, s);
      hover(r2, `<b>${spec.xlab ? spec.xlab(x) : x}</b><div>${nf(c)} ${spec.unit || ''}</div>`, spec.onClick && (() => spec.onClick(x)));
      if (i % every === 0) txt(s, l + g * i + g / 2, H - b + 14, spec.xlab ? spec.xlab(x) : x, { 'text-anchor': 'middle' });
    });
    (spec.marks || []).forEach(([x, lab, col]) => {
      const i = bins.findIndex(b2 => b2[0] >= x); if (i < 0) return;
      const xx = l + g * i + g / 2; el('line', { x1: xx, x2: xx, y1: t, y2: t + h, stroke: col, 'stroke-width': 1.6, 'stroke-dasharray': '5 3' }, s);
      txt(s, xx + 4, t + 11, lab, { fill: col, 'font-weight': 700 });
    });
    if (spec.title) txt(s, l + w / 2, H - 2, spec.title, { 'text-anchor': 'middle', 'font-size': 9.5 });
  }

  /* Waterfall: steps [{label,v,kind:'total'|'up'|'down'}] */
  function waterfall(host, spec) {
    const [s, W, H] = svgOf(host), l = 58, r = 12, t = 14, b = 30, w = W - l - r, h = H - t - b;
    let run = 0; const bars = spec.steps.map(st => { let y0, y1; if (st.kind === 'total') { y0 = 0; y1 = st.v; run = st.v; } else { y0 = run; run += st.v; y1 = run; } return { ...st, y0, y1 }; });
    const mx = niceMax(Math.max(...bars.map(x => Math.max(x.y0, x.y1)))), Y = v => t + h - h * v / mx, g = w / bars.length;
    for (let k = 0; k <= 4; k++) { const y = Y(mx * k / 4); el('line', { x1: l, x2: l + w, y1: y, y2: y, stroke: css('grid'), 'stroke-dasharray': k ? '2 3' : '' }, s); txt(s, l - 5, y + 3.5, compact(mx * k / 4), { 'text-anchor': 'end' }); }
    bars.forEach((x, i) => {
      const bx = l + g * i + g * 0.18, bw = g * 0.64, col = x.kind === 'total' ? css('profit') : x.v >= 0 ? css('purchase') : css('sales');
      const rr = el('rect', { x: bx, y: Y(Math.max(x.y0, x.y1)), width: bw, height: Math.max(1, Math.abs(Y(x.y0) - Y(x.y1))), fill: col, rx: 2 }, s);
      hover(rr, `<b>${esc(x.label)}</b><div>${x.v >= 0 && x.kind !== 'total' ? '+' : ''}${nf(x.v)} ${spec.unit || ''}</div>${x.note ? `<small>${x.note}</small>` : ''}`);
      txt(s, bx + bw / 2, Y(Math.max(x.y0, x.y1)) - 5, (x.kind !== 'total' && x.v > 0 ? '+' : '') + compact(x.v), { 'text-anchor': 'middle', fill: css('ink'), 'font-weight': 700 });
      txt(s, bx + bw / 2, H - b + 15, x.label, { 'text-anchor': 'middle', fill: css('ink') });
      if (i < bars.length - 1) el('line', { x1: bx + bw, x2: bx + g, y1: Y(x.y1), y2: Y(x.y1), stroke: css('muted'), 'stroke-dasharray': '2 2' }, s);
    });
  }

  /* Lịch nhiệt theo ngày: days [[date, hasSales, hasRecv, value]] */
  function calendar(host, spec) {
    const [s, W, H] = svgOf(host), days = spec.days, first = new Date(days[0][0] + 'T00:00:00'), off = (first.getDay() + 6) % 7;
    const cols = Math.ceil((days.length + off) / 7), l = 26, t = 18, cs = Math.max(6, Math.min((W - l - 6) / cols, (H - t - 26) / 7));
    const mx = Math.max(...days.map(d => d[3]));
    ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'].forEach((d, i) => txt(s, l - 4, t + cs * i + cs * 0.72, d, { 'text-anchor': 'end', 'font-size': 9 }));
    days.forEach((d, i) => {
      const p = i + off, x = l + Math.floor(p / 7) * cs, y = t + (p % 7) * cs, dt = new Date(d[0] + 'T00:00:00');
      if (dt.getDate() === 1) txt(s, x, t - 6, 'T' + (dt.getMonth() + 1), { 'font-size': 9 });
      const rr = el('rect', { x: x + 0.7, y: y + 0.7, width: cs - 1.4, height: cs - 1.4, rx: 2, fill: d[1] ? css('purchase') : css('bad'), 'fill-opacity': d[1] ? 0.12 + 0.88 * d[3] / mx : 1, stroke: d[2] ? 'none' : css('ink'), 'stroke-width': d[2] ? 0 : 1.2 }, s);
      hover(rr, `<b>${dt.toLocaleDateString('vi-VN', { weekday: 'long', day: '2-digit', month: '2-digit' })}</b><div>Doanh thu: <b>${d[1] ? nf(d[3]) + ' USD' : 'không có dòng bán'}</b></div><div>${d[2] ? 'Có nhận hàng' : 'Không nhận hàng'}</div>`, spec.onClick && (() => spec.onClick(dt.getMonth() + 1)));
    });
    const ly = t + cs * 7 + 14;
    el('rect', { x: l, y: ly - 9, width: 10, height: 10, fill: css('bad'), rx: 2 }, s); txt(s, l + 14, ly, 'Không có dòng bán');
    el('rect', { x: l + 130, y: ly - 9, width: 10, height: 10, fill: 'none', stroke: css('ink'), rx: 2 }, s); txt(s, l + 144, ly, 'Không nhận hàng');
    txt(s, l + 260, ly, 'Ô đậm = doanh thu cao · bấm 1 ngày để lọc tháng đó');
  }

  return { category, histogram, waterfall, calendar, tooltip, css, nf, compact, empty };
})();
