"""Сравнения «было / стало»: python3 compare.py SCRATCH OUT"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
S, O = sys.argv[1:3]; F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/{n}.otf', s); W, H = 900, 1100
def sheet(items, name):
    B = Image.new('RGB', (len(items)*(W+40)+40, H+190), '#fff'); d = ImageDraw.Draw(B)
    for k, (im, a, b) in enumerate(items):
        x = 40+k*(W+40); B.paste(im, (x, 150)); d.text((x, 30), a, font=F('Inter-Bold', 44), fill='#24272c'); d.text((x, 90), b, font=F('Inter-Medium', 30), fill='#6d6f72')
    B.save(f'{O}/{name}.jpg', quality=92)
def crop(p, top): i = Image.open(p).convert('RGB').resize((W, 1600), Image.LANCZOS); return i.crop((0, top, W, top+H))
sheet([(crop(f'{S}/h1/0165.png', 380), 'Сейчас', 'горы вытянуты в 1,35 раза'), (crop(f'{S}/h2/0165.png', 380), 'Один к одному', 'настоящая высота')], 'compare-height-gorge')
sheet([(crop(f'{S}/ex1.35/0000.png', 380), 'Сейчас', 'горы вытянуты в 1,35 раза'), (crop(f'{S}/ex1.0/0000.png', 380), 'Один к одному', 'настоящая высота')], 'compare-height-model')
u = np.load(f'{S}/unroll.npz'); s = u['s']; i = u['img'][(s > 740) & (s < 1140)][::-1, 120:480]; sat = Image.fromarray(i).resize((W, 1000), Image.LANCZOS).resize((W, H)); d = ImageDraw.Draw(sat); d.text((20, H-44), 'Снимок: Esri World Imagery', font=F('Inter-Medium', 26), fill='#fff')
sheet([(crop(f'{S}/h3/0165.png', 380), 'Сейчас', 'дорога и река примерные'), (crop(f'{S}/h2/0165.png', 380), 'Как в реальности', 'по спутниковому снимку, км 128'), (sat, 'Спутник', 'то же место сверху, выпрямлено вдоль дороги')], 'compare-road')
