from playwright.sync_api import sync_playwright
from pathlib import Path
import json
assets=Path('Vendor.Report/StaticResources/RegisteredResources')
assets.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge')
 page=b.new_page(viewport=dict(width=1600,height=900),reduced_motion='reduce')
 page.goto(Path('../../olap/index.html').resolve().as_uri())
 page.add_style_tag(content='*{animation:none!important;transition:none!important}')
 pages=dict(page.locator('#dd [data-pg]').evaluate_all('els=>els.map(e=>[e.dataset.pg,e.innerText])'))
 page.evaluate('''()=>{window.plot={};for(let name of Object.keys(V)){let fn=V[name];if(typeof fn=='function') V[name]=function(...a){
 let id=a[0] instanceof Element?a[0].id:null;if(id)plot[id]=[name,...a.slice(1)];return fn.apply(this,a)}}}''')
 stats={}
 for k in pages:
  page.locator(f'#dd [data-pg="{k}"]').evaluate('e=>e.click()')
  page.wait_for_timeout(180)
  stats[k]=page.locator('main .kpi').evaluate_all('''els=>els.map(e=>{let c=e.cloneNode(true); c.querySelectorAll('svg,.katex,.sp,button').forEach(n=>n.remove());return [...c.children].map(x=>x.textContent.trim())})''')
  st=page.add_style_tag(content='main .card, main .kpi,main .optpar,#slicers,main .card *,main .kpi *{visibility:hidden!important}')
  page.screenshot(path=assets/f'edit{k}.png')
  st.evaluate('e=>e.remove()')
 Path('stats.json').write_text(json.dumps(stats,ensure_ascii=False),encoding='utf8')
 page.evaluate('''()=>{for(let [name,d] of Object.values(plot))if(name=='costCurve'){
 d.labels=Array.from({length:151},(_,i)=>d.lo+(d.hi-d.lo)*i/150)
 d.series=d.comps.map((c,i)=>({name:c.fx||('Chi phí '+(i+1)),values:d.labels.map(x=>c.f(x))}))
 }}''')
 data=page.evaluate('JSON.stringify(plot,(k,v)=>v instanceof Set?[...v]:v)')
 Path('plots.json').write_text(data,encoding='utf8')

