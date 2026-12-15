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

  // ------------------------------------------------------------ trạng thái (định dạng có điều kiện)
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
    maWindow: 3, runMin: 2, fixed: {}, tsMeas: 'y', tsGrain: 'm', tsShow: { reg: true, ma: true, ext: true }, fcGrain: 'm', fcModel: '', anoThr: 3.5, anoDay: null,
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
      { id: 'ts', title: 'Xu hướng, mùa vụ', render: pgTs },
      { id: 'fc', title: 'Dự báo', render: pgFc },
      { id: 'ano', title: 'Bất thường', render: pgAno },
      { id: 'geo', title: 'Theo cửa hàng', render: pgGeo }] },
    { id: 'olap', title: 'Khám phá OLAP', tab: 'OLAP', type: 'Phân tích', icon: 'cube', render: pgOlap },
    { id: 'ops', title: 'Vận hành', tab: 'Vận hành', type: 'Vận hành', icon: 'truck', render: pgOps },
    { id: 'opt', title: 'Tối ưu đặt hàng', tab: 'Tối ưu', type: 'Tối ưu', icon: 'target', render: pgOpt },
  ];

  // Info icon (tr.11): cách tính của từng chỉ số
  // Trình bày công thức trong hộp thông tin và dùng lại giữa các màn hình.
  const guide = {
    sales: ['Bán và nhận hàng', 'Tổng hợp riêng tiền bán R và tiền mua M theo cùng bộ lọc. S là số chai bán, N là số chai nhận. Giá bán bình quân được tính theo số chai.',
      'R=\\sum_i R_i,\\quad M=\\sum_j M_j,\\quad G=R-M',
      'S=\\sum_i S_i,\\quad N=\\sum_j N_j',
      '\\bar p=\\frac{R}{S},\\qquad \\text{Tỷ lệ bán trên nhận}=100\\frac{S}{N}%'],
    margin: ['Biên bán – mua', 'Biên dùng tiền mua của các lô nhận trong kỳ, không phải giá vốn của hàng đã bán. Chênh lệch giữa hai biên tính bằng điểm phần trăm.',
      'm_t=100\\frac{R_t-M_t}{R_t},\\qquad \\Delta m=m_t-m_{t-1}'],
    growth: ['Tăng trưởng doanh thu', 'So doanh thu R với kỳ liền trước theo tháng (MoM) hoặc quý (QoQ). Thẻ tổng quan khi chọn cả năm so quý 4 với quý 3. Kỳ thiếu số đối chiếu hoặc có mẫu số bằng 0 hiển thị dấu gạch ngang.',
      'g_t=100\\left(\\frac{R_t}{R_{t-1}}-1\\right)%'],
    stock: ['Vòng quay và số ngày cung ứng', 'Dùng số chai tồn đầu năm và cuối năm để ước lượng tồn bình quân. S là số chai bán trong d ngày của kỳ lọc. Vòng quay quy về 366 ngày của năm 2024.',
      '\\bar I=\\frac{I_0+I_1}{2},\\qquad \\text{Vòng quay}=\\frac{366S}{d\\bar I}',
      '\\text{Số ngày cung ứng}=\\frac{dI_1}{S}'],
    balance: ['Cân đối năm 2024', 'Chênh lệch là phần tồn cuối năm chưa giải thích được từ tồn đầu, số chai nhận N và số chai bán S. Biểu đồ này luôn dùng cả năm.',
      '\\text{Chênh lệch}=I_1-I_0-N+S'],
    abc: ['Nhóm nhà cung cấp', 'Xếp nhà cung cấp theo doanh thu năm 2024 giảm dần. Nhóm của mỗi nhà cung cấp phụ thuộc vào tỷ trọng lũy kế trước vị trí đó. Biểu đồ cơ cấu tính lại tỷ trọng theo bộ lọc, giữ cả ba nhóm.',
      'c_i=100\\frac{\\sum_{j<i}R_j}{\\sum_jR_j},\\qquad \\text{Tỷ trọng nhóm }k=100\\frac{R_k}{R_A+R_B+R_C}%',
      'A:c_i<80,\\quad B:80\\le c_i<95,\\quad C:c_i\\ge95'],
    matrix: ['Ma trận nhà cung cấp', 'Trục ngang dùng thang logarit. Hai đường tham chiếu biểu thị trung vị doanh thu của các điểm và biên toàn bộ bộ lọc. Bán kính tăng theo tồn cuối năm. Chỉ vẽ nhà cung cấp trong phạm vi sau.',
      'R\\ge50\\,000\\text{ USD},\\qquad -50<m<90',
      'r=3,5+17\\sqrt{\\frac{I_1}{\\max(1,\\max_i I_{1,i})}}'],
    po: ['Đơn mua (PO)', 'Mỗi đơn được đếm một lần. Phí vận chuyển tính trên tổng giá trị đơn mua. Lead time đo từ ngày đặt đến ngày nhận đủ. Mỗi khoảng trong chu trình là trung bình số ngày giữa hai mốc liên tiếp. Toàn chu trình kéo dài từ lúc đặt đến khi thanh toán.',
      'n=\\sum_{i\\in\\mathrm{PO}}1,\\qquad \\text{Tỷ lệ phí}=100\\frac{\\sum_i\\text{phí}_i}{\\sum_i\\text{giá trị PO}_i}%',
      'L_i=t_{\\text{nhận đủ},i}-t_{\\text{đặt},i},\\qquad \\bar L=\\frac{1}{n}\\sum_i L_i',
      '\\bar d_{a,b}=\\frac{1}{n}\\sum_i(t_{b,i}-t_{a,i})'],
    quant: ['Phân vị', 'Sắp xếp các giá trị từ nhỏ đến lớn, đánh số từ 0 và nội suy giữa hai vị trí kề nhau. P50 là trung vị. P90 là phân vị 90% của thời gian giao đủ hàng.',
      'h=(n-1)p,\\qquad j=\\lfloor h\\rfloor',
      'Q(p)=x_j+(h-j)(x_{\\lceil h\\rceil}-x_j)',
      'P_{50}=Q(0,5),\\qquad P_{90}=Q(0,9)'],
    geo: ['Cửa hàng và thành phố', 'Bản đồ minh họa dùng 5 mức màu theo các phân vị 20%, 40%, 60% và 80% của chỉ số đang chọn. Diện tích thành phố biểu thị doanh thu, màu biểu thị biên. Gộp các thành phố sau hạng 14 vào nhóm Khác. Khi chưa chọn cửa hàng, bảng chi tiết lấy cửa hàng có doanh thu lớn nhất.',
      'R_k=\\sum_{i\\in k}R_i,\\quad \\text{Tỷ trọng thành phố }k=100\\frac{R_k}{\\sum_j R_j}%'],
    alert: ['Cảnh báo nhà cung cấp', 'Mỗi tiêu chí có ba mức từ 0 đến 2, tương ứng ổn, theo dõi và cần xử lý. Tiêu chí thiếu dữ liệu không phát cảnh báo. Chỉ đếm nhà cung cấp nhóm A và B có doanh thu dương. D là số ngày cung ứng.',
      `\\text{Biên}:\\quad ${TH.mg.crit}\\le m<${TH.mg.warn}\\Rightarrow 1,\\quad m<${TH.mg.crit}\\Rightarrow 2`,
      `${TH.dos.warn}<D\\le${TH.dos.crit}\\Rightarrow 1,\\quad D>${TH.dos.crit}\\Rightarrow 2`,
      `${TH.pp90.warn}<P_{90}<${TH.pp90.crit}\\Rightarrow 1,\\quad P_{90}\\ge${TH.pp90.crit}\\Rightarrow 2`,
      'a_i=\\max(a_{m,i},a_{D,i},a_{P_{90},i})',
      'N_{\\text{cần xử lý}}=\\sum_{i\\in A\\cup B}\\mathbf 1(a_i=2)'],
    opt: ['Lượng đặt tối ưu', 'Tính riêng cho từng nhà cung cấp theo dữ liệu cả năm. Q là lượng bán, C là đơn giá mua bình quân, A là chi phí một lần đặt hàng, I là tỷ lệ chi phí lưu kho năm. Đường chi phí bỏ phần tiền mua cố định CQ. Tại điểm tối ưu, chi phí đặt hàng bằng chi phí lưu kho.',
      'Q=S,\\quad C=\\frac{M}{N},\\quad F(q)=CQ+\\frac{AQ}{q}+\\frac{ICq}{2}',
      'q^*=\\sqrt{\\frac{2AQ}{IC}},\\quad n^*=\\frac{Q}{q^*},\\quad t^*=\\frac{1}{n^*}\\ \\text{năm}'],
    order: ['Điểm đặt hàng', 'L là thời gian nhận đủ bình quân theo ngày. Quy đổi về năm để tính lượng cần trong phần chu kỳ còn lại. Ước lượng độ lệch chuẩn nhu cầu ngày từ 12 lượng bán tháng. Hệ số z là phân vị chuẩn ứng với mức phục vụ p. Dự trữ bảo hiểm giả định nhu cầu các ngày độc lập.',
      'T_0=\\frac{L}{366},\\quad B^*=Q\\left(T_0-t^*\\left\\lfloor\\frac{T_0}{t^*}\\right\\rfloor\\right)',
      '\\bar S=\\frac{1}{12}\\sum_{j=1}^{12} S_j,\\quad \\sigma=\\sqrt{\\frac{\\sum_{j=1}^{12}(S_j-\\bar S)^2}{11\\times30,5}}',
      'z=\\Phi^{-1}(p),\\quad D_{\\text{bh}}=z\\sigma\\sqrt{L},\\quad B=B^*+D_{\\text{bh}}'],
    saving: ['Chi phí giảm ước tính', 'So lượng đặt bình quân của các đơn mua thực tế với lượng tối ưu. Tổng mức giảm cộng trên các nhà cung cấp đủ dữ liệu. Tỷ lệ giảm tính trên chi phí đặt và lưu kho hiện tại.',
      '\\bar q=\\frac{\\sum_i q_i}{n_{\\mathrm{PO}}},\\qquad \\Delta F=F(\\bar q)-F(q^*)',
      '\\text{Tỷ lệ giảm}=100\\frac{\\sum_i\\Delta F_i}{\\sum_i[F_i(\\bar q_i)-C_iQ_i]}%'],
  };
  const DESC = {
    'Doanh thu': ['sales', 'margin'],
    'Biên bán – mua': ['margin', 'sales'],
    'Ma trận NCC': ['matrix', 'margin', 'sales', 'abc'],
    'Cơ cấu doanh thu': ['abc', 'sales'],
    'Vòng quay tồn (quy năm)': ['stock', 'balance'],
    'Số ngày cung ứng': ['stock'],
    'Lead time P90': ['po', 'quant'],
    'Tăng trưởng QoQ': ['growth', 'margin', 'sales'],
    'Tăng trưởng MoM': ['growth', 'sales'],
    'Mức biên': ['margin', 'sales', 'alert'],
    'Mức cảnh báo NCC': ['alert', 'margin', 'stock', 'po', 'quant', 'abc'],
    'Số NCC cảnh báo': ['alert', 'abc', 'margin', 'stock', 'po', 'quant'],
    'Chỉ số OLAP': ['sales', 'margin', 'stock', 'po', 'quant'],
    'Cửa hàng và thành phố': ['geo', 'sales', 'margin', 'stock', 'quant'],
    'Tối ưu đặt hàng': ['opt', 'order', 'saving', 'sales', 'po'],
  };
  function metricGuide(keys) {
    return '<div class="meth">' + keys.map(key => {
      const [heading, note, ...formulas] = guide[key];
      return `<h4>${esc(heading)}</h4><p>${esc(note)}</p>${formulas.map(f => `<div class="fl">${tex(f, true)}</div>`).join('')}`;
    }).join('') + '</div>';
  }

  // ============================================================ khung: menu, slicer, chip, footer
  function renderMenu() {
    const pg = PAGES.find(p => p.id === S.page), cur = pg.subs ? pg.subs.find(x => x.id === S.sub) : null;
    $('#menu').innerHTML = PAGES.map((p, i) => `<button class="${p.id === S.page ? 'on' : ''}" data-pg="${p.id}" title="${esc(p.title)} (phím ${i + 1})"${p.id === S.page ? ' aria-current="page"' : ''}>${ic(p.icon)}${esc(p.title)}</button>`).join('');
    $('#tabbar').innerHTML = PAGES.map(p => `<button class="${p.id === S.page ? 'on' : ''}"${p.id === S.page ? ' aria-current="page"' : ''} data-pg="${p.id}">${ic(p.icon)}<span>${esc(p.tab)}</span></button>`).join('');
    $('#dd').innerHTML = PAGES.map(p => `<button role="menuitem" class="${p.id === S.page && !p.subs ? 'on' : ''}" data-pg="${p.id}">${ic(p.icon)}${esc(p.title)}</button>` +
      (p.subs || []).map(x => `<button role="menuitem" class="sub${p.id === S.page && x.id === S.sub ? ' on' : ''}" data-pg="${x.id}">${esc(x.title)}</button>`).join('')).join('') +
      `<hr><button role="menuitemcheckbox" id="ddTheme" aria-checked="${document.documentElement.dataset.theme === 'dark'}">${ic('moon')}Chế độ tối<span class="theme-switch" aria-hidden="true"></span></button>
       <button role="menuitem" id="ddShare">${ic('globe')}Chia sẻ dashboard</button>`;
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
  const infoBtn = name => name ? `<button class="info" data-metric="${esc(name)}" title="Cách tính: ${esc(name)}" aria-label="Cách tính ${esc(name)}">${ic('info')}</button>` : '';
  const ctaBtn = (pg, label) => `<button class="cta" data-goto="${pg}">${esc(label)}${ic('arrowR')}</button>`;
  const card = (cls, h, opts = {}) => {
    const key = opts.hid || opts.chart || '';
    return `<section class="card ${cls}${opts.hero ? ' hero' : ''}"><header><div class="hd"><h2${key ? ` id="h-${key}"` : ''}>${esc(h)}</h2>${opts.sub ? `<span class="sub">${opts.sub}</span>` : ''}</div><div class="tools">${opts.tools || ''}${opts.cta || ''}${infoBtn(opts.metric)}${opts.method ? `<button class="info" data-method="1" title="Phương pháp, sai số và giới hạn" aria-label="Phương pháp, sai số và giới hạn">${ic('info')}</button>` : ''}</div></header><div class="body">${opts.body || `<div class="chart ${opts.size || ''}" id="${opts.chart}"></div>`}</div></section>`;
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
      ${card('ga', 'Ma trận nhà cung cấp', { chart: 'cScatter', size: 'tall', metric: 'Ma trận NCC' })}
      ${card('gb', 'Cơ cấu doanh thu theo nhóm NCC', { chart: 'cAbc', size: 'short', metric: 'Cơ cấu doanh thu' })}
      ${card('gc', 'Top 10 nhà cung cấp', { chart: 'cTop', metric: 'Mức cảnh báo NCC', cta: ctaBtn('ops', 'Xem cảnh báo') })}</div>`;
    const f = F(), fT = F({ noTime: true }), g = growthCtx();
    const tot = totals(f, ['sd', 'mg', 'turn', 'dos', 'pp90', 'plead']), noPO = poBlocked(f).length > 0;
    if (noPO) tot.pp90 = null;
    const qc = g.prev >= 1 ? totals(merge(fT, { q: new Set([g.cur]) }), ['sd', 'mg', 'turn', 'pp90']) : null;
    const qp = g.prev >= 1 ? totals(merge(fT, { q: new Set([g.prev]) }), ['sd', 'mg', 'turn', 'pp90']) : null;
    const mon = E.evaluate(['m'], ['sd'], fT), mv = id => Array.from({ length: 12 }, (_, i) => mon.value(i + 1, id).v ?? null);
    const rows = vendorRows(f), wr = rows.filter(watched), nc = wr.filter(r => r.level === 2).length, nw = wr.filter(r => r.level === 1).length;
    const delta = (a, b, mode) => {
      if (a == null || b == null || (mode === 'pct' && !b)) return `<span class="delta flat">—</span>`;
      const x = mode === 'pct' ? (a / b - 1) * 100 : a - b;
      if (!isFinite(x)) return `<span class="delta flat">—</span>`;
      const good = mode === 'inv' ? x < 0 : x > 0, suf = mode === 'pct' ? '%' : mode === 'pt' ? ' điểm %' : ' ngày';
      if (x === 0) return `<span class="delta flat">0${suf}</span>`;
      return `<span class="delta ${good ? 'up' : 'down'}">${x >= 0 ? '▲' : '▼'} ${V.sig(Math.abs(x))}${suf}</span>`;
    };
    const hi = S.q ? [(S.q - 1) * 3, S.q * 3 - 1] : null;
    const K = [
      { id: 'kAl', lb: 'NCC nhóm A–B cần xử lý', hero: true, alert: nc > 0, v: `${ic(nc ? 'crit' : 'ok')}${nf(nc)}`, u: `/ ${wr.length} NCC`, g: `${stHTML(nw ? 1 : 0, `${nw} theo dõi`)}<span class="cta">Xem danh sách${ic('arrowR')}</span>`, bar: [wr.length - nc - nw, nw, nc], metric: 'Số NCC cảnh báo' },
      { id: 'kSd', lb: 'Doanh thu', v: V.sig(tot.sd / 1000), u: 'tr USD', cmp: true, g: qc && delta(qc.sd, qp.sd, 'pct'), spark: mv('sd'), metric: 'Tăng trưởng QoQ' },
      { id: 'kMg', lb: 'Biên bán – mua', lv: level('mg', tot.mg), v: V.sig(tot.mg), u: '%', cmp: true, g: qc && delta(qc.mg, qp.mg, 'pt'), metric: 'Biên bán – mua',
        bullet: tot.mg == null ? null : { value: tot.mg, max: Math.max(40, tot.mg * 1.2), bands: [[TH.mg.crit, 0], [TH.mg.warn, 1], [1e9, 2]], marks: [[TH.mg.crit, TH.mg.crit + '%'], [TH.mg.warn, TH.mg.warn + '%']] } },
      { id: 'kTurn', lb: 'Vòng quay tồn', lv: level('dos', tot.dos), v: V.sig(tot.turn), u: 'vòng/năm', g: `<span>Đủ bán <b>${V.sig(tot.dos)}</b> ngày</span>`, metric: 'Số ngày cung ứng',
        bullet: tot.dos == null ? null : { value: tot.dos, max: Math.max(150, tot.dos * 1.2), bands: [[TH.dos.warn, 2], [TH.dos.crit, 1], [1e9, 0]], marks: [[TH.dos.warn, String(TH.dos.warn)], [TH.dos.crit, String(TH.dos.crit)]] } },
      { id: 'kLead', lb: 'Lead time P90', lv: noPO ? 0 : level('pp90', tot.pp90), v: V.sig(tot.pp90), u: noPO ? '' : 'ngày', cmp: !noPO, g: noPO ? `<span title="${PO_NOTE}">Không áp dụng</span>` : qc && delta(qc.pp90, qp.pp90, 'inv'), metric: 'Lead time P90',
        bullet: noPO || tot.pp90 == null ? null : { value: tot.pp90, max: Math.max(24, tot.pp90 * 1.3), bands: [[TH.pp90.warn, 2], [TH.pp90.crit, 1], [1e9, 0]], marks: [[TH.pp90.warn, String(TH.pp90.warn)], [TH.pp90.crit, String(TH.pp90.crit)]] } },
    ];
    $('#kpis').innerHTML = K.map(k => `<div class="kpi${k.alert ? ' alert' : ''}${k.hero ? ' hero' : ''}" ${k.hero ? 'role="button" tabindex="0" data-goto="ops" title="Mở danh sách cảnh báo"' : ''}><span class="lb">${k.lb}</span>${infoBtn(k.metric)}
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
      xFmt: v => V.money(v, 0, ''), yFmt: v => nf(v, 0) + '%', yTitle: 'Biên bán – mua (%)', xTitle: 'Doanh thu (USD)', xRef: medX, yRef: tot.mg, sel: S.v,
      quad: ['Ưu tiên giữ', 'Tiềm năng', 'Xem lại', 'Đàm phán giá'], legend: [[cols[0], 'Nhóm A'], [cols[1], 'Nhóm B'], [cols[2], 'Nhóm C'], ['ring', 'Cần xử lý']],
      onClick: p => toggle('v', p.id),
    });
    const crit = pts.filter(r => watched(r) && r.level === 2).sort((a, b) => b.sd - a.sd);
    say('cScatter', !wr.length ? 'Ma trận nhà cung cấp' : crit.length ? `Cần xử lý: ${crit.slice(0, 3).map(r => vShort(r.v)).join(', ')}${crit.length > 3 ? ` và ${crit.length - 3} NCC khác` : ''}` : 'Không NCC nhóm A–B nào cần xử lý');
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
      ${card('ga', 'Doanh thu và tiền mua theo tháng', { chart: 'tLine', hero: true, metric: 'Doanh thu' })}
      ${card('gb', 'Tăng trưởng doanh thu so tháng trước', { chart: 'tGrow', metric: 'Tăng trưởng MoM' })}
      ${card('gc', 'Biên theo tháng', { chart: 'tMg', metric: 'Mức biên' })}
      ${card('gd', 'So sánh quý', { hid: 'tQ', body: '<div class="tbl" id="tQ"></div>', metric: 'Tăng trưởng QoQ' })}</div>`;
    const f = F({ noTime: true }), R = E.evaluate(['m'], ['sd', 'rd', 'mg'], f);
    const labs = Array.from({ length: 12 }, (_, i) => `T${i + 1}`), val = id => labs.map((_, i) => R.value(i + 1, id).v ?? null);
    const sd = val('sd').map(v => v == null ? null : v * 1000), rd = val('rd').map(v => v == null ? null : v * 1000), mg = val('mg');
    const band = S.m ? [S.m - 1, S.m - 1] : S.q ? [(S.q - 1) * 3, S.q * 3 - 1] : null;
    const fin = sd.filter(v => v != null), mx = Math.max(...fin, ...rd.filter(v => v != null));
    V.lines($('#tLine'), { labels: labs, series: [{ name: 'Doanh thu', color: cv('s1'), values: sd }, { name: 'Tiền mua', color: cv('s2'), values: rd }], fmt: v => V.money(v, 1), axis: V.axisFmt(mx), yTitle: 'USD', band, onClick: i => toggle('m', i + 1) });
    if (fin.some(v => v > 0)) { const iMax = sd.indexOf(Math.max(...fin)); say('tLine', `Doanh thu cao nhất vào tháng ${iMax + 1}: ${V.money(sd[iMax], 1)}`); }
    const gr = sd.map((v, i) => i === 0 || v == null || !sd[i - 1] ? null : (v / sd[i - 1] - 1) * 100);
    V.diverging($('#tGrow'), { labels: labs.slice(1), values: gr.slice(1), fmt: v => V.signed(v), yTitle: 'So tháng trước (%)', sel: S.m > 1 ? S.m - 2 : null, onClick: i => toggle('m', i + 2) });
    const nDown = gr.filter(v => v != null && v < 0).length;
    if (!fin.some(v => v > 0)) say('tGrow', 'Không có doanh thu với bộ lọc này'); else say('tGrow', nDown ? `${nDown} tháng doanh thu giảm so tháng trước` : 'Doanh thu không giảm tháng nào');
    const totMg = totals(f, ['mg']).mg, mgv = mg.filter(v => v != null);
    V.lines($('#tMg'), {
      labels: labs, series: [{ name: 'Biên', color: cv('abcA'), values: mg }], fmt: v => V.pct(v), axis: v => nf(v, 0) + '%', yTitle: 'Biên (%)', yMin: Math.min(15, Math.floor(Math.min(...mgv) - 2)), band,
      ref: [{ v: TH.mg.crit, label: `Ngưỡng ${TH.mg.crit}%`, color: cv('ink2') }, { v: totMg, label: `TB ${V.sig(totMg)}%`, color: cv('axis') }],
      dots: v => v < TH.mg.crit ? cv('hi') : null, onClick: i => toggle('m', i + 1),
    });
    if (mgv.length) say('tMg', `Biên dao động từ ${V.pct(Math.min(...mgv))} đến ${V.pct(Math.max(...mgv))}`);
    // bảng quý: tăng trưởng QoQ + định dạng có điều kiện
    const Q = E.evaluate(['q'], ['sd', 'mg', 'rd'], f), qs = [1, 2, 3, 4].map(k => ({ k, sd: Q.value(k, 'sd').v, mg: Q.value(k, 'mg').v }));
    const mxq = Math.max(...qs.map(r => r.sd || 0));
    const dl = (x, suf, d = 1) => x == null ? '<span class="delta flat">—</span>' : `<span class="delta ${x >= 0 ? 'up' : 'down'}">${x >= 0 ? '▲' : '▼'} ${V.sig(Math.abs(x))}${suf}</span>`;
    $('#tQ').innerHTML = `<table><thead><tr><th>Quý</th><th class="n">Doanh thu<span class="u">USD</span></th><th class="n">QoQ</th><th class="n">Biên</th><th class="n">Δ biên<span class="u">điểm %</span></th></tr></thead><tbody>${qs.map((r, i) => {
      const p = qs[i - 1];
      return `<tr class="${S.q === r.k ? 'sel' : ''}${p && p.sd && r.sd != null && r.sd < p.sd ? ' down' : ''}" data-q="${r.k}"><td><b>Q${r.k}</b></td><td class="n dbar"><i style="width:${(r.sd || 0) / mxq * 100}%"></i><span>${usd(r.sd).replace(' USD', '')}</span></td><td class="n">${p && p.sd && r.sd != null ? dl((r.sd / p.sd - 1) * 100, '%') : dl(null)}</td><td class="n">${r.mg == null ? '—' : stHTML(level('mg', r.mg), V.pct(r.mg))}</td><td class="n">${p && p.mg != null && r.mg != null ? dl(r.mg - p.mg, '') : dl(null)}</td></tr>`;
    }).join('')}</tbody></table>`;
    $('#tQ').querySelectorAll('tr[data-q]').forEach(tr => tr.onclick = () => toggle('q', +tr.dataset.q));
    const best = qs.filter(r => r.sd != null).sort((a, b) => b.sd - a.sd)[0];
    if (best && best.sd > 0) say('tQ', `Q${best.k} có doanh thu cao nhất: ${usd(best.sd)}`);
  }

  // ============================================================ 2b–2d. PHÂN TÍCH CHUỖI THỜI GIAN (fact Bán hàng ở grain ngày; hàm tính trong ts.js)
  // Panel "Xu hướng, mùa vụ", "Dự báo", "Bất thường". Bộ lọc NCC / nhóm hàng / cửa hàng áp dụng cho chuỗi ngày;
  // slicer Kỳ / tháng là khung thời gian (drill-down: Quý → Tháng → Ngày; roll-up ngược lại).
  // fmt: có đơn vị (tiêu đề, tooltip, KPI); fmtS: không đơn vị, dùng trong bảng và nhãn khi đơn vị đã ghi ở tiêu đề cột / trục
  const TSM = { y: { label: 'Doanh thu', unit: 'USD', axisT: 'Doanh thu (USD)', fmt: v => V.money(v, 1), fmtS: v => V.money(v, 1, '') }, q: { label: 'SL bán', unit: 'chai', axisT: 'Số chai bán', fmt: v => V.qty(v), fmtS: v => V.money(v, 1, '') } };
  const GUNIT = { d: 'ngày', w: 'tuần', m: 'tháng', q: 'quý' }, GNEXT = { d: 'w', w: 'm', m: 'q' };
  const tsCache = new Map();
  const fKey = f => Object.keys(f).sort().map(k => k + ':' + [...f[k]].join(',')).join('|');
  const memo = (kind, f, fn) => { const k = kind + '|' + S.tsMeas + '|' + fKey(f); if (!tsCache.has(k)) tsCache.set(k, fn()); return tsCache.get(k); };
  const tsF = () => F({ noTime: true });
  const tsData = f => memo('day', f, () => E.daily(f, S.tsMeas));
  const dayOf = (m, dd = 1) => Math.round((Date.UTC(2024, m - 1, dd) - Date.UTC(2024, 0, 1)) / 864e5);
  function tsWindow() {
    if (S.m) return { d0: dayOf(S.m), d1: dayOf(S.m + 1) - 1, label: `tháng ${S.m}`, level: 'm' };
    if (S.q) return { d0: dayOf(S.q * 3 - 2), d1: dayOf(S.q * 3 + 1) - 1, label: `Q${S.q}`, level: 'q' };
    return { d0: 0, d1: 365, label: 'năm 2024', level: 'y' };
  }
  function scopeLab() { // phạm vi đang lọc, đưa vào tiêu đề storytelling
    const p = [];
    if (S.v != null) p.push(vShort(S.v)); else if (S.abc != null) p.push(`nhóm NCC ${ABCN[S.abc]}`);
    if (S.c != null) p.push(S.c === 1 ? 'rượu mạnh' : 'rượu vang');
    if (S.s != null) p.push(`cửa hàng ${STORE[S.s][0]}`); else if (S.city != null) p.push(cityName(S.city));
    return p.length ? ` (${p.join(', ')})` : '';
  }
  const okv = v => v != null && Number.isFinite(v);
  const tsEmpty = (main, id, msg) => { main.innerHTML = `<div class="page" id="${id}">${subnav()}${card('ga', 'Dữ liệu chưa đủ cho bộ lọc này', { hero: true, body: `<div class="empty">${esc(msg)}</div>` })}</div>`; };

  // ------------------------------------------------------------ công thức khi rê chuột (KaTeX; dự phòng MathML khi không có KaTeX)
  let TXC = {};
  const txHTML = (head, lines, subst, note) => `<div class="fx"><h4>${esc(head)}</h4>${lines.map(l => `<div class="fl">${tex(l, true)}</div>`).join('')}${subst ? `<div class="fl sub">${tex(subst, true)}</div>` : ''}${note ? `<div class="note">${esc(note)}</div>` : ''}</div>`;
  document.addEventListener('pointermove', e => { const t = e.target.closest?.('[data-tx]'); if (t && TXC[t.dataset.tx]) V.tip(e, TXC[t.dataset.tx]()); });
  document.addEventListener('pointerout', e => { if (e.target.closest?.('[data-tx]') && !e.relatedTarget?.closest?.('[data-tx]')) V.tip(null); });
  const tn = v => Number.isFinite(v) ? V.sig(v) : v === Infinity ? '\\infty' : '\\text{—}'; // số trong công thức (dấu phẩy thập phân được tex() bảo vệ)
  const kpiTs = k => `<div class="kpi"><span class="lb"${k.tx ? ` data-tx="${k.tx}"` : ''}>${k.lb}</span><span></span><div class="v"${k.tx ? ` data-tx="${k.tx}"` : ''}>${k.v}<small>${k.u || ''}</small></div><div class="g">${k.g || ''}</div></div>`;

  // ------------------------------------------------------------ 2b. Xu hướng, mùa vụ
  const tuneButton = active => `<button type="button" id="tune" class="op${active ? ' tuned' : ''}" aria-haspopup="dialog">Tham số</button>`;
  const forecastFor = (f, y) => memo('fc' + JSON.stringify(S.fixed), f, () => TS.forecast(y, { fixed: S.fixed }));
  function showParams() {
    const forecast = S.sub === 'fc';
    const names = { a: ['\\alpha', 'Mức'], b: ['\\beta', 'Xu hướng'], g: ['\\gamma', 'Mùa vụ tuần'], phi: ['\\phi', 'Hệ số tắt dần'] };
    const fields = forecast ? Object.entries(TS.grids).map(([k, grid]) =>
      `<label><span>${tex(names[k][0])} ${names[k][1]}</span><select name="${k}"><option value="">Tự động</option>${grid.map(v => `<option value="${v}"${S.fixed[k] === v ? ' selected' : ''}>${nf(v, 3)}</option>`).join('')}</select></label>`).join('') :
      `<label>Trung bình trượt (MA)<input name="maWindow" type="number" min="2" max="366" required value="${S.maWindow}"></label>
       <label>Số lần tăng, giảm liên tiếp tối thiểu<input name="runMin" type="number" min="2" max="365" required value="${S.runMin}"></label>`;
    modal(forecast ? 'Tham số Holt và Holt-Winters' : 'Tham số xu hướng', `<form id="tsParams">${fields}
      <p>${forecast ? `${tex('\\beta\\leq\\alpha,\\quad\\alpha+\\gamma\\leq1')}. Chỉ Holt-Winters dùng ${tex('\\gamma')}. Naive không dùng các hệ số này.` : 'MA dùng số kỳ ở cấp thời gian đang xem. Chỉ vẽ khi có đủ kỳ liên tiếp.'}</p>
      <div role="alert"></div><footer><button type="button" class="op" id="defaults">Mặc định</button><button type="submit" class="op">Áp dụng</button></footer></form>`);
    const form = $('#tsParams');
    $('#defaults').onclick = () => {
      if (forecast) form.querySelectorAll('select').forEach(el => { el.value = ''; });
      else { form.elements.maWindow.value = 3; form.elements.runMin.value = 2; }
      form.querySelector('[role=alert]').textContent = '';
    };
    form.oninput = () => { form.querySelector('[role=alert]').textContent = ''; };
    form.onsubmit = e => {
      e.preventDefault();
      const chosen = Object.fromEntries([...new FormData(form)].filter(([,v]) => v !== '').map(([k,v]) => [k, Number(v)]));
      if (forecast) {
        if (chosen.b > chosen.a || chosen.a + chosen.g > 1) {
          form.querySelector('[role=alert]').textContent = 'Các hệ số chưa thỏa điều kiện. Hãy đổi giá trị hoặc chọn Tự động.';
          return;
        }
        S.fixed = chosen;
      } else {
        Object.assign(S, chosen);
        S.tsShow.ma = true;
      }
      $('#mClose').click();
      render();
      $('#tune')?.focus();
    };
  }
  function pgTs(main) {
    const W = tsWindow(), grains = W.level === 'y' ? ['q', 'm', 'w', 'd'] : W.level === 'q' ? ['m', 'w', 'd'] : ['w', 'd'];
    if (!grains.includes(S.tsGrain)) S.tsGrain = grains.includes('m') ? 'm' : 'd';
    const G = S.tsGrain, M = TSM[S.tsMeas], f = tsF(), Dt = tsData(f);
    if (Dt.na) return tsEmpty(main, 'pg-ts', Dt.na);
    const canUp = W.level !== 'y' || G !== 'q';
    const tog = (k, l) => `<button class="tog${S.tsShow[k] ? ' on' : ''}" data-tog="${k}"${k === 'ma' ? ' data-tx="ma"' : ''} aria-pressed="${!!S.tsShow[k]}">${l}</button>`;
    const tools = `${seg('tsMeas', [['y', 'Doanh thu'], ['q', 'SL bán']], S.tsMeas)}${seg('tsGrain', grains.map(g => [g, TS.GRAINS[g]]), G)}<div class="togs" role="group" aria-label="Đường phân tích">${tog('reg', 'Hồi quy')}${tog('ma', `MA${S.maWindow}`)}${tog('ext', 'Đỉnh, đáy')}</div><button class="op" id="tsUp" title="Lên một cấp" aria-label="Lên một cấp"${canUp ? '' : ' disabled'}>${ic('zoomOut')}</button>${tuneButton(S.maWindow !== 3 || S.runMin !== 2)}`;
    main.innerHTML = `<div class="page" id="pg-ts">${subnav()}<div class="kpis" id="tsK"></div>
      ${card('ga', 'Xu hướng', { chart: 'tsC', hero: true, tools, method: true })}

      ${card('gw', 'Theo thứ trong tuần', { chart: 'tsW' })}
      ${card('gh', 'Tháng × thứ', { chart: 'tsH' })}
      ${card('gr', 'Giai đoạn tăng, giảm liên tiếp', { hid: 'tsR', body: '<div class="tbl" id="tsR"></div>' })}</div>`;
    const y = Dt.values, sc = scopeLab(), u = GUNIT[G];
    const per = TS.periods(y, G, W.d0, W.d1), vals = per.map(p => p.partial ? null : p.value);
    const lr = TS.linreg(vals), cls = TS.trendClass(lr), mav = TS.ma(vals, S.maWindow), ex = TS.extrema(vals, G === 'd' ? 3 : 2), rn = TS.runs(vals, S.runMin);
    const mon = TS.periods(y, 'm', W.d0, W.d1).map(p => p.partial ? null : p.value), gr = TS.avgGrowth(mon), monP = TS.periods(y, 'm', W.d0, W.d1);
    const wk = TS.weekday(y, W.d0, W.d1);
    if (!vals.some(okv)) return tsEmpty(main, 'pg-ts', 'Không có giao dịch trong khung thời gian này');
    const dirTxt = ['ổn định', 'tăng', 'giảm'][cls.dir === 1 ? 1 : cls.dir === -1 ? 2 : 0];

    if (!mav.some(okv)) {
      const btn = $('[data-tog="ma"]');
      btn.disabled = true;
      btn.title = `Cần ${S.maWindow} ${u} liên tiếp. Giảm số kỳ trong Tham số.`;
      btn.setAttribute('aria-pressed', 'false');
      btn.classList.remove('on');
    }
    // công thức
    const nV = vals.filter(okv).length;
    TXC = {
      cmgr: () => txHTML('Tốc độ tăng bình quân', ['\\bar{t} = \\sqrt[n-1]{\\frac{y_n}{y_1}}', '\\bar{a} = (\\bar{t} - 1) \\times 100'], gr ? `\\bar{a} = \\left(\\sqrt[${gr.n - 1}]{\\frac{${tn(gr.last, 0)}}{${tn(gr.first, 0)}}} - 1\\right) \\times 100 = ${tn(gr.rate)}%` : '', 'Từ tháng đầu đến tháng cuối có đủ ngày'),
      reg: () => txHTML('Hồi quy tuyến tính theo thời gian', ['\\hat{y}_t = a + b\\,t', 'b = \\frac{\\sum (t - \\bar{t})(y_t - \\bar{y})}{\\sum (t - \\bar{t})^2}', 'R^2 = 1 - \\frac{\\sum (y_t - \\hat{y}_t)^2}{\\sum (y_t - \\bar{y})^2}'], lr ? `b = ${tn(lr.b, 0)},\\; \\frac{b}{\\bar{y}} = ${tn(cls.rel)}%,\\; R^2 = ${tn(lr.r2, 2)},\\; t_b = ${tn(lr.t, 1)}` : '', `${nV} kỳ quan sát`),
      ma: () => txHTML('Trung bình trượt', ['\\mathrm{MA}_k(t)=\\frac1k\\sum_{j=0}^{k-1} y_{t-j}'], `k=${S.maWindow}`),
      si: () => txHTML('Chỉ số thời vụ theo thứ', ['\\bar{y}_w = \\frac{\\sum_{\\text{ngày thứ } w} y}{\\text{số ngày thứ } w}', 'I_w = \\frac{\\bar{y}_w}{\\bar{y}_0} \\times 100'], wk.hi != null ? `I_{\\text{${TS.WD[wk.hi]}}} = \\frac{${tn(wk.avg[wk.hi], 0)}}{${tn(wk.y0, 0)}} \\times 100 = ${tn(wk.idx[wk.hi], 0)}` : '', 'Chia cho số ngày của từng thứ để loại bỏ ảnh hưởng số ngày khác nhau'),
      we: () => txHTML('Cuối tuần so ngày thường', ['\\Delta = \\left(\\frac{\\bar{y}_{\\text{T7, CN}}}{\\bar{y}_{\\text{T2–T6}}} - 1\\right) \\times 100'], wk.weGap != null ? `\\Delta = \\left(\\frac{${tn(wk.avgWe, 0)}}{${tn(wk.avgWk, 0)}} - 1\\right) \\times 100 = ${tn(wk.weGap)}%` : ''),
    };

    // KPI (summary, tr.16)
    $('#tsK').innerHTML = [
      { tx: 'cmgr', lb: 'Tăng bình quân mỗi tháng', v: gr ? V.signed(gr.rate) : '—', u: gr ? '/tháng' : '', g: gr ? `${esc(monP.find(p => !p.partial && p.value)?.label || '')} → ${esc(monP.filter(p => !p.partial).at(-1)?.label || '')}: ${M.fmt(gr.first)} → ${M.fmt(gr.last)}` : 'Cần ít nhất 2 tháng đủ ngày' },
      { tx: 'reg', lb: 'Xu hướng hồi quy', v: lr ? dirTxt[0].toUpperCase() + dirTxt.slice(1) : '—', u: lr ? `${V.signed(cls.rel)}/${u}` : '', g: lr ? tex(`R^2=${V.sig(lr.r2)},\\quad t_b=${Number.isFinite(lr.t) ? V.sig(lr.t) : '\\infty'}`) : 'Cần ít nhất 3 kỳ' },
      { tx: 'si', lb: 'Cao điểm trong tuần', v: wk.hi != null ? TS.WD[wk.hi] : '—', u: wk.hi != null ? tex(`I=${V.sig(wk.idx[wk.hi])}`) : '', g: wk.lo != null ? `Thấp điểm: ${TS.WD[wk.lo]}` : '' },
      { tx: 'we', lb: 'Cuối tuần so ngày thường', v: V.signed(wk.weGap), u: '', g: wk.avgWe != null ? `T7–CN ${M.fmtS(wk.avgWe)} / T2–T6 ${M.fmtS(wk.avgWk)} ${M.unit}` : '' },
    ].map(kpiTs).join('');

    // biểu đồ xu hướng (hero)
    const sh = S.tsShow;
    const layers = [{ kind: 'line', name: M.label, color: cv('s1'), values: vals, width: G === 'd' ? 1.5 : 2 }];
    if (sh.reg && lr) layers.push({ kind: 'line', name: 'Hồi quy tuyến tính', color: cv('ink2'), values: vals.map((_, i) => lr.fit(i)), width: 1.5, dots: false });
    if (sh.ma && mav.some(okv)) layers.push({ kind: 'line', name: `MA${S.maWindow}`, color: cv('s3'), values: mav, width: 2, dots: G !== 'd' && mav.length <= 40 });
    const marks = sh.ext ? [...ex.peaks.map(i => ({ i, v: vals[i], color: cv('hi'), label: `Đỉnh ${per[i].label}`, ink: cv('hiInk') })), ...ex.troughs.map(i => ({ i, v: vals[i], color: cv('hi'), label: `Đáy ${per[i].label}`, ink: cv('hiInk'), below: true }))] : [];
    const mx = Math.max(...vals.filter(okv));
    V.tsChart($('#tsC'), {
      labels: per.map(p => p.label), layers, marks, markLegend: marks.length ? [{ color: cv('hi'), name: 'Đỉnh, đáy' }] : [],
      fmt: M.fmt, axis: V.axisFmt(mx), yTitle: M.axisT, xTitle: TS.GRAINS[G], labelW: G === 'd' ? 48 : G === 'w' ? 52 : 40,
      tipAt: i => {
        const p = per[i], v = vals[i];
        let h = `<h4>${esc(p.range)}</h4>` + V.tipRow(cv('s1'), M.label, p.partial ? 'kỳ chưa đủ ngày, không tính' : M.fmt(p.value));
        if (sh.reg && lr) h += V.tipRow(cv('ink2'), 'Hồi quy', M.fmt(lr.fit(i)));
        if (sh.ma && okv(mav[i])) h += V.tipRow(cv('s3'), `MA${S.maWindow}`, M.fmt(mav[i]));
        if (i > 0 && okv(v) && vals[i - 1]) h += V.tipRow(cv('surface2'), `So ${u} trước`, V.signed((v / vals[i - 1] - 1) * 100));

        if (!p.partial && p.nOpen < p.nDays) h += `<div class="note">Có ${p.nDays - p.nOpen} ngày cả chuỗi không giao dịch</div>`;

        return h;
      },
      onClick: i => { const p = per[i]; if (G === 'q') { S.tsGrain = 'm'; set('q', (p.key % 4) + 1); } else if (G === 'm') { S.tsGrain = 'd'; set('m', p.key + 1); } else if (G === 'w') { S.tsGrain = 'd'; render(); } },
    });

    say('tsC', `${M.label}${sc} trong ${W.label}: ${lr ? dirTxt : 'chưa đủ kỳ'}${lr && cls.dir ? ` ${V.sig(Math.abs(cls.rel))}%/${u}` : ''}`);

    // theo thứ trong tuần: một màu, màu nhấn cho cao điểm (tr.27)
    V.colBars($('#tsW'), {
      labels: TS.WDS, values: wk.avg, colors: wk.avg.map((_, i) => i === wk.hi ? cv('hi') : cv('s1')), fmt: V.axisFmt(Math.max(...wk.avg.filter(okv))), yTitle: `TB 1 ngày (${M.unit})`, xTitle: 'Thứ',
      tipAt: i => `<h4>${TS.WD[i]}</h4>${V.tipRow(i === wk.hi ? cv('hi') : cv('s1'), 'TB 1 ngày', M.fmt(wk.avg[i]))}${V.tipRow(cv('surface2'), 'TB mọi ngày', M.fmt(wk.y0))}${V.tipRow(cv('surface2'), 'Số ngày', nf(wk.n[i]))}${V.tipRow(cv('surface2'), 'Chỉ số thời vụ', nf(wk.idx[i], 0))}<div class="fl">${tex(`I = \\frac{${tn(wk.avg[i], 0)}}{${tn(wk.y0, 0)}} \\times 100 = ${tn(wk.idx[i], 0)}`)}</div>`,
    });
    if (wk.hi != null) say('tsW', `Bình quân ngày cao nhất vào ${TS.WD[wk.hi].toLowerCase()}`);

    // tháng × thứ (heat grid): màu tuần tự 5 bậc theo ngũ phân vị
    const hm = TS.heat(y), cells = hm.avg.flat().filter(okv).sort((a, b) => a - b), qb = [0.2, 0.4, 0.6, 0.8].map(p => E.quant(cells, p)), ramp = [1, 2, 3, 4, 5].map(i => cv('seq' + i));
    const monAvg = hm.avg.map((r, m) => { const s = r.reduce((a, v, w) => a + (okv(v) ? v * hm.n[m][w] : 0), 0), n = hm.n[m].reduce((a, b) => a + b, 0); return n ? s / n : null; });
    let best = null; hm.avg.forEach((r, m) => r.forEach((v, w) => { if (okv(v) && (!best || v > best.v)) best = { m, w, v }; }));
    V.heatgrid($('#tsH'), {
      rows: Array.from({ length: 12 }, (_, i) => `T${i + 1}`), cols: TS.WDS, value: (m, w) => hm.avg[m][w], selRow: S.m ? S.m - 1 : null,
      color: v => { const b = qb.filter(t => v > t).length; return { fill: ramp[b], ink: b >= 3 ? '#fff' : cv('ordInk') }; },
      legend: cells.length ? { steps: ramp, lo: M.fmt(cells[0]), hi: M.fmt(cells.at(-1)) } : null, yTitle: 'Tháng', xTitle: 'Thứ',
      tipAt: (m, w) => `<h4>${TS.WD[w]}, tháng ${m + 1}</h4>${V.tipRow(cv('seq4'), 'TB 1 ngày', M.fmt(hm.avg[m][w]))}${V.tipRow(cv('surface2'), 'Số ngày', nf(hm.n[m][w]))}${okv(hm.avg[m][w]) && monAvg[m] ? V.tipRow(cv('surface2'), 'So TB tháng', V.signed((hm.avg[m][w] / monAvg[m] - 1) * 100)) : ''}`,
      onClick: m => { S.tsGrain = 'd'; set('m', m + 1); },
    });
    if (best) say('tsH', `Đỉnh năm 2024 vào ${TS.WD[best.w].toLowerCase()} tháng ${best.m + 1}`);

    // giai đoạn tăng/giảm liên tiếp
    const rs = [...rn].sort((a, b) => b.len - a.len || Math.abs(b.chg) - Math.abs(a.chg));
    $('#tsR').innerHTML = rs.length ? `<table><thead><tr><th>Giai đoạn</th><th>Hướng</th><th class="n">Số ${u}<span class="u">liên tiếp</span></th><th class="n">Thay đổi<span class="u">%</span></th></tr></thead><tbody>${rs.slice(0, 12).map(r => `<tr><td>${esc(per[r.from].label)} → ${esc(per[r.to].label)}</td><td><span class="delta ${r.dir > 0 ? 'up' : 'down'}">${r.dir > 0 ? '▲ Tăng' : '▼ Giảm'}</span></td><td class="n">${r.len}</td><td class="n">${V.signed(r.chg)}</td></tr>`).join('')}</tbody></table>` : `<div class="empty">Không có giai đoạn tăng hoặc giảm từ ${S.runMin} ${u} liên tiếp</div>`;

    say('tsR', rs.length ? `Chuỗi ${rs[0].dir > 0 ? 'tăng' : 'giảm'} dài nhất gồm ${rs[0].len} ${u}` : 'Biến động liên tiếp');

  }
  function tsRollUp() {
    const W = tsWindow(), G = S.tsGrain;
    if (W.level === 'm') { S.tsGrain = 'm'; return set('m', null); }
    if (W.level === 'q') { if (G === 'm') { S.tsGrain = 'q'; return set('q', null); } S.tsGrain = 'm'; return render(); }
    if (GNEXT[G]) { S.tsGrain = GNEXT[G]; render(); }
  }

  // ------------------------------------------------------------ 2c. Dự báo
  const MCOL = { naive: 's5', holt: 's3', hw: 's4' };
  const parTxt = (p, hw) => tex(`\\alpha=${V.sig(p.a)},\\;\\beta=${V.sig(p.b)},\\;${hw ? `\\gamma=${V.sig(p.g)},\\;` : ''}\\phi=${V.sig(p.phi)}`);
  function pgFc(main) {
    const f = tsF(), Dt = tsData(f), M = TSM[S.tsMeas], sc = scopeLab();
    if (Dt.na) return tsEmpty(main, 'pg-fc', Dt.na);
    const R = forecastFor(f, Dt.values);
    const tools = `${seg('tsMeas', [['y', 'Doanh thu'], ['q', 'SL bán']], S.tsMeas)}${seg('fcGrain', [['d', 'Ngày'], ['m', 'Tháng']], S.fcGrain)}${seg('fcModel', [['', 'Tự động'], ['naive', 'Naive'], ['holt', 'Holt'], ['hw', 'Holt-Winters']].filter(([k]) => !k || !R.ids || R.ids.includes(k)), S.fcModel)}${tuneButton(Object.keys(S.fixed).length)}`;
    main.innerHTML = `<div class="page" id="pg-fc">${subnav()}<div class="kpis" id="fcK"></div>
      ${card('ga', 'Dự báo', { chart: 'fcC', hero: true, tools, method: true })}
      ${card('gb', 'Dự báo theo tháng', { hid: 'fcT', body: '<div class="tbl" id="fcT"></div>' })}
      ${card('gd', 'Thực tế và dự báo trên tập kiểm định', { chart: 'fcV' })}
      ${card('gc', 'So sánh mô hình', { hid: 'fcM', body: '<div class="tbl" id="fcM"></div>' })}
    </div>`;
    if (!R.fc) return tsEmpty(main, 'pg-fc', `Không đủ dữ liệu để dự báo${sc}: ${R.adq.reasons.join(', ')}. Hãy mở rộng bộ lọc.`);
    const id = S.fcModel && R.ids.includes(S.fcModel) ? S.fcModel : R.best, FC = R.fc[id], cvm = R.cv[id].all, y = Dt.values, n = R.n;
    const sum = (a, b) => { let s = 0; for (let d = a; d <= b; d++) if (TS.ok(y[d])) s += y[d]; return s; };
    const q1 = sum(0, 90), yoy = q1 ? (FC.total.point / q1 - 1) * 100 : null, short = TS.MODELS[id].short;
    TXC = {
      pi: () => txHTML('Khoảng dự báo 95%', ['y^{(r)}_{T+h} = \\hat{y}_{T+h|T+h-1} + \\varepsilon^{(r)},\\; \\varepsilon \\sim N(0, \\hat{\\sigma}^2)', '[\\,Q_{2,5\\%},\\; Q_{97,5\\%}\\,] \\text{ của } \\sum_{h} y^{(r)}_{T+h},\\; r = 1,\\ldots,1000'], `\\hat{\\sigma} = ${tn(R.fits[id].sigma)}`, 'Mô phỏng 1.000 đường đi; khoảng của tổng tháng, tổng quý lấy trên tổng mỗi đường đi'),
      mae: () => txHTML('MAE: sai số tuyệt đối trung bình', ['\\text{MAE} = \\frac{1}{n} \\sum |y_t - \\hat{y}_t|'], `\\text{MAE} = ${tn(cvm.mae, 0)},\\; n = ${nf(cvm.n)}`, 'Trên mọi ngày dự báo của 5 gốc kiểm định cuốn chiếu'),
      rmse: () => txHTML('RMSE: căn bậc hai sai số bình phương trung bình', ['\\text{RMSE} = \\sqrt{\\frac{1}{n} \\sum (y_t - \\hat{y}_t)^2}'], `\\text{RMSE} = ${tn(cvm.rmse, 0)}`, 'Phạt nặng các ngày sai lớn'),
      wape: () => txHTML('WAPE: sai số tuyệt đối có trọng số', ['\\text{WAPE} = \\frac{\\sum |y_t - \\hat{y}_t|}{\\sum |y_t|} \\times 100'], `\\text{WAPE} = ${tn(cvm.wape)}%`, 'Chọn mô hình có WAPE thấp nhất'),
      naive: () => txHTML('Naive mùa vụ (đường cơ sở)', ['\\hat{y}_{T+h} = y_{T+h-7k},\\; k = \\left\\lceil h/7 \\right\\rceil'], '', 'Lặp lại doanh thu cùng thứ của tuần cuối'),
      holt: () => txHTML('Holt, xu hướng tắt dần', ['\\ell_t = \\ell_{t-1} + \\phi b_{t-1} + \\alpha e_t', 'b_t = \\phi b_{t-1} + \\beta e_t', '\\hat{y}_{T+h} = \\ell_T + (\\phi + \\phi^2 + \\dots + \\phi^h)\\, b_T'], R.fits.holt ? `\\alpha = ${tn(R.fits.holt.p.a, 2)},\\; \\beta = ${tn(R.fits.holt.p.b, 3)},\\; \\phi = ${tn(R.fits.holt.p.phi, 2)}` : '', 'Tối thiểu hóa sai số bình phương với các hệ số chưa cố định'),
      hw: () => txHTML('Holt-Winters cộng tính, mùa vụ tuần (m = 7)', ['\\ell_t = \\ell_{t-1} + \\phi b_{t-1} + \\alpha e_t', 'b_t = \\phi b_{t-1} + \\beta e_t', 's_t = s_{t-7} + \\gamma e_t', '\\hat{y}_{T+h} = \\ell_T + \\phi_h b_T + s_{T+h-7k}'], R.fits.hw ? `\\alpha = ${tn(R.fits.hw.p.a, 2)},\\; \\beta = ${tn(R.fits.hw.p.b, 3)},\\; \\gamma = ${tn(R.fits.hw.p.g, 2)},\\; \\phi = ${tn(R.fits.hw.p.phi, 2)}` : '', R.hwOk ? 'Có mùa vụ tuần' : 'Mùa vụ tuần yếu'),
    };
    const pick = S.fcModel && id === S.fcModel ? 'Thủ công' : 'Tự động';
    $('#fcK').innerHTML = [
      { tx: 'pi', lb: `Dự báo Q1/2025 (${M.label.toLowerCase()})`, v: M.fmt(FC.total.point), g: `95%: ${M.fmtS(FC.total.lo)} – ${M.fmt(FC.total.hi)}` },
      { lb: 'So cùng kỳ Q1/2024', v: V.signed(yoy), g: `Q1/2024: ${M.fmt(q1)}` },
      { tx: id, lb: 'Mô hình', v: esc(short), g: pick },
      { tx: 'mae', lb: 'MAE mỗi ngày', v: M.fmt(cvm.mae), g: `RMSE ${M.fmt(cvm.rmse)}` },
      { tx: 'wape', lb: 'WAPE (kiểm định)', v: V.pct(cvm.wape), g: `${nf(cvm.n)} lượt` },
    ].map(kpiTs).join('');

    // biểu đồ thực tế + dự báo + khoảng 95% (phân biệt bằng màu và chú giải, không dùng nét đứt: tr.30)
    const fcol = cv(MCOL[id]), band95 = cv('band') || cv('seq1');
    let labels, act, fpt, flo, fhi, ranges, band = null;
    if (S.fcGrain === 'd') {
      const N = n + R.H; labels = Array.from({ length: N }, (_, d) => TS.dayLab(d, d >= n));
      act = labels.map((_, d) => d < n && TS.ok(y[d]) ? y[d] : null);
      fpt = labels.map((_, d) => d >= n ? FC.point[d - n] : null); flo = labels.map((_, d) => d >= n ? FC.lo[d - n] : null); fhi = labels.map((_, d) => d >= n ? FC.hi[d - n] : null);
      ranges = labels.map((_, d) => ({ from: d, to: d }));
      const W = tsWindow(); if (W.level !== 'y') band = [W.d0, W.d1];
    } else {
      const mp = TS.periods(y, 'm'); labels = [...mp.map(p => p.label), ...FC.months.map(m => TS.monLab(m.m))];
      act = [...mp.map(p => p.value), null, null, null]; fpt = [...mp.map(() => null), ...FC.months.map(m => m.point)];
      flo = [...mp.map(() => null), ...FC.months.map(m => m.lo)]; fhi = [...mp.map(() => null), ...FC.months.map(m => m.hi)];
      ranges = [...mp.map(p => ({ from: p.from, to: p.to })), ...FC.months];
      if (S.m) band = [S.m - 1, S.m - 1]; else if (S.q) band = [S.q * 3 - 3, S.q * 3 - 1];
    }
    V.tsChart($('#fcC'), {
      labels, band, fmt: M.fmt, axis: V.axisFmt(Math.max(...fhi.filter(okv), ...act.filter(okv))), yTitle: M.axisT, xTitle: S.fcGrain === 'd' ? 'Ngày' : 'Tháng', labelW: S.fcGrain === 'd' ? 52 : 44,
      connectAt: S.fcGrain === 'd' ? n : 12,
      layers: [{ kind: 'range', name: 'Khoảng dự báo 95%', color: band95, lo: flo, hi: fhi }, { kind: 'line', name: 'Thực tế 2024', color: cv('s1'), values: act, width: S.fcGrain === 'd' ? 1.4 : 2 }, { kind: 'line', name: `Dự báo (${short})`, color: fcol, values: fpt, width: 2, dots: S.fcGrain !== 'd' }],
      tipAt: i => {
        const r = ranges[i], isF = okv(fpt[i]);
        let h = `<h4>${esc(S.fcGrain === 'd' ? `${TS.WD[TS.wd(r.from)]}, ${TS.dayLab(r.from, true)}` : labels[i])}</h4>`;
        if (isF) h += V.tipRow(fcol, `Dự báo (${short})`, M.fmt(fpt[i])) + V.tipRow(band95, 'Khoảng 95%', `${M.fmt(flo[i])} – ${M.fmt(fhi[i])}`) + (S.fcGrain === 'm' && act[i - 12] != null ? V.tipRow(cv('s1'), `Cùng kỳ 2024`, M.fmt(act[i - 12])) : '');
        else h += V.tipRow(cv('s1'), 'Thực tế', act[i] == null ? 'không giao dịch' : M.fmt(act[i]));
        return h;
      },
    });
    say('fcC', `${M.label}${sc} Q1/2025${yoy == null ? '' : `: ${V.signed(yoy)} so với cùng kỳ`}`);

    // bảng dự báo theo tháng
    const mp24 = TS.periods(y, 'm');
    const forecastRow = (label, m, a) => `<tr><td>${label}</td><td class="n"><b>${M.fmtS(m.point)}</b></td><td class="n">${M.fmtS(m.lo)} – ${M.fmtS(m.hi)}</td><td class="n" title="2024: ${M.fmt(a)}">${a ? V.signed((m.point / a - 1) * 100) : '—'}</td></tr>`;
    $('#fcT').innerHTML = `<table><thead><tr><th>2025</th><th class="n">Dự báo<span class="u">${M.unit}</span></th><th class="n" data-tx="pi">Khoảng 95%<span class="u">${M.unit}</span></th><th class="n">So 2024<span class="u">%</span></th></tr></thead>
      <tbody>${FC.months.map((m, k) => forecastRow('T' + (k + 1), m, mp24[k].value)).join('')}</tbody>
      <tfoot>${forecastRow('Q1', FC.total, q1)}</tfoot></table>`;
    const mTop = FC.months.reduce((a, b) => (b.point > a.point ? b : a));
    say('fcT', `${TS.monLab(mTop.m)} dự báo cao nhất: ${M.fmt(mTop.point)}`);

    // so sánh mô hình (sai số kiểm định cuốn chiếu)
    const allIds = ['naive', 'holt', 'hw'];
    $('#fcM').innerHTML = `<table><thead><tr><th>Mô hình</th><th class="n" data-tx="mae">MAE<span class="u">${M.unit}/ngày</span></th><th class="n" data-tx="rmse">RMSE<span class="u">${M.unit}/ngày</span></th><th class="n" data-tx="wape">WAPE<span class="u">%</span></th></tr></thead><tbody>${allIds.map(k => {
      if (!R.ids.includes(k)) return `<tr class="off"><td data-tx="${k}">${esc(TS.MODELS[k].short)}</td><td colspan="3">Mùa vụ tuần yếu</td></tr>`;
      const c = R.cv[k].all;
      return `<tr data-model="${k}" class="${k === id ? 'sel' : ''}"><td data-tx="${k}">${esc(TS.MODELS[k].short)}</td><td class="n">${M.fmtS(c.mae)}</td><td class="n">${M.fmtS(c.rmse)}</td><td class="n"><b>${V.pct(c.wape)}</b></td></tr>`;
    }).join('')}</tbody></table>`;
    $('#fcM').querySelectorAll('tr[data-model]').forEach(tr => tr.onclick = () => { S.fcModel = tr.dataset.model === R.best ? '' : tr.dataset.model; render(); });
    say('fcM', `${TS.MODELS[R.best].short} có WAPE thấp nhất (${V.pct(R.cv[R.best].all.wape)})`);

    // tập kiểm định: gốc cuối (phép chia huấn luyện / kiểm định theo thứ tự thời gian)
    const o = R.origins.at(-1), L = n - o, vl = Array.from({ length: L }, (_, h) => TS.dayLab(o + h));
    const lastF = k => R.cv[k].folds.at(-1);
    V.tsChart($('#fcV'), {
      labels: vl, fmt: M.fmt, axis: V.axisFmt(Math.max(...Array.from({ length: L }, (_, h) => y[o + h]).filter(okv))), yTitle: M.axisT, xTitle: 'Ngày', labelW: 52,
      layers: [{ kind: 'line', name: 'Thực tế', color: cv('s1'), values: vl.map((_, h) => TS.ok(y[o + h]) ? y[o + h] : null), width: 2, dots: false }, ...R.ids.map(k => ({ kind: 'line', name: TS.MODELS[k].short, color: cv(MCOL[k]), values: [...lastF(k).pred], width: k === id ? 2 : 1.3, dots: false }))],
      tipAt: h => `<h4>${TS.WD[TS.wd(o + h)]}, ${TS.dayLab(o + h, true)}</h4>${V.tipRow(cv('s1'), 'Thực tế', TS.ok(y[o + h]) ? M.fmt(y[o + h]) : 'không giao dịch')}${R.ids.map(k => V.tipRow(cv(MCOL[k]), TS.MODELS[k].short, M.fmt(lastF(k).pred[h]))).join('')}`,
    });
    const lf = lastF(id).m;
    say('fcV', `Kiểm định ${TS.dayLab(o)}–${TS.dayLab(n - 1)}: ${short} lệch ${V.pct(lf.wape)} (WAPE)`);

  }

  // ------------------------------------------------------------ 2d. Bất thường
  function pgAno(main) {
    const f = tsF(), Dt = tsData(f), M = TSM[S.tsMeas], sc = scopeLab();
    if (Dt.na) return tsEmpty(main, 'pg-ano', Dt.na);
    const y = Dt.values, adq = TS.adequacy(y);
    const tools = `${seg('tsMeas', [['y', 'Doanh thu'], ['q', 'SL bán']], S.tsMeas)}<div class="sl"><span data-tx="z">${tex('|z|\\geq')}</span>${seg('anoThr', [[3, '3'], [3.5, '3,5'], [4, '4']], S.anoThr)}</div>`;
    main.innerHTML = `<div class="page" id="pg-ano">${subnav()}<div class="kpis" id="anK"></div>
      ${card('ga', 'Ngày bất thường', { chart: 'anC', hero: true, tools, method: true })}
      ${card('gt', 'Danh sách ngày bất thường', { hid: 'anT', body: '<div class="tbl" id="anT"></div>' })}
      ${card('gd', 'Chi tiết ngày', { hid: 'anD', body: '<div class="anod" id="anD"></div>' })}</div>`;
    if (adq.pos < 60) return tsEmpty(main, 'pg-ano', `Chỉ có ${adq.pos} ngày bán hàng. Cần ít nhất 60 ngày để phát hiện bất thường.`);
    const A = memo('ano' + S.anoThr, f, () => TS.anomalies(y, S.anoThr));
    const W = tsWindow();
    const list = A.list.filter(a => a.d >= W.d0 && a.d <= W.d1).sort((a, b) => Math.abs(b.z) - Math.abs(a.z));
    const byDay = new Map(list.map(a => [a.d, a]));
    const sel = byDay.get(S.anoDay) || list[0] || null;
    TXC = {
      z: () => txHTML('Điểm z bền vững', ['E_t = T_t \\times S_w', 'p_t = \\frac{y_t}{E_t} - 1', 'z_t = \\frac{0,6745\\,(p_t - \\tilde{p})}{\\text{MAD}}'], `\\tilde{p} = ${tn(A.med * 100, 2)}%,\\; \\text{MAD} = ${tn(A.mad * 100, 2)}%`, 'Đã điều chỉnh xu hướng và mùa vụ tuần'),
    };
    const up = list.filter(a => a.pct > 0), dn = list.filter(a => a.pct < 0);
    const big = (arr, s) => arr.length ? arr.reduce((a, b) => (s * b.pct > s * a.pct ? b : a)) : null, bu = big(up, 1), bd = big(dn, -1);
    $('#anK').innerHTML = [
      { tx: 'z', lb: 'Ngày bất thường', v: nf(list.length), u: W.level === 'y' ? `/ ${nf(adq.open)} ngày` : 'trong ' + W.label, g: `${up.length} tăng, ${dn.length} giảm` },
      { lb: 'Tăng mạnh nhất', v: bu ? TS.dayLab(bu.d) : '—', u: bu ? TS.WD[TS.wd(bu.d)] : '', g: bu ? `<span class="delta up">${V.signed(bu.pct, 0)}</span> so kỳ vọng (+${M.fmt(bu.diff)})` : '' },
      { lb: 'Giảm mạnh nhất', v: bd ? TS.dayLab(bd.d) : '—', u: bd ? TS.WD[TS.wd(bd.d)] : '', g: bd ? `<span class="delta down">${V.signed(bd.pct, 0)}</span> so kỳ vọng (−${M.fmt(Math.abs(bd.diff))})` : '' },
      { tx: 'z', lb: 'Độ lệch điển hình (MAD)', v: V.pct(A.mad * 100), g: tex('|z|\\geq ' + V.sig(S.anoThr)) },
    ].map(kpiTs).join('');

    // biểu đồ ngày: thực tế, kỳ vọng sau khi khử xu hướng và mùa vụ, điểm bất thường (màu nhấn cam, tr.27)
    const labels = Array.from({ length: y.length }, (_, d) => TS.dayLab(d)), vals = [...y].map(v => TS.ok(v) ? v : null), exp = [...A.E].map(v => TS.ok(v) ? v : null);

    V.tsChart($('#anC'), {
      labels, fmt: M.fmt, axis: V.axisFmt(Math.max(...vals.filter(okv))), yTitle: M.axisT, xTitle: 'Ngày', labelW: 52, band: W.level !== 'y' ? [W.d0, W.d1] : null,
      layers: [{ kind: 'line', name: 'Thực tế', color: cv('s1'), values: vals, width: 1.3, dots: false }, { kind: 'line', name: 'Kỳ vọng (xu hướng × mùa vụ)', color: cv('seq2'), values: exp, width: 1.6, dots: false }],
      marks: list.map(a => ({ i: a.d, v: a.y, d: a.d, color: cv('hi'), r: sel && sel.d === a.d ? 7 : 5, label: sel?.d === a.d ? TS.dayLab(a.d) : null, ink: cv('hiInk') })),
      markLegend: [{ color: cv('hi'), name: 'Bất thường' }],
      tipAt: d => {
        const a = byDay.get(d);
        let h = `<h4>${TS.WD[TS.wd(d)]}, ${TS.dayLab(d, true)}</h4>${V.tipRow(cv('s1'), 'Thực tế', vals[d] == null ? 'không giao dịch' : M.fmt(vals[d]))}`;
        if (exp[d] != null) h += V.tipRow(cv('seq2'), 'Kỳ vọng', M.fmt(exp[d]));
        if (vals[d] != null && exp[d]) h += V.tipRow(cv('surface2'), 'Chênh lệch', `${V.signed((vals[d] / exp[d] - 1) * 100)} (${vals[d] >= exp[d] ? '+' : '−'}${M.fmt(Math.abs(vals[d] - exp[d]))})`) + V.tipRow(cv('surface2'), 'z', V.sig(A.z[d]));
        if (a) h += `<div class="fl">${tex(`z = \\frac{0,6745 \\times (${tn(a.pct / 100, 3)} - ${tn(A.med, 3)})}{${tn(A.mad, 3)}} = ${tn(a.z, 1)}`)}</div>`;
        return h;
      },
      onMark: m => { S.anoDay = m.d; render(); }, onClick: d => { if (byDay.has(d)) { S.anoDay = d; render(); } },
    });
    say('anC', list.length ? `${M.label}${sc} lệch nhiều nhất ngày ${TS.dayLab(list[0].d)} (${V.signed(list[0].pct, 0)})` : `Không có ngày nào${sc} lệch quá ngưỡng`);

    // danh sách
    $('#anT').innerHTML = list.length ? `<table><thead><tr><th>Ngày</th><th>Thứ</th><th class="n">Thực tế<span class="u">${M.unit}</span></th><th class="n">Kỳ vọng<span class="u">${M.unit}</span></th><th class="n">Chênh lệch<span class="u">%</span></th><th class="n" data-tx="z">${tex('z')}</th></tr></thead><tbody>${list.map(a => `<tr data-d="${a.d}" class="${sel && sel.d === a.d ? 'sel' : ''}"><td>${TS.dayLab(a.d)}</td><td>${TS.WDS[TS.wd(a.d)]}</td><td class="n">${M.fmtS(a.y)}</td><td class="n">${M.fmtS(a.e)}</td><td class="n"><span class="delta ${a.pct > 0 ? 'up' : 'down'}">${V.signed(a.pct, 0)}</span></td><td class="n">${V.sig(a.z)}</td></tr>`).join('')}</tbody></table>` : `<div class="empty">${stHTML(0, 'Không có ngày bất thường')}</div>`;
    $('#anT').querySelectorAll('tr[data-d]').forEach(tr => tr.onclick = () => { S.anoDay = +tr.dataset.d; render(); });
    say('anT', `${up.length} ngày tăng, ${dn.length} ngày giảm bất thường`);

    // chi tiết: đóng góp của từng NCC / cửa hàng / nhóm hàng so với cùng thứ ±4 tuần
    if (!sel) { $('#anD').innerHTML = '<div class="empty">Chọn một ngày bất thường</div>'; return; }
    const dl = [sel.d, ...[-4, -3, -2, -1, 1, 2, 3, 4].map(k => sel.d + 7 * k)];
    const parts = [['v', 'Nhà cung cấp', k => vName(k)], ['s', 'Cửa hàng', k => `CH ${STORE[k][0]}, ${title(STORE[k][1])}`], ['c', 'Nhóm hàng', k => k === 1 ? 'Rượu mạnh' : 'Rượu vang']];
    $('#anD').innerHTML = parts.map(([a, l]) => `<div class="anop"><h3>${l} (chênh lệch, ${M.unit})</h3><div class="chart" id="anD_${a}"></div></div>`).join('');
    let lead = null;
    for (const [a, l, nm] of parts) {
      const r = E.dailyBy(f, a, dl, S.tsMeas);
      if (r.na) { V.empty($('#anD_' + a), r.na); continue; }
      const items = [];
      for (const [k, arr] of r.map) {
        const base = dl.slice(1).map((d, j) => (d >= 0 && d < E.NDAY && E.OPEN[d] ? arr[j + 1] : null)).filter(v => v != null);
        const exp1 = base.length ? base.reduce((s, v) => s + v, 0) / base.length : 0, dv = arr[0] - exp1;
        items.push({ id: k, label: nm(k), value: dv, tip: `<h4>${esc(nm(k))}</h4>${V.tipRow(cv('s1'), 'Ngày ' + TS.dayLab(sel.d), M.fmt(arr[0]))}${V.tipRow(cv('seq2'), `TB cùng thứ ±4 tuần (${base.length} ngày)`, M.fmt(exp1))}${V.tipRow(dv >= 0 ? cv('pos') : cv('neg'), 'Chênh lệch', (dv >= 0 ? '+' : '−') + M.fmt(Math.abs(dv)))}` });
      }
      items.sort((p, q) => Math.abs(q.value) - Math.abs(p.value));
      const topI = items.slice(0, a === 'c' ? 2 : 5);
      if (a === 'v' && topI[0]) lead = topI[0];
      V.dbars($('#anD_' + a), { items: topI, fmt: v => (v >= 0 ? '+' : '−') + M.fmtS(Math.abs(v)), onClick: a === 'c' ? null : it => set(a, it.id) });
    }
    say('anD', `${TS.WD[TS.wd(sel.d)]} ${TS.dayLab(sel.d, true)} (${V.signed(sel.pct, 0)})${lead ? `: ${lead.label} ${lead.value >= 0 ? 'đóng góp nhiều nhất vào mức tăng' : 'giảm nhiều nhất'}` : ''}`);
  }

  // ------------------------------------------------------------ phương pháp, sai số, giới hạn (công khai, Info icon tr.11)
  function showMethod() {
    const f = tsF(), Dt = tsData(f), R = Dt.na ? null : forecastFor(f, Dt.values);
    const L = (s) => `<div class="fl">${tex(s, true)}</div>`;
    const math = (parts, ...values) => L(String.raw(parts, ...values));
    const unit = TSM[S.tsMeas].unit;
    const row = k => { const c = R.cv[k].all; return `<tr><td>${esc(TS.MODELS[k].label)}</td><td>${k === 'naive' ? '—' : parTxt(R.fits[k].p, k === 'hw')}</td><td class="n">${V.sig(c.mae)}</td><td class="n">${V.sig(c.rmse)}</td><td class="n">${V.pct(c.wape)}</td></tr>`; };
    modal('Phương pháp phân tích chuỗi thời gian', `<div class="meth">
      <h4 style="margin-top:0">Dữ liệu</h4><p>Fact Bán hàng ở grain ngày (2 cube tổng hợp: Ngày × NCC × Nhóm hàng và Ngày × Cửa hàng × Nhóm hàng), 01/01–31/12/2024. Hai ngày cả chuỗi không giao dịch (27/03, 24/11) được coi là thiếu quan sát, không phải doanh thu 0. Bộ lọc nhà cung cấp, nhóm hàng, cửa hàng áp dụng cho mọi phép tính; kỳ (quý, tháng) là khung thời gian. Chưa có cube Ngày × Cửa hàng × NCC nên không lọc đồng thời cửa hàng và nhà cung cấp.</p>
      <h4>Xu hướng và trung bình trượt</h4>
      <p>${tex('y_t')} là doanh thu hoặc số chai trong kỳ, ${tex('t')} là thứ tự kỳ. Hồi quy dùng các kỳ đủ dữ liệu. Trung bình trượt cần đủ quan sát liên tiếp.</p>
      ${math`\mathrm{MA}_k(t)=\frac{1}{k}\sum_{j=0}^{k-1}y_{t-j},\qquad k=${S.maWindow}`}
      ${math`\hat y_t=a+bt,\quad b=\frac{\sum(t-\bar t)(y_t-\bar y)}{\sum(t-\bar t)^2},\quad a=\bar y-b\bar t`}
      ${math`e_t=y_t-\hat y_t,\quad R^2=1-\frac{\sum e_t^2}{\sum(y_t-\bar y)^2},\quad t_b=\frac{b}{\sqrt{\frac{\sum e_t^2}{(n-2)\sum(t-\bar t)^2}}}`}
      <p>Phân loại tăng hoặc giảm theo dấu của hệ số góc khi đồng thời thỏa hai điều kiện sau. Các trường hợp còn lại được xem là ổn định.</p>
      ${math`|t_b|\ge2,\qquad |b/\bar y|\ge0,5\%`}
      <p>Tốc độ tăng bình quân tháng dùng tháng đầu và cuối trong số ${tex('n')} tháng trọn vẹn. Mức thay đổi của một chuỗi từ kỳ đầu đến kỳ cuối cần ít nhất ${S.runMin} lần thay đổi liên tiếp cùng chiều.</p>
      ${math`g=\left[\left(\frac{y_n}{y_1}\right)^{1/(n-1)}-1\right]100\%,\qquad \Delta_{i,j}=\left(\frac{y_j}{y_i}-1\right)100\%`}
      <p>Đỉnh, đáy cao hoặc thấp hơn các kỳ liền kề có dữ liệu. Hai đầu chuỗi chỉ so với một kỳ.</p>
      <h4>Mùa vụ tuần</h4>
      <p>Lấy tổng chia số ngày có quan sát của từng thứ hoặc nhóm ngày. Chỉ số 100 tương ứng với bình quân chung. Bản đồ nhiệt dùng bình quân theo từng tháng và thứ.</p>
      ${math`\bar y_w=\frac{\sum_{t\in w}y_t}{n_w},\quad I_w=100\frac{\bar y_w}{\bar y},\quad \Delta_{\rm weekend}=\left(\frac{\bar y_{\rm T7,CN}}{\bar y_{\rm T2-T6}}-1\right)100\%`}
      <h4>Dự báo quý I năm 2025</h4>
      <p>Naive lấy giá trị gần nhất của cùng thứ. Holt dự báo từ mức và xu hướng. Holt-Winters cộng thêm mùa vụ tuần khi độ mạnh mùa vụ đạt 0,25. Tham số tự động được chọn lại ở từng lần kiểm định để giảm tổng bình phương sai số một bước. Tham số chọn tay giữ nguyên.</p>
      ${math`\hat y_{T+h}^{\rm Naive}=y_{T+h-7k},\quad k=\min\{j\ge1:T+h-7j\le T,\ y_{T+h-7j}\ \text{có dữ liệu}\}`}
      ${math`e_t=y_t-(\ell_{t-1}+\phi b_{t-1}+s_{t-7}),\quad \mathrm{SSE}=\sum_{t>7}e_t^2`}
      ${math`\ell_t=\ell_{t-1}+\phi b_{t-1}+\alpha e_t,\qquad b_t=\phi b_{t-1}+\beta e_t`}
      ${math`s_t=s_{t-7}+\gamma e_t,\qquad \hat y_{T+h}=\ell_T+b_T\sum_{i=1}^{h}\phi^i+s_{T+h-7\lceil h/7\rceil}`}
      <p>Holt đặt ${tex('s_t=0')}. Dự báo điểm âm được đưa về 0 trước khi cộng theo tháng và quý. Hệ số ${tex('\\alpha,\\beta,\\gamma')} điều chỉnh mức, xu hướng, mùa vụ và ${tex('\\phi')} giảm dần ảnh hưởng của xu hướng. Dự báo tháng hoặc quý là tổng theo ngày. So cùng kỳ lấy năm 2024 làm gốc.</p>
      ${math`\hat Y_A=\sum_{t\in A}\hat y_t,\qquad g_A=\left(\frac{\hat Y_{A,2025}}{Y_{A,2024}}-1\right)100\%`}
      <p>Khoảng 95% lấy phân vị của 1.000 tổng mô phỏng theo từng khoảng thời gian. Sai số chuẩn dùng số sai số quan sát được và số bậc tự do đã trừ cho mô hình (Naive 1, Holt 5, Holt-Winters 13). Cận âm được đưa về 0.</p>
      ${math`\hat\sigma^2=\frac{\mathrm{SSE}}{\max(1,n-p)},\quad\varepsilon_t\sim\mathcal N(0,\hat\sigma^2),\quad Y_A^{(r)}=\sum_{t\in A} y_t^{(r)}`}
      ${math`\mathrm{PI}_{95\%}(A)=\left[Q_{0,025}(Y_A^{(r)}),Q_{0,975}(Y_A^{(r)})\right]`}
      <h4>Đánh giá độ chính xác</h4>
      <p>Kiểm định cuốn chiếu từ ${TS.ORIGINS.map(o => TS.dayLab(o)).join(', ')}. Mỗi lần huấn luyện trên dữ liệu trước mốc rồi dự báo 90 ngày. Biểu đồ chỉ hiện lần cuối. Bảng gộp mọi lượt có dữ liệu thực tế, kể cả ngày trùng giữa các lần. MAE và RMSE tính theo ${unit}/ngày. Chế độ tự động chọn WAPE nhỏ nhất.</p>
      ${math`\mathrm{MAE}=\frac{\sum |e_t|}{n},\quad \mathrm{RMSE}=\sqrt{\frac{\sum e_t^2}{n}},\quad \mathrm{WAPE}=\frac{\sum|e_t|}{\sum|y_t|}100\%`}
      <div class="scores">${R && R.fc ? `<table><thead><tr><th>Mô hình</th><th>Tham số</th><th>MAE</th><th>RMSE</th><th>WAPE</th></tr></thead><tbody>${R.ids.map(row).join('')}</tbody></table>` : `<p>${esc(Dt.na || R.adq.reasons.join(', '))}</p>`}</div>
      <h4>Ngày bất thường</h4>
      <p>Ước lượng mùa vụ từ trung vị tỷ số với trung bình trượt 7 ngày theo từng thứ, chuẩn hóa về bình quân 1. Xu hướng là trung vị của tối đa 6 ngày lân cận đã khử mùa vụ, cần ít nhất 3 quan sát.</p>
      ${math`r_w=\operatorname{med}_{t\in w}\frac{y_t}{\bar y_{t-3:t+3}},\quad S_w=\frac{7r_w}{\sum_j r_j},\quad T_t=\operatorname{med}_{1\le |j-t|\le3}\frac{y_j}{S_{w(j)}}`}
      ${math`F_s=\max\left(0,1-\frac{\operatorname{Var}(y_t/(T_t S_{w(t)}))}{\operatorname{Var}(y_t/T_t)}\right)`}
      <p>Kỳ vọng bằng xu hướng nhân mùa vụ. Độ lệch tương đối được chuẩn hóa bằng trung vị và độ lệch tuyệt đối trung vị (MAD). Ngưỡng hiện tại áp dụng trên điểm tuyệt đối.</p>
      ${math`E_t=T_t S_{w(t)},\quad p_t=\frac{y_t}{E_t}-1,\quad \mathrm{MAD}=\operatorname{med}|p_t-\tilde p|`}
      ${math`z_t=\frac{0,6745(p_t-\tilde p)}{\mathrm{MAD}},\qquad |z_t|\ge ${V.sig(S.anoThr)}`}
      <p>Chi tiết từng nhóm so với trung bình cùng thứ trong 4 tuần trước và sau, chỉ lấy ngày có dữ liệu. Đây là mốc so sánh riêng của biểu đồ đóng góp.</p>
      ${math`D_{g,t}=y_{g,t}-\frac{1}{|J_t|}\sum_{j\in J_t}y_{g,j},\quad J_t=\{t+7k:1\le|k|\le4\}\cap\mathcal D`}
      <h4>Giới hạn</h4><ul class="steps"><li>Chỉ có năm 2024: chưa đủ cơ sở kết luận mùa vụ lặp lại hằng năm; dự báo Q1/2025 là kịch bản giữ mức cuối năm.</li><li>Ngày lễ (25/12, 01/01) và ngày trước lễ không được mô hình hóa riêng nên xuất hiện như bất thường.</li><li>Khoảng 95% giả định sai số chuẩn, độc lập và tham số cố định; độ bất định thực tế lớn hơn.</li><li>Phương pháp theo Hyndman và Athanasopoulos, <i>Forecasting: Principles and Practice</i> (3rd ed.), chương 5 và 8.</li></ul></div>`);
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
    if (m.unit === '%') return V.pct(v);
    return m.unit === 'PO' ? nf(v) : V.sig(v);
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
        hid: 'oPivot', hero: true, metric: 'Chỉ số OLAP',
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
    const heat = v => { if (v == null) return ''; const p = Math.round(8 + (v - lo) / (hi - lo || 1) * 52); return `background:color-mix(in srgb, var(--s1) ${p}%, transparent)${p > 46 ? ';color:var(--on-heat, #fff)' : ''}`; };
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
      requestAnimationFrame(() => V.grouped($('#oChart'), { cats: lines.map(lab), series, fmt: v => fmtMeas(meas, v) + ' ' + unitOf(meas), yTitle: MLAB[meas] + ((u => u ? ` (${u})` : '')(E.MEAS_BY[meas].unit === '%' ? '%' : unitOf(meas))) }));
    }
    S._csv = [[ATTR[rows].label, ...(rows2 ? [ATTR[rows2].label] : []), ...(cols ? ck.map(c => memLab(cols, c)) : [MLAB[meas]])],
      ...groups.flatMap(g => g.r2s.map(r2 => [memLab(rows, g.r1), ...(rows2 ? [memLab(rows2, r2)] : []), ...(cols ? ck.map(c => cell(g.r1, r2, c).v ?? '') : [cell(g.r1, r2).v ?? ''])]))];
  }

  // ============================================================ 4. VẬN HÀNH (dashboard vận hành, tr.9)
  // Không quá 3–4 phần; threshold grid (bảng cảnh báo); deviation (waterfall); tập trung vào giá trị bất thường.
  function pgOps(main) {
    main.innerHTML = `<div class="page" id="pg-ops">
      ${card('ga', 'Chu trình đơn mua', { chart: 'pPipe', size: 'short', metric: 'Lead time P90' })}
      ${card('gb', 'Phân phối lead time', { chart: 'pHist' })}
      ${card('gw', 'Cân đối tồn kho', { chart: 'pWf', metric: 'Vòng quay tồn (quy năm)' })}
      ${card('gt', 'Cảnh báo nhà cung cấp', { hid: 'pTbl', hero: true, body: '<div class="tbl" id="pTbl"></div>', tools: seg('alertOnly', [['1', 'Cần chú ý'], ['0', 'Tất cả A–B']], S.alertOnly ? '1' : '0'), metric: 'Mức cảnh báo NCC' })}</div>`;
    const f = F(), noPO = poBlocked(f).length > 0, pos = noPO ? [] : E.drillThrough('po', f, 1e9).rows;
    const avg = i => pos.length ? pos.reduce((a, o) => a + o.lag[i], 0) / pos.length : 0;
    if (noPO) { V.empty($('#pPipe'), PO_NOTE); } else {
      V.pipeline($('#pPipe'), {
        stages: [['Đặt hàng', 'Chờ lô đầu'], ['Lô đầu', 'Giao đủ'], ['Nhận đủ', 'Lập hóa đơn'], ['Hóa đơn', 'Thanh toán']].map(([from, short], i) => ({ from, short, label: `${from} → ${short.toLowerCase()}`, value: avg(i) })),
        total: '',
      });
      if (pos.length) say('pPipe', `Từ đặt hàng đến thanh toán trung bình ${V.sig(pos.reduce((a, o) => a + o.cycle, 0) / pos.length)} ngày`);
    }
    const leads = pos.map(o => o.r[P.lead]);
    if (leads.length) {
      const mn = Math.min(...leads), mx = Math.max(...leads), bins = Array.from({ length: mx - mn + 1 }, (_, i) => ({ x: mn + i, n: 0 }));
      leads.forEach(v => bins[v - mn].n++);
      const p50 = E.quant(leads, 0.5), p90 = E.quant(leads, 0.9);
      V.histogram($('#pHist'), { bins, color: cv('s1'), yTitle: 'Số PO', xTitle: 'Lead time (ngày)', marks: [{ i: Math.round(p50) - mn, label: `P50 ${nf(p50, 0)}` }, { i: Math.round(p90) - mn, label: `P90 ${nf(p90, 0)}` }] });
      say('pHist', `90% đơn mua được giao trong ${nf(p90, 0)} ngày`);
    } else V.empty($('#pHist'), noPO ? PO_NOTE : undefined);
    const t = totals(F({ noTime: true }), ['iq0', 'iq1', 'rq', 'sq']);
    if (t.iq0 != null) {
      V.waterfall($('#pWf'), {
        steps: [{ label: 'Tồn đầu', value: t.iq0, total: true }, { label: 'Nhận', value: t.rq || 0 }, { label: 'Bán', value: -(t.sq || 0) }, { label: 'Chênh lệch', value: t.iq1 - t.iq0 - (t.rq || 0) + (t.sq || 0) }, { label: 'Tồn cuối', value: t.iq1, total: true }],
        fmt: v => V.money(v, 1, ''), axis: V.axisFmt(Math.max(t.iq0, t.iq1, t.iq0 + (t.rq || 0))), yTitle: 'Chai',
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
    if (typeof katex === 'undefined') return esc(src);
    // Giữ nguyên chữ Việt trong \text để tránh KaTeX xếp chồng dấu thanh thủ công.
    const labels = [];
    const formula = src.replace(/\\text\{([^{}]*)\}/g, (_, label) => '\\text{VpagLabel' + (labels.push(label) - 1) + '}')
      .replace(/(\d),(?=\d)/g, '$1{,}').replace(/(?<!\\)%/g, '\\%');
    try {
      return katex.renderToString(formula, { displayMode: block, throwOnError: true, trust: false })
        .replace(/VpagLabel(\d+)/g, (_, i) => esc(labels[i]));
    } catch (err) {
      console.error('Không thể hiển thị công thức', err);
      return esc(src);
    }
  }
  const n0 = v => nf(v, 0), n2 = V.sig, n4 = V.sig;
  // mỗi mục: [tên, [các dòng công thức tổng quát], dòng thế số, đơn vị, ghi chú]
  const FX = {
    Q: r => ['Nhu cầu năm', ['Q = \\sum \\text{SL bán 2024}'], `Q = ${n0(r.Q)}`, 'chai/năm', 'Fact Bán hàng'],
    C: r => ['Đơn giá', ['C = \\frac{\\text{tiền mua}}{\\text{SL nhận}}'], `C = ${n2(r.C)}`, 'USD/chai', 'Fact Nhận hàng'],
    I: r => ['Hệ số chi phí dự trữ', ['IC = \\text{chi phí giữ 1 chai trong 1 năm}'], `IC = ${nf(r.I, 2)} \\times ${n2(r.C)} = ${n2(r.I * r.C)}`, 'USD/chai/năm', 'Tham số chọn trên trang'],
    A: r => ['Chi phí mỗi lần đặt hàng', ['A = \\text{chi phí cố định của 1 đơn mua}'], `A = ${n0(r.A)}`, 'USD/lần', 'Tham số chọn trên trang. Phí vận chuyển tỷ lệ với lượng mua (khoảng 0,5% giá trị PO) nên không thuộc A'],
    T0: r => ['Thời gian đặt hàng', ['L = \\frac{1}{n}\\sum_i(t_{\\text{nhận đủ}, i}-t_{\\text{đặt}, i})', 'T_0 = L/366'], `T_0 = \\frac{${V.sig(r.T0d)}}{366} = ${n4(r.T0)}`, `năm (${V.sig(r.T0d)} ngày)`, 'Fact Đơn mua'],
    sd: r => ['Độ lệch chuẩn nhu cầu ngày', ['\\sigma = \\frac{\\sigma_{\\text{tháng}}}{\\sqrt{30,5}}'], `\\sigma = \\frac{${n0(r.sM)}}{\\sqrt{30,5}} = ${n0(r.sD)}`, 'chai', '12 tháng của fact Bán hàng'],
    z: r => ['Hệ số mức phục vụ', [`p = ${S.optZ}%,\\quad z=\\Phi^{-1}(p)`], `z = ${nf(r.z, 3)}`, '', 'Phân vị chuẩn ứng với mức phục vụ đã chọn'],
    qo: r => ['Lượng đặt hàng tối ưu', ["F'(q) = -\\frac{AQ}{q^2} + \\frac{IC}{2} = 0", 'q^{*} = \\sqrt{\\frac{2AQ}{IC}}'], `q^{*} = \\sqrt{\\frac{2 \\times ${n0(r.A)} \\times ${n0(r.Q)}}{${nf(r.I, 2)} \\times ${n2(r.C)}}} = ${n0(r.qo)}`, 'chai', ''],
    no: r => ['Số lần đặt hàng tối ưu', ['n^{*} = \\frac{Q}{q^{*}}'], `n^{*} = \\frac{${n0(r.Q)}}{${n0(r.qo)}} = ${V.sig(r.no)}`, 'lần/năm', `Thực tế 2024: ${n0(r.nc)} lần`],
    to: r => ['Chu kỳ dự trữ', ['t^{*} = \\frac{1}{n^{*}}'], `t^{*} = \\frac{1}{${V.sig(r.no)}} = ${n4(r.to)}`, `năm (${V.sig(r.toD)} ngày)`, 'Khoảng cách giữa hai lần nhập hàng'],
    Bs: r => ['Điểm đặt hàng', ['B^{*} = Q\\,[T_0 - t^{*} \\times \\mathrm{int}(T_0 / t^{*})]', `\\mathrm{int}(T_0 / t^{*}) = \\mathrm{int}(${nf(r.T0 / r.to, 2)}) = ${r.kk}`], `B^{*} = ${n0(r.Q)} \\times [${n4(r.T0)} - ${n4(r.to)} \\times ${r.kk}] = ${n0(r.Bs)}`, 'chai', ''],
    bh: r => ['Dự trữ bảo hiểm', ['D_{\\text{bh}} = z\\,\\sigma\\sqrt{L}'], `D_{\\text{bh}} = ${nf(r.z, 3)} \\times ${n0(r.sD)} \\times \\sqrt{${V.sig(r.T0d)}} = ${n0(r.bh)}`, 'chai', 'L là thời gian nhận đủ trung bình tính bằng ngày'],
    B: r => ['Điểm đặt hàng có bảo hiểm', ['B = B^{*} + D_{\\text{bh}}'], `B = ${n0(r.Bs)} + ${n0(r.bh)} = ${n0(r.B)}`, 'chai', 'Khi tồn kho còn B chai thì đặt đơn mới'],
    F: r => ['Tổng chi phí dự trữ', ['F(q) = CQ + \\frac{AQ}{q} + \\frac{ICq}{2}', 'F(q^{*}) = CQ + \\sqrt{2AQIC}'], `\\sqrt{2AQIC} = ${n0(r.Fo)}`, 'USD/năm', 'Chi phí mua hàng không đổi theo lượng mỗi lần đặt'],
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
      ${card('gi', 'Dữ liệu đầu vào', { hid: 'oIn', metric: 'Tối ưu đặt hàng', body: '<div class="tbl" id="oIn"></div>' })}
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
      { fx: 'to', lb: `Chu kỳ dự trữ ${tex('t^{*}')}`, v: V.sig(r.toD), u: 'ngày', g: `<span data-fx="to">${tex(`t^{*} = ${n4(r.to)}`)} năm</span>` },
      { fx: 'B', lb: `Điểm đặt hàng ${tex('B')}`, v: n0(r.B), u: 'chai', g: `<span data-fx="Bs">${tex(`B^{*} = ${n0(r.Bs)}`)}</span><span data-fx="bh">${tex(`D_{\\text{bh}} = ${n0(r.bh)}`)}</span>` },
      { fx: 'dF', lb: `Chi phí giảm ${tex('\\Delta F')}`, v: V.money(r.dF, 1, ''), u: 'USD/năm', g: `<span data-fx="F">Giảm ${V.pct(r.dF / r.Fc * 100)}</span>` },
    ];
    $('#oKpis').innerHTML = K.map(k => `<div class="kpi${k.hero ? ' hero' : ''}"><span class="lb" data-fx="${k.fx}">${k.lb}</span><span></span><div class="v" data-fx="${k.fx}">${k.v}<small>${k.u}</small></div><div class="g">${k.g}</div><div class="sp"></div></div>`).join('');

    // dữ liệu đầu vào (ký hiệu theo giáo trình)
    const IN = [['Q', 'Q', 'Nhu cầu năm', n0(r.Q), 'chai'], ['C', 'C', 'Đơn giá', n2(r.C), 'USD'], ['I', 'I', 'Hệ số chi phí dự trữ', nf(r.I, 2), ''], ['A', 'A', 'Chi phí mỗi lần đặt', n0(r.A), 'USD'], ['T0', 'T_0', 'Thời gian đặt hàng', V.sig(r.T0d), 'ngày'], ['sd', '\\sigma', 'Độ lệch chuẩn nhu cầu ngày', n0(r.sD), 'chai'], ['z', 'z', 'Hệ số mức phục vụ', nf(r.z, 3), '']];
    $('#oIn').innerHTML = `<table class="inp"><tbody>${IN.map(([k, s, l, v, u]) => `<tr data-fx="${k}"><td class="sym">${tex(s)}</td><td>${l}</td><td class="n"><b>${v}</b> <span class="u">${u}</span></td></tr>`).join('')}</tbody></table>`;
    say('oIn', `Đầu vào: ${nm}`);

    // đồ thị chi phí: AQ/q, ICq/2 và F(q) − CQ; tại q* hai thành phần bằng nhau
    const lo = r.qo * 0.25, hi = Math.max(r.qo * 2.6, r.qc * 1.15);
    const L = { F: tex('F(q) - CQ'), o: tex('\\frac{AQ}{q}'), h: tex('\\frac{ICq}{2}') };
    const row = (c, h, v) => `<div class="tr"><i style="background:${c}"></i><span>${h}</span><b>${V.money(v, 1)}</b></div>`;
    const tipAt = q => `<h4>${tex(`q = ${n0(q)}`)} chai</h4>${row(cv('s3'), L.o, r.A * r.Q / q)}${row(cv('s4'), L.h, r.I * r.C * q / 2)}${row(cv('s1'), L.F, r.Fv(q))}`;
    V.costCurve($('#oCurve'), {
      lo, hi, fmtX: v => V.money(v, 0, ''), fmtY: v => V.money(v, 0, ''), yTitle: 'USD/năm', xTitle: 'Lượng đặt (chai)', tipAt,
      comps: [{ html: L.F, color: cv('s1'), f: r.Fv, bold: true, fx: 'F' }, { html: L.o, color: cv('s3'), f: q => r.A * r.Q / q, fx: 'F' }, { html: L.h, color: cv('s4'), f: q => r.I * r.C * q / 2, fx: 'F' }],
      marks: [{ x: r.qo, y: r.Fo, color: cv('good'), html: tex('q^{*}'), fx: 'qo' }, { x: r.qc, y: r.Fc, color: cv('hi'), html: tex('\\bar{q}'), fx: 'qc' }],
    });
    say('oCurve', `Chi phí đặt và lưu kho tại mức tối ưu: ${V.money(r.Fo, 1)}/năm`);

    // đồ thị mức dự trữ theo thời gian
    V.sawtooth($('#oSaw'), {
      q: r.qo, ss: r.bh, B: r.B, t: r.toD, T0: r.T0d, yTitle: 'Mức dự trữ (chai)', fmtY: v => V.money(v, 0, ''), fmtT: v => `${nf(v, Number.isInteger(v) ? 0 : 1)} ngày`,
      labels: { B: tex('B'), ss: tex('D_{\\text{bh}}'), T0: `${tex(`T_0 = ${V.sig(r.T0d)}`)} ngày`, t: `${tex(`t^{*} = ${V.sig(r.toD)}`)} ngày` },
    });
    say('oSaw', `Đặt khi còn ${n0(r.B)} chai`);

    // bảng lời giải mọi NCC
    const sk = S.optSort || { k: 'dF', d: -1 };
    const tr = [...rows].sort((a, b) => (typeof a[sk.k] === 'string' ? a[sk.k].localeCompare(b[sk.k], 'vi') : (a[sk.k] ?? -1e9) - (b[sk.k] ?? -1e9)) * sk.d);
    const mx = Math.max(1, ...tr.map(x => x.dF)), tot = rows.reduce((a, x) => a + x.dF, 0), totC = rows.reduce((a, x) => a + x.Fc, 0);
    const Hd = [['name', 'Nhà cung cấp', '', ''], ['abc', 'Nhóm', '', ''], ['Q', 'Q', 'chai/năm', 'Q'], ['C', 'C', 'USD', 'C'], ['T0d', 'T_0', 'ngày', 'T0'], ['qc', '\\bar{q}', 'chai', 'qc'], ['qo', 'q^{*}', 'chai', 'qo'], ['nc', '\\bar{n}', 'lần', 'qc'], ['no', 'n^{*}', 'lần', 'no'], ['toD', 't^{*}', 'ngày', 'to'], ['B', 'B', 'chai', 'B'], ['dF', '\\Delta F', 'USD/năm', 'dF']];
    const cell = (x, k) => ({ Q: V.money(x.Q, 1, ''), C: n2(x.C), T0d: V.sig(x.T0d), qc: V.money(x.qc, 1, ''), qo: `<b>${V.money(x.qo, 1, '')}</b>`, nc: n0(x.nc), no: V.sig(x.no), toD: V.sig(x.toD), B: V.money(x.B, 1, '') })[k];
    $('#oTbl').innerHTML = `<table><thead><tr>${Hd.map(([k, l, u, fx]) => `<th class="${['name', 'abc'].includes(k) ? '' : 'n'}${k === 'name' ? ' rh' : ''}" data-sort="${k}"${fx ? ` data-fx="${fx}"` : ''}>${fx ? tex(l) : l}${sk.k === k ? (sk.d < 0 ? ' ▼' : ' ▲') : ''}${u ? `<span class="u">${u}</span>` : ''}</th>`).join('')}</tr></thead><tbody>${tr.map(x => `<tr data-v="${x.v}" class="${r.v === x.v ? 'sel' : ''}">
      <td class="rh" title="${esc(x.name)}">${esc(x.name)}</td><td>${ABCN[x.abc] ?? '—'}</td>${['Q', 'C', 'T0d', 'qc', 'qo', 'nc', 'no', 'toD', 'B'].map(k => `<td class="n" data-fx="${Hd.find(h => h[0] === k)[3]}">${cell(x, k)}</td>`).join('')}
      <td class="n dbar" data-fx="dF"><i style="width:${Math.max(0, x.dF) / mx * 100}%"></i><span>${V.money(x.dF, 1, '')}</span></td></tr>`).join('')}</tbody></table>`;
    say('oTbl', `${rows.length} NCC có thể giảm ${V.money(tot, 1)}/năm (${nf(tot / totC * 100, 0)}%)`);
    $('#oTbl').querySelectorAll('th[data-sort]').forEach(th => th.onclick = () => { const k = th.dataset.sort; S.optSort = { k, d: sk.k === k ? -sk.d : -1 }; render(); });
    $('#oTbl').querySelectorAll('tr[data-v]').forEach(t => t.onclick = () => set('v', +t.dataset.v));
  }

  // ============================================================ 2. PHÂN TÍCH: panel "Theo cửa hàng"
  // Map / image layout và heat map (tr.53–54): diện tích = doanh thu, màu tuần tự = biên.
  function pgGeo(main) {
    const GM = { sd: ['Doanh thu', v => usd(v)], mg: ['Biên', v => V.pct(v)], turn: ['Vòng quay', v => V.sig(v) + ' vòng/năm'] };
    const m = S.geo;
    main.innerHTML = `<div class="page" id="pg-geo">${subnav()}
      ${card('ga', 'Bản đồ 80 cửa hàng', { chart: 'gMap', metric: 'Cửa hàng và thành phố', size: 'tall', hero: true, tools: seg('geo', Object.entries(GM).map(([k, [l]]) => [k, l]), m) })}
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
    $('#gDet').innerHTML = `<div class="kv"><div><small>Doanh thu</small><b>${usd(one.sd)}</b></div><div><small>Biên</small><b>${stHTML(level('mg', one.mg), V.pct(one.mg))}</b></div><div><small>Vòng quay</small><b>${V.sig(one.turn)}</b></div><div><small>SL bán</small><b>${V.qty(one.sq)}</b></div></div><div class="chart short" id="gTopV"></div>`;
    const TV = E.evaluate(['v'], ['sd'], merge(F({ noStore: true }), { s: new Set([sel]) }));
    const tv = TV.keys.filter(k => k !== 255).map(k => ({ id: k, label: vName(k), value: (TV.value(k, 'sd').v || 0) * 1000 })).sort((a, b) => b.value - a.value).slice(0, 5);
    V.hbars($('#gTopV'), { items: tv, fmt: v => V.money(v, 1), color: cv('s1'), sel: S.v, onClick: it => toggle('v', it.id) });
  }

  // ============================================================ modal: info (luồng thông tin), chỉ số, chia sẻ
  function modal(title, html) { $('#mTitle').textContent = title; $('#mBody').innerHTML = html; $('#mBody').scrollTop = 0; $('#modal').classList.add('on'); $('#mClose').focus(); }
  function showMetric(name) {
    if (Object.hasOwn(DESC, name)) modal(`Cách tính: ${name}`, metricGuide(DESC[name]));
  }
  function showInfo() {
    modal('Luồng thông tin và cách đọc dashboard', `
      <h4 style="margin-top:0">Dữ liệu đi từ đâu tới đâu</h4>
      <div class="flow"><span>CSV nguồn năm 2024</span>${ic('arrowR')}<span>4 bảng fact + chiều dùng chung (Kimball)</span>${ic('arrowR')}<span>Khối OLAP tính ngay trong trình duyệt</span>${ic('arrowR')}<span>5 màn hình</span></div>
      <h4>Năm màn hình</h4>
      <table><thead><tr><th>Màn hình</th><th>Loại</th><th>Dành cho</th><th>Trả lời câu hỏi</th></tr></thead><tbody>
        <tr><td><b>Tổng quan</b></td><td>Chiến lược</td><td>Lãnh đạo</td><td>Tình hình chung; NCC nào cần xử lý</td></tr>
        <tr><td><b>Phân tích</b></td><td>Phân tích</td><td>Quản lý, kế hoạch</td><td>Xu hướng, mùa vụ tuần, dự báo, ngày bất thường và khác biệt giữa các cửa hàng</td></tr>
        <tr><td><b>Khám phá OLAP</b></td><td>Phân tích</td><td>Nhà phân tích</td><td>Slice, dice, drill, pivot tự do trên khối dữ liệu</td></tr>
        <tr><td><b>Vận hành</b></td><td>Vận hành</td><td>Bộ phận mua hàng</td><td>Đơn mua chậm, tồn kho, danh sách cảnh báo</td></tr>
        <tr><td><b>Tối ưu đặt hàng</b></td><td>Tối ưu</td><td>Bộ phận mua hàng</td><td>Lượng đặt, số đơn và điểm đặt hàng theo mô hình Wilson</td></tr></tbody></table>
      <h4>Phân tích theo thời gian</h4>
      <p>Mở Tham số để đổi số kỳ MA, độ dài chuỗi tăng giảm hoặc hệ số dự báo. Chọn quý hoặc tháng trên đường xu hướng để xem chi tiết. Chọn ngày bất thường để xem đóng góp của từng nhóm. Dự báo luôn dùng cả năm 2024. Nút ⓘ bên biểu đồ giải thích cách tính, sai số và giới hạn.</p>
      <h4>Cách đọc màu</h4>
      <ul class="steps"><li>Xanh dương: giá trị chính. Sắc độ đậm hơn: giá trị lớn hơn hoặc nhóm quan trọng hơn (A đậm nhất).</li>
        <li>Cam: điểm cần chú ý trên biểu đồ (NCC cần xử lý, tháng giảm, biên dưới ngưỡng).</li>
        <li>Trên thẻ KPI và bảng: <span class="delta up">▲ xanh lá</span> là tốt, <span class="delta down">▼ đỏ</span> là xấu; trạng thái luôn có icon ${stHTML(0)} ${stHTML(1)} ${stHTML(2)}.</li></ul>
      <h4>Công thức và quy ước</h4>
      <p>Giá trị rút gọn hiển thị tối đa 3 chữ số có nghĩa. Số đếm giữ nguyên. Các phép tính dùng giá trị trước khi làm tròn.</p>
      <p>Chọn tiêu đề để xem cách tính. Số liệu được làm tròn khi hiển thị. Các phép tính dùng giá trị gốc.</p>
      ${[['Bán hàng và tăng trưởng', ['sales', 'margin', 'growth']], ['Tồn kho', ['stock', 'balance']], ['Đơn mua và phân vị', ['po', 'quant']], ['Nhà cung cấp và cảnh báo', ['abc', 'matrix', 'alert']], ['Cửa hàng và thành phố', ['geo']], ['Tối ưu đặt hàng', ['opt', 'order', 'saving']]].map(([title, keys]) =>
        `<details><summary style="cursor:pointer;padding:5px 0">${esc(title)}</summary>${metricGuide(keys)}</details>`).join('')}
      <button class="op" data-method="1">Phương pháp chuỗi thời gian</button>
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
    const t = e.target.closest('[data-pg],[data-set],[data-clear],[data-metric],[data-preset],[data-goto],[data-tog],[data-method]');
    if (!t) return;
    if (t.dataset.method) { e.stopPropagation(); return showMethod(); }
    if (t.dataset.tog) { S.tsShow[t.dataset.tog] = !S.tsShow[t.dataset.tog]; return render(); }
    if (t.dataset.pg) return go(t.dataset.pg);
    if (t.dataset.metric) { e.stopPropagation(); return showMetric(t.dataset.metric); }
    if (t.dataset.goto) return go(t.dataset.goto);
    if (t.dataset.clear) { if (t.dataset.clear === 'v') S.abc = null; return set(t.dataset.clear, null); }
    if (t.dataset.preset) { const p = PRESETS[+t.dataset.preset]; Object.assign(S.olap, { rows: p.rows, rows2: p.rows2 || '', cols: p.cols, meas: p.meas, preset: +t.dataset.preset, stack: [], slice: {} }); return render(); }
    const k = t.dataset.set, raw = t.dataset.val;
    if (k === 'view') { S.olap.view = raw; return render(); }
    if (k === 'alertOnly') { S.alertOnly = raw === '1'; return render(); }
    if (k === 'geo') { S.geo = raw; return render(); }
    if (['tsMeas', 'tsGrain', 'fcGrain', 'fcModel'].includes(k)) { S[k] = raw; return render(); }
    if (k === 'anoThr') { S.anoThr = +raw; return render(); }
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
    if (id === 'tune') showParams();
    if (id === 'tsUp') tsRollUp();
    if (id === 'ddTheme') {
      const root = document.documentElement;
      root.dataset.theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem('vpa2024.theme', root.dataset.theme); } catch { /* Chỉ áp dụng cho lần xem này. */ }
      V.tip(null);
      render(); // Các biểu đồ SVG đọc màu từ CSS khi vẽ.
      $('#ddTheme').focus({ preventScroll: true });
      return;
    }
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
    if (e.key !== 'Escape' && e.target.matches('input,select,textarea')) return;
    if (e.key === 'Escape') { $('#modal').classList.remove('on'); closeDD(); }
    if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.goto) { e.preventDefault(); go(e.target.dataset.goto); }
    if ($('#modal').classList.contains('on') || e.ctrlKey || e.metaKey || e.altKey) return;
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
