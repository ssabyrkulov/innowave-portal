"""Листы раскадровки: python3 board_sheet.py FRAMES SCRIPT.md OUT"""
import sys, re, json, os
from PIL import Image, ImageDraw, ImageFont
FR, SC, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True); F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{n}.otf', s); INK, GR, AM = '#24272c', '#6d6f72', '#c98a00'
R = [[c.strip() for c in l.strip().strip('|').split('|')] for l in open(SC) if re.match(r'\| \d+ ', l)]; NIGHT = {1, 2, 8, 10, 11, 12, 13, 14, 15}; W, H = 1120, 630
KM = {2: 'км 131', 5: 'км 131', 6: 'км 131', 7: 'км 131', 8: 'км 141', 9: 'км 141', 10: 'км 161', 11: 'км 171', 12: 'км 172'}
def wrap(d, t, f, w):
    L, c = [], ''
    for a in t.split():
        if d.textlength((c+' '+a).strip(), font=f) > w: L.append(c); c = a
        else: c = (c+' '+a).strip()
    return L+[c]
T, cells = 0., []
for n, place, voice, cam, txt in R:
    n = int(n); q = '(' in voice; dur = 2.5 if q else len(re.findall('[А-Яа-яё-]+', voice))*.4+1.; im = Image.open(f'{FR}/f{n}.png').convert('RGB').resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(im, 'RGBA'); ink = '#ffffff' if n in NIGHT else INK
    if n in KM: d.rounded_rectangle((28, 26, 158, 70), 22, fill=(255, 255, 255, 235)); d.text((93, 48), KM[n], font=F('SemiBold', 25), fill=INK, anchor='mm')
    if txt:
        f = F('Bold', 64 if n == 15 else 40); y = 120 if n == 15 else H-52
        w = d.textlength(txt, font=f)/2+26; d.rounded_rectangle((W/2-w, y-36, W/2+w, y+36), 14, fill=(18, 22, 30, 150) if n in NIGHT else (244, 242, 238, 205)) if n != 15 else None; d.text((W/2, y), txt, font=f, fill=ink, anchor='mm')
    if n == 9:
        for k, v in json.load(open(f'{FR}/f9.json')).items(): t = {'panel': 'Солнечная панель', 'bat': 'Аккумулятор', 'lamp': 'Светильник'}[k]; x, y = v[0]*W, (1-v[1])*H; f = F('SemiBold', 26); L = d.textlength(t, font=f); s = -1 if k == 'lamp' else 1; x0 = x+s*70; d.line((x, y, x0, y), fill=INK, width=2); a = (x0-L-28, x0) if s < 0 else (x0, x0+L+28); d.rounded_rectangle((a[0], y-21, a[1], y+21), 21, fill='#fff'); d.text((sum(a)/2, y), t, font=f, fill=INK, anchor='mm')
    im.save(f'{O}/scene-{n:02d}.jpg', quality=90); cells.append((n, place, voice, cam, T, dur, im)); T += dur
tm = lambda t: f'{int(t)//60}:{int(t)%60:02d}'; print('всего', tm(T))
for p, (a, b, name) in enumerate(((0, 5, 'Задача'), (5, 11, 'Решение'), (11, 15, 'Развязка'))):
    c = cells[a:b]; B = Image.new('RGB', (1800, 130+len(c)*590), '#fff'); d = ImageDraw.Draw(B); d.text((40, 32), f'{p+1}. {name}', font=F('Bold', 56), fill=INK); d.text((1760, 50), f'{tm(c[0][4])} – {tm(c[-1][4]+c[-1][5])}', font=F('SemiBold', 34), fill=GR, anchor='ra')
    for k, (n, place, voice, cam, t, dur, im) in enumerate(c):
        y = 125+k*590; B.paste(im.resize((992, 558), Image.LANCZOS), (40, y)); x = 1070; d.text((x, y+4), str(n), font=F('Bold', 60), fill=AM); d.text((x+90, y+14), place, font=F('SemiBold', 27), fill=INK); d.text((x+90, y+48), f'{tm(t)}, {dur:.0f} сек', font=F('Medium', 25), fill=GR); y += 110
        for l in wrap(d, 'Тишина' if '(' in voice else voice, F('SemiBold', 36), 690): d.text((x, y), l, font=F('SemiBold', 36), fill=INK); y += 47
        y += 22
        for l in wrap(d, cam, F('Medium', 27), 690): d.text((x, y), l, font=F('Medium', 27), fill=GR); y += 36
    B.save(f'{O}/part-{p+1}.jpg', quality=90)
w, h = 592, 333; B = Image.new('RGB', (3*(w+24)+56, 5*(h+24)+140), '#fff'); d = ImageDraw.Draw(B); d.text((40, 34), 'Боомское ущелье: раскадровка', font=F('Bold', 52), fill=INK)
for k, c in enumerate(cells): x, y = 40+k%3*(w+24), 120+k//3*(h+24); B.paste(c[6].resize((w, h), Image.LANCZOS), (x, y)); d.rounded_rectangle((x+w-56, y+12, x+w-12, y+50), 19, fill='#fff'); d.text((x+w-34, y+31), str(c[0]), font=F('Bold', 24), fill=INK, anchor='mm')
B.save(f'{O}/overview.jpg', quality=90)
