"""Раскадровка по SCRIPT-v4: python3 sheet4.py OLD_FRAMES NEW_FRAMES OUT"""
import sys, json, os, re
from PIL import Image, ImageDraw, ImageFont
OLD, NEW, O = sys.argv[1:4]; os.makedirs(O, exist_ok=True); W, H = 1120, 630; INK, GR, AM = '#24272c', '#6d6f72', '#c98a00'; F = lambda n, s: ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{n}.otf', s)
V = {l.split('|')[1].strip(): l.split('|')[3].strip() for l in open(os.path.dirname(os.path.abspath(__file__))+'/SCRIPT-v4-5min.md') if re.match(r'\| \d+[абв]? ', l)}
def cut(k, a, b=None): return ' '.join(re.split(r'(?<=[.?!])\s+', V[k])[a:b])
# номер, файл, тема, голос, км, крупно, мелко, ночь, что происходит
R = [('1а', 'o1', 'С чего начинаем', cut('1', 0, 1), '', '1 час Солнца', '≈ 1 год всего человечества', 1, 'Ночь наползает на Кыргызстан, камера падает к точке'), ('1б', 'o2', 'Ночь в ущелье', cut('1', 1), 'км 131', 'Боомское ущелье', 'сейчас, ночью', 1, 'Одна машина в темноте'),
 ('2', 'n1', 'Почему Боом', V['2'], '', '71 км', 'ворота на Иссык-Куль', 0, 'Камера летит вдоль линии к озеру'), ('3', 'o4', 'Почему не провода', V['3'], '', '36 подстанций', '7,6 млн сомов в год за электричество', 0, 'Будки встают вдоль трассы и исчезают'),
 ('4а', 'n2', 'Что мы предлагаем', cut('4', 0, 4), '', '', '', 0, 'Опора раскрывается на части, камера обходит вокруг'), ('4б', 'n3', 'Светильник крупно', cut('4', 4), '', '36 000 люмен', 'с одного светильника', 0, 'Светодиоды загораются рядами'),
 ('5', 'n4', 'Где ставить', V['5'], 'км 131', '2 840 опор вместо 5 680', 'минус 100 млн сомов', 0, 'Красные опоры по краям съезжаются в центр'), ('6а', 'n5', 'Трудно: дорога сжата', V['6а'], 'км 131', 'Опора в ограждении', 'середина шириной около метра', 0, 'Камера опускается к основанию, опора входит в барьер'),
 ('6б', 'n6', 'Трудно: середины нет', V['6б'], 'км 171', 'Через одну', 'узкая дорога, две полосы', 1, 'Опоры загораются по очереди: слева, справа'), ('6в', 'n7', 'Трудно: сход камней', V['6в'], 'км 136, схема', 'Опору сдвигаем', 'здесь её снесёт', 1, 'Камни скатываются, соседние опоры смыкают свет'),
 ('7', 'n8', 'Почему 12 метров', V['7'], '', '', '', 0, 'Опора растёт: пятно света шире, но ветер сильнее'), ('8', 'n9', 'Не будет ли чёрных пятен', V['8'], 'км 161', 'Норма 10 люкс', 'на полной мощности до 39', 1, 'Лучи раскрываются веером и встречаются посередине'),
 ('9', 'n10', 'Выдержит ли ветер', V['9'], '', '', '', 0, 'Ветер давит на панель, сила уходит в фундамент'), ('10', 'o8', 'Хватит ли зимой', V['10'], 'км 141', '', '', 1, 'Темнеет, шкала заряда садится и снова растёт'),
 ('11', 'n11', 'Чем лучше других', V['11'], '', '', '', 0, 'Строки сравнения зажигаются по одной'), ('12', 'n12', 'Как строим', V['12'], '', 'По 5–7 км', 'вся дорога за 18–22 месяца', 1, 'Участки загораются один за другим'),
 ('13', 'o12', 'Тишина', '', 'км 172', '', '', 1, 'Всё гаснет. Две секунды тишины у озера'), ('14а', 'n13', 'Первый вечер', cut('14', 0, 3), 'км 161', '', '', 1, 'Семья едет на озеро, опоры проплывают за стеклом'), ('14б', 'o13', 'Волна света', cut('14', 3, 5), '', '71 километр света', 'и ни одного провода', 1, 'Свет бежит от озера в ущелье'),
 ('14в', 'n14', 'Гордость', cut('14', 5), '', 'Новая линия на карте страны', '', 1, 'Взлёт: вся страна ночью, горит одна новая линия'), ('15', 'o14', 'Решение', V['15'], '', 'Осталось ваше решение', 'первый участок: 5–7 км', 1, 'Линия горит, логотип')]
def pill(d, x, y, t, f, fill='#fff', ink=INK, anc='mm'):
    w = d.textlength(t, font=f)/2+18; x = min(max(x, w+14), W-w-14); h = f.size*.82; d.rounded_rectangle((x-w, y-h, x+w, y+h), h, fill=fill); d.text((x, y), t, font=f, fill=ink, anchor='mm'); return x, w
def extra(n, d, P):
    f = F('SemiBold', 25); px = lambda k: (P[k][0]*W, (1-P[k][1])*H)
    def call(k, t, dx, dy=0): x, y = px(k); X, Y = x+dx, y+dy; d.line((x, y, X, Y), fill=INK, width=2); d.ellipse((x-5, y-5, x+5, y+5), fill=AM); w = d.textlength(t, font=f)/2+18; pill(d, X+(w if dx > 0 else -w), Y, t, f)
    if n == '4а': call('panel', 'Две панели по 500 Вт', 80); call('bat', 'Два аккумулятора по 2 400 Вт·ч', 80); call('lamp', 'Два светильника по 200 Вт', -40, 70)
    if n == '4б': x, y = px('led'); d.line((x, y, x, 84), fill=INK, width=2); d.ellipse((x-6, y-6, x+6, y+6), fill=AM); pill(d, x, 84, '480 светодиодов, 100 000 часов', f)
    if n == '6а': pill(d, *px('l'), 'скала', f); pill(d, W-150, 330, 'рельсы и река', f)
    if n == '7':
        for h, t in ((8, 'слепит, свет пятнами'), (12, 'то, что нужно'), (15, 'сильнее ветер, тяжелее')): x, y = px(f't{h}'); pill(d, x, y-14, f'{h} м', F('Bold', 34), AM if h == 12 else '#fff', '#fff' if h == 12 else INK); x, y = px(f'b{h}'); pill(d, x, y+48, t, F('SemiBold', 23))
    if n == '8': (x0, y0), (x1, y1) = px('a'), px('b'); y = max(y0, y1)+24; d.line((x0, y, x1, y), fill='#ffb932', width=3); [d.line((x, y-9, x, y+9), fill='#ffb932', width=3) for x in (x0, x1)]; pill(d, (x0+x1)/2, y, '25 м на опору', f, '#ffb932')
    if n == '9': call('wind', 'ветер ≈ 130 км/ч', -30, 60); call('st', 'сталь Ø325 мм, 6 мм', -120); call('anc', 'анкеры по 1 метру', -130); call('base', 'фундамент 6,5 м³', 130)
    if n == '10':
        d.rounded_rectangle((40, 392, 620, 596), 22, fill=(18, 22, 30, 205)); d.text((66, 408), 'Декабрьская ночь: 14,5 часа', font=F('Bold', 32), fill='#fff')
        for i, (t, v, c) in enumerate((('собирает за день', 765, '#ffb932'), ('тратит за ночь', 744, '#9fb0c6'))): y = 466+i*40; d.text((66, y), t, font=F('Medium', 23), fill='#dfe3ea'); d.rounded_rectangle((280, y+3, 280+v*.27, y+25), 6, fill=c); d.text((294+v*.27, y), f'{v} Вт·ч', font=F('SemiBold', 23), fill='#fff')
        d.text((66, 550), 'полный аккумулятор: около 3 ночей без солнца', font=F('Medium', 23), fill='#ffb932')
    if n == '11':
        for k, (t, a, b, c) in dict(a=('Сеть', '36 подстанций', '7,6 млн сомов в год', 0), b=('Обычный солнечный', '6 000 люмен', 'нужно не меньше 9 236', 0), c=('Наша система', '36 000 люмен', '0 подстанций, 0 сомов в год', 1)).items():
            x = dict(a=220, b=W/2, c=W-220)[k]; d.rounded_rectangle((x-160, 478, x+160, 606), 18, fill=AM if c else '#fff'); [d.text((x, y), s, font=F(w, z), fill='#fff' if c else INK, anchor='mm') for y, s, w, z in ((506, t, 'Bold', 27), (542, a, 'SemiBold', 23), (576, b, 'Medium', 20))]
    if n == '12': [pill(d, px(k)[0]+dx, px(k)[1]+dy, t, F('SemiBold', 22), c, i) for k, t, dx, dy, c, i in (('s1', 'участок 1: горит', 40, -44, '#ffb932', INK), ('s2', '2', -40, 12, '#59616f', '#fff'), ('s3', '3', -40, 12, '#59616f', '#fff'))]
    if n == '14в': [d.text((px(k)[0], px(k)[1]-26), k, font=F('Medium', 22), fill='#c9d0db', anchor='mm') for k in ('Бишкек', 'Ош', 'Каракол')]; x, y = px('boom'); pill(d, x, y-62, 'Боом', f, '#ffb932')
C, T = [], 0.
for n, fl, th, vo, km, big, small, nt, act in R:
    src = (OLD if fl[0] == 'o' else NEW)+f'/f{fl[1:]}'; im = Image.open(src+'.png').convert('RGB').resize((W, H), Image.LANCZOS).convert('RGBA'); L = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(L)
    if km: pill(d, W, 46, km, F('SemiBold', 24))
    if big: tw = max(d.textlength(big, font=F('Bold', 50)), d.textlength(small, font=F('Medium', 25))); y = 494 if small else 524; d.rounded_rectangle((36, y-14, 36+tw+60, 606), 16, fill=(18, 22, 30, 165) if nt else (244, 242, 238, 215)); d.rectangle((52, y, 57, 592), fill='#ffb020'); k = '#fff' if nt else INK; d.text((74, y-4), big, font=F('Bold', 50), fill=k); d.text((76, y+62), small, font=F('Medium', 25), fill=k)
    extra(n, d, json.load(open(src+'.json'))); im = Image.alpha_composite(im, L).convert('RGB'); im.save(f'{O}/scene-{n}.jpg', quality=90); du = len(vo.split())/2.35+1.8 if vo else 2.5; C.append((n, th, vo, act, T, du, im)); T += du
tm = lambda t: f'{int(t)//60}:{int(t)%60:02d}'; print('кадров', len(C), 'всего', tm(T))
def wrap(d, t, f, w):
    L, c = [], ''
    for a in t.split():
        if d.textlength((c+' '+a).strip(), font=f) > w: L.append(c); c = a
        else: c = (c+' '+a).strip()
    return L+[c]
for p, (a, b, nm) in enumerate(((0, 6, 'Задача и наша модель'), (6, 11, 'Где ставить и почему 12 метров'), (11, 16, 'Доказательства'), (16, 21, 'Развязка'))):
    c = C[a:b]; B = Image.new('RGB', (1800, 130+len(c)*590), '#fff'); d = ImageDraw.Draw(B); d.text((40, 32), f'{p+1}. {nm}', font=F('Bold', 56), fill=INK); d.text((1760, 50), f'{tm(c[0][4])} – {tm(c[-1][4]+c[-1][5])}', font=F('SemiBold', 34), fill=GR, anchor='ra')
    for k, (n, th, vo, act, t, du, im) in enumerate(c):
        y = 125+k*590; B.paste(im.resize((992, 558), Image.LANCZOS), (40, y)); x = 1070; d.text((x, y), n, font=F('Bold', 54), fill=AM); d.text((x+110, y+4), th, font=F('SemiBold', 29), fill=INK); d.text((x+110, y+42), f'{tm(t)}, {du:.0f} сек', font=F('Medium', 24), fill=GR); y += 96; z = 32 if len(vo) < 260 else 27
        for l in wrap(d, vo or 'Тишина', F('SemiBold', z), 690): d.text((x, y), l, font=F('SemiBold', z), fill=INK); y += int(z*1.3)
        y += 16
        for l in wrap(d, act, F('Medium', 25), 690): d.text((x, y), l, font=F('Medium', 25), fill=GR); y += 33
        if y > 125+(k+1)*590: print('не влез', n)
    B.save(f'{O}/part-{p+1}.jpg', quality=88)
w, h = 592, 333; B = Image.new('RGB', (3*(w+24)+56, 7*(h+24)+140), '#fff'); d = ImageDraw.Draw(B); d.text((40, 34), 'Боомское ущелье: раскадровка длинной версии', font=F('Bold', 52), fill=INK)
for k, c in enumerate(C): x, y = 40+k%3*(w+24), 120+k//3*(h+24); B.paste(c[6].resize((w, h), Image.LANCZOS), (x, y)); d.rounded_rectangle((x+10, y+10, x+70, y+46), 18, fill='#fff'); d.text((x+40, y+28), c[0], font=F('Bold', 22), fill=INK, anchor='mm')
B.save(f'{O}/overview.jpg', quality=88)
