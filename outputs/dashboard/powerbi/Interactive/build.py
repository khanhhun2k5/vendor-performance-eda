from pathlib import Path
import os,base64,gzip,json,re,zipfile,shutil
os.chdir(Path(__file__).parent)
src=Path('../../olap')
def read(p):return p.read_text(encoding='utf-8-sig')
def dump(obj):return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
def save(p,obj):
 p.parent.mkdir(exist_ok=True,parents=True)
 p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf8')
def b64(data):return base64.b64encode(data).decode()
def css(name):
 file=src/name
 def embed(m):
  f=file.parent/m[1]
  return 'url("data:font/woff2;base64,'+b64(f.read_bytes())+'")'
 text=re.sub(r'url\([\x22\x27]?([^()\x22\x27]+?\.woff2)[\x22\x27]?\)',embed,read(file))
 return re.sub(r',url\([^)]*\.(?:woff|ttf)\) format\([^)]*\)','',text)
html=read(src/'index.html')
body=html.split('<body>')[1].split('<script')[0]
styles='\n'.join(css(f) for f in re.findall(r'<link rel="stylesheet" href="([^"?]+)',html))
files=re.findall(r'<script src="([^"?]+)',html)
cube=read(src/'data.js').split('=',1)[1].strip().rstrip(';')
assert json.loads(cube)['dim']
scripts=[]
for name in files:
 if name=='data.js':continue
 text=read(src/name)
 if name.endswith('katex.min.js'):
  text='(function(module,exports,define){'+text+'\n})(); const katex=window.katex;'
 if name=='app.js':
  text=text.replace('const h0 = location.hash.slice(1)',"const h0 = settings.start || location.hash.slice(1)")
  text=text.replace("history.replaceState(null, '', '#' + h);","{try {history.replaceState(null, '', '#' + h);} catch { /* opaque host origin */ }}")
  text=text.replace("const a = document.createElement('a'); a.href = URL.createObjectURL", """if (host.downloadService?.exportVisualsContent) {
      host.downloadService.exportVisualsContent(csv,'pivot_vpa2024.csv','csv','Vendor Performance').then(ok=>{if(!ok) fallbackCsv(csv);}).catch(()=>fallbackCsv(csv)); return;
    }
    const a = document.createElement('a'); a.href = URL.createObjectURL""")
 scripts.append(text)
mount="""
async function mountVendor(element,host,settings){
 const fallbackCsv=(csv)=>{ const ta=document.createElement('textarea');ta.value=csv;
 Object.assign(ta.style,{position:'fixed',inset:'10%',width:'80%',height:'80%',zIndex:99999});element.appendChild(ta);ta.select();ta.onblur=()=>ta.remove();};
 document.documentElement.lang='vi';
 const css=document.createElement('style');
 css.textContent=STYLES;
 document.head.appendChild(css);
 element.innerHTML=MARKUP;
 element.addEventListener('click',e=>{
  const a=e.target.closest?.('a[href^="https://"]');
  if(a && host.launchUrl){e.preventDefault();host.launchUrl(a.href);}
 });
 const compressed=Uint8Array.from(atob(PAYLOAD),c=>c.charCodeAt(0));
 const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
 window.VPA_DATA=await new Response(stream).json();
 try{if(localStorage.getItem('vpa2024.theme')==='dark')document.documentElement.dataset.theme='dark';}catch{}
 await document.fonts.ready;
 APP_CODE
}
""".replace('STYLES',dump(styles)).replace('MARKUP',dump(body)).replace('PAYLOAD',dump(b64(gzip.compress(cube.encode(),compresslevel=6,mtime=0)))).replace('APP_CODE','\n;\n'.join(scripts))
with zipfile.ZipFile('shell.zip') as shell:
 meta=json.loads(shell.read('package.json'))
 guid=meta['visual']['guid']
 res=meta['resources'][0]['file']
 bundle=json.loads(shell.read(res))
js=bundle['content']['js']
assert 'class Visual {' in js
js=js.replace('class Visual {',mount+'\nclass Visual {')
bundle['content']['js']=js
with zipfile.ZipFile('VendorOLAP.pbiviz','w',zipfile.ZIP_DEFLATED) as pack:
 pack.writestr('package.json',dump(meta))
 pack.writestr(res,dump(bundle))
Path('preview.html').write_text('<!doctype html><meta charset="utf-8"><div id="visual"></div><script>'+re.sub(r'</script',r'<\\/script',js,flags=re.I)+f'\nconst visual={guid}.default.create({{element:document.getElementById("visual"),host:{{}}}});visual.update({{}});</script>',encoding='utf8')
print('visual',guid,len(js),len(styles))

