"""Compile the local OLAP dashboard into a PBIP with editable PBIR visuals."""
from pathlib import Path
import os,json,base64,hashlib,re
os.chdir(Path(__file__).parent)
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,d):
 p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
def uid(s):return hashlib.sha1(s.encode()).hexdigest()[:20]
layout,plots,stats,extras,fields=[load(k+'.json') for k in ('layout','plots','stats','extras','fields')]
bim=Path('Vendor.SemanticModel/model.bim')
db=load(bim)
tables=db['model']['tables']
tables[:]=[t for t in tables if t['name'] in fields['tables']]
sales=next(t for t in tables if t['name']=='Sales')
measures=sales['measures']
measures[:]=[m for m in measures if m['name'] in fields['measures']]
def measure(n,e,fmt=None):
 m=dict(name=n,expression=e)
 if fmt:m['formatString']=fmt
 measures.append(m)
 return n
measure('Doanh thu ma trận','IF([Doanh thu]>=50000 && NOT ISBLANK([Biên lợi nhuận]) && [Biên lợi nhuận]>-0.5 && [Biên lợi nhuận]<0.9,[Doanh thu])','#,0')
measure('Biên ma trận','IF(NOT ISBLANK([Doanh thu ma trận]),[Biên lợi nhuận])','0.0%')
measure('Tồn ma trận','IF(NOT ISBLANK([Doanh thu ma trận]),COALESCE([Tồn cuối],0)+1)','#,0')
measure('Tăng trưởng tháng','VAR m=SELECTEDVALUE(\'Month\'[Tháng]) VAR p=CALCULATE([Doanh thu],ALL(\'Month\'),\'Month\'[Tháng]=m-1) RETURN DIVIDE([Doanh thu]-p,p)','0.0%')
measure('Bán trên nhận','DIVIDE([SL bán],[SL nhận])','0.0%')
measure('Giá trị tồn cuối','CALCULATE(SUM(Inventory[Cents]),Inventory[Ảnh]=1)/100','#,0')
measure('Tỷ lệ vận chuyển','DIVIDE([Phí vận chuyển],[Giá trị PO])','0.00%')
measure('Giao nhiều đợt','DIVIDE(COUNTROWS(FILTER(PO,PO[Nhận đầu]<>PO[Nhận đủ])),[Số đơn mua])','0.0%')
measure('Bình quân ngày','AVERAGEX(VALUES(Daily[Ngày]),[Doanh thu ngày])','#,0')
for name,test in [('Biên thấp','[Biên lợi nhuận]<0.25'),('Tồn lâu','[Số ngày cung ứng]>75'),('Giao chậm','[Lead time P90]>14')]:
 measure(name, """COUNTROWS(FILTER('Vendor','Vendor'[Nhóm NCC] IN {"A","B"} && [Doanh thu]>0 && """+test+"))+0")
for v in extras.values():tables.extend(v.values())
report=Path('Vendor.Report')
root=report/'definition'
assets=report/'StaticResources/RegisteredResources'
font='Be Vietnam Pro'
navy='#0D2B49'
def schema(k,v='2.0.0'):return {'$schema':f'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/{k}/{v}/schema.json'}
save(root/'version.json',dict(**schema('versionMetadata','1.0.0'),version='2.0.0'))
save('Vendor.pbip',dict(version='1.0',artifacts=[dict(report=dict(path='Vendor.Report'))],settings=dict(enableAutoRecovery=True)))
save(report/'definition.pbir',dict(version='4.0',datasetReference=dict(byPath=dict(path='../Vendor.SemanticModel'))))
theme=dict(name='Vendor Performance 2024',dataColors=['#0067A5','#E8710A','#8ABAD7','#003A70','#00815E','#C93523','#1F6FAE','#506477'],background='#FFFFFF',foreground=navy,tableAccent='#0067A5',textClasses={k:dict(fontFace=font,fontSize=n,color=navy) for k,n in [('title',11),('callout',19),('label',10),('header',11)]})
save(assets/'Vendor.json',theme)
items=[dict(name=f.name,path=f.name,type='Image' if f.suffix=='.png' else 'CustomTheme') for f in sorted(assets.iterdir())]
save(root/'report.json',dict(**schema('report','2.1.0'),themeCollection=dict(baseTheme=dict(name='CY24SU10',reportVersionAtImport='5.59',type='SharedResources'),customTheme=dict(name='Vendor.json',reportVersionAtImport='5.59',type='RegisteredResources')),resourcePackages=[dict(name='RegisteredResources',type='RegisteredResources',items=items),dict(name='SharedResources',type='SharedResources',items=[dict(name='CY24SU10',path='BaseThemes/CY24SU10.json',type='BaseTheme')])]))
def lit(v):
 s=str(v).lower() if isinstance(v,bool) else str(v)+'D' if isinstance(v,(int,float)) else "'"+v.replace("'","''")+"'"
 return dict(expr=dict(Literal=dict(Value=s)))
def col(v):return dict(solid=dict(color=lit(v)))
def props(**p):return [dict(properties={k:v if isinstance(v,dict) else lit(v) for k,v in p.items()})]
def proj(x):
 m=isinstance(x,str)
 t,c=('Sales',x) if m else x
 if m:assert any(q['name']==x for q in measures),x
 else:assert any(q['name']==c for q in next(t1 for t1 in tables if t1['name']==t)['columns']),x
 return dict(field={('Measure' if m else 'Column'):dict(Expression=dict(SourceRef=dict(Entity=t)),Property=c)},queryRef=t+'.'+c,nativeQueryRef=c)
written=set()
def add(typ,r,title='',obj=None,link=None,sort=None,**roles):
 global z
 z+=1
 x,y,w,h=r
 h=min(h,895-y)
 name=uid(page+str(z))
 container=dict(background=props(show=not link,color=col('#FFFFFF'),transparency=0),border=props(show=not link,color=col('#DDE4EB'),radius=6))
 if title:container['title']=props(show=True,text=title,fontFamily=font,fontSize=11,bold=True,fontColor=col(navy))
 if link:
  container.update(visualLink=props(show=True,type='PageNavigation',navigationSection=lit(uid(link))),visualHeader=props(show=False))
 v=dict(visualType=typ,visualContainerObjects=container)
 if roles:
  query=dict(queryState={k:dict(projections=[proj(a) for a in (args if isinstance(args,list) else [args])]) for k,args in roles.items()})
  if sort: query['sortDefinition']=dict(sort=[dict(field=proj(sort[0])['field'],direction=sort[1])])
  v['query']=query
 if typ=='clusteredBarChart':obj={'labels':props(show=True,fontSize=9)}
 if obj:v['objects']=obj
 path=root/'pages'/page/'visuals'/name/'visual.json'
 written.add(path)
 save(path,dict(**schema('visualContainer','2.1.0'),name=name,position=dict(x=x,y=y,width=w,height=h,z=z*1000,tabOrder=z*1000),visual=v))
def button(r,key):
 add('actionButton',r,link=key,obj={'fill':props(show=False),'outline':props(show=False),'icon':props(show=False),'text':props(show=False)})
def table(r,t,cols):add('tableEx',r,t,Values=cols)
def chart(r,t,cat,ys,typ='lineChart',desc=False):
 add(typ,r,t,Category=cat,Y=ys,sort=((ys[0] if isinstance(ys,list) else ys,'Descending') if desc else (cat,'Ascending')))
def snapshot(key,r,title):
 if key in ['pWf','aCrit','pPipe']:title+=' · Cố định cả năm'
 typ,d=plots[key][:2]
 bar='clusteredColumnChart'
 style='lineChart'
 if 'layers' in d:
  labels=d['labels'];series=[]
  for layer in d['layers']:
   if 'values' in layer:series.append((layer.get('name') or d['yTitle'],layer['values']))
   elif 'lo' in layer:series.extend([('Cận dưới',layer['lo']),('Cận trên',layer['hi'])])
 elif 'series' in d:
  labels=d.get('cats',d.get('labels'))
  series=[(l['name'],l['values']) for l in d['series']]
  if typ=='grouped':style=bar
  if typ=='costCurve':
   labels=[round(x,3) for x in labels]
   names={'oCurve':['Tổng chi phí','Đặt hàng','Lưu kho'],'dCurve':['Mức 1','Mức 2','Mức 3','Đường bao'],'cFront':['Chi phí 1','Chi phí 2','Chi phí 3'],'kCost':['Chi phí 1','Chi phí 2','Chi phí 3']}[key]
   series=list(zip(names,[v for _,v in series]))
 elif 'values' in d:
  labels=d.get('labels',list(range(1,len(d['values'])+1)));series=[(d.get('yTitle') or 'Chỉ số',d['values'])];style=bar
 elif 'spec' in d:
  labels=[s['k'] for s in d['spec']];series=[('Mật độ phổ',[s['I'] for s in d['spec']])]
 elif 'items' in d or 'stages' in d or 'steps' in d:
  rows=d.get('items',d.get('stages',d.get('steps')))
  labels=[a.get('short') or a['label'] for a in rows];series=[('Giá trị',[a['value'] for a in rows])];style='clusteredBarChart'
 elif key=='oSaw':
  labels=[round(i*d["t"]/30,5) for i in range(121)];series=[('Tồn kho',[d['ss']+d['q']*(1-i%30/30) for i,_ in enumerate(labels)])]
 else:raise ValueError(key)
 tn='Kịch bản '+key
 labels=[str(v) for v in labels]
 if len(set(labels))!=len(labels):labels=[f'{i+1}. {v}' for i,v in enumerate(labels)]
 cols=['STT','Trục']+['Giá trị '+str(i+1) for i in range(len(series))]
 rows=[[i+1,x]+[l[i] for _,l in series] for i,x in enumerate(labels)]
 data=base64.b64encode(json.dumps(rows,ensure_ascii=False,allow_nan=False).encode()).decode()
 expr='Table.FromRows(Json.Document(Binary.FromText("'+data+'",BinaryEncoding.Base64)),{'+','.join(json.dumps(c,ensure_ascii=False) for c in cols)+'})'
 cs=[dict(name=c,sourceColumn=c,dataType=['int64','string'][i] if i<2 else 'double',summarizeBy='none') for i,c in enumerate(cols)]
 cs[1]['sortByColumn']='STT'
 tables.append(dict(name=tn,columns=cs,partitions=[dict(name=tn,mode='import',source=dict(type='m',expression=expr))]))
 ys=[measure(f'{key} · {n}',f"SUM('{tn}'[{c}])",'#,0.##') for (n,_),c in zip(series,cols[2:])]
 chart(r,title,(tn,'Trục'),ys,style)
V=('Vendor','Nhà cung cấp');G=('Vendor','Nhóm NCC');M=('Month','Tháng');Q=('Month','Quý');P=('Product','Nhóm hàng');S=('Store','Cửa hàng')
D='Doanh thu';B='Biên lợi nhuận';L='Lead time P90';T='Tiền mua';R='SL nhận';U='SL bán';H='Lead time TB';W='Vòng quay';A='Số ngày cung ứng'
bar='clusteredBarChart';column='clusteredColumnChart'
def panel(k,i,r,title):
 if k=='overview':
  if i==0:add('scatterChart',r,title,Category=V,X='Doanh thu ma trận',Y='Biên ma trận',Size='Tồn ma trận',Series=G,obj={'categoryAxis':props(axisScale='log',start=10000,end=100000000),'valueAxis':props(start=-0.2,end=0.75)})
  if i==1:add('hundredPercentStackedBarChart',r,title,Series=G,Y=D,obj={'labels':props(show=True)})
  if i==2:chart(r,title,V,'Top 10',bar,True)
 elif k=='trend':
  if i==3:table(r,title,[Q,D,T,B,U,R,W])
  else:chart(r,title,M,[[D,T],'Tăng trưởng tháng',B][i],column if i==1 else 'lineChart')
 elif k=='geo':
  if i==0:chart(r,'Doanh thu theo cửa hàng',S,D,bar,True)
  if i==1:add('treemap',r,title,Group=('Store','Thành phố'),Values=D)
  if i==2:table(r,title,[S,D,B,W,A])
 elif k=='olap':
  if i==0:chart(r,'Doanh thu theo nhóm nhà cung cấp',G,D,column)
  if i==1:add('pivotTable',r,title,Rows=[G,P],Columns=Q,Values=[D,T,B])
 elif k=='recv':
  if i==0:chart(r,title,M,[R,U],column)
  if i==1:snapshot('pPipe',r,title)
  if i==2:chart(r,title,('PO','Lead time'),'Số đơn mua',column)
  if i==3:chart(r,title,M,[H,L])
  if i==4:add('scatterChart',r,title,Category=V,X='Lô hiện tại',Y=H,Size='Số đơn mua')
  if i==5:table([14,698,1572,165],title,[V,'Số đơn mua',H,L,'Giá trị PO','Phí vận chuyển'])
 elif k=='stock':
  if i==0:snapshot('pWf',r,title)
  if i==1:chart(r,title,('Band','Phân khúc giá'),['Tồn đầu','Tồn cuối'],column)
  if i==2:chart(r,title,V,A,bar,True)
  if i==3:chart(r,title,M,'Bán trên nhận')
 elif k=='alert' and i==1:table([14,247,961,614],title,[V,G,'Mức cảnh báo',D,B,A,L])
 elif k=='ts' and i==1:chart(r,title,('Daily','Thứ'),'Bình quân ngày',column)
 elif k=='ts' and i==2:add('pivotTable',r,title,Rows=M,Columns=('Daily','Thứ'),Values='Bình quân ngày')
 elif str(i) in extras[k]:
  t=extras[k][str(i)]
  table(r,title,[(t['name'],c['name']) for c in t['columns']])
 elif k=='season' and i==0 or k=='ano' and i==2:
  for name,pos,_ in layout[k]['cards']:
   if name in ['seO','seS','seR','anD_v','anD_s','anD_c']:
    snapshot(name,pos,{'anD_v':'Nhà cung cấp','anD_s':'Cửa hàng','anD_c':'Nhóm hàng'}.get(name,plots[name][1].get('yTitle')))
 else:
  key={'ts':['tsC'],'season':['','seAcf','sePg','seW','seM'],'fc':['fcC','','fcV'],'ano':['anC'],'alert':['aCrit'],'eoq':['','oCurve','oSaw'],'disc':['dCurve'],'cap':['cFront','cBars'],'risk':['kSS','kCost','kVar'],'dyn':['yPlan']}[k][i]
  snapshot(key,r,title)
order=[]
for edit in [True,False]:
 for k,d in layout.items():
  prefix='edit' if edit else ''
  page=uid(prefix+k);order.append(page);z=0
  img=prefix+k+'.png'
  bg=dict(name=lit(img),url=dict(expr=dict(ResourcePackageItem=dict(PackageName='RegisteredResources',PackageType=1,ItemName=img))),scaling=lit('Fit'))
  save(root/'pages'/page/'page.json',dict(**schema('page'),name=page,displayName=('' if edit else 'Gốc · ')+d['title'],displayOption='FitToPage',width=1600,height=900,objects=dict(background=props(image=dict(image=bg),transparency=0))))
  for target,r,label in d['nav']:
   target={'analysis':'trend','ops':'recv','opt':'eoq'}.get(target,target)
   if target in layout and r[1]<147:button(r,prefix+target)
  button([1475,0,37,52],prefix+'overview')
  button([1513,0,39,52],('' if edit else 'edit')+k)
  if not edit:continue
  live=k in ('overview','trend','geo','olap','recv','stock','alert')
  if live:
   for j,field in enumerate([Q,P,G,V]):
    add('slicer',[14+395*j,53,387,49],obj=dict(data=props(mode='Dropdown'),header=props(show=True,fontSize=9),items=props(textSize=9)),Values=field)
  else:
   add('textbox',[14,54,1572,42],obj=dict(general=[dict(properties=dict(paragraphs=[dict(textRuns=[dict(value='Kịch bản mặc định  •  Số liệu tính sẵn từ dashboard 2024. Chọn Ctrl + ⓘ để xem giao diện gốc.',textStyle=dict(fontFamily=font,fontSize='11pt',color=navy))])]))]))
  kp={'overview':['Cần xử lý',D,B,W,L],'recv':['Số đơn mua',R,H,L,'Giao nhiều đợt','Tỷ lệ vận chuyển'],'stock':['Tồn đầu','Tồn cuối','Giá trị tồn cuối',W,A,'Bán trên nhận'],'alert':['Cần xử lý','Theo dõi','Biên thấp','Tồn lâu','Giao chậm']}.get(k,[])
  cards=[x for x in d['cards'] if x[0].startswith('kpi') and x[0]!='kpis']
  for j,((_,r,_),parts) in enumerate(zip(cards,stats[k])):
   title=parts[0];val=next((x for x in parts[1:] if x),'—')
   field=kp[j] if j<len(kp) else measure(f'{k} · {j+1} '+title.replace('[','(').replace(']',')'),'"'+val.replace('"','""')+'"')
   if k=='overview':
    formats=['FORMAT([Cần xử lý],"0") & " / " & FORMAT([Cần xử lý]+[Theo dõi]+[Ổn],"0") & " NCC"','FORMAT([Doanh thu]/1000000,"0.##","vi-VN") & " tr USD"','FORMAT([Biên lợi nhuận],"0.0%","vi-VN")','FORMAT([Vòng quay],"0.00","vi-VN") & " vòng/năm"','IF(NOT ISFILTERED(Product[Nhóm hàng]), FORMAT([Lead time P90],"0","vi-VN") & " ngày","—")']
    field=measure('KPI '+str(j+1),formats[j])
   add('card',r,title,obj=dict(labels=props(fontFamily=font,fontSize=17,color=col('#C93523' if j==0 and k in ['overview','alert'] else navy)),categoryLabels=props(show=False)),Values=field)
  for i,(_,r,t) in enumerate(x for x in d['cards'] if x[0].startswith('card')):
   panel(k,i,r,t.splitlines()[0])
save(root/'pages/pages.json',dict(**schema('pagesMetadata','1.0.0'),pageOrder=order,activePageName=order[0]))
save(bim,db)
print(len(written),'visuals',len(tables),'tables',len(measures),'measures')
assert len(set(m['name'] for m in measures))==len(measures)
