// Kiểm thử ts.js:  node outputs/dashboard/olap/tests/ts.test.js
'use strict';
const assert = require('assert');
const path = require('path');
const fs = require('fs');
const vm = require('vm');
const TS = require('../ts.js');
let pass = 0;
const t = (name, fn) => { fn(); pass++; console.log('ok  ', name); };
const near = (a, b, eps, msg) => assert.ok(Math.abs(a - b) <= eps, `${msg}: ${a} ≠ ${b}`);

t('wd: 01/01/2024 là thứ 2, 07/01 là CN', () => { assert.strictEqual(TS.wd(0), 0); assert.strictEqual(TS.wd(6), 6); assert.strictEqual(TS.dayLab(365), '31/12'); assert.strictEqual(TS.dayLab(366), '01/01/2025'); });
t('periods: 12 tháng, 53 tuần (tuần cuối thiếu), 4 quý; tổng bảo toàn', () => {
  const y = new Float64Array(366).fill(1); y[10] = NaN;
  const m = TS.periods(y, 'm'), w = TS.periods(y, 'w'), q = TS.periods(y, 'q');
  assert.strictEqual(m.length, 12); assert.strictEqual(w.length, 53); assert.strictEqual(q.length, 4);
  assert.ok(w.at(-1).partial && w.at(-1).nDays === 2); assert.ok(!m[1].partial && m[1].nDays === 29);
  for (const p of [m, w, q]) assert.strictEqual(p.reduce((a, b) => a + b.value, 0), 365);
  assert.strictEqual(m[0].nOpen, 30);
});
t('linreg: đường thẳng hoàn hảo', () => { const r = TS.linreg([1, 3, 5, 7, null, 11]); near(r.b, 2, 1e-12, 'b'); near(r.a, 1, 1e-12, 'a'); near(r.r2, 1, 1e-12, 'r2'); });
t('ma3 trượt lùi', () => assert.deepStrictEqual(TS.ma([3, 6, 9, 12]), [null, null, 6, 9]));
t('avgGrowth: 100 → 121 qua 2 kỳ = 10%', () => near(TS.avgGrowth([100, 110, 121]).rate, 10, 1e-9, 'rate'));
t('runs: tăng 3 kỳ rồi giảm 2 kỳ', () => { const r = TS.runs([1, 2, 3, 4, 3, 2, 2, 5]); assert.deepStrictEqual(r.map(x => [x.dir, x.from, x.to, x.len]), [[1, 0, 3, 3], [-1, 3, 5, 2]]); near(r[0].chg, 300, 1e-9, 'chg'); });
t('extrema: đỉnh 9 (i=2), đáy 0 (i=4)', () => { const e = TS.extrema([1, 5, 9, 4, 0, 3, 2], 1); assert.deepStrictEqual(e, { peaks: [2], troughs: [4] }); });
t('weekday: chỉ số thời vụ trung bình theo thứ, cuối tuần', () => {
  const y = new Float64Array(364).map((_, d) => TS.wd(d) >= 5 ? 200 : 100);
  const w = TS.weekday(y);
  near(w.y0, (5 * 100 + 2 * 200) / 7, 1e-9, 'y0'); near(w.idx[6], 200 / w.y0 * 100, 1e-9, 'I_CN'); near(w.weGap, 100, 1e-9, 'gap'); assert.ok(w.hi >= 5 && w.lo <= 4);
});
// chuỗi tổng hợp: xu hướng + mùa vụ tuần + nhiễu nhỏ + 1 ngày đột biến
const rnd = (() => { let s = 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
const SI = [1.4, 1.5, 0.9, 0.7, 0.7, 0.8, 1.0];
const syn = new Float64Array(366).map((_, d) => (1000 + 2 * d) * SI[TS.wd(d)] * (1 + (rnd() - 0.5) * 0.04));
syn[200] *= 1.8; syn[50] = NaN;
t('decompose: mùa vụ tuần ước lượng đúng (sai ≤ 3%), độ mạnh mùa vụ cao', () => {
  const dc = TS.decompose(syn), m = SI.reduce((a, b) => a + b) / 7;
  SI.forEach((v, i) => near(dc.S[i], v / m, 0.03, 'S' + i)); assert.ok(dc.Fs > 0.9, 'Fs ' + dc.Fs);
});
t('anomalies: phát hiện đúng ngày 200, không báo nhầm nhiều', () => { const a = TS.anomalies(syn); assert.ok(a.list.some(x => x.d === 200 && x.z > 3.5)); assert.ok(a.list.length <= 3, 'số bất thường ' + a.list.length); assert.ok(!a.list.some(x => x.d === 50)); });
t('forecast: chọn Holt-Winters trên chuỗi mùa vụ, WAPE nhỏ, khoảng 95% chứa điểm dự báo', () => {
  const f = TS.forecast(syn, { R: 300 });
  assert.ok(f.hwOk); assert.strictEqual(f.best, 'hw', 'best ' + f.best); assert.ok(f.cv.hw.all.wape < 6, 'wape ' + f.cv.hw.all.wape);
  assert.ok(f.cv.hw.all.wape < f.cv.holt.all.wape);
  const fc = f.fc.hw; assert.strictEqual(fc.point.length, 90); assert.deepStrictEqual(fc.months.map(m => [m.m, m.to - m.from + 1]), [[12, 31], [13, 28], [14, 31]]);
  for (const m of fc.months) assert.ok(m.lo <= m.point && m.point <= m.hi);
  // xu hướng +2/ngày tiếp diễn: T1/2025 kỳ vọng ≈ Σ (1000 + 2d) × SI
  let exp = 0; for (let d = 366; d < 397; d++) exp += (1000 + 2 * d) * SI[TS.wd(d)];
  near(fc.months[0].point / exp, 1, 0.05, 'T1/2025');
});
t('adequacy: chuỗi thưa bị từ chối', () => { const y = new Float64Array(366); for (let d = 0; d < 366; d += 3) y[d] = 5; const f = TS.forecast(y); assert.ok(!f.adq.ok && f.adq.reasons.length); assert.ok(!f.fc); });
t('metrics: MAE, RMSE, WAPE', () => { const m = TS.metrics([[10, 8], [20, 24], [NaN, 1]]); near(m.mae, 3, 1e-12, 'mae'); near(m.rmse, Math.sqrt(10), 1e-12, 'rmse'); near(m.wape, 20, 1e-12, 'wape'); });

t('MA và chuỗi biến động dùng số kỳ đã chọn', () => {
  assert.deepStrictEqual(TS.ma([1, 2, 3, 4, 5, 6], 5), [null, null, null, null, 3, 4]);
  assert.deepStrictEqual(TS.ma([1, null, 2, 4], 2), [null, null, null, 3]);
  assert.strictEqual(TS.runs([1, 2, 3, 4, 3, 2], 3).length, 1);
});

// dữ liệu thật (data.js + engine.js)
const dir = path.join(__dirname, '..');
global.window = {}; global.performance = { now: () => 0 };
vm.runInThisContext(fs.readFileSync(path.join(dir, 'data.js'), 'utf8'));
vm.runInThisContext(fs.readFileSync(path.join(dir, 'engine.js'), 'utf8').replace("const VPA =", "global.VPA ="));
const E = global.VPA;
t('engine.daily: tổng năm khớp tổng kiểm soát; 2 ngày cả chuỗi đóng là NaN', () => {
  const r = E.daily({}); let s = 0, nan = [];
  r.values.forEach((v, d) => Number.isNaN(v) ? nan.push(TS.dayLab(d)) : (s += v));
  near(s * 100, E.D.check.sales_d, 1, 'tổng'); assert.deepStrictEqual(nan, ['27/03', '24/11']);
  const v1 = E.daily({ v: new Set([0]) }).values, s1 = E.daily({ s: new Set([0]) }).values;
  assert.ok(v1.some(v => v > 0) && s1.some(v => v > 0));
  assert.ok(E.daily({ v: new Set([0]), s: new Set([0]) }).na);
  // lọc NCC + nhóm hàng khớp fact tháng
  const f = { c: new Set([2]), abc: new Set([1]) }, d2 = E.daily(f).values, m2 = E.evaluate([], ['sd'], f).value(0, 'sd').v * 1000;
  near(d2.reduce((a, b) => a + (Number.isNaN(b) ? 0 : b), 0), m2, 1, 'lọc');
});
t('ETS giữ hệ số đã chọn trên cả 5 lần kiểm định và lần dự báo cuối', () => {
  const y = E.daily({}).values;
  const fixed = { a: 0.3, b: 0.005, g: 0.2, phi: 0.8 };
  const f = TS.forecast(y, { fixed, R: 20 });
  assert.deepStrictEqual(f.fits.hw.p, fixed);
  assert.deepStrictEqual(f.fits.holt.p, { ...fixed, g: 0 });
  const auto = TS.forecast(y, { R: 20 });
  for (const id of ['holt', 'hw']) {
    assert.strictEqual(f.cv[id].folds.length, 5);
    f.cv[id].folds.forEach((fold, i) => assert.notDeepStrictEqual(fold.pred, auto.cv[id].folds[i].pred));
    near(f.fc[id].point.reduce((a, b) => a + b, 0), f.fc[id].total.point, 1e-5, 'tổng quý');
  }
  assert.deepStrictEqual(f.fc.naive, auto.fc.naive);
  assert.strictEqual(TS.forecast(y, { fixed: { b: 0.1 }, R: 10 }).fits.hw.p.b, 0.1);
});
t('ETS từ chối giá trị ngoài lưới và tổ hợp không hợp lệ', () => {
  const y = E.daily({}).values;
  for (const fixed of [{ a: 0.02, b: 0.1 }, { a: 0.8, g: 0.4 }, { phi: -1 }])
    assert.throws(() => TS.forecast(y, { fixed }), RangeError);
});

t('dữ liệu thật: dự báo chạy < 2 s và chọn mô hình theo WAPE', () => {
  const y = E.daily({}).values, t0 = Date.now(), f = TS.forecast(y);
  const ms = Date.now() - t0; assert.ok(ms < 2000, ms + ' ms');
  console.log('      ', ms, 'ms; Fs', f.Fs.toFixed(2), '; best', f.best, Object.fromEntries(f.ids.map(id => [id, +f.cv[id].all.wape.toFixed(1)])), 'Q1/2025', (f.fc[f.best].total.point / 1e6).toFixed(1), 'tr [', (f.fc[f.best].total.lo / 1e6).toFixed(1), (f.fc[f.best].total.hi / 1e6).toFixed(1), ']', 'α β γ', JSON.stringify(f.fits[f.best].p));
  const a = TS.anomalies(y); console.log('       bất thường:', a.list.map(x => `${TS.dayLab(x.d)} ${x.pct.toFixed(0)}% z=${x.z.toFixed(1)}`).join('; '));
});
console.log(`\n${pass} test đạt`);
