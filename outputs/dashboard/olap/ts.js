/* Phân tích chuỗi thời gian cho dashboard VPA 2024 (hàm thuần, không đụng DOM; chạy được trong Node để kiểm thử).
 * Đầu vào: chuỗi doanh thu (hoặc số chai) theo ngày, Float64Array(366), NaN = ngày cả chuỗi không giao dịch.
 * Ký hiệu và công thức thống kê theo giáo trình Nguyên lý thống kê (NEU): tốc độ phát triển bình quân,
 * chỉ số thời vụ I = ȳ_i / ȳ_0 × 100. Dự báo: san bằng mũ (Hyndman & Athanasopoulos, Forecasting: Principles and Practice, 3rd ed.,
 * chương 8: ETS(A,Ad,N) = Holt, ETS(A,Ad,A) = Holt-Winters cộng tính, xu hướng tắt dần φ); đường cơ sở Naive mùa vụ;
 * kiểm định cuốn chiếu (rolling origin, mục 5.10); khoảng dự báo 95% bằng mô phỏng đường đi (mục 8.7).
 * Bất thường: phân rã cổ điển nhân tính (xu hướng × mùa vụ tuần) rồi điểm z bền vững (Iglewicz & Hoaglin, 1993: |z| ≥ 3,5).
 */
'use strict';
const TS = (() => {
  const Y0 = Date.UTC(2024, 0, 1), DAY = 864e5;
  const date = d => new Date(Y0 + d * DAY);
  /** 0 = Thứ 2 … 6 = Chủ nhật (01/01/2024 là thứ 2) */
  const wd = d => ((d % 7) + 7) % 7;
  const WD = ['Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật'], WDS = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];
  const p2 = n => String(n).padStart(2, '0');
  const ym = d => { const t = date(d); return (t.getUTCFullYear() - 2024) * 12 + t.getUTCMonth(); }; // 0 = 01/2024, 12 = 01/2025
  const dayLab = (d, year = false) => { const t = date(d); return `${p2(t.getUTCDate())}/${p2(t.getUTCMonth() + 1)}${year || t.getUTCFullYear() !== 2024 ? '/' + t.getUTCFullYear() : ''}`; };
  const monLab = k => k < 12 ? `T${k + 1}` : `T${k - 11}/${2024 + Math.floor(k / 12)}`;
  const ok = v => v != null && !Number.isNaN(v);
  const mean = a => { let s = 0, n = 0; for (const v of a) if (ok(v)) { s += v; n++; } return n ? s / n : NaN; };
  const median = a => { const b = a.filter(ok).sort((x, y) => x - y); if (!b.length) return NaN; const h = (b.length - 1) / 2; return (b[Math.floor(h)] + b[Math.ceil(h)]) / 2; };

  // ------------------------------------------------------------ cấp thời gian: Ngày → Tuần → Tháng → Quý
  const GRAINS = { d: 'Ngày', w: 'Tuần', m: 'Tháng', q: 'Quý' };
  /** Gộp chuỗi ngày [d0, d1] thành các kỳ. Tuần bắt đầu thứ 2 (tuần 1 = 01–07/01). Kỳ thiếu ngày được đánh dấu partial. */
  function periods(y, grain, d0 = 0, d1 = y.length - 1) {
    const key = { d: d => d, w: d => Math.floor(d / 7), m: ym, q: d => Math.floor(ym(d) / 3) }[grain];
    const out = [];
    let cur = null;
    for (let d = d0; d <= d1; d++) {
      const k = key(d);
      if (!cur || cur.key !== k) {
        cur = { key: k, from: d, to: d, sum: 0, nOpen: 0, nDays: 0 }; out.push(cur);
      }
      cur.to = d; cur.nDays++;
      if (ok(y[d])) { cur.sum += y[d]; cur.nOpen++; }
    }
    for (const p of out) {
      p.value = p.nOpen ? p.sum : null;
      // kỳ bị cắt bởi biên dữ liệu (tuần 52 chỉ có 30–31/12) hoặc bởi khung đang xem
      const full = { d: 1, w: 7, m: new Date(Date.UTC(2024, p.key + 1, 0)).getUTCDate(), q: null }[grain];
      p.partial = grain === 'q' ? false : p.nDays < full;
      p.label = grain === 'd' ? dayLab(p.from) : grain === 'w' ? `Tuần ${p.key + 1}` : grain === 'm' ? monLab(p.key) : `Q${(p.key % 4) + 1}${p.key >= 4 ? '/' + (2024 + Math.floor(p.key / 4)) : ''}`;
      p.range = grain === 'd' ? `${WD[wd(p.from)]}, ${dayLab(p.from, true)}` : `${dayLab(p.from)}–${dayLab(p.to, true)}`;
    }
    return out;
  }

  // ------------------------------------------------------------ xu hướng
  /** Hồi quy tuyến tính y = a + b t (t = 0..n−1, bỏ giá trị null). Trả cả sai số chuẩn của b để kiểm định xu hướng. */
  function linreg(ys) {
    const pts = ys.map((v, i) => [i, v]).filter(p => ok(p[1]));
    const n = pts.length; if (n < 3) return null;
    const mx = pts.reduce((a, p) => a + p[0], 0) / n, my = pts.reduce((a, p) => a + p[1], 0) / n;
    let sxx = 0, sxy = 0, syy = 0;
    for (const [x, v] of pts) { sxx += (x - mx) ** 2; sxy += (x - mx) * (v - my); syy += (v - my) ** 2; }
    const b = sxy / sxx, a = my - b * mx, sse = Math.max(0, syy - b * sxy);
    const se = Math.sqrt(sse / (n - 2) / sxx), r2 = syy ? 1 - sse / syy : 0;
    return { a, b, r2, se, t: se ? b / se : Infinity, n, mean: my, fit: i => a + b * i };
  }
  /** Trung bình trượt k kỳ (trượt lùi: kỳ hiện tại và k − 1 kỳ trước). */
  const ma = (ys, k = 3) => ys.map((_, i) => { if (i < k - 1) return null; const w = ys.slice(i - k + 1, i + 1); return w.every(ok) ? w.reduce((a, b) => a + b, 0) / k : null; });
  /** Tốc độ phát triển bình quân t̄ = (y_n / y_1)^(1/(n−1)); tốc độ tăng bình quân = t̄ − 1 (đơn vị %). */
  function avgGrowth(ys) {
    const v = ys.filter(ok); if (v.length < 2 || v[0] <= 0 || v.at(-1) <= 0) return null;
    return { first: v[0], last: v.at(-1), n: v.length, rate: ((v.at(-1) / v[0]) ** (1 / (v.length - 1)) - 1) * 100 };
  }
  /** Giai đoạn tăng/giảm liên tiếp: chuỗi các kỳ thay đổi cùng dấu (≥ minLen lần liên tiếp). */
  function runs(ys, minLen = 2) {
    const out = []; let cur = null;
    for (let i = 1; i < ys.length; i++) {
      if (!ok(ys[i]) || !ok(ys[i - 1]) || ys[i] === ys[i - 1]) { cur = null; continue; }
      const dir = ys[i] > ys[i - 1] ? 1 : -1;
      if (cur && cur.dir === dir) { cur.to = i; cur.len++; } else { cur = { dir, from: i - 1, to: i, len: 1 }; out.push(cur); }
    }
    return out.filter(r => r.len >= minLen).map(r => ({ ...r, chg: ys[r.from] ? (ys[r.to] / ys[r.from] - 1) * 100 : null }));
  }
  /** Đỉnh/đáy: cực trị địa phương (lớn/nhỏ hơn cả hai kỳ kề), giữ k đỉnh cao nhất và k đáy thấp nhất; luôn gồm max/min toàn kỳ. */
  function extrema(ys, k = 3) {
    const idx = ys.map((v, i) => i).filter(i => ok(ys[i]));
    if (idx.length < 3) return { peaks: [], troughs: [] };
    const nb = (i, s) => [ys[i - 1], ys[i + 1]].filter(ok).every(v => s * (ys[i] - v) > 0);
    const pk = idx.filter(i => nb(i, 1)), tr = idx.filter(i => nb(i, -1));
    const top = (arr, s) => [...arr].sort((a, b) => s * (ys[b] - ys[a])).slice(0, k);
    return { peaks: top(pk, 1).sort((a, b) => a - b), troughs: top(tr, -1).sort((a, b) => a - b) };
  }
  /** Phân loại xu hướng: dốc có ý nghĩa (|t| ≥ 2) và đủ lớn (≥ 0,5% trung bình mỗi kỳ) mới gọi là tăng/giảm. */
  function trendClass(lr) {
    if (!lr) return { dir: 0, rel: null };
    const rel = lr.mean ? lr.b / lr.mean * 100 : 0;
    return { dir: Math.abs(lr.t) >= 2 && Math.abs(rel) >= 0.5 ? Math.sign(lr.b) : 0, rel };
  }

  // ------------------------------------------------------------ mùa vụ theo thứ trong tuần
  /** Trung bình theo thứ (chia cho số ngày có mở cửa của thứ đó), chỉ số thời vụ I_w = ȳ_w / ȳ_0 × 100. */
  function weekday(y, d0 = 0, d1 = y.length - 1) {
    const s = Array(7).fill(0), n = Array(7).fill(0); let S = 0, N = 0;
    for (let d = d0; d <= d1; d++) if (ok(y[d])) { s[wd(d)] += y[d]; n[wd(d)]++; S += y[d]; N++; }
    const avg = s.map((v, i) => n[i] ? v / n[i] : null), y0 = N ? S / N : null;
    const idx = avg.map(v => v == null || !y0 ? null : v / y0 * 100);
    const we = [5, 6], wk = [0, 1, 2, 3, 4];
    const sum = (ks, a) => ks.reduce((t, k) => t + a[k], 0);
    const avgWe = sum(we, n) ? sum(we, s) / sum(we, n) : null, avgWk = sum(wk, n) ? sum(wk, s) / sum(wk, n) : null;
    const valid = idx.map((v, i) => i).filter(i => idx[i] != null);
    const hi = valid.length ? valid.reduce((a, b) => (avg[b] > avg[a] ? b : a)) : null, lo = valid.length ? valid.reduce((a, b) => (avg[b] < avg[a] ? b : a)) : null;
    return { avg, n, idx, y0, N, avgWe, avgWk, weGap: avgWe != null && avgWk ? (avgWe / avgWk - 1) * 100 : null, hi, lo, range: hi != null ? idx[hi] - idx[lo] : null };
  }
  /** Lưới tháng × thứ: trung bình doanh thu một ngày của mỗi ô. */
  function heat(y) {
    const s = Array.from({ length: 12 }, () => Array(7).fill(0)), n = Array.from({ length: 12 }, () => Array(7).fill(0));
    for (let d = 0; d < y.length; d++) if (ok(y[d])) { const m = ym(d); s[m][wd(d)] += y[d]; n[m][wd(d)]++; }
    return { avg: s.map((r, m) => r.map((v, w) => n[m][w] ? v / n[m][w] : null)), n };
  }

  // ------------------------------------------------------------ phân rã cổ điển (nhân tính) và bất thường
  /** Xu hướng T_t: trung vị 6 ngày lân cận (±3, bỏ chính ngày t) đã khử mùa vụ; mùa vụ S_w: trung bình y/MA7 theo thứ (cửa sổ đủ 7 ngày), chuẩn hóa TB = 1.
   *  Kỳ vọng E_t = T_t × S_w. Bỏ chính ngày t khỏi xu hướng để một ngày bất thường không tự kéo kỳ vọng về phía nó. */
  function decompose(y) {
    const n = y.length, r = Array.from({ length: 7 }, () => []);
    for (let t = 3; t < n - 3; t++) {
      let s = 0, c = 0; for (let j = t - 3; j <= t + 3; j++) if (ok(y[j])) { s += y[j]; c++; }
      if (c === 7 && s > 0 && ok(y[t])) r[wd(t)].push(y[t] / (s / 7));
    }
    let S = r.map(a => a.length ? median(a) : 1); const sm = S.reduce((a, b) => a + b, 0) / 7; S = S.map(v => v / sm);
    const T = new Float64Array(n).fill(NaN), E = new Float64Array(n).fill(NaN);
    for (let t = 0; t < n; t++) {
      const nb = []; for (let j = t - 3; j <= t + 3; j++) if (j !== t && j >= 0 && j < n && ok(y[j]) && S[wd(j)] > 0) nb.push(y[j] / S[wd(j)]);
      if (nb.length >= 3) { T[t] = median(nb); E[t] = T[t] * S[wd(t)]; }
    }
    // độ mạnh mùa vụ F_s = max(0, 1 − Var(phần dư)/Var(mùa vụ + phần dư)) trên chuỗi đã khử xu hướng (Wang, Smith & Hyndman, 2006)
    const det = [], rem = [];
    for (let t = 0; t < n; t++) if (ok(y[t]) && T[t] > 0) { det.push(y[t] / T[t]); rem.push(y[t] / T[t] / S[wd(t)]); }
    const vr = a => { const m = mean(a); return a.reduce((s, v) => s + (v - m) ** 2, 0) / Math.max(1, a.length - 1); };
    const Fs = det.length > 14 && vr(det) > 0 ? Math.max(0, 1 - vr(rem) / vr(det)) : 0;
    return { T, E, S, Fs };
  }
  /** Điểm z bền vững trên sai lệch tương đối p_t = y_t/E_t − 1: z = 0,6745 (p − trung vị) / MAD. */
  function anomalies(y, thr = 3.5) {
    const dc = decompose(y), n = y.length, p = new Float64Array(n).fill(NaN);
    for (let t = 0; t < n; t++) if (ok(y[t]) && dc.E[t] > 0) p[t] = y[t] / dc.E[t] - 1;
    const pv = [...p].filter(ok), med = median(pv), mad = median(pv.map(v => Math.abs(v - med)));
    const z = new Float64Array(n).fill(NaN);
    if (mad > 0) for (let t = 0; t < n; t++) if (ok(p[t])) z[t] = 0.6745 * (p[t] - med) / mad;
    const list = [];
    for (let t = 0; t < n; t++) if (ok(z[t]) && Math.abs(z[t]) >= thr) list.push({ d: t, y: y[t], e: dc.E[t], diff: y[t] - dc.E[t], pct: p[t] * 100, z: z[t] });
    return { ...dc, p, z, med, mad, thr, list };
  }

  // ------------------------------------------------------------ dự báo: Naive mùa vụ, Holt, Holt-Winters (ETS cộng tính)
  const M = 7;
  // lưới tham số (α, β, γ, φ); φ < 1: xu hướng tắt dần (Gardner & McKenzie, FPP mục 8.2), φ = 1: Holt tuyến tính cổ điển
  const GRID_A = [0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.8], GRID_B = [0, 0.005, 0.03, 0.1], GRID_G = [0, 0.05, 0.1, 0.2, 0.4], GRID_PHI = [0.8, 0.9, 0.95, 0.98, 1];
  function initState(y, n, seasonal) {
    const w1 = [], w2 = []; for (let t = 0; t < Math.min(n, 14); t++) if (ok(y[t])) (t < 7 ? w1 : w2).push(y[t]);
    const l = mean(w1.length ? w1 : [0]), b = w2.length && w1.length ? (mean(w2) - l) / 7 : 0;
    const s = new Float64Array(M); if (seasonal) for (let t = 0; t < M; t++) s[t] = ok(y[t]) ? y[t] - l : 0;
    return { l, b, s };
  }
  /** Chạy ETS trên y[0..n−1] (NaN: không cập nhật theo sai số). Trả SSE một bước, số quan sát, trạng thái cuối. */
  function runETS(y, n, p, seasonal) {
    let { l, b, s } = initState(y, n, seasonal); s = Float64Array.from(s);
    let sse = 0, cnt = 0;
    for (let t = 0; t < n; t++) {
      const st = seasonal ? s[t % M] : 0, f = l + p.phi * b + st, e = ok(y[t]) ? y[t] - f : 0;
      if (ok(y[t]) && t >= M) { sse += e * e; cnt++; }
      const l1 = l + p.phi * b + p.a * e; b = p.phi * b + p.b * e; l = l1;
      if (seasonal) s[t % M] = st + p.g * e;
    }
    return { sse, cnt, l, b, s, n };
  }
  const grids = { a: GRID_A, b: GRID_B, g: GRID_G, phi: GRID_PHI };
  function fitETS(y, n, seasonal, fixed = {}) {
    const candidates = k => fixed[k] == null ? grids[k] : [fixed[k]];
    let best = null;
    for (const a of candidates("a")) for (const bb of candidates("b")) {
      if (bb > a) continue;
      for (const g of seasonal ? candidates("g") : [0]) {
        if (g + a > 1) continue;
        for (const phi of candidates("phi")) {
          const r = runETS(y, n, { a, b: bb, g, phi }, seasonal);
          if (!best || r.sse < best.sse) best = { ...r, p: { a, b: bb, g, phi } };
        }
      }
    }
    const k = seasonal ? 4 + 2 + M : 3 + 2;
    best.sigma = Math.sqrt(best.sse / Math.max(1, best.cnt - k));
    return best;
  }
  /** Naive mùa vụ tuần: ŷ_{T+h} = y của cùng thứ gần nhất. σ từ sai số một bước trong mẫu. */
  function fitNaive(y, n) {
    const last = Array(M).fill(NaN); let sse = 0, cnt = 0;
    for (let t = 0; t < n; t++) { const f = last[t % M]; if (ok(y[t])) { if (ok(f)) { sse += (y[t] - f) ** 2; cnt++; } last[t % M] = y[t]; } }
    return { last, sigma: Math.sqrt(sse / Math.max(1, cnt - 1)), n, p: {} };
  }
  const MODELS = {
    naive: { label: 'Naive mùa vụ', short: 'Naive', fit: (y, n) => fitNaive(y, n) },
    holt: { label: 'Holt (xu hướng tắt dần)', short: 'Holt', fit: (y, n, fixed) => fitETS(y, n, false, fixed) },
    hw: { label: 'Holt-Winters (xu hướng tắt dần, mùa vụ tuần)', short: 'Holt-Winters', fit: (y, n, fixed) => fitETS(y, n, true, fixed) },
  };
  /** Dự báo điểm h = 1..H bước sau ngày n−1. */
  function point(id, f, H) {
    if (f.ml) return f.point(H);
    const out = new Float64Array(H); let ph = 0;
    for (let h = 1; h <= H; h++) {
      const t = f.n + h - 1; if (id !== 'naive') ph += f.p.phi ** h; // φ_h = φ + φ² + … + φ^h
      out[h - 1] = Math.max(0, id === 'naive' ? f.last[t % M] : f.l + ph * f.b + (id === 'hw' ? f.s[t % M] : 0));
    }
    return out;
  }
  // bộ sinh số ngẫu nhiên có hạt giống (mulberry32) + Box–Muller → kết quả lặp lại được giữa các lần vẽ
  function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  /** Mô phỏng R đường đi với sai số N(0, σ²) đưa ngược vào phương trình trạng thái. Trả mảng R × H. */
  function simulate(id, f, H, R = 1000, seed = 7) {
    if (f.ml) return f.simulate(H, Math.min(R, 300), seed);
    const u = rng(seed), gauss = () => { let a = 0; while (!a) a = u(); return Math.sqrt(-2 * Math.log(a)) * Math.cos(2 * Math.PI * u()); };
    const paths = [];
    for (let r = 0; r < R; r++) {
      const out = new Float64Array(H);
      if (id === 'naive') {
        const last = [...f.last];
        for (let h = 0; h < H; h++) { const t = f.n + h, v = last[t % M] + f.sigma * gauss(); out[h] = v; last[t % M] = v; }
      } else {
        let l = f.l, b = f.b; const s = Float64Array.from(f.s);
        for (let h = 0; h < H; h++) {
          const t = f.n + h, st = id === 'hw' ? s[t % M] : 0, e = f.sigma * gauss();
          out[h] = l + f.p.phi * b + st + e; const l1 = l + f.p.phi * b + f.p.a * e; b = f.p.phi * b + f.p.b * e; l = l1; if (id === 'hw') s[t % M] = st + f.p.g * e;
        }
      }
      paths.push(out);
    }
    return paths;
  }
  const quantile = (a, q) => { const b = [...a].sort((x, y) => x - y), h = (b.length - 1) * q, lo = Math.floor(h); return b[lo] + (h - lo) * ((b[lo + 1] ?? b[lo]) - b[lo]); };

  // ------------------------------------------------------------ đánh giá độ chính xác
  /** Kiểm định cuốn chiếu: gốc dự báo o = 156, 186, …, 276; mỗi gốc huấn luyện trên [0, o), dự báo H = 90 ngày.
   *  Gốc cuối là phép chia huấn luyện / kiểm định theo thứ tự thời gian (kiểm định 276–365 = 03/10–31/12). */
  const H = 90, ORIGINS = [156, 186, 216, 246, 276];
  function metrics(pairs) {
    let ae = 0, se = 0, ay = 0, n = 0;
    for (const [a, f] of pairs) if (ok(a) && ok(f)) { ae += Math.abs(a - f); se += (a - f) ** 2; ay += Math.abs(a); n++; }
    return n ? { mae: ae / n, rmse: Math.sqrt(se / n), wape: ay ? ae / ay * 100 : null, n } : null;
  }
  /** Điều kiện dữ liệu đủ để dự báo. */
  function adequacy(y) {
    let open = 0, pos = 0, recent = 0;
    for (let d = 0; d < y.length; d++) if (ok(y[d])) { open++; if (y[d] > 0) { pos++; if (d >= y.length - 28) recent++; } }
    const reasons = [];
    if (pos < 180) reasons.push(`chỉ ${pos} ngày có bán (cần ít nhất 180)`);
    if (recent < 14) reasons.push(`4 tuần cuối năm chỉ ${recent} ngày có bán (cần ít nhất 14)`);
    return { ok: !reasons.length, open, pos, reasons };
  }
  /** Toàn bộ quy trình dự báo cho một chuỗi ngày. */
  function forecast(y, opt = {}) {
    const n = y.length, adq = adequacy(y);
    if (!adq.ok) return { adq };
    const fixed = opt.fixed || {};
    for (const [k, v] of Object.entries(fixed)) {
      if (!Object.hasOwn(grids, k) || !grids[k].includes(v)) throw new RangeError('Tham số không thuộc lưới');
    }
    if (fixed.b > fixed.a || fixed.g + fixed.a > 1) throw new RangeError('Tham số không tương thích');
    const dc = decompose(y), hwOk = dc.Fs >= 0.25; // Holt-Winters chỉ dùng khi chuỗi ngày có mùa vụ tuần đủ rõ
    const ml = typeof TSML !== 'undefined' && opt.ml !== false ? Object.keys(TSML.MODELS) : [];
    for (const k of ml) MODELS[k] = TSML.MODELS[k];
    const ids = ['naive', 'holt', ...(hwOk ? ['hw'] : []), ...ml];
    const cv = {};
    for (const id of ids) {
      const pairs = [], folds = [];
      for (const o of ORIGINS) {
        const f = MODELS[id].fit(y, o, fixed), pf = point(id, f, Math.min(H, n - o));
        const fp = []; for (let h = 0; h < pf.length; h++) { pairs.push([y[o + h], pf[h]]); fp.push([y[o + h], pf[h]]); }
        folds.push({ o, pred: pf, m: metrics(fp) });
      }
      cv[id] = { all: metrics(pairs), folds };
    }
    const best = ids.reduce((a, b) => (cv[b].all.wape < cv[a].all.wape ? b : a));
    const fits = {}, fc = {};
    for (const id of ids) {
      const f = MODELS[id].fit(y, n, fixed); if (f.ml) f.scale = Math.max(1, cv[id].all.rmse / f.sigma);
      const pt = point(id, f, H), paths = simulate(id, f, H, opt.R || 1000);
      const lo = new Float64Array(H), hi = new Float64Array(H);
      for (let h = 0; h < H; h++) { const col = paths.map(p => p[h]); lo[h] = Math.max(0, quantile(col, 0.025)); hi[h] = Math.max(0, quantile(col, 0.975)); }
      // tổng theo tháng 2025: khoảng 95% lấy trên tổng của từng đường đi (không cộng cận của từng ngày)
      const months = [];
      for (let d = n, k = 0; k < H; ) { const m = ym(d); const st = k; while (k < H && ym(n + k) === m) k++; const sums = paths.map(p => { let s = 0; for (let j = st; j < k; j++) s += p[j]; return s; }); let s = 0; for (let j = st; j < k; j++) s += pt[j]; months.push({ m, from: n + st, to: n + k - 1, point: Math.max(0, s), lo: Math.max(0, quantile(sums, 0.025)), hi: Math.max(0, quantile(sums, 0.975)) }); d = n + k; }
      const tot = paths.map(p => p.reduce((a, b) => a + b, 0));
      fits[id] = f;
      fc[id] = { point: pt, lo, hi, months, total: { point: Math.max(0, pt.reduce((a, b) => a + b, 0)), lo: Math.max(0, quantile(tot, 0.025)), hi: Math.max(0, quantile(tot, 0.975)) } };
    }
    return { adq, ids, best, cv, fits, fc, Fs: dc.Fs, hwOk, H, n, origins: ORIGINS };
  }

  return { grids, date, wd, WD, WDS, ym, dayLab, monLab, GRAINS, periods, linreg, ma, avgGrowth, runs, extrema, trendClass, weekday, heat, decompose, anomalies, forecast, metrics, adequacy, MODELS, H, ORIGINS, ok, median, mean };
})();
if (typeof module !== 'undefined') module.exports = TS;
