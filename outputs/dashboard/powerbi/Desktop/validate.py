"""Local PBIR checks for the generated project. No connection to a cloud service."""
import collections,json
from pathlib import Path
root=Path(__file__).resolve().parent
def read(f):
    return json.loads(f.read_text(encoding='utf-8-sig'))
report=root/'Vendor.Report'
pages=report/'definition/pages'
ids=read(pages/'pages.json')['pageOrder']
assert len(ids)==len(set(ids))==32
types=collections.Counter()
for pid in ids:
    page=read(pages/pid/'page.json')
    assert page['name']==pid
    html=page['displayName'].startswith('HTML · ')
    if not html:
        bg=page['objects']['background'][0]['properties']['image']['image']['url']['expr']['ResourcePackageItem']['ItemName']
        assert (report/'StaticResources/RegisteredResources'/bg).is_file()
    seen=set()
    visible=[]
    for f in (pages/pid/'visuals').glob('*/visual.json'):
        visual=read(f)
        pos=visual['position']
        assert 0<=pos['x']<pos['x']+pos['width']<=1601 and 0<=pos['y']<pos['y']+pos['height']<=901,(pid,pos)
        assert visual['name'] not in seen
        seen.add(visual['name'])
        v=visual['visual']
        types[v['visualType']]+=1
        if not visual.get('isHidden'):visible.append(v['visualType'])
        if v['visualType']=='actionButton':
            target=v['visualContainerObjects']['visualLink'][0]['properties']['navigationSection']['expr']['Literal']['Value'].strip("'")
            assert target in ids
    assert seen
    if html:
        assert len(visible)==1 and visible[0].startswith('vendorOlap')
        assert 'background' not in page.get('objects',{})
print(len(ids),'pages',types)
