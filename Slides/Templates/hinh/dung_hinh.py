"""Dựng lại họa tiết nền của trang bìa và trang chương (nen-1..5.tex).
Các hình trang-NNN.tex viết tay bằng bộ lệnh trong bo-ve.tex, sửa thẳng trong từng tệp.
"""
from pathlib import Path
import pymupdf as pdf

DIR=Path(__file__).resolve().parent
INK={'1C0770':'27517C','1D0771':'27517C','1D4ED8':'27517C','4338CA':'27517C','0F766E':'0D2E52','B77942':'CC4702','2563EB':'27517C','F4F8FF':'FFFFFF','2A168F':'0D2E52','E8EEFF':'BDDBF4','FFD270':'FBE292'}
def code(rgb):
    s=bytes(round(v*255) for v in rgb).hex().upper()
    return INK.get(s,s)
def rgb(c):
    return ' '.join(f'{x/255:.4f}' for x in bytes.fromhex(code(c)))

def xy(p):
    return f'{p.x:.2f} {p.y:.2f}'
def path(r):
    # Vẽ lại đường thẳng, đa giác và đường cong Bézier.
    a=[]
    if r['fill'] is not None:a.append(rgb(r['fill'])+' rg')
    if r['color'] is not None:
        a.append(f"{rgb(r['color'])} RG {r['width']:.2f} w {r['dashes'] or '[] 0'} d")
    cur=None
    for k,*pts in r['items']:
        if k=='re':
            box,orient=pts
            a.append(f'{box.x0:.2f} {box.y0 if orient==1 else box.y1:.2f} {box.width:.2f} {box.height*orient:.2f} re')
            cur=None
        elif k=='qu':
            q=pts[0]
            a.append(f'{xy(q.ul)} m {xy(q.ur)} l {xy(q.lr)} l {xy(q.ll)} l h')
            cur=None
        else:
            if cur!=pts[0]:a.append(xy(pts[0])+' m')
            a.append(' '.join(map(xy,pts[1:]))+' '+k);cur=pts[-1]
    if r['closePath']:a.append('h')
    a.append({'s':'S','f':'f','fs':'B'}[r['type']]+('*' if r['even_odd'] and r['type']!='s' else ''))
    return ' '.join(a)

# Họa tiết nền lấy từ bản mẫu vector cục bộ.
def backgrounds():
    guide=pdf.open(DIR.parent/'guide-backgrounds.pdf')
    for n,page in enumerate(guide,1):
        lines=[r'\begingroup\setlength{\unitlength}{1bp}\begin{picture}(841.68,594.72)%',
               r'\put(0,0){\special{pdf:content q 1 0 0 -1 0 594.72 cm 0 0 841.68 594.72 re W n']
        lines.extend(path(r) for r in page.get_drawings() if n!=1 or r["rect"].y1>135)
        lines.extend(['Q}}%',r'\end{picture}\endgroup%'])
        (DIR/f'nen-{n}.tex').write_text('\n'.join(lines),encoding='utf8')
if __name__=='__main__':backgrounds()

