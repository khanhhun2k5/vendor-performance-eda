"""Upgrade the 16 existing reference pages in place. Keep native pages and the data model intact."""
from pathlib import Path
import json,hashlib,zipfile,os
os.chdir(Path(__file__).parent)
root=Path('../Desktop/Vendor.Report')
definition=root/'definition'
pages=definition/'pages'
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_suffix('.writing')
 tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 tmp.replace(p)
def lit(s):return dict(expr=dict(Literal=dict(Value=s)))
def off():return [dict(properties=dict(show=lit('false')))]
order=load(pages/'pages.json')
cfg=load(definition/'report.json')
layout=load(Path('../Desktop/layout.json'))
targets={}
for pid in order['pageOrder']:
 page=load(pages/pid/'page.json')
 if page['displayName'].startswith(('Gốc · ','HTML · ')):
  key=next(k for k in layout if hashlib.sha1(k.encode()).hexdigest()[:20]==pid)
  assert key in layout
  targets[key]=pid
assert set(targets)==set(layout) and len(targets)==16
with zipfile.ZipFile('VendorOLAP.pbiviz') as z:
 meta=json.loads(z.read('package.json'))
 guid=meta['visual']['guid']
 res=meta['resources'][0]['file']
 assert res=='resources/'+guid+'.pbiviz.json'
 for f in ['package.json',res]:save(root/'CustomVisuals'/guid/f,json.loads(z.read(f)))
cfg['resourcePackages']=[r for r in cfg['resourcePackages'] if r['name']!=guid]
item=dict(name=Path(res).name,path=Path(res).name,type='CustomVisualMetadata')
cfg['resourcePackages'].append(dict(name=guid,type='CustomVisual',items=[item]))
save(definition/'report.json',cfg)
for key,pid in targets.items():
 directory=pages/pid
 page=load(directory/'page.json')
 page['displayName']='HTML · '+layout[key]['title']
 page.get('objects',{}).pop('background',None)
 if not page.get('objects'):page.pop('objects',None)
 save(directory/'page.json',page)
 vid=hashlib.sha1(('vpa-'+key).encode()).hexdigest()[:20]
 for f in (directory/'visuals').glob('*/visual.json'):
  old=load(f)
  if old['visual']['visualType']=='actionButton' and not old.get('isHidden'):
   old['isHidden']=True
   save(f,old)
 field=dict(Measure=dict(Expression=dict(SourceRef=dict(Entity='Sales')),Property='Doanh thu'))
 proj=dict(field=field,queryRef='Sales.Doanh thu',nativeQueryRef='Doanh thu')
 props=dict(start=lit("'"+key+"'"))
 v=dict(visualType=guid,query=dict(queryState=dict(Values=dict(projections=[proj]))),
        objects=dict(dashboard=[dict(properties=props)]),
        visualContainerObjects={k:off() for k in ['title','background','border','visualHeader','dropShadow']})
 obj={'$schema':'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.1.0/schema.json','name':vid,
      'position':dict(x=0,y=0,width=1600,height=900,z=50000,tabOrder=0),'visual':v}
 path=directory/'visuals'/vid/'visual.json'
 if path.exists():
  previous=load(path)
  assert previous['visual']['visualType']==guid
  obj=previous
 save(path,obj)
order['pageOrder']=[targets[k] for k in layout]+[pid for pid in order['pageOrder'] if pid not in targets.values()]
order['activePageName']=targets['overview']
save(pages/'pages.json',order)
print('Updated',len(targets),'existing pages, total',len(order['pageOrder']))
