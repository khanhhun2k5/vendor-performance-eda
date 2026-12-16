'use strict';

// Tập con DAX cho từng ô đã lọc. SUM đọc tổng theo đúng trục và bộ lọc của engine.js.
// Chỉ chấp nhận DEFINE MEASURE, SUM(cột), DIVIDE(tử, mẫu) và hằng số nguyên dương.
window.VPA_DAX = (() => {
  const columns = new Map([
    ['F_SALES[q]', c => c.sales[0]], ['F_SALES[d]', c => c.sales[1]],
    ['F_SALES[x]', c => c.sales[2]], ['F_RECEIPT[q]', c => c.recv[0]],
    ['F_RECEIPT[d]', c => c.recv[1]],
  ]);
  const measures = new Map();
  const lines = window.VPA_DAX_SOURCE.trim().split(/\r?\n/);
  if (lines.shift().trim() !== 'DEFINE') throw new Error('Thiếu DEFINE trong measures.dax');
  for (const line of lines) {
    if (!line.trim()) continue;
    const match = /^\s*MEASURE\s+(F_SALES|F_RECEIPT)\[(\w+)\]\s*=\s*(.+)$/.exec(line);
    if (!match || measures.has(match[2])) throw new Error('Khai báo DAX không hợp lệ: ' + line);
    const [, table, id, text] = match;
    const tokens = text.match(/\w+\[\w+\]|\w+|\S/g);
    let i = 0;
    function take(token) {
      if (tokens[i++] !== token) throw new Error('Sai cú pháp DAX: ' + line);
    }
    function expression() {
      const op = tokens[i++];
      if (/^[1-9]\d*$/.test(op) && Number.isSafeInteger(Number(op))) return () => Number(op);
      take('(');
      if (op === 'SUM') {
        const key = tokens[i++];
        if (!columns.has(key) || !key.startsWith(table + '[')) throw new Error('Sai cột DAX: ' + key);
        take(')');
        return columns.get(key);
      }
      if (op !== 'DIVIDE') throw new Error('Hàm DAX chưa hỗ trợ: ' + op);
      const numerator = expression();
      take(',');
      const denominator = expression();
      take(')');
      return cell => {
        const a = numerator(cell), b = denominator(cell);
        return a == null || !b ? null : a / b;
      };
    }
    const f = expression();
    if (i !== tokens.length) throw new Error('Dư ký hiệu trong công thức DAX: ' + line);
    measures.set(id, { fact: table === 'F_SALES' ? 'sales' : 'recv', f });
  }
  return measures;
})();
