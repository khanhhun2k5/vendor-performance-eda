'use strict';
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const read = file => fs.readFileSync(path.join(__dirname, '..', file), 'utf8');
const source = read('measures.dax');

function compile(text) {
  const window = { VPA_DAX_SOURCE: text };
  vm.runInNewContext(read('dax.js'), { window });
  return window;
}

test('DIVIDE trả BLANK khi mẫu bằng 0, bảo toàn đơn vị cent', () => {
  const measures = compile(source).VPA_DAX;
  assert.equal(measures.get('sp').f({ sales: [0, 400] }), null);
  assert.equal(measures.get('rp').f({ recv: [2, 451] }), 2.255);
  assert.equal(measures.get('sd').f({ sales: [0, 120000] }), 1.2);
});

test('Chặn cột sai, biểu thức dư, khai báo trùng và hàm ngoài phạm vi', () => {
  for (const bad of ['SUM(F_RECEIPT[d])', 'SUM(F_SALES[n])', 'SUM(F_SALES[d]) + 1', 'COUNT(F_SALES[d])']) {
    assert.throws(() => compile(source + '\nMEASURE F_SALES[test] = ' + bad));
  }
  assert.throws(() => compile(source + '\nMEASURE F_SALES[sd] = 2'));
});

test('Đối chiếu 7 chỉ số trên dữ liệu thực, theo tháng và nhóm cửa hàng', () => {
  const data = {};
  vm.runInNewContext(read('data.js'), { window: data });
  const engine = window => vm.runInNewContext(read('engine.js') + '\nVPA', { window, atob, performance });
  const old = engine(data);
  const app = compile(source);
  const live = engine({ ...data, ...app });
  const ids = [...app.VPA_DAX.keys()];
  for (const id of ids) assert.equal(live.MEAS_BY[id].f, app.VPA_DAX.get(id).f);
  for (const [axis, filters] of [[[], {}], [['m'], {}], [['s'], { m: new Set([1, 3]) }]]) {
    const a = old.evaluate(axis, ids, filters), b = live.evaluate(axis, ids, filters);
    assert.ok(a.keys.length);
    assert.deepEqual([...a.keys], [...b.keys]);
    for (const k of a.keys) for (const id of ids) assert.equal(a.value(k, id).v, b.value(k, id).v);
  }
});
