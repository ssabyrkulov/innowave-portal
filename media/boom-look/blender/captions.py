"""Подписи: python3 captions.py RENDERS OUT. Первая строка гаснет, вторая звучит сейчас."""
import sys, json
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1:3]; W, H = 1080, 1920; F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/{n}.otf', s)
INK, SUB = '#24272c', '#a3a19c'
T = {1: ('Боомское ущелье.', '71 километр дороги.'), 2: ('Слева скала.', 'Справа река.'), 3: ('По краям не встать.', 'Ставим посередине.'), 4: ('Ущелье кончается.', 'Свет идёт до озера.'), 5: ('Солнце, запас, свет.', 'Всё на одной опоре.'), 6: ('2 840 опор.', 'Ноль проводов.')}
L = {1: [('k101', 'км 101', 0, -70), ('k172', 'км 172', -40, -80)], 3: [('l', 'склон к реке', -60, -190), ('r', 'скала', -20, -190)], 4: [('lake', 'Иссык-Куль', 0, 0)],
     5: [('panel', 'солнечная панель', 60, -150), ('bat', 'аккумулятор', 190, 20), ('lamp', 'светильник', 40, 130)], 6: [('k101', 'км 101', 0, -80), ('k172', 'км 172', -40, -90)]}
fr = []
for k, (a, b) in T.items():
    im = Image.open(f'{src}/f{k}.png').convert('RGB').resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im); dark = k == 6; P = json.load(open(f'{src}/f{k}.json')); f = F('Inter-SemiBold', 80)
    d.text((W/2, 236), a, font=f, fill='#5d6470' if dark else SUB, anchor='mm'); d.text((W/2, 336), b, font=f, fill='#f4f2ee' if dark else INK, anchor='mm')
    for n, t, dx, dy in L.get(k, []):
        x, y = P[n][0]*W, (1-P[n][1])*H; g = F('Inter-Medium', 34); w = d.textlength(t, g)/2+22; qx = min(max(x+dx, w+30), W-w-30); qy = y+dy; c = '#f4f2ee' if dark else INK
        if dx or dy: d.line((x, y, qx, qy), fill=c, width=2); d.ellipse((x-6, y-6, x+6, y+6), fill=c)
        d.rounded_rectangle((qx-w, qy-31, qx+w, qy+31), 31, fill='#2b323d' if dark else '#ffffff'); d.text((qx, qy), t, font=g, fill=c, anchor='mm')
    im.save(f'{out}/look-{k}.jpg', quality=93); fr.append(im)
B = Image.new('RGB', (3*720+4*40, 2*1280+3*40), '#ffffff'); [B.paste(i.resize((720, 1280), Image.LANCZOS), (40+n % 3*760, 40+n//3*1320)) for n, i in enumerate(fr)]; B.save(f'{out}/look-board.jpg', quality=90)
