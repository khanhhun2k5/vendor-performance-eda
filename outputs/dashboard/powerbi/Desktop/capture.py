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
 out={}
 for k,title in pages.items():
  page.locator(f'#dd [data-pg="{k}"]').evaluate('e=>e.click()')
  page.evaluate('document.fonts.ready')
  page.wait_for_timeout(520)
  page.mouse.move(0,0)
  d=page.evaluate("""()=>{let rect=e=>{let {x,y,width,height}=e.getBoundingClientRect();return [x,y,width,height].map(Math.round)}
  let read=s=>[...document.querySelectorAll(s)].filter(e=>e.offsetWidth).map(e=>[e.id||e.dataset.pg||e.dataset.sub||e.className,rect(e),e.innerText.slice(0,75)])
  return {nav:read('#menu button, [data-sub], main [data-pg], [data-goto]'),cards:read('main .card, main .kpi,main .chart,main .page>:not(.card)'),h:document.documentElement.scrollHeight}}""")
  d['title']=title
  out[k]=d
  print(k,d['h'],[a[0] for a in d['cards']],flush=True)
  page.screenshot(path=assets/f'{k}.png',full_page=True)
 Path('layout.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')

