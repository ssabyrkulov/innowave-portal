"""Карта и таблица мест под опоры. python3 place_map.py place.npz cap.npy OUTDIR"""
import sys, numpy as np; from scipy import ndimage as ndi; from PIL import Image, ImageDraw, ImageFont; from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment
d = dict(np.load(sys.argv[1])); M = np.load(sys.argv[2]); OUT = sys.argv[3]; st = d['st']; n = len(st); dx = 25
NOMED = [(0, 900), (19850, 20480), (67650, 70700)]; nom = np.zeros(n, bool)
for a, b in NOMED: nom |= (st >= a) & (st < b)
def cls(s):   # 2 свободно, 1 с работами, 0 нельзя без особого решения
    sl, r, w, b = [d[s+k] for k in ('slope', 'rail', 'wat', 'bld')]; g = np.full(n, 2)
    g[(sl > .15) | (sl < -.15) | (r < 10) | (w < 12) | (b < 6)] = 1; g[(sl > .35) | (sl < -.33) | (r < 7) | (w < 7) | (b < 4)] = 0; g[d['bridge']] = 0
    return np.clip(ndi.median_filter(g, 9), 0, 2)
L, R = cls('L'), cls('R')
# схема: A обе стороны свободны; B одна свободна; C обе или одна с работами; D нет места; E село и город
sch = np.where((L == 2) & (R == 2), 0, np.where((L == 2) | (R == 2), 1, np.where((L == 1) | (R == 1), 2, 3))); sch[nom] = 4
def merge():
    while True:
        lab = np.r_[0, np.cumsum(np.diff(sch) != 0)]; done = True
        for k in range(lab.max()+1):
            q = np.where(lab == k)[0]
            if len(q) < 8 and sch[q[0]] != 4:
                nb = [sch[i] for i in (q[0]-1, q[-1]+1) if 0 <= i < n and sch[i] != 4]
                if not nb: continue
                if sch[q[0]] > max(nb) and len(q) >= 4: continue   # трудный кусок от 100 м не прячем
                v = max(nb) if max(nb) != sch[q[0]] else min(nb)
                if v == sch[q[0]]: continue
                sch[q] = v; done = False; break
        if done: return lab
lab = merge()
NM = ['Обе стороны свободны', 'Свободна одна сторона', 'Только с работами (подпорная стенка, сваи, ограждение)', 'Сбоку места нет: особое решение', 'Село или город, разделителя нет']
CO = ['#2e9e5b', '#8cc152', '#f0ad2e', '#d6402b', '#5b7fb5']
med = ndi.median_filter(np.interp(st, M[:, 0], M[:, 4]), 21)
def why(s, q):
    o = []; sl, r, w, b = [d[s+k][q] for k in ('slope', 'rail', 'wat', 'bld')]
    if (sl > .15).mean() > .3: o.append('склон вверх')
    if (sl < -.15).mean() > .3: o.append('обрыв вниз')
    if (r < 10).mean() > .15: o.append(f'рельсы от {max(r.min(), 3):.0f} м')
    if (w < 12).mean() > .15: o.append('река вплотную')
    if (b < 6).mean() > .15: o.append('дома')
    return ', '.join(o) or 'свободно'
def km(s): s = int(round(s)); return f'{101+s//1000}+{s%1000:03d}'
def mtxt(a, q):
    if nom[q].mean() > .5: return 'не видно' if a < 1000 else 'нет'
    k = 101+a/1000
    if k < 105: return 'не больше 3,5 (снимок нечёткий)'
    if 114 <= k < 145: return 'около 1,5–2,5 (снимок нечёткий)'
    u, v = [f'{np.percentile(med[q], p):.1f}'.replace('.', ',') for p in (15, 85)]; return 'около '+u if u == v else u+'–'+v
rows = []
for k in range(lab.max()+1):
    q = np.where(lab == k)[0]; a, b = st[q[0]], min(st[q[-1]]+dx, 70700); l2, r2 = (L[q] == 2).mean(), (R[q] == 2).mean(); l1, r1 = (L[q] >= 1).mean(), (R[q] >= 1).mean(); t = sch[q[0]]
    side = {0: 'слева и справа', 1: 'слева' if l2 > r2+.15 else 'справа' if r2 > l2+.15 else 'сторона меняется', 2: 'слева' if l1+.3*l2 > r1+.3*r2+.1 else 'справа' if r1+.3*r2 > l1+.3*l2+.1 else 'выбрать на месте', 3: 'нет', 4: 'за бордюром, с двух сторон'}[t]
    rows.append((km(a), km(b), (b-a)/1000, NM[t], side, mtxt((a+b)/2, q), float(np.median(2*d['h'][q])), why('L', q), why('R', q), 'да' if (d['R'][q] < 600).mean() > .15 else '', t))
T = [sum(r[2] for r in rows if r[-1] == k) for k in range(5)]
for k in range(5): print(NM[k], round(T[k], 1), 'км')
print('участков', len(rows)); [print(r[:10]) for r in rows]
np.savez(OUT+'/../../gorge/schema.npz', st=st, sch=sch, L=L, R=R)
# ---- картинка
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans'; f = lambda z, b=0: ImageFont.truetype(B+('-Bold' if b else '')+'.ttf', z); W_, H_ = 2400, 1500; im = Image.new('RGB', (W_, H_), 'white'); g = ImageDraw.Draw(im)
g.text((60, 36), 'Где можно ставить опоры: Боом, км 101–172', fill='#1b1f24', font=f(44, 1)); g.text((60, 96), 'Разделитель везде уже 4–5 м, по нормам центр не проходит. Поэтому смотрим края дороги, через каждые 25 м.', fill='#555', font=f(25))
C3 = ['#d6402b', '#f0ad2e', '#2e9e5b']
for r in range(3):
    a0 = r*24000; y = 180+r*350; X = lambda s: 250+(s-a0)/24000*2090
    for t_, yy in (('Слева', y+34), ('Центр, м', y+96), ('Справа', y+158), ('Итог', y+226)): g.text((60, yy), t_, fill='#1b1f24', font=f(23, 1))
    for i in np.where((st >= a0) & (st < a0+24000))[0]:
        x0, x1 = X(st[i]), X(st[i]+dx)+.6; g.rectangle((x0, y+28, x1, y+66), fill=C3[L[i]]); g.rectangle((x0, y+152, x1, y+190), fill=C3[R[i]]); g.rectangle((x0, y+212, x1, y+262), fill=CO[sch[i]]); g.rectangle((x0, y+90, x1, y+128), fill='#c9d3e2' if nom[i] else '#e9ebee')
    for a_, b_, t_ in ((0, 900, ''), (900, 4000, 'до 3,5'), (4000, 13000, '2,8–3,1'), (13000, 19850, '≈1,5–2,5'), (19850, 20480, ''), (20480, 44000, '≈1,5–2,5'), (44000, 55000, '2,5–2,6'), (55000, 58000, '1,6–2,6'), (58000, 62000, '2,7–2,8'), (62000, 67650, '1,5–3,5'), (67650, 70700, 'нет')):
        a1, b1 = max(a_, a0), min(b_, a0+24000)
        if b1-a1 > 1200: g.text(((X(a1)+X(b1))/2, y+109), t_, fill='#1b1f24', font=f(21), anchor='mm')
        if a0 < a_ < a0+24000: g.line((X(a_), y+90, X(a_), y+128), fill='white', width=3)
    for k in range(25):
        if a0+k*1000 <= 71000: g.line((X(a0+k*1000), y+262, X(a0+k*1000), y+270), fill='#888', width=2); (k % 2 == 0) and g.text((X(a0+k*1000), y+274), str(101+r*24+k), fill='#555', font=f(19), anchor='ma')
y = 1242
for k in range(5): x = 60+(k % 3)*770; yy = y+(k//3)*44; g.rectangle((x, yy, x+30, yy+30), fill=CO[k]); g.text((x+42, yy+1), ['Свободны обе стороны', 'Свободна одна сторона', 'Только с работами', 'Сбоку места нет', 'Село, город: разделителя нет'][k]+f': {T[k]:.1f} км'.replace('.', ','), fill='#1b1f24', font=f(23))
g.text((60, 1348), '«Центр» это ширина разделительной полосы. Слева и справа: зелёный свободно, жёлтый с работами, красный нельзя. Сторона по ходу в Балыкчы.', fill='#555', font=f(21))
g.text((60, 1382), 'Предварительно, по спутнику. Ширина ±0,5 м, на км 114–144 до ±1 м. Рельсы и река ± несколько метров. Склоны по высотам через ~30 м.', fill='#555', font=f(21)); g.text((60, 1416), 'Для проекта нужны топосъёмка и геология. Данные: Esri World Imagery, SRTM/USGS, Mapzen, OpenStreetMap.', fill='#555', font=f(21)); im.save(OUT+'/karta-opor.png')
# ---- таблица
wb = Workbook(); ws = wb.active; ws.title = 'Участки'; hd = ['От, км', 'До, км', 'Длина, км', 'Что с местом', 'Где ставить', 'Разделитель, м', 'Асфальт, м', 'Слева', 'Справа', 'Кривые R<600']; ws.append(hd)
for r in rows: ws.append([r[0], r[1], round(r[2], 3)]+list(r[3:6])+[round(r[6], 1)]+list(r[7:10])); ws.cell(ws.max_row, 4).fill = PatternFill('solid', fgColor=CO[r[-1]].lstrip('#')); ws.cell(ws.max_row, 4).font = Font(color='FFFFFF' if r[-1] != 2 else '000000')
e = ws.max_row; ws.append(['Итого', '', f'=SUM(C2:C{e})']); ws.freeze_panes = 'A2'; ws.auto_filter.ref = f'A1:J{e}'
for c, w in zip('ABCDEFGHIJ', (11, 11, 11, 44, 27, 30, 12, 32, 32, 14)): ws.column_dimensions[c].width = w
w2 = wb.create_sheet('Итог'); w2.append(['Что с местом', 'Длина, км', 'Доля'])
for k in range(5): w2.append([NM[k], f"=SUMIF(Участки!D2:D{e},A{k+2},Участки!C2:C{e})", f'=B{k+2}/B$7'])
w2.append(['Всего', '=SUM(B2:B6)', '=B7/B$7']); w3 = wb.create_sheet('Нормы'); w3.append(['Документ, пункт', 'Что сказано', 'Как у нас', 'Статус документа для КР'])
for r in (('СНиП 2.05.02-85, п. 2.7', 'Опоры, как правило, за бровкой земляного полотна. На разделительной полосе только при ширине от 5 м и с ограждением.', 'Разделитель до ~3 м: центр не проходит', 'Базовый СНиП. В КР действует СНиП КР 32-01:2004, его пункт нужно сверить'),
          ('ПУЭ, п. 6.3.9', 'По центру можно при разделительной полосе от 4 м.', 'Не проходит', 'Действующую в КР редакцию сверить'), ('ПУЭ, п. 6.3.8', 'До цоколя опоры от бортового камня не менее 1 м, без камня не менее 1,75 м от кромки проезжей части.', 'Сбоку выполнимо', 'то же'),
          ('ПУЭ, п. 6.3.12', 'На мостах опоры в створе ограждений, на фланцах к несущим элементам.', 'Мосты у км 102, 114, 128', 'то же'), ('ГОСТ Р 52766-2007, п. 4.6.1.10', 'За бровкой не менее 0,5 м. На насыпи до 3 м присыпная берма, выше сваи. В стеснённых местах можно на обочине или разделителе, но с травмобезопасными опорами.', 'Путь для тесных участков', 'Российский, в КР как ориентир'),
          ('СНиП 2.05.02-85, п. 9.3', 'Опоры ближе 4 м от кромки проезжей части ограждают. Ограждение нужно и там, где рядом рельсы, река или ущелье (до 25 м при 4 000 прив. авт./сут и больше).', 'Ограждение нужно почти везде в тесной части', 'как п. 2.7'), ('ГОСТ Р 52289-2019, п. 8.1.3', 'Опора освещения считается массивным препятствием: учитывают рабочую ширину ограждения.', 'Опора вплотную за ограждением не годится без расчёта', 'Российский, ориентир')): w3.append(r)
w4 = wb.create_sheet('Точность')
for r in (('Что', 'Как получено', 'Точность'), ('Разделитель и полосы', 'спутниковый снимок, усреднение вдоль дороги по 50–110 м', '±0,5 м; км 101–105 и 114–144 до ±1 м'), ('Рельсы, река', 'снимок', 'несколько метров'), ('Склоны', 'высоты примерно через 30 м', 'только общая картина, уступов не видно'), ('Дома', 'крыши на снимке', 'часть могла быть пропущена'), ('Не проверено', 'грунты, кабели, связь, полоса отвода, земли железной дороги', 'нужны изыскания'), ('Свободно', 'склон до 15 %, рельсы от 10 м, река от 12 м, дома от 6 м от кромки асфальта', 'пороги выбраны нами для предварительного отбора, это не норма'), ('С работами', 'склон вверх до 35 %, вниз до 33 %, рельсы 7–10 м, река 7–12 м, дома 4–6 м', 'то же')): w4.append(r)
for w in (w2, w3, w4):
    for c, z in zip('ABCD', (48, 70, 46, 46)): w.column_dimensions[c].width = z
for c in ('B', 'C'): w2.column_dimensions[c].width = 14
for w in wb:
    for c in w[1]: c.font = Font(bold=True); c.fill = PatternFill('solid', fgColor='DDE3EA')
    for r in w.iter_rows():
        for c in r: c.alignment = Alignment(wrap_text=True, vertical='top')
for k in range(2, 8): w2[f'B{k}'].number_format = '0.0'; w2[f'C{k}'].number_format = '0%'
wb.save(OUT+'/opory-po-uchastkam.xlsx')
