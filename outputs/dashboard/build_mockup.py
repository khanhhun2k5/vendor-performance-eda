"""Sinh mockup giao diện 6 trang dashboard Power BI (HTML tĩnh, 1280×720/trang).

Số liệu lấy thật từ data/processed/analytics.db, để bố cục và tỷ lệ biểu đồ
giống bản Power BI sẽ dựng. Chạy:  python outputs/dashboard/build_mockup.py
Kết quả: outputs/dashboard/mockup_dashboard.html (mở bằng trình duyệt).
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "data" / "processed" / "analytics.db"
OUT = Path(__file__).with_name("mockup_dashboard.html")
THEME = Path(__file__).with_name("vpa_powerbi_theme.json")


def rows(con: sqlite3.Connection, sql: str) -> list[list]:
    return [list(r) for r in con.execute(sql).fetchall()]


def one(con: sqlite3.Connection, sql: str):
    return con.execute(sql).fetchone()


def collect() -> dict:
    con = sqlite3.connect(DB)
    d: dict = {}
    s, p, gp, fr, nv = one(con, "SELECT sum(sales_dollars), sum(purchase_dollars), sum(gross_profit), sum(freight), count(*) FROM mart_vendor")
    d["kpi"] = dict(sales=s, purch=p, gp=s - p, margin=(s - p) / s * 100, freight=fr, freight_pct=fr / p * 100, n_vendor=nv)
    d["month_sales"] = rows(con, "SELECT Month, sum(dollars) FROM mart_sales_daily GROUP BY Month ORDER BY Month")
    d["month_purch"] = rows(con, "SELECT Month, sum(dollars) FROM mart_purchases_vendor_month WHERE Month LIKE '2024%' GROUP BY Month ORDER BY Month")
    d["class_sales"] = rows(con, "SELECT Classification, sum(dollars) FROM mart_sales_daily GROUP BY 1 ORDER BY 1")
    d["class_month"] = rows(con, "SELECT Month, Classification, sum(dollars) FROM mart_sales_daily GROUP BY 1,2 ORDER BY 1,2")
    d["vendors"] = rows(con, """SELECT VendorName, sales_dollars, purchase_dollars, margin_pct, freight_pct, stock_turnover,
            sales_share_pct, cum_sales_share_pct, avg_lead_days, avg_pay_days, n_brands, n_unsold_brands
        FROM mart_vendor ORDER BY sales_dollars DESC""")
    d["vendor_month_top"] = rows(con, """SELECT v.VendorName, m.Month, m.dollars FROM mart_sales_vendor_month m
        JOIN mart_vendor v USING (VendorNumber) WHERE v.sales_rank <= 5 ORDER BY v.sales_rank, m.Month""")
    d["band_margin"] = rows(con, """SELECT PriceBand, Classification, sum(gross_profit)/sum(sales_dollars)*100, sum(sales_dollars)
        FROM mart_vendor_brand WHERE sales_dollars > 0 GROUP BY 1,2 ORDER BY 1,2""")
    d["margin_hist"] = rows(con, """SELECT CAST(floor(max(min(margin_pct, 60), -40) / 5) * 5 AS INT) b, count(*)
        FROM mart_vendor_brand WHERE margin_pct IS NOT NULL GROUP BY b ORDER BY b""")
    d["slow"] = rows(con, """SELECT Description, VendorName, purchase_qty, sales_qty, stock_turnover,
            (purchase_qty - sales_qty) * purchase_dollars / NULLIF(purchase_qty, 0) AS unsold
        FROM mart_vendor_brand WHERE stock_turnover < 0.5 ORDER BY unsold DESC LIMIT 8""")
    d["slow_n"], d["slow_cost"] = one(con, """SELECT count(*), sum((purchase_qty-sales_qty)*purchase_dollars/NULLIF(purchase_qty,0))
        FROM mart_vendor_brand WHERE stock_turnover < 0.5""")
    promo_sql = """WITH r AS (SELECT *, PERCENT_RANK() OVER (ORDER BY sales_dollars) sp,
            PERCENT_RANK() OVER (ORDER BY margin_pct) mp FROM mart_vendor_brand
            WHERE sales_dollars > 0 AND purchase_dollars > 0 AND margin_pct IS NOT NULL)
        SELECT {cols} FROM r WHERE sp <= 0.25 AND mp >= 0.75"""
    d["promo_n"] = one(con, promo_sql.format(cols="count(*)"))[0]
    d["promo"] = rows(con, promo_sql.format(cols="Description, VendorName, RetailPrice, sales_dollars, margin_pct") + " ORDER BY margin_pct DESC LIMIT 8")
    d["unsold_n"] = one(con, "SELECT count(*) FROM mart_vendor_brand WHERE sales_dollars = 0 AND purchase_dollars > 0")[0]
    d["loss_n"] = one(con, "SELECT count(*) FROM mart_vendor_brand WHERE gross_profit < 0")[0]
    d["po"] = dict(zip(["n", "lead", "pay", "multi", "fr1", "rematch"], one(con, """SELECT count(*), avg(lead_days), avg(pay_days),
        sum(FirstReceivingDate <> LastReceivingDate), sum(freight_pct > 1), sum(match_type <> 'khớp số PO') FROM mart_po""")))
    lead = sorted(r[0] for r in con.execute("SELECT lead_days FROM mart_po WHERE lead_days IS NOT NULL"))
    d["po"]["p50"], d["po"]["p90"] = lead[len(lead) // 2], lead[int(len(lead) * 0.9)]
    d["lead_hist"] = rows(con, "SELECT lead_days, count(*) FROM mart_po GROUP BY 1 ORDER BY 1")
    d["pay_hist"] = rows(con, "SELECT CAST(pay_days / 5 AS INT) * 5, count(*) FROM mart_po GROUP BY 1 ORDER BY 1")
    d["po_month"] = rows(con, "SELECT POMonth, count(*), sum(line_dollars) FROM mart_po WHERE POMonth >= '2024-01' GROUP BY 1 ORDER BY 1")
    d["po_slow"] = rows(con, """SELECT p.PONumber, v.VendorName, p.PODate, p.LastReceivingDate, p.lead_days, p.n_stores,
            p.Freight, p.freight_pct, p.match_type FROM mart_po p JOIN mart_vendor v USING (VendorNumber)
        ORDER BY p.lead_days DESC, p.line_dollars DESC LIMIT 8""")
    sf = one(con, "SELECT sum(begin_onhand), sum(purchased), sum(sold), sum(end_onhand), count(*), sum(gap <> 0) FROM mart_stock_flow")
    d["stock"] = dict(zip(["begin", "recv", "sold", "end", "n_id", "gap"], sf))
    d["stock"]["begin_val"], d["stock"]["end_val"] = one(con, "SELECT sum(begin_value), sum(end_value) FROM mart_inventory_store")
    d["stock"]["review"] = one(con, "SELECT count(*) FROM mart_stock_flow WHERE end_onhand > 0 AND purchased > 0 AND sold * 1.0 / purchased < 0.5")[0]
    d["flow_month"] = rows(con, """SELECT p.Month, p.q, s.q FROM
        (SELECT Month, sum(qty) q FROM mart_purchases_store_month GROUP BY 1) p
        JOIN (SELECT Month, sum(qty) q FROM mart_sales_store_month GROUP BY 1) s USING (Month) ORDER BY 1""")
    d["store_end"] = rows(con, "SELECT 'Store ' || Store || ' · ' || City, end_value, begin_value FROM mart_inventory_store ORDER BY end_value DESC LIMIT 10")
    d["review_rows"] = rows(con, """SELECT f.Store, p.Description, f.begin_onhand, f.purchased, f.sold, f.end_onhand,
            round(f.sold * 100.0 / f.purchased, 1) FROM mart_stock_flow f JOIN dim_product p USING (Brand)
        WHERE f.end_onhand > 0 AND f.purchased > 0 AND f.sold * 1.0 / f.purchased < 0.5
        ORDER BY f.end_onhand DESC LIMIT 8""")
    d["dq_sev"] = rows(con, "SELECT severity, count(*) FROM dq_consistency GROUP BY 1")
    d["dq_checks"] = rows(con, "SELECT check_name, table_name, n_affected, n_total, action FROM dq_checks ORDER BY n_affected * 1.0 / n_total DESC")
    d["calendar"] = rows(con, "SELECT day, has_sales, has_receiving, sales_dollars FROM dq_calendar WHERE day LIKE '2024%' ORDER BY day")
    d["built_at"] = one(con, "SELECT built_at FROM build_info")[0]
    con.close()
    return d


# ---------------------------------------------------------------- bảng màu dùng chung (HTML + theme Power BI)
COLORS = {
    "purchase": "#0F4D92",   # mua / nhập hàng — xanh lam đậm
    "sales": "#E07B39",      # bán / doanh thu — cam đất
    "profit": "#42949E",     # chênh lệch bán–mua, biên — xanh ngọc
    "spirits": "#3775BA",    # Rượu mạnh (Classification 1)
    "wine": "#9A4D8E",       # Rượu vang (Classification 2)
    "neutral": "#B8BDC6",    # nền, nhóm "khác"
    "good": "#2E8B57", "warn": "#C99A06", "bad": "#B64342",
    "highlight": "#FFD24D",
    "ink": "#1F2933", "muted": "#66707D", "grid": "#E4E8EE",
    "bg": "#F3F5F8", "card": "#FFFFFF", "nav": "#0D2B4E",
}


def theme_json() -> dict:
    """Theme JSON cho Power BI Desktop (View ▸ Themes ▸ Browse for themes)."""
    c = COLORS
    return {
        "name": "VPA 2024 — Hài hòa xanh–cam",
        "dataColors": [c["purchase"], c["sales"], c["profit"], c["wine"], c["spirits"], "#7A8B99", "#D9A3C9", "#8CC5CB"],
        "background": c["card"], "foreground": c["ink"], "tableAccent": c["purchase"],
        "good": c["good"], "neutral": c["warn"], "bad": c["bad"],
        "maximum": c["purchase"], "center": "#F7F7F7", "minimum": "#F6CFCB",
        "textClasses": {
            "callout": {"fontSize": 24, "fontFace": "Arial", "color": c["ink"]},
            "title": {"fontSize": 12, "fontFace": "Arial", "color": c["ink"]},
            "header": {"fontSize": 11, "fontFace": "Arial", "color": c["ink"]},
            "label": {"fontSize": 9, "fontFace": "Arial", "color": c["muted"]},
        },
        "visualStyles": {
            "*": {"*": {
                "background": [{"show": True, "color": {"solid": {"color": c["card"]}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": c["grid"]}}, "radius": 8}],
                "dropShadow": [{"show": False}],
                "title": [{"show": True, "fontFamily": "Arial", "fontSize": 12, "bold": True, "fontColor": {"solid": {"color": c["ink"]}}}],
                "valueAxis": [{"gridlineColor": {"solid": {"color": c["grid"]}}, "gridlineStyle": "dotted"}],
            }},
            "page": {"*": {"background": [{"color": {"solid": {"color": c["bg"]}}, "transparency": 0}]}},
        },
    }


HTML = r"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8">
<title>Mockup dashboard Power BI · Vendor Performance 2024</title>
<style>
:root{--purchase:%(purchase)s;--sales:%(sales)s;--profit:%(profit)s;--spirits:%(spirits)s;--wine:%(wine)s;
--neutral:%(neutral)s;--good:%(good)s;--warn:%(warn)s;--bad:%(bad)s;--hl:%(highlight)s;--ink:%(ink)s;--muted:%(muted)s;
--grid:%(grid)s;--bg:%(bg)s;--card:%(card)s;--nav:%(nav)s}
*{box-sizing:border-box}body{margin:0;background:#D9DEE5;font-family:Arial,Helvetica,sans-serif;color:var(--ink)}
.wrap{display:flex;flex-direction:column;align-items:center;gap:28px;padding:28px}
.pagecap{width:1280px;font-size:13px;color:#39424d}.pagecap b{font-size:15px}
.canvas{width:1280px;height:720px;background:var(--bg);display:grid;grid-template-columns:148px 1fr;box-shadow:0 6px 24px rgba(13,43,78,.18);overflow:hidden}
.nav{background:var(--nav);color:#C9D6E6;padding:14px 10px;display:flex;flex-direction:column;gap:4px;font-size:12px}
.nav .logo{color:#fff;font-weight:700;font-size:13px;line-height:1.25;margin:0 4px 14px}
.nav .logo small{display:block;font-weight:400;color:#8FA6C1;font-size:10.5px;margin-top:3px}
.nav a{padding:8px 8px;border-radius:6px;display:flex;gap:7px;align-items:center}.nav a i{font-style:normal;width:16px;text-align:center;opacity:.8}
.nav a.on{background:rgba(255,255,255,.13);color:#fff;font-weight:700;box-shadow:inset 3px 0 0 var(--sales)}
.nav .foot{margin-top:auto;font-size:10px;color:#8FA6C1;line-height:1.45;padding:0 4px}
.main{padding:12px 14px 10px;display:grid;gap:10px;min-height:0}
.head{display:flex;align-items:center;gap:10px;height:34px}
.head h1{font-size:18px;margin:0;font-weight:700}.head .type{font-size:10.5px;padding:3px 8px;border-radius:10px;background:#E3EAF3;color:var(--purchase);font-weight:700;letter-spacing:.02em}
.head .sp{flex:1}.slicer{font-size:11px;border:1px solid #CBD3DD;background:#fff;border-radius:6px;padding:5px 9px;color:#3b4652;min-width:92px}
.slicer:after{content:" ▾";color:var(--muted)}.reset{font-size:11px;color:var(--purchase);text-decoration:underline}
.card{background:var(--card);border:1px solid var(--grid);border-radius:8px;padding:9px 11px;min-width:0;min-height:0;display:flex;flex-direction:column;position:relative}
.card h3{font-size:12px;margin:0 0 2px;font-weight:700}.card .sub{font-size:10px;color:var(--muted);margin-bottom:4px}
.card svg{flex:1;min-height:0;width:100%%}
.kpis{display:grid;gap:10px}.kpi{background:var(--card);border:1px solid var(--grid);border-radius:8px;padding:8px 12px;position:relative;overflow:hidden}
.kpi .l{font-size:10.5px;color:var(--muted);font-weight:700;text-transform:uppercase;letter-spacing:.03em}
.kpi .v{font-size:23px;font-weight:700;margin-top:2px;white-space:nowrap}.kpi .v small{font-size:12px;color:var(--muted);font-weight:400}
.kpi .d{font-size:10.5px;color:var(--muted);margin-top:1px}.kpi:before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--c,var(--purchase))}
.kpi svg{position:absolute;right:8px;bottom:6px;width:86px;height:28px}
table{border-collapse:collapse;width:100%%;font-size:10.5px}th{text-align:left;color:var(--muted);font-weight:700;border-bottom:1px solid #CBD3DD;padding:4px 5px;white-space:nowrap}
td{padding:3.5px 5px;border-bottom:1px solid #EEF1F5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:165px}td.n,th.n{text-align:right;font-variant-numeric:tabular-nums}
.bar{display:inline-block;height:9px;background:var(--sales);opacity:.75;border-radius:2px;vertical-align:middle;margin-right:4px}
.tag{font-size:9.5px;padding:1px 6px;border-radius:8px;font-weight:700}.t-good{background:#DDF1E5;color:var(--good)}.t-warn{background:#FBF0CC;color:#8A6A00}.t-bad{background:#F6D9D8;color:var(--bad)}
.insight{font-size:11px;line-height:1.45}.insight li{margin-bottom:5px}.insight b{color:var(--purchase)}
.legend{display:flex;gap:12px;font-size:10px;color:var(--muted);margin-bottom:2px;flex-wrap:wrap}.legend span:before{content:"";display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;background:var(--c);vertical-align:-1px}
.status{font-size:10px;color:var(--muted);display:flex;gap:14px;align-items:center}.status b{color:var(--ink)}
svg text{font-family:Arial,Helvetica,sans-serif}
.note{position:absolute;right:8px;top:8px;font-size:9.5px;color:var(--muted)}
</style></head><body><div class="wrap" id="root"></div>
<script>
const D = /*DATA*/;
const C = getComputedStyle(document.documentElement);
const col = n => C.getPropertyValue('--'+n).trim();
const NS='http://www.w3.org/2000/svg';
const fmt = (v,d=1) => v==null?'—':Number(v).toLocaleString('vi-VN',{minimumFractionDigits:d,maximumFractionDigits:d});
const M = v => fmt(v/1e6,1);              // triệu USD
const I = v => fmt(v,0);
const MON = ['T1','T2','T3','T4','T5','T6','T7','T8','T9','T10','T11','T12'];
function el(tag,attrs={},parent){const e=document.createElementNS(NS,tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(parent)parent.appendChild(e);return e}
function txt(p,x,y,s,a={}){const t=el('text',Object.assign({x,y,'font-size':10,fill:col('muted')},a),p);t.textContent=s;return t}
function svgIn(card){const s=card.querySelector('svg');const r=s.getBoundingClientRect();s.setAttribute('viewBox',`0 0 ${r.width} ${r.height}`);return [s,r.width,r.height]}
function axisY(s,x0,y0,w,h,max,ticks,f){for(let i=0;i<=ticks;i++){const v=max*i/ticks,y=y0+h-h*i/ticks;el('line',{x1:x0,x2:x0+w,y1:y,y2:y,stroke:col('grid'),'stroke-dasharray':i?'2 3':''},s);txt(s,x0-5,y+3,f(v),{'text-anchor':'end'})}}
function niceMax(v){const p=Math.pow(10,Math.floor(Math.log10(v)));for(const m of [1,1.2,1.5,2,2.5,3,4,5,6,8,10])if(m*p>=v)return m*p}

// ---- biểu đồ cột ghép (series: [{name,color,values}])
function columns(card,labels,series,o={}){const [s,W,H]=svgIn(card);const l=o.left||38,b=18,t=8,w=W-l-(o.line?34:6),h=H-b-t;
 const mx=niceMax(Math.max(...series.flatMap(z=>z.values))*1.05);axisY(s,l,t,w,h,mx,4,o.f||(v=>fmt(v,0)));
 const g=w/labels.length,bw=Math.min(18,(g*0.72)/series.length);
 labels.forEach((lb,i)=>{series.forEach((z,j)=>{const v=z.values[i],bh=h*v/mx;el('rect',{x:l+g*i+g/2-bw*series.length/2+j*bw,y:t+h-bh,width:bw-1.5,height:bh,fill:z.color,rx:1.5,opacity:(o.hl!=null&&o.hl!==i)?.45:1},s)});
  txt(s,l+g*i+g/2,H-5,lb,{'text-anchor':'middle'})});
 if(o.line){const z=o.line,m2=o.lineMax||100;const pts=z.values.map((v,i)=>[l+g*i+g/2,t+h-h*v/m2]);el('polyline',{points:pts.map(p=>p.join(',')).join(' '),fill:'none',stroke:z.color,'stroke-width':2},s);
  pts.forEach(p=>el('circle',{cx:p[0],cy:p[1],r:2.2,fill:z.color},s));if(o.ref!=null){const y=t+h-h*o.ref/m2;el('line',{x1:l,x2:l+w,y1:y,y2:y,stroke:col('bad'),'stroke-dasharray':'4 3'},s);txt(s,l+w-2,y-3,o.refLabel,{'text-anchor':'end',fill:col('bad')})}
  const lf=o.lineFmt||(v=>v+'%%');for(let i=0;i<=4;i++)txt(s,l+w+4,t+h-h*i/4+3,lf(m2*i/4),{'text-anchor':'start'})}
 return s}
// ---- thanh ngang
function hbars(card,items,o={}){const [s,W,H]=svgIn(card);const lw=o.lw||150,r=o.right||46,rh=(H-4)/items.length,mx=Math.max(...items.map(x=>x[1]));
 items.forEach(([lb,v,extra],i)=>{const y=2+i*rh,bw=(W-lw-r)*v/mx;txt(s,lw-6,y+rh/2+3.5,lb.length>24?lb.slice(0,23)+'…':lb,{'text-anchor':'end',fill:col('ink')});
  el('rect',{x:lw,y:y+rh*0.18,width:bw,height:rh*0.64,fill:(o.color&&o.color(i))||col('sales'),rx:2},s);txt(s,lw+bw+4,y+rh/2+3.5,o.f?o.f(v,extra):fmt(v,1),{fill:col('ink')})});
 if(o.ref!=null){const x=lw+(W-lw-r)*o.ref/mx;el('line',{x1:x,x2:x,y1:0,y2:H,stroke:col('sales'),'stroke-width':1.5,'stroke-dasharray':'4 3'},s);}return s}
// ---- tần suất (histogram)
function hist(card,bins,o={}){const [s,W,H]=svgIn(card);const l=34,b=18,t=8,w=W-l-6,h=H-b-t,mx=niceMax(Math.max(...bins.map(x=>x[1])));axisY(s,l,t,w,h,mx,4,v=>fmt(v,0));
 const g=w/bins.length;bins.forEach(([k,v],i)=>{const bh=h*v/mx;el('rect',{x:l+g*i+0.8,y:t+h-bh,width:g-1.6,height:bh,fill:o.color?o.color(k):col('purchase')},s);if(!o.every||i%%o.every==0)txt(s,l+g*i+g/2,H-5,o.lab?o.lab(k):k,{'text-anchor':'middle'})});
 (o.marks||[]).forEach(([k,lab,c])=>{const i=bins.findIndex(x=>x[0]==k);if(i<0)return;const x=l+g*i+g/2;el('line',{x1:x,x2:x,y1:t,y2:t+h,stroke:c,'stroke-width':1.5,'stroke-dasharray':'4 3'},s);txt(s,x+3,t+9,lab,{fill:c,'font-weight':700})});return s}
// ---- sparkline
function spark(svg,vals,c){const W=86,H=28,mx=Math.max(...vals),mn=Math.min(...vals);svg.setAttribute('viewBox','0 0 86 28');
 const pts=vals.map((v,i)=>[i*W/(vals.length-1),H-2-(H-4)*(v-mn)/(mx-mn||1)]);el('polyline',{points:pts.map(p=>p.join(',')).join(' '),fill:'none',stroke:c,'stroke-width':1.6},svg)}

function card(title,sub,area,extra=''){return `<div class="card" style="grid-area:${area}"><h3>${title}</h3>${sub?`<div class="sub">${sub}</div>`:''}${extra}<svg></svg></div>`}
function tcard(title,sub,area,html){return `<div class="card" style="grid-area:${area};overflow:hidden"><h3>${title}</h3>${sub?`<div class="sub">${sub}</div>`:''}${html}</div>`}
function kpi(l,v,d,c,sp){return `<div class="kpi" style="--c:${c}"><div class="l">${l}</div><div class="v">${v}</div><div class="d">${d}</div>${sp?`<svg data-sp="${sp}" data-c="${c}"></svg>`:''}</div>`}
function table(head,rows,num=[]){return `<table><tr>${head.map((h,i)=>`<th class="${num.includes(i)?'n':''}">${h}</th>`).join('')}</tr>${rows.map(r=>`<tr>${r.map((c,i)=>`<td class="${num.includes(i)?'n':''}">${c}</td>`).join('')}</tr>`).join('')}</table>`}
const legend = xs => `<div class="legend">${xs.map(([n,c])=>`<span style="--c:${c}">${n}</span>`).join('')}</div>`;

const PAGES=[['◎','Tổng quan'],['▤','Nhà cung cấp'],['◈','Sản phẩm'],['⇄','Mua hàng'],['▦','Tồn kho'],['✓','Chất lượng DL']];
function page(idx,title,type,slicers,cap,body,grid){
 const nav=PAGES.map((p,i)=>`<a class="${i==idx?'on':''}"><i>${p[0]}</i>${p[1]}</a>`).join('');
 return `<div class="pagecap"><b>Trang ${idx+1}/6 · ${title}</b> — ${cap}</div>
 <div class="canvas"><div class="nav"><div class="logo">Vendor Performance<small>Chuỗi bán lẻ rượu · 2024</small></div>${nav}
 <div class="foot">Kỳ nghiệp vụ: 01/01–31/12/2024<br>Dựng dữ liệu: ${D.built_at.slice(0,10)}<br>⚠ Thiếu bán ngày 27/03, 24/11</div></div>
 <div class="main" style="grid-template-rows:34px ${grid.rows};grid-template-columns:${grid.cols};grid-template-areas:'h ${'h '.repeat(grid.cols.split(' ').length-1)}' ${grid.areas}">
 <div class="head" style="grid-area:h"><h1>${title}</h1><span class="type">${type}</span><span class="sp"></span>${slicers.map(x=>`<span class="slicer">${x}</span>`).join('')}<span class="reset">Đặt lại</span></div>
 ${body}</div></div>`}

const K=D.kpi, V=D.vendors, ms=D.month_sales.map(r=>r[1]), mp=D.month_purch.map(r=>r[1]);
let H='';
// ================= Trang 1 — Tổng quan điều hành
H+=page(0,'Tổng quan điều hành','CHIẾN LƯỢC',['Năm: 2024','Nhóm hàng: Tất cả'],
 'Ban giám đốc xem 1 lần/tuần: kinh doanh có khỏe không, tiền tập trung ở đâu, việc gì cần làm.',
 `<div class="kpis" style="grid-area:k;grid-template-columns:repeat(5,1fr)">
  ${kpi('Doanh thu',M(K.sales)+' <small>tr USD</small>','12 tháng · cao nhất T12',col('sales'),'s')}
  ${kpi('Tiền mua hàng',M(K.purch)+' <small>tr USD</small>','theo ngày nhận',col('purchase'),'p')}
  ${kpi('Chênh lệch bán – mua',M(K.gp)+' <small>tr USD</small>','chưa trừ biến động tồn',col('profit'))}
  ${kpi('Biên bán – mua',fmt(K.margin,1)+' <small>%%</small>','= (DT − tiền mua) / DT',col('profit'))}
  ${kpi('Phí vận chuyển',fmt(K.freight/1e6,2)+' <small>tr USD</small>',fmt(K.freight_pct,2)+'%% tiền mua',col('neutral'))}</div>
 ${card('Doanh thu và tiền mua theo tháng','Triệu USD · cột ghép cùng đơn vị · bấm 1 tháng để tô sáng','a',legend([['Doanh thu',col('sales')],['Tiền mua',col('purchase')]]))}
 ${card('10 nhà cung cấp lớn nhất','Doanh thu, triệu USD · nhãn = tỷ trọng · bấm để lọc trang','b')}
 ${card('Cơ cấu doanh thu theo nhóm hàng','Triệu USD/tháng · cột chồng','c',legend([['Rượu mạnh',col('spirits')],['Rượu vang',col('wine')]]))}
 ${tcard('Điểm cần chú ý','Sinh từ measure, đổi theo bộ lọc','d',`<ul class="insight" style="padding-left:16px;margin:4px 0">
  <li><b>18/129 NCC</b> tạo 81%% doanh thu → rủi ro phụ thuộc.</li>
  <li><b>${I(D.slow_n)} sản phẩm</b> bán &lt; 50%% lượng mua, kẹt ~${fmt(D.slow_cost/1e6,1)} tr USD vốn.</li>
  <li><b>${I(D.promo_n)} sản phẩm</b> biên cao, bán chậm → ứng viên khuyến mãi.</li>
  <li>Đỉnh mùa vụ <b>T7 và T12</b>: chuẩn bị đặt hàng từ T5 và T10.</li>
  <li><span class="tag t-warn">⚠ Dữ liệu</span> thiếu bán 27/03 và 24/11.</li></ul>`)}`,
 {rows:'86px 1fr 1fr',cols:'1.55fr 1fr 0.9fr',areas:"'k k k' 'a a b' 'c c d'"});
// ================= Trang 2 — Nhà cung cấp
H+=page(1,'Hiệu quả nhà cung cấp','PHÂN TÍCH',['Nhà cung cấp','Nhóm hàng','Phân khúc giá'],
 'Bộ phận mua hàng: NCC nào quan trọng, NCC nào biên thấp, nên đàm phán với ai.',
 `${card('Pareto doanh thu theo nhà cung cấp','30 NCC lớn nhất · cột = doanh thu (tr USD) · đường = tỷ trọng lũy kế','a',legend([['Doanh thu',col('sales')],['Lũy kế %%',col('purchase')],['Ngưỡng 80%%',col('bad')]]))}
 ${card('Ma trận quy mô × biên','Trục X log doanh thu · Y biên bán–mua · cỡ = số sản phẩm · đường = trung vị','b')}
 ${tcard('Bảng điểm nhà cung cấp','12 NCC lớn nhất · tô màu theo ngưỡng · drill-through sang chi tiết NCC','c',table(
   ['#','Nhà cung cấp','Doanh thu (tr)','Tỷ trọng','Biên %%','Bán/Mua','Phí VC %%','Lead TB','Trả tiền TB','SP không bán'],
   V.slice(0,12).map((v,i)=>[i+1,v[0],`<span class="bar" style="width:${v[1]/V[0][1]*60}px"></span>${M(v[1])}`,fmt(v[6],1)+'%%',
    `<span class="tag ${v[3]>=30?'t-good':v[3]>=25?'t-warn':'t-bad'}">${fmt(v[3],1)}</span>`,fmt(v[5],2),fmt(v[4],2),fmt(v[8],1)+' ng',fmt(v[9],1)+' ng',v[11]]),[0,2,3,4,5,6,7,8,9]))}`,
 {rows:'1fr 1.08fr',cols:'1.15fr 1fr',areas:"'a b' 'c c'"});
// ================= Trang 3 — Sản phẩm & giá
H+=page(2,'Sản phẩm & phân khúc giá','PHÂN TÍCH',['Nhà cung cấp','Nhóm hàng','Phân khúc giá'],
 'Quản lý ngành hàng: phân khúc nào lời, sản phẩm nào chôn vốn, sản phẩm nào nên đẩy bán.',
 `<div class="kpis" style="grid-area:k;grid-template-columns:repeat(4,1fr)">
  ${kpi('Sản phẩm bán chậm',I(D.slow_n),'tỷ lệ bán/mua &lt; 0,5',col('warn'))}
  ${kpi('Vốn kẹt ước tính',fmt(D.slow_cost/1e6,2)+' <small>tr USD</small>','(mua − bán) × giá mua TB',col('bad'))}
  ${kpi('Ứng viên khuyến mãi',I(D.promo_n),'DT ≤ P25 và biên ≥ P75',col('profit'))}
  ${kpi('Cặp NCC × SP lỗ gộp',I(D.loss_n),I(D.unsold_n)+' SP mua nhưng chưa bán',col('neutral'))}</div>
 ${card('Biên bán – mua theo phân khúc giá','Ma trận nhiệt · %% · ô càng đậm biên càng cao','a')}
 ${card('Phân phối biên của các cặp NCC × sản phẩm','Số cặp · bin 5 điểm %% · cắt ở −40 và 60','b')}
 ${tcard('Hàng chôn vốn — ưu tiên xử lý','Xếp theo vốn kẹt · mở chi tiết theo cửa hàng','c',table(['Sản phẩm','NCC','SL mua','SL bán','Bán/Mua','Vốn kẹt (USD)'],
   D.slow.map(r=>[r[0],r[1],I(r[2]),I(r[3]),`<span class="tag t-bad">${fmt(r[4],2)}</span>`,I(r[5])]),[2,3,4,5]))}
 ${tcard('Ứng viên khuyến mãi','Doanh thu thấp, biên cao','d',table(['Sản phẩm','Giá lẻ','DT (USD)','Biên %%'],
   D.promo.map(r=>[r[0],fmt(r[2],2),I(r[3]),`<span class="tag t-good">${fmt(r[4],1)}</span>`]),[1,2,3]))}`,
 {rows:'78px 1fr 1fr',cols:'1fr 1fr',areas:"'k k' 'a b' 'c d'"});
// ================= Trang 4 — Mua hàng & giao nhận
const P=D.po;
H+=page(3,'Mua hàng & giao nhận','TÁC NGHIỆP',['Nhà cung cấp','Tháng đặt'],
 'Nhân viên mua hàng xem hằng ngày: NCC nào giao lâu, PO nào bất thường, chi phí vận chuyển có vượt ngưỡng không.',
 `<div class="kpis" style="grid-area:k;grid-template-columns:repeat(5,1fr)">
  ${kpi('Số đơn mua (PO)',I(P.n),I(P.multi)+' PO giao nhiều đợt',col('purchase'))}
  ${kpi('Thời gian nhận đủ',fmt(P.lead,1)+' <small>ngày</small>','trung vị '+P.p50+' · P90 '+P.p90+' ngày',col('purchase'))}
  ${kpi('Thời gian trả tiền',fmt(P.pay,1)+' <small>ngày</small>','hóa đơn → thanh toán',col('profit'))}
  ${kpi('PO phí VC &gt; 1%%',I(P.fr1),'trên '+I(P.n)+' PO',col('warn'))}
  ${kpi('Hóa đơn ghép lại',I(P.rematch),'số PO bị xáo trộn',col('bad'))}</div>
 ${card('Phân phối thời gian nhận đủ hàng','Số PO theo số ngày đặt → lần nhận cuối','a')}
 ${card('Thời gian nhận đủ TB theo NCC','10 NCC lớn nhất · ngày · đường cam đứt = TB toàn chuỗi '+fmt(P.lead,1)+' ngày','b')}
 ${card('Số PO và giá trị đặt theo tháng','Cột = triệu USD · đường = số PO','c',legend([['Giá trị đặt',col('purchase')],['Số PO',col('sales')]]))}
 ${tcard('PO nhận chậm nhất','Bấm 1 dòng để xem từng lần nhận','d',table(['PO','NCC','Ngày đặt','Nhận cuối','Ngày','CH','Phí VC %%','Ghép'],
   D.po_slow.map(r=>[r[0],r[1],r[2],r[3],`<span class="tag t-bad">${r[4]}</span>`,r[5],fmt(r[7],2),r[8].startsWith('khớp')?'<span class="tag t-good">khớp</span>':'<span class="tag t-warn">ghép lại</span>']),[0,4,5,6]))}`,
 {rows:'78px 1fr 1fr',cols:'1fr 1fr',areas:"'k k' 'a b' 'c d'"});
// ================= Trang 5 — Tồn kho
const S=D.stock;
H+=page(4,'Tồn kho cửa hàng','TÁC NGHIỆP',['Cửa hàng','Nhóm hàng','Sản phẩm'],
 'Quản lý kho/cửa hàng: hàng tăng ở đâu, mặt hàng nào cần kiểm tra. Thẻ tồn luôn là số cả năm, không đổi theo tháng.',
 `<div class="kpis" style="grid-area:k;grid-template-columns:repeat(5,1fr)">
  ${kpi('Tồn đầu (chai)',I(S.begin),'01/01/2024 · '+M(S.begin_val)+' tr USD giá lẻ',col('neutral'))}
  ${kpi('Nhận (chai)','+'+I(S.recv),'cả năm 2024',col('purchase'))}
  ${kpi('Bán (chai)','−'+I(S.sold),'cả năm 2024',col('sales'))}
  ${kpi('Tồn cuối (chai)',I(S.end),'31/12/2024 · '+M(S.end_val)+' tr USD giá lẻ',col('profit'))}
  ${kpi('Cặp cần rà soát',I(S.review),'CH × SP: bán/nhận &lt; 50%%, còn tồn',col('warn'))}</div>
 ${card('Nhận và bán theo tháng','Nghìn chai · cột ghép cùng đơn vị · nhận = xanh, bán = cam','a',legend([['Nhận',col('purchase')],['Bán',col('sales')]]))}
 ${card('Cửa hàng có giá trị tồn cuối cao nhất','Triệu USD giá lẻ · nhãn = thay đổi so với đầu năm · bấm để lọc','b')}
 ${tcard('Mặt hàng cần rà soát','Cửa hàng × sản phẩm · xếp theo tồn cuối · cân đối: đầu + nhận − bán = cuối','c',table(['Cửa hàng','Sản phẩm','Tồn đầu','Nhận','Bán','Tồn cuối','Bán/Nhận','Cân đối'],
   D.review_rows.map(r=>[r[0],r[1],I(r[2]),I(r[3]),I(r[4]),I(r[5]),`<span class="tag t-warn">${fmt(r[6],1)}%%</span>`,'<span class="tag t-good">✓ 0</span>']),[0,2,3,4,5,6]))}`,
 {rows:'78px 1fr 1fr',cols:'1.25fr 1fr',areas:"'k k' 'a b' 'c c'"});
// ================= Trang 6 — Chất lượng dữ liệu
const sev=Object.fromEntries(D.dq_sev);
H+=page(5,'Kiểm chứng chất lượng dữ liệu','QUẢN TRỊ DỮ LIỆU',['Lô dữ liệu: '+D.built_at.slice(0,10)],
 'Người dựng báo cáo và giảng viên: con số nào tin được, con số nào cần thận trọng. Trang này không chịu bộ lọc nghiệp vụ.',
 `<div class="kpis" style="grid-area:k;grid-template-columns:repeat(5,1fr)">
  ${kpi('Kiểm tra chéo đạt',sev['Đạt']+' <small>/ 39</small>','giữa 6 file nguồn',col('good'))}
  ${kpi('Cảnh báo',sev['Cảnh báo'],'đã có cách xử lý',col('warn'))}
  ${kpi('Lỗi',sev['Lỗi'],'số PO trên hóa đơn bị xáo trộn',col('bad'))}
  ${kpi('Ngày thiếu dữ liệu bán','2','27/03 và 24/11 · 364/366 ngày',col('warn'))}
  ${kpi('Mã tồn lệch cân đối',I(S.gap),'trên '+I(S.n_id)+' mã tồn kho',col('good'))}</div>
 ${card('Lịch phủ dữ liệu 2024','Mỗi ô = 1 ngày · đậm = doanh thu cao · đỏ = không có dòng bán · viền = không nhận hàng','a')}
 ${tcard('Nhật ký kiểm tra chất lượng','Xếp theo tỷ lệ dòng bị ảnh hưởng','b',table(['Kiểm tra','Bảng','Bị ảnh hưởng','Tỷ lệ','Cách xử lý'],
   D.dq_checks.slice(0,10).map(r=>{const p=r[2]/r[3]*100;return [r[0],r[1],I(r[2]),`<span class="tag ${p>20?'t-bad':p>0?'t-warn':'t-good'}">${fmt(p,1)}%%</span>`,r[4]]}),[2,3]))}`,
 {rows:'78px 196px 1fr',cols:'1fr 1fr',areas:"'k k' 'a a' 'b b'"});
document.getElementById('root').innerHTML=H;

// ---------------- vẽ biểu đồ sau khi DOM có kích thước
const cards=[...document.querySelectorAll('.card')].filter(c=>c.querySelector('svg'));let k=0;const next=()=>cards[k++];
document.querySelectorAll('svg[data-sp]').forEach(s=>spark(s,s.dataset.sp=='s'?ms:mp,s.dataset.c));
// P1
columns(next(),MON,[{color:col('sales'),values:ms.map(v=>v/1e6)},{color:col('purchase'),values:mp.map(v=>v/1e6)}],{hl:11});
hbars(next(),V.slice(0,10).map(v=>[v[0],v[1]/1e6,v[6]]),{lw:170,right:72,f:(v,e)=>fmt(v,1)+' · '+fmt(e,1)+'%%',color:i=>i<3?col('sales'):col('sales')+'B3'});
(()=>{const cm={};D.class_month.forEach(([m,c,v])=>{(cm[m]=cm[m]||{})[c]=v/1e6});const ks=Object.keys(cm).sort();const c=next();const [s,W,H]=svgIn(c);
 const l=32,b=18,t=6,w=W-l-6,h=H-b-t,mx=niceMax(Math.max(...ks.map(m=>cm[m][1]+cm[m][2])));axisY(s,l,t,w,h,mx,3,v=>fmt(v,0));const g=w/12;
 ks.forEach((m,i)=>{let y=t+h;[[1,'spirits'],[2,'wine']].forEach(([cl,cc])=>{const bh=h*cm[m][cl]/mx;y-=bh;el('rect',{x:l+g*i+g*0.18,y,width:g*0.64,height:bh,fill:col(cc)},s)});txt(s,l+g*i+g/2,H-5,MON[i],{'text-anchor':'middle'})})})();
// P2
(()=>{const top=V.slice(0,30);columns(next(),top.map((v,i)=>i%%5==0?'#'+(i+1):''),[{color:col('sales'),values:top.map(v=>v[1]/1e6)}],{line:{color:col('purchase'),values:top.map(v=>v[7])},lineMax:100,ref:80,refLabel:'80%%',left:30})})();
(()=>{const c=next();const [s,W,H]=svgIn(c);const l=36,b=24,t=8,w=W-l-10,h=H-b-t;const vs=V.filter(v=>v[1]>1e5&&v[3]!=null);
 const lx=v=>Math.log10(v),x0=5,x1=Math.ceil(lx(Math.max(...vs.map(v=>v[1])))),y0=0,y1=50;const X=v=>l+w*(lx(v)-x0)/(x1-x0),Y=v=>t+h-h*(Math.max(y0,Math.min(y1,v))-y0)/(y1-y0);
 for(let e=x0;e<=x1;e++){el('line',{x1:X(10**e),x2:X(10**e),y1:t,y2:t+h,stroke:col('grid')},s);txt(s,X(10**e),H-10,e>=6?fmt(10**(e-6),0)+' tr':fmt(10**(e-3),0)+' n',{'text-anchor':'middle'})}
 for(let yy=0;yy<=50;yy+=10){el('line',{x1:l,x2:l+w,y1:Y(yy),y2:Y(yy),stroke:col('grid'),'stroke-dasharray':'2 3'},s);txt(s,l-5,Y(yy)+3,yy+'%%',{'text-anchor':'end'})}
 const med=a=>{a=[...a].sort((p,q)=>p-q);return a[a.length>>1]};const mxv=med(vs.map(v=>v[1])),myv=med(vs.map(v=>v[3]));
 el('line',{x1:X(mxv),x2:X(mxv),y1:t,y2:t+h,stroke:col('muted'),'stroke-dasharray':'4 3'},s);el('line',{x1:l,x2:l+w,y1:Y(myv),y2:Y(myv),stroke:col('muted'),'stroke-dasharray':'4 3'},s);
 txt(s,l+w-4,t+10,'Lớn · biên cao: giữ quan hệ',{'text-anchor':'end',fill:col('good'),'font-weight':700});txt(s,l+w-4,t+h-6,'Lớn · biên thấp: đàm phán giá',{'text-anchor':'end',fill:col('bad'),'font-weight':700});
 txt(s,l+4,t+10,'Nhỏ · biên cao: phát triển',{fill:col('profit'),'font-weight':700});txt(s,l+4,t+h-6,'Nhỏ · biên thấp: xem xét',{fill:col('muted'),'font-weight':700});
 vs.forEach(v=>{const hi=v[1]>=mxv&&v[3]<myv;el('circle',{cx:X(v[1]),cy:Y(v[3]),r:Math.max(2.5,Math.sqrt(v[10])*0.9),fill:hi?col('bad'):col('purchase'),'fill-opacity':.42,stroke:hi?col('bad'):col('purchase'),'stroke-width':.8},s)});
 txt(s,l+w/2,H-0,'Doanh thu (USD, log)',{'text-anchor':'middle','font-size':9})})();
// P3
(()=>{const c=next();const [s,W,H]=svgIn(c);const bands=[...new Set(D.band_margin.map(r=>r[0]))];const l=110,t=20,cw=(W-l-10)/bands.length,rh=(H-t-24)/2;
 const val={};D.band_margin.forEach(r=>val[r[0]+'|'+r[1]]=r);const mn=10,mx=40;
 bands.forEach((b,i)=>txt(s,l+cw*i+cw/2,t-6,b.replace(/^\d\.\s*/,''),{'text-anchor':'middle',fill:col('ink'),'font-weight':700}));
 [[1,'Rượu mạnh'],[2,'Rượu vang']].forEach(([cl,name],j)=>{txt(s,l-8,t+rh*j+rh/2+4,name,{'text-anchor':'end',fill:col('ink'),'font-weight':700});
  bands.forEach((b,i)=>{const r=val[b+'|'+cl];const a=Math.max(0,Math.min(1,(r[2]-mn)/(mx-mn)));el('rect',{x:l+cw*i+1.5,y:t+rh*j+1.5,width:cw-3,height:rh-3,fill:col('profit'),'fill-opacity':0.12+0.85*a,rx:4},s);
   txt(s,l+cw*i+cw/2,t+rh*j+rh/2,fmt(r[2],1)+'%%',{'text-anchor':'middle',fill:a>0.55?'#fff':col('ink'),'font-size':15,'font-weight':700});
   txt(s,l+cw*i+cw/2,t+rh*j+rh/2+15,'DT '+fmt(r[3]/1e6,1)+' tr',{'text-anchor':'middle',fill:a>0.55?'#E8F3F4':col('muted'),'font-size':9.5})})});
 txt(s,l,H-4,'Biên giảm khi giá tăng ở rượu mạnh; rượu vang giữ biên cao ở mọi phân khúc.',{fill:col('muted')})})();
hist(next(),D.margin_hist,{every:2,lab:k=>k<=-40?'≤−40%%':k>=60?'≥60%%':k+'%%',color:k=>k<0?col('bad'):col('profit'),marks:[[30,'trung vị ~31%%',col('ink')]]});
// P4
hist(next(),D.lead_hist,{color:k=>k>=P.p90?col('bad'):col('purchase'),marks:[[P.p50,'P50',col('ink')],[P.p90,'P90',col('bad')]]});
hbars(next(),V.slice(0,10).map(v=>[v[0],v[8]]),{lw:170,right:40,f:v=>fmt(v,1),color:()=>col('purchase'),ref:P.lead,refLabel:'TB chuỗi '+fmt(P.lead,1)});
(()=>{const pm=D.po_month.slice(0,12);columns(next(),MON,[{color:col('purchase'),values:pm.map(r=>r[2]/1e6)}],{line:{color:col('sales'),values:pm.map(r=>r[1])},lineMax:niceMax(Math.max(...pm.map(r=>r[1]))*1.1),lineFmt:v=>fmt(v,0)})})();
// P5
columns(next(),MON,[{color:col('purchase'),values:D.flow_month.map(r=>r[1]/1e3)},{color:col('sales'),values:D.flow_month.map(r=>r[2]/1e3)}],{left:40});
hbars(next(),D.store_end.map(r=>[r[0],r[1]/1e6,(r[1]/r[2]-1)*100]),{lw:170,right:76,color:()=>col('profit'),f:(v,e)=>fmt(v,2)+' · '+(e>=0?'+':'')+fmt(e,0)+'%%'});
// P6 — lịch phủ dữ liệu
(()=>{const c=next();const [s,W,H]=svgIn(c);const days=D.calendar;const first=new Date(days[0][0]+'T00:00');const off=(first.getDay()+6)%%7;
 const cols=Math.ceil((days.length+off)/7),l=26,t=16,cs=Math.min((W-l-6)/cols,(H-t-40)/7);const mx=Math.max(...days.map(d=>d[3]||0));
 ['T2','T3','T4','T5','T6','T7','CN'].forEach((d,i)=>txt(s,l-4,t+cs*i+cs*0.7,d,{'text-anchor':'end','font-size':8.5}));
 days.forEach((d,i)=>{const p=i+off,x=l+Math.floor(p/7)*cs,y=t+(p%%7)*cs,dt=new Date(d[0]+'T00:00');
  if(dt.getDate()==1)txt(s,x,t-5,'T'+(dt.getMonth()+1),{'font-size':8.5});
  el('rect',{x:x+0.6,y:y+0.6,width:cs-1.2,height:cs-1.2,rx:1.5,fill:d[1]?col('purchase'):col('bad'),'fill-opacity':d[1]?0.15+0.85*(d[3]/mx):1,stroke:d[2]?'none':col('ink'),'stroke-width':d[2]?0:1},s)});
 const ly=t+cs*7+14;el('rect',{x:l,y:ly,width:10,height:10,fill:col('bad')},s);txt(s,l+14,ly+9,'không có dòng bán (27/03, 24/11)');
 el('rect',{x:l+190,y:ly,width:10,height:10,fill:'#fff',stroke:col('ink')},s);txt(s,l+204,ly+9,'không nhận hàng (CN, lễ 25/12)')})();
</script></body></html>"""


def main() -> None:
    data = collect()
    html = (HTML % COLORS).replace("/*DATA*/", json.dumps(data, ensure_ascii=False))
    OUT.write_text(html, encoding="utf-8")
    THEME.write_text(json.dumps(theme_json(), ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Đã ghi {OUT.relative_to(ROOT)} và {THEME.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
