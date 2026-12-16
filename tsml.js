/* Kỹ thuật chuỗi thời gian chuyên dụng và học máy cho dashboard VPA 2024 (hàm thuần, không đụng DOM).
 * Chọn theo đặc điểm EDA của chuỗi doanh thu ngày 2024:
 *  - mùa vụ tuần mạnh (T2–T3 cao, T5–T6 thấp), xu hướng tăng và hai đỉnh tháng 7, tháng 12, chỉ 1 năm dữ liệu, thiếu 27/03 và 24/11,
 *    có ngày lễ (04/07, Thanksgiving, 24–25/12, 31/12).
 * Kỹ thuật:
 *  1. STL (Cleveland và cộng sự, 1990): phân rã xu hướng + mùa vụ tuần + phần dư bằng LOESS, có trọng số bền vững.
 *  2. Phát hiện mùa vụ: ACF có dải ±1,96/√n, kiểm định Ljung–Box, periodogram (chu kỳ trội), Kruskal–Wallis theo thứ,
 *     độ mạnh xu hướng và mùa vụ F_T, F_S (Wang, Smith và Hyndman, 2006).
 *  3. Bất thường: S-H-ESD (Hochenbaum, Vallis và Kejariwal, 2017) = Generalized ESD của Rosner (1983) trên phần dư STL, dùng trung vị và MAD.
 *  4. Dự báo học máy, dự báo đệ quy với đặc trưng lịch (thứ, ngày lễ), độ trễ 7–28 ngày và trung bình trượt:
 *     Ridge (hồi quy tuyến tính có phạt L2), Gradient Boosting (cây hồi quy trên phần dư Ridge, Friedman 2001),
 *     NNAR (mạng nơ-ron truyền thẳng 1 lớp ẩn, trung bình 3 mạng, Hyndman và Athanasopoulos, FPP mục 12.4).
 *     Khoảng dự báo 95% bằng mô phỏng đường đi với phần dư bootstrap.
 */
'use strict';
const TSML = (() => {
  const ok = v => v != null && !Number.isNaN(v);
  const Y0 = Date.UTC(2024, 0, 1), DAY = 864e5;
  const wd = d => ((d % 7) + 7) % 7;
  const median = a => { const b = a.filter(ok).sort((x, y) => x - y); if (!b.length) return NaN; const h = (b.length - 1) / 2; return (b[Math.floor(h)] + b[Math.ceil(h)]) / 2; };
  const mean = a => { let s = 0, n = 0; for (const v of a) if (ok(v)) { s += v; n++; } return n ? s / n : NaN; };
  const variance = a => { const b = a.filter(ok), m = mean(b); return b.length > 1 ? b.reduce((s, v) => s + (v - m) ** 2, 0) / (b.length - 1) : 0; };
  function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

  // ------------------------------------------------------------ phân phối (cho kiểm định)
  function normInv(p) { // Acklam
    const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239];
    const b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
    const c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
    const d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
    const pl = 0.02425;
    if (p < pl) { const q = Math.sqrt(-2 * Math.log(p)); return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1); }
    if (p > 1 - pl) return -normInv(1 - p);
    const q = p - 0.5, r = q * q;
    return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
  }
  const normCdf = x => { const t = 1 / (1 + 0.2316419 * Math.abs(x)), d = 0.3989423 * Math.exp(-x * x / 2), p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274)))); return x > 0 ? 1 - p : p; };
  const normPdf = x => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
  /** Phân vị Student t bằng khai triển Cornish–Fisher (sai số < 1e-4 khi ν ≥ 10). */
  function tInv(p, nu) {
    const z = normInv(p), z3 = z ** 3, z5 = z ** 5, z7 = z ** 7;
    return z + (z3 + z) / (4 * nu) + (5 * z5 + 16 * z3 + 3 * z) / (96 * nu * nu) + (3 * z7 + 19 * z5 + 17 * z3 - 15 * z) / (384 * nu ** 3);
  }
  function lnGamma(x) { const g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5]; let y = x, t = x + 5.5; t -= (x + 0.5) * Math.log(t); let s = 1.000000000190015; for (const c of g) s += c / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
  /** P(a, x): hàm gamma chuẩn hóa dưới (chuỗi hoặc liên phân số). */
  function gammaP(a, x) {
    if (x <= 0) return 0;
    if (x < a + 1) { let s = 1 / a, d = s; for (let n = 1; n < 500; n++) { d *= x / (a + n); s += d; if (Math.abs(d) < Math.abs(s) * 1e-12) break; } return s * Math.exp(-x + a * Math.log(x) - lnGamma(a)); }
    let b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
    for (let i = 1; i < 500; i++) { const an = -i * (i - a); b += 2; d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300; c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; const del = d * c; h *= del; if (Math.abs(del - 1) < 1e-12) break; }
    return 1 - Math.exp(-x + a * Math.log(x) - lnGamma(a)) * h;
  }
  const chi2Sf = (x, k) => Math.max(0, 1 - gammaP(k / 2, x / 2));

  // ------------------------------------------------------------ tiện ích chuỗi
  /** Nội suy tuyến tính các ngày thiếu (chỉ để tính toán phân rã; không thay dữ liệu hiển thị). */
  function fill(y) {
    const x = Float64Array.from(y), n = x.length;
    for (let t = 0; t < n; t++) if (!ok(x[t])) {
      let a = t - 1; while (a >= 0 && !ok(x[a])) a--;
      let b = t + 1; while (b < n && !ok(y[b])) b++;
      x[t] = a >= 0 && b < n ? x[a] + (y[b] - x[a]) * (t - a) / (b - a) : a >= 0 ? x[a] : b < n ? y[b] : 0;
    }
    return x;
  }

  // ------------------------------------------------------------ 1. STL
  /** LOESS bậc 1 trên các điểm cách đều x = 0..m−1, tính tại các vị trí xs (có thể ngoài khoảng), cửa sổ q điểm, trọng số ngoài rw. */
  function loess(ys, q, xs, rw) {
    const m = ys.length, out = new Float64Array(xs.length);
    for (let k = 0; k < xs.length; k++) {
      const x = xs[k];
      let lo = Math.max(0, Math.min(m - q, Math.round(x - (q - 1) / 2))), hi = Math.min(m - 1, lo + q - 1);
      lo = Math.max(0, hi - q + 1);
      let dmax = Math.max(x - lo, hi - x); if (q > m) dmax += (q - m) / 2; dmax = Math.max(dmax, 1);
      let sw = 0, sx = 0, sy = 0, sxx = 0, sxy = 0;
      for (let j = lo; j <= hi; j++) {
        const u = Math.abs(j - x) / (dmax * 1.0001); if (u >= 1) continue;
        const w = (1 - u ** 3) ** 3 * (rw ? rw[j] : 1); if (w <= 0) continue;
        sw += w; sx += w * j; sy += w * ys[j]; sxx += w * j * j; sxy += w * j * ys[j];
      }
      if (sw <= 0) { out[k] = ys[Math.max(0, Math.min(m - 1, Math.round(x)))]; continue; }
      const mx = sx / sw, my = sy / sw, vx = sxx / sw - mx * mx;
      out[k] = vx > 1e-12 ? my + (sxy / sw - mx * my) / vx * (x - mx) : my;
    }
    return out;
  }
  const maN = (a, k) => { const out = new Float64Array(a.length - k + 1); let s = 0; for (let i = 0; i < a.length; i++) { s += a[i]; if (i >= k) s -= a[i - k]; if (i >= k - 1) out[i - k + 1] = s / k; } return out; };
  /** STL cộng tính với chu kỳ np (mặc định 7 ngày). ns: cửa sổ mùa vụ, nt: cửa sổ xu hướng. */
  function stl(y0, { np = 7, ns = 7, nt = null, inner = 2, outer = 1 } = {}) {
    const y = fill(y0), n = y.length;
    nt = nt || (() => { let v = Math.ceil(1.5 * np / (1 - 1.5 / ns)); return v % 2 ? v : v + 1; })();
    const nl = np % 2 ? np : np + 1;
    let T = new Float64Array(n), S = new Float64Array(n), rw = null;
    for (let o = 0; o <= outer; o++) {
      for (let it = 0; it < inner; it++) {
        const det = y.map((v, t) => v - T[t]);
        const C = new Float64Array(n + 2 * np);
        for (let k = 0; k < np; k++) {
          const idx = []; for (let t = k; t < n; t += np) idx.push(t);
          const sub = idx.map(t => det[t]), w = rw ? idx.map(t => rw[t]) : null;
          const xs = Array.from({ length: sub.length + 2 }, (_, j) => j - 1), sm = loess(sub, ns, xs, w);
          for (let j = 0; j < xs.length; j++) { const pos = k + (j - 1) * np + np; if (pos >= 0 && pos < C.length) C[pos] = sm[j]; }
        }
        const L0 = maN(maN(maN(C, np), np), 3), L = loess(Array.from(L0), nl, Array.from({ length: n }, (_, t) => t), null);
        for (let t = 0; t < n; t++) S[t] = C[t + np] - L[t];
        const des = y.map((v, t) => v - S[t]);
        T = loess(Array.from(des), nt, Array.from({ length: n }, (_, t) => t), rw);
      }
      const r = y.map((v, t) => v - T[t] - S[t]), h = 6 * median(Array.from(r).map(Math.abs));
      rw = Array.from(r, v => { const u = h > 0 ? Math.abs(v) / h : 0; return u < 1 ? (1 - u * u) ** 2 : 0; });
    }
    const R = y.map((v, t) => v - T[t] - S[t]);
    for (let t = 0; t < n; t++) if (!ok(y0[t])) R[t] = NaN;
    const vR = variance(Array.from(R)), FT = Math.max(0, 1 - vR / variance(Array.from(R, (v, t) => v + T[t]))), FS = Math.max(0, 1 - vR / variance(Array.from(R, (v, t) => v + S[t])));
    const prof = Array.from({ length: np }, (_, k) => mean(Array.from(S).filter((_, t) => t % np === k)));
    return { T, S, R, FT, FS, prof, nt, ns, np };
  }

  // ------------------------------------------------------------ 2. phát hiện mùa vụ
  /** ACF đến độ trễ K, Ljung–Box Q(K) và p-value (χ² K bậc tự do). */
  function acf(x0, K = 42) {
    const x = Array.from(x0).filter(ok), n = x.length, m = mean(x), c0 = x.reduce((s, v) => s + (v - m) ** 2, 0) / n;
    const r = [];
    for (let k = 1; k <= K; k++) { let s = 0; for (let t = k; t < n; t++) s += (x[t] - m) * (x[t - k] - m); r.push(s / n / c0); }
    const lb = k => n * (n + 2) * r.slice(0, k).reduce((s, v, i) => s + v * v / (n - i - 1), 0);
    const Q = lb(Math.min(14, K));
    return { r, n, band: 1.96 / Math.sqrt(n), Q, lag: Math.min(14, K), p: chi2Sf(Q, Math.min(14, K)) };
  }
  /** Periodogram I(f_k) = |Σ x_t e^{−2πi k t/n}|² / n, k = 1..⌊n/2⌋. Trả các đỉnh (chu kỳ ngày). */
  function periodogram(x0) {
    const x = fill(x0), n = x.length, m = mean(Array.from(x)), out = [];
    for (let k = 1; k <= Math.floor(n / 2); k++) {
      let re = 0, im = 0; const w = 2 * Math.PI * k / n;
      for (let t = 0; t < n; t++) { re += (x[t] - m) * Math.cos(w * t); im -= (x[t] - m) * Math.sin(w * t); }
      out.push({ k, f: k / n, period: n / k, I: (re * re + im * im) / n });
    }
    const tot = out.reduce((s, p) => s + p.I, 0);
    const peaks = out.filter((p, i) => (i === 0 || p.I > out[i - 1].I) && (i === out.length - 1 || p.I > out[i + 1].I)).sort((a, b) => b.I - a.I).slice(0, 4).map(p => ({ ...p, share: p.I / tot * 100 }));
    return { spec: out, peaks, tot };
  }
  /** Kruskal–Wallis: giá trị theo nhóm (thứ trong tuần) có cùng phân phối không. H ~ χ²(g − 1). */
  function kruskal(vals, groups, g = 7) {
    const pts = []; vals.forEach((v, i) => { if (ok(v)) pts.push([v, groups[i]]); });
    pts.sort((a, b) => a[0] - b[0]);
    const rank = new Float64Array(pts.length);
    for (let i = 0; i < pts.length;) { let j = i; while (j + 1 < pts.length && pts[j + 1][0] === pts[i][0]) j++; for (let k = i; k <= j; k++) rank[k] = (i + j) / 2 + 1; i = j + 1; }
    const R = Array(g).fill(0), c = Array(g).fill(0); pts.forEach((p, i) => { R[p[1]] += rank[i]; c[p[1]]++; });
    const N = pts.length, H = 12 / (N * (N + 1)) * R.reduce((s, r, k) => s + (c[k] ? r * r / c[k] : 0), 0) - 3 * (N + 1);
    return { H, df: g - 1, p: chi2Sf(H, g - 1), meanRank: R.map((r, k) => c[k] ? r / c[k] : null), N };
  }
  /** Toàn bộ chẩn đoán mùa vụ cho một chuỗi ngày. */
  function seasonality(y) {
    const st = stl(y), det = Array.from(y, (v, t) => ok(v) ? v - st.T[t] : NaN);
    const ac = acf(det, 42), pg = periodogram(det);
    const ratio = Array.from(y, (v, t) => ok(v) && st.T[t] > 0 ? v / st.T[t] : NaN), kw = kruskal(ratio, Array.from(y, (_, t) => wd(t)));
    const mon = Array.from({ length: 12 }, () => []); for (let t = 0; t < y.length; t++) if (ok(y[t])) mon[new Date(Y0 + t * DAY).getUTCMonth()].push(y[t]);
    const mAvg = mon.map(mean), all = mean(Array.from(y)), mIdx = mAvg.map(v => v / all * 100);
    return { stl: st, acf: ac, pg, kw, mIdx, mAvg };
  }

  // ------------------------------------------------------------ 3. S-H-ESD
  /** Generalized ESD (Rosner) bản bền vững trên phần dư STL: R_i = max|x − trung vị| / MAD, tối đa k = maxFrac × n điểm, mức α. */
  function shesd(y, { alpha = 0.05, maxFrac = 0.05, st = null } = {}) {
    st = st || stl(y);
    const idx = [], x = [];
    for (let t = 0; t < y.length; t++) if (ok(y[t])) { idx.push(t); x.push(st.R[t]); }
    const n = x.length, k = Math.max(1, Math.floor(maxFrac * n)), alive = x.map(() => true), cand = [];
    let nOut = 0;
    for (let i = 1; i <= k; i++) {
      const cur = x.filter((_, j) => alive[j]), med = median(cur), mad = 1.4826 * median(cur.map(v => Math.abs(v - med)));
      if (!(mad > 0)) break;
      let jb = -1, Rb = -1; x.forEach((v, j) => { if (alive[j]) { const r = Math.abs(v - med) / mad; if (r > Rb) { Rb = r; jb = j; } } });
      const m = n - i + 1, p = 1 - alpha / (2 * m), tq = tInv(p, m - 2), lam = (m - 1) * tq / Math.sqrt((m - 2 + tq * tq) * m);
      cand.push({ j: jb, R: Rb, lam });
      if (Rb > lam) nOut = i;
      alive[jb] = false;
    }
    const list = cand.slice(0, nOut).map(c => { const t = idx[c.j], e = st.T[t] + st.S[t]; return { d: t, y: y[t], e, diff: y[t] - e, pct: e > 0 ? (y[t] / e - 1) * 100 : 0, z: Math.sign(st.R[t]) * c.R, lam: c.lam }; });
    const E = new Float64Array(y.length); for (let t = 0; t < y.length; t++) E[t] = ok(y[t]) ? st.T[t] + st.S[t] : NaN;
    return { list, E, st, alpha, k, cand };
  }

  // ------------------------------------------------------------ 4. học máy: đặc trưng, Ridge, Gradient Boosting, NNAR
  const dayDate = d => new Date(Y0 + d * DAY);
  const nthWd = (y, m, w, nth) => { const f = new Date(Date.UTC(y, m, 1)), off = (w - f.getUTCDay() + 7) % 7; return 1 + off + 7 * (nth - 1); };
  const lastWd = (y, m, w) => { const l = new Date(Date.UTC(y, m + 1, 0)); return l.getUTCDate() - ((l.getUTCDay() - w + 7) % 7); };
  /** Ngày lễ Mỹ ảnh hưởng bán lẻ rượu: 1 = ngày lễ, 2 = ngày trước lễ. */
  function holiday(d) {
    const t = dayDate(d), y = t.getUTCFullYear(), m = t.getUTCMonth(), dd = t.getUTCDate();
    const H = [[0, 1], [6, 4], [11, 25], [4, lastWd(y, 4, 1)], [8, nthWd(y, 8, 1, 1)], [10, nthWd(y, 10, 4, 4)]];
    if (H.some(([hm, hd]) => hm === m && hd === dd)) return 1;
    const nx = dayDate(d + 1), nm = nx.getUTCMonth(), nd = nx.getUTCDate();
    return H.some(([hm, hd]) => hm === nm && hd === nd) ? 2 : 0;
  }
  const FEAT = ['Xu hướng t', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN', 'Ngày lễ', 'Trước lễ', 'Trễ 7', 'Trễ 14', 'Trễ 21', 'Trễ 28', 'TB 7 ngày trước', 'TB 28 ngày trước'];
  /** Vector đặc trưng tại ngày t từ lịch sử h (đã điền, đơn vị chia cho thang s). */
  function feat(h, t, s) {
    const w = wd(t), hol = holiday(t), g = k => (t - k >= 0 ? h[t - k] : h[w]) / s;
    let a7 = 0, a28 = 0; for (let k = 1; k <= 28; k++) { const v = g(k); if (k <= 7) a7 += v; a28 += v; }
    return [t / 366, w === 1, w === 2, w === 3, w === 4, w === 5, w === 6, hol === 1, hol === 2, g(7), g(14), g(21), g(28), a7 / 7, a28 / 28].map(Number);
  }
  function design(y, n) {
    const h = fill(Array.from(y).slice(0, n)), s = mean(Array.from(h)) || 1, X = [], Y = [], T = [];
    for (let t = 28; t < n; t++) if (ok(y[t])) { X.push(feat(h, t, s)); Y.push(y[t] / s); T.push(t); }
    return { h, s, X, Y, T };
  }
  function solve(A, b) { // khử Gauss có chọn trụ
    const n = b.length, M = A.map((r, i) => [...r, b[i]]);
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]]; const piv = M[c][c] || 1e-12;
      for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c] / piv; if (f) for (let k = c; k <= n; k++) M[r][k] -= f * M[c][k]; }
    }
    return M.map((r, i) => r[n] / (r[i] || 1e-12));
  }
  /** Ridge: chuẩn hóa đặc trưng, β = (XᵀX + λI)⁻¹ Xᵀy, không phạt hệ số chặn. */
  function ridgeCore(D, lambda = 2) {
    const p = D.X[0].length;
    const mu = Array(p).fill(0), sd = Array(p).fill(0);
    D.X.forEach(r => r.forEach((v, j) => { mu[j] += v / D.X.length; }));
    D.X.forEach(r => r.forEach((v, j) => { sd[j] += (v - mu[j]) ** 2 / D.X.length; }));
    for (let j = 0; j < p; j++) sd[j] = Math.sqrt(sd[j]) || 1;
    const Z = D.X.map(r => [1, ...r.map((v, j) => (v - mu[j]) / sd[j])]), q = p + 1;
    const A = Array.from({ length: q }, () => Array(q).fill(0)), b = Array(q).fill(0);
    Z.forEach((r, i) => { for (let a = 0; a < q; a++) { b[a] += r[a] * D.Y[i]; for (let c = 0; c < q; c++) A[a][c] += r[a] * r[c]; } });
    for (let a = 1; a < q; a++) A[a][a] += lambda;
    const beta = solve(A, b);
    const pred = x => beta[0] + x.reduce((s, v, j) => s + beta[j + 1] * (v - mu[j]) / sd[j], 0);
    return { pred, beta, mu, sd, lambda };
  }
  function fitRidge(y, n) {
    const D = design(y, n), R = ridgeCore(D);
    return finish(D, R.pred, n, { beta: R.beta, lambda: R.lambda, imp: R.beta.slice(1).map(Math.abs) });
  }
  /** Gradient Boosting: khởi đầu từ Ridge (phần tuyến tính, ngoại suy được xu hướng), rồi cây hồi quy sâu 3 học phần dư phi tuyến.
   *  Đặc trưng chia sẵn thành 16 ngưỡng (phân vị), tốc độ học ν, lấy mẫu con 80%. */
  function fitGBM(y, n, { trees = 100, depth = 2, lr = 0.03, minLeaf = 20, sub = 0.8 } = {}) {
    const D = design(y, n), N = D.X.length, p = D.X[0].length, u = rng(11), RC = ridgeCore(D);
    const cuts = Array.from({ length: p }, (_, j) => { const v = D.X.map(r => r[j]).sort((a, b) => a - b), c = new Set(); for (let k = 1; k < 16; k++) c.add(v[Math.floor(k / 16 * (N - 1))]); return [...c].sort((a, b) => a - b); });
    const bin = D.X.map(r => r.map((v, j) => { let k = 0; while (k < cuts[j].length && v > cuts[j][k]) k++; return k; }));
    const F = Float64Array.from(D.X, x => RC.pred(x)), forest = [], imp = Array(p).fill(0);
    function grow(rows, res, dep) {
      const G = rows.reduce((s, i) => s + res[i], 0), val = G / rows.length;
      if (dep >= depth || rows.length < 2 * minLeaf) return { v: val };
      let best = null;
      for (let j = 0; j < p; j++) {
        const nb = cuts[j].length + 1, sg = new Float64Array(nb), cn = new Float64Array(nb);
        for (const i of rows) { sg[bin[i][j]] += res[i]; cn[bin[i][j]]++; }
        let gl = 0, nl = 0;
        for (let k = 0; k < nb - 1; k++) {
          gl += sg[k]; nl += cn[k]; const nr = rows.length - nl; if (nl < minLeaf || nr < minLeaf) continue;
          const gain = gl * gl / nl + (G - gl) ** 2 / nr - G * G / rows.length;
          if (!best || gain > best.gain) best = { j, k, gain };
        }
      }
      if (!best || best.gain <= 1e-12) return { v: val };
      imp[best.j] += best.gain;
      const L = rows.filter(i => bin[i][best.j] <= best.k), R = rows.filter(i => bin[i][best.j] > best.k);
      return { j: best.j, thr: cuts[best.j][best.k], l: grow(L, res, dep + 1), r: grow(R, res, dep + 1) };
    }
    const at = (nd, x) => { while (nd.v === undefined) nd = x[nd.j] <= nd.thr ? nd.l : nd.r; return nd.v; };
    for (let m = 0; m < trees; m++) {
      const res = D.Y.map((v, i) => v - F[i]), rows = []; for (let i = 0; i < N; i++) if (u() < sub) rows.push(i);
      const tr = grow(rows, res, 0); forest.push(tr);
      for (let i = 0; i < N; i++) F[i] += lr * at(tr, D.X[i]);
    }
    const pred = x => { let s = RC.pred(x); for (const tr of forest) s += lr * at(tr, x); return s; };
    return finish(D, pred, n, { trees, depth, lr, imp });
  }
  /** NNAR: mạng 1 lớp ẩn tanh, Adam, trung bình 3 mạng khởi tạo khác nhau. */
  function fitNNAR(y, n, { hidden = 6, epochs = 130, nets = 3, lr = 0.02, l2 = 1e-4 } = {}) {
    const D = design(y, n), N = D.X.length, p = D.X[0].length;
    const mu = Array(p).fill(0), sd = Array(p).fill(0);
    D.X.forEach(r => r.forEach((v, j) => { mu[j] += v / N; })); D.X.forEach(r => r.forEach((v, j) => { sd[j] += (v - mu[j]) ** 2 / N; }));
    for (let j = 0; j < p; j++) sd[j] = Math.sqrt(sd[j]) || 1;
    const Z = D.X.map(r => r.map((v, j) => (v - mu[j]) / sd[j])), ym = mean(D.Y), ys = Math.sqrt(variance(D.Y)) || 1, T = D.Y.map(v => (v - ym) / ys);
    const models = [];
    for (let s = 0; s < nets; s++) {
      const u = rng(101 + s * 17), g = () => (u() * 2 - 1) * Math.sqrt(1 / p);
      const W = Array.from({ length: hidden }, () => Array.from({ length: p }, g)), b = Array(hidden).fill(0), V = Array.from({ length: hidden }, () => (u() * 2 - 1) * Math.sqrt(1 / hidden)); let c = 0;
      const params = [W.flat(), b, V, [c]].flat(), P = params.length, mA = new Float64Array(P), vA = new Float64Array(P);
      let w = Float64Array.from(params);
      // W: 0..h·p−1, b, V, c (cuối)
      const iW = (k, j) => k * p + j, ib = k => hidden * p + k, iV = k => hidden * p + hidden + k, ic = P - 1;
      for (let ep = 1; ep <= epochs; ep++) {
        const gr = new Float64Array(P);
        for (let i = 0; i < N; i++) {
          const x = Z[i], a = new Float64Array(hidden); let o = w[ic];
          for (let k = 0; k < hidden; k++) { let z = w[ib(k)]; for (let j = 0; j < p; j++) z += w[iW(k, j)] * x[j]; a[k] = Math.tanh(z); o += w[iV(k)] * a[k]; }
          const e = (o - T[i]) / N; gr[ic] += e;
          for (let k = 0; k < hidden; k++) { gr[iV(k)] += e * a[k]; const da = e * w[iV(k)] * (1 - a[k] * a[k]); gr[ib(k)] += da; for (let j = 0; j < p; j++) gr[iW(k, j)] += da * x[j]; }
        }
        for (let q = 0; q < P; q++) { const gq = gr[q] + l2 * w[q]; mA[q] = 0.9 * mA[q] + 0.1 * gq; vA[q] = 0.999 * vA[q] + 0.001 * gq * gq; w[q] -= lr * (mA[q] / (1 - 0.9 ** ep)) / (Math.sqrt(vA[q] / (1 - 0.999 ** ep)) + 1e-8); }
      }
      const wf = w;
      models.push(z => { let o = wf[ic]; for (let k = 0; k < hidden; k++) { let s2 = wf[ib(k)]; for (let j = 0; j < p; j++) s2 += wf[iW(k, j)] * z[j]; o += wf[iV(k)] * Math.tanh(s2); } return o; });
    }
    const pred = x => { const z = x.map((v, j) => (v - mu[j]) / sd[j]); return ym + ys * models.reduce((s, f) => s + f(z), 0) / models.length; };
    return finish(D, pred, n, { hidden, epochs, nets, p });
  }
  /** Phần chung: phần dư trong mẫu, σ, hàm dự báo đệ quy và mô phỏng bootstrap. */
  function finish(D, pred, n, info) {
    const res = D.X.map((x, i) => (D.Y[i] - pred(x)) * D.s), sse = res.reduce((a, e) => a + e * e, 0);
    const path = (H, noise) => {
      const h = Float64Array.from({ length: n + H }, (_, t) => t < n ? D.h[t] : 0), out = new Float64Array(H);
      for (let k = 0; k < H; k++) { const t = n + k; const v = Math.max(0, pred(feat(h, t, D.s)) * D.s + (noise ? noise() : 0)); out[k] = v; h[t] = v; }
      return out;
    };
    const M = {
      n, ml: true, info, res, scale: 1, sigma: Math.sqrt(sse / Math.max(1, res.length - D.X[0].length - 1)), sse, cnt: res.length, p: {},
      point: H => path(H, null),
      // phần dư bootstrap, nhân hệ số scale = RMSE kiểm định / σ trong mẫu (≥ 1) để khoảng không hẹp giả tạo
      simulate: (H, R = 200, seed = 7) => { const u = rng(seed); return Array.from({ length: R }, () => path(H, () => M.scale * res[Math.floor(u() * res.length)])); },
    };
    return M;
  }
  const MODELS = {
    ridge: { label: 'Ridge (hồi quy có phạt L2, đặc trưng lịch và độ trễ)', short: 'Ridge', fit: (y, n) => fitRidge(y, n), ml: true, kind: 'Học máy' },
    gbm: { label: 'Gradient Boosting trên phần dư Ridge (100 cây sâu 2)', short: 'Boosting', fit: (y, n) => fitGBM(y, n), ml: true, kind: 'Học máy' },
    nnar: { label: 'NNAR (mạng nơ-ron 1 lớp ẩn, 3 mạng)', short: 'NNAR', fit: (y, n) => fitNNAR(y, n), ml: true, kind: 'Học sâu' },
  };

  return { stl, acf, periodogram, kruskal, seasonality, shesd, holiday, FEAT, MODELS, normInv, normCdf, normPdf, tInv, chi2Sf, fill, median, mean };
})();
if (typeof module !== 'undefined') module.exports = TSML;
