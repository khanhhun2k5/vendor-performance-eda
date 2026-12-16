from pathlib import Path
import urllib.request
for w in ['Regular','Bold','Medium','SemiBold']:
 name='BeVietnamPro-'+w+'.ttf'
 f=Path('fonts')/name
 f.parent.mkdir(exist_ok=True)
 urllib.request.urlretrieve('https://raw.githubusercontent.com/google/fonts/main/ofl/bevietnampro/'+name,f)
 assert f.read_bytes()[:4]==b'\x00\x01\x00\x00'
