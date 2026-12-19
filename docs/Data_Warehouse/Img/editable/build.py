"""Chạy python3 build.py để tạo lại hai trình chỉnh sửa từ mã SVG."""
from pathlib import Path
import base64
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
template = (ROOT / 'editor.html.in').read_text(encoding='utf-8')
for name in ('data-pipeline', 'data-warehouse'):
    source = (ROOT / (name + '.svg')).read_text(encoding='utf-8')
    svg = ET.fromstring(source)
    for icon in ROOT.glob('*.png'):
        data = base64.b64encode(icon.read_bytes()).decode('ascii')
        source = source.replace(f'href="{icon.name}"', f'href="data:image/png;base64,{data}"')
    page = template.replace('@NAME@', name).replace('@SIZE@', f"{svg.get('width')}px {svg.get('height')}px")
    (ROOT / (name + '.html')).write_text(page.replace('@DRAWING@', source), encoding='utf-8')
