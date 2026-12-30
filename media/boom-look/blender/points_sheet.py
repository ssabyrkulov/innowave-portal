"""Карточки «макет + спутник» и общая доска: python3 points_sheet.py RENDERS PREP SAT_WIDE OUT"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from points_data import P
R, PP, SW, O = sys.argv[1:5]; F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{n}.otf', s); os.makedirs(O, exist_ok=True); INK, GR = '#24272c', '#6d6f72'; W, H = 864, 1080; cells = []
num = lambda v: f'{v:.1f}'.replace('.', ',').replace(',0', '')
for km, q in P.items():
    d = np.load(f'{PP}/{km}.npz'); i = np.interp(0, d['s'], d['hw'])*2; m = np.interp(0, d['s'], d['md'])*2
    a = f'полотно около {round(i)} м, ' + (f'разделитель около {round(m)} м' if m > .3 else 'разделителя не видно'); im = Image.open(f'{R}/{km}.png').convert('RGB'); cells.append((km, im, a, q['side']))
    z = np.load(f'{SW}/{km}.npz'); s = z['s']; o = z['o']; k = (s >= q['cam']-60) & (s < q['cam']+740); j = (o >= -200) & (o < 200); sat = Image.fromarray(z['img'][k][:, j][::-1]).resize((540, H), Image.LANCZOS)
    B = Image.new('RGB', (W+540+100, H+190), '#fff'); t = ImageDraw.Draw(B); B.paste(im, (40, 150)); B.paste(sat, (W+60, 150)); t.text((40, 28), f'км {km}', font=F('Bold', 48), fill=INK); t.text((40, 94), a+' · '+q['side'], font=F('Medium', 28), fill=GR); t.text((W+60, 40), 'То же место со спутника', font=F('SemiBold', 30), fill=INK)
    t.rectangle((W+60, H+106, W+600, H+150), fill='#24272c'); t.text((W+74, H+113), 'Esri World Imagery · 400 × 800 м вперёд', font=F('Medium', 22), fill='#fff'); B.save(f'{O}/km{km}.jpg', quality=91)
w, h = 660, 825; B = Image.new('RGB', (4*(w+30)+50, 2*(h+150)+150), '#fff'); t = ImageDraw.Draw(B); t.text((40, 30), 'Трасса через каждые 10 км, всё один к одному', font=F('Bold', 54), fill=INK)
for n, (km, im, a, b) in enumerate(cells):
    x, y = 40+n%4*(w+30), 130+n//4*(h+150); B.paste(im.resize((w, h), Image.LANCZOS), (x, y+0)); t.text((x, y+h+10), f'км {km}', font=F('Bold', 34), fill=INK); t.text((x, y+h+52), a, font=F('Medium', 25), fill=INK); t.text((x, y+h+84), b, font=F('Medium', 25), fill=GR)
B.save(f'{O}/board.jpg', quality=91)
