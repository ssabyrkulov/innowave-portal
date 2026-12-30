"""Подписи поверх рендеров и общий лист раскадровки: python compose.py CONFIG.py RENDERS OUT
CONFIG: NAME, T {кадр: строки}, V {кадр: голос}, DARK {кадры}, notes(k, d, P, label, callout)"""
import sys, json, runpy
from PIL import Image, ImageDraw, ImageFont
cfg = runpy.run_path(sys.argv[1]); src, out = sys.argv[2:4]; W, H = 1080, 1920
T, V, DARK = cfg['T'], cfg['V'], cfg['DARK']
F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/{n}.otf', s)
INK, SUB, AMB = '#24272c', '#6d6f72', '#f7b500'
def title(d, lines, dark):
    f = F('Inter-Bold', 78); y = 250
    for l in lines:
        x = 84; hi = False
        for i, part in enumerate(l.split('*')):
            if part:
                x += 12 if i else 0
                w = d.textlength(part, f)
                if i % 2: d.rounded_rectangle((x-14, y-2, x+w+14, y+98), 16, fill=AMB)
                d.text((x, y), part, font=f, fill=INK if (i % 2 or not dark) else '#f2f1ee')
                x += w
        y += 112
def label(d, xy, big, small=None, anchor='mm'):
    x, y = xy; d.text((x, y), big, font=F('Inter-Bold', 46), fill=INK, anchor=anchor)
    if small: d.text((x, y+50), small, font=F('Inter-Medium', 34), fill=SUB, anchor=anchor)
def callout(d, p, q, text):
    d.line((p, q), fill=INK, width=3); d.ellipse((p[0]-7, p[1]-7, p[0]+7, p[1]+7), fill=INK); f = F('Inter-SemiBold', 36)
    w = d.textlength(text, f); d.rounded_rectangle((q[0]-w/2-20, q[1]-32, q[0]+w/2+20, q[1]+32), 14, fill='#ffffff'); d.text(q, text, font=f, fill=INK, anchor='mm')
fr = {}
for k in T:
    im = Image.open(f'{src}/f{k}.png').convert('RGBA').resize((W, H), Image.LANCZOS); a, b = (0xf1, 0xef, 0xea), (0xdc, 0xda, 0xd4)
    g = Image.new('RGBA', (1, H)); [g.putpixel((0, y), tuple(int(a[i]+(b[i]-a[i])*y/H) for i in range(3))+(255,)) for y in range(H)]
    c = Image.alpha_composite(g.resize((W, H)), im); d = ImageDraw.Draw(c)
    P = {n: (x*W, (1-y)*H) for n, (x, y) in json.load(open(f'{src}/f{k}.json')).items()}
    title(d, T[k], k in DARK); cfg['notes'](k, d, P, label, callout)
    fr[k] = c.convert('RGB'); fr[k].save(f'{out}/frame-{k}.png')
cols = 4 if len(T) > 6 else 3; w, h = 540, 960; m = 60; rows = -(-len(T)//cols); B = Image.new('RGB', (m+cols*(w+m), 150+rows*(h+290)), '#ffffff'); d = ImageDraw.Draw(B)
d.text((m, 50), cfg['NAME'], font=F('Inter-Bold', 48), fill=INK)
for k, im in fr.items():
    x = m+(k-1)%cols*(w+m); y = 150+(k-1)//cols*(h+290); B.paste(im.resize((w, h), Image.LANCZOS), (x, y)); f = F('Inter-Medium', 27)
    d.text((x, y+h+22), f'Кадр {k}. Голос:', font=F('Inter-Bold', 27), fill='#a87400'); ln = ''; yy = y+h+60
    for wd in V[k].split()+[None]:
        if wd is None or d.textlength(ln+' '+wd, f) > w: d.text((x, yy), ln, font=f, fill=INK); yy += 37; ln = wd or ''
        else: ln = (ln+' '+wd).strip()
B.save(f'{out}/storyboard.jpg', quality=92)
