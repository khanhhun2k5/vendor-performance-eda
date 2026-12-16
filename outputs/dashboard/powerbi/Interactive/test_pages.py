"""Run the actual PBIR metadata and embedded JS in isolated Edge frames."""
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parent
rep=base.parent/'Desktop/Vendor.Report'
pages=rep/'definition/pages'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
ids=load(pages/'pages.json')['pageOrder']
assert len(ids)==len(set(ids))==32
seen=set()
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='msedge',args=['--disable-gpu'])
    page=browser.new_page(viewport={'width':1600,'height':900})
    errors=[]
    page.on('pageerror',lambda exc:errors.append(exc.stack[:360]))
    for pid in ids[:16]:
        files=[load(f) for f in (pages/pid/'visuals').glob('*/visual.json')]
        visible=[v for v in files if not v.get('isHidden')]
        assert len(visible)==1
        visual=visible[0]['visual']
        guid=visual['visualType']
        props=visual['objects']['dashboard'][0]['properties']
        values={k:v['expr']['Literal']['Value'].strip("'") for k,v in props.items()}
        start=values['start']
        assert start not in seen
        seen.add(start)
        if len(seen)==1:
            js=load(rep/'CustomVisuals'/guid/'resources'/(guid+'.pbiviz.json'))['content']['js']
        page.goto('data:text/html,<html><body></body></html>'); page.set_content('<style>*{margin:0;border:0}</style><iframe sandbox="allow-scripts" width="1600" height="900" srcdoc="<!doctype html><div id=visual></div>"></iframe>')
        frame=page.frames[-1]
        frame.wait_for_selector('#visual',state='attached')
        frame.add_script_tag(content=js)
        frame.evaluate("""([guid,values])=>{
          window.vis=window[guid].default.create({element:document.querySelector('#visual'),host:{}});
          vis.update({dataViews:[{metadata:{objects:{dashboard:values}}}]});
        }""",[guid,values])
        frame.wait_for_selector('#dd [data-pg="'+start+'"].on',state='attached',timeout=12000)
        assert all(frame.evaluate('VPA_SELFTEST').values())
        assert not frame.locator('.katex-error').count()
        assert len(frame.evaluate('vis.getFormattingModel().cards[0].groups[0].slices'))==4
        print(start,frame.title(),flush=True)
    browser.close()
assert not errors,errors


