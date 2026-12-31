"""Черновик длинной версии без голоса: python3 cut4.py SMOOTH_DIR NEW_FRAMES MUSIC OUT.mp4 | лист: ... OUT.jpg 1,2,3 (секунды)"""
import sys, os, re, json, math, subprocess, bisect
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
SM, NF, MUS, OUT = sys.argv[1:5]; FPS, W, H, XF = 24, 1280, 720, .4; INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'; K = W/1120
fnt = lambda n, s, c={}: c.setdefault((n, s), ImageFont.truetype(INTER % n, s)); ss = lambda x: (lambda q: q*q*(3-2*q))(min(max(x, 0.), 1.)); AM = (255, 176, 32); INK = (30, 33, 38)
V = {l.split('|')[1].strip(): l.split('|')[3].strip() for l in open(os.path.dirname(os.path.abspath(__file__))+'/SCRIPT-v4-5min.md') if re.match(r'\| \d+[абв]? ', l)}
def sen(k, a=0, b=None): return re.split(r'(?<=[.?!])\s+', V[k])[a:b]
num = lambda x: f'{int(round(x)):,}'.replace(',', '\u202f'); run = lambda a, b, t0, d, s: (lambda t: num(a+(b-a)*ss((t-t0)/d))+s)
# сцена, источник, секунды источника (от-до), длина, ночь, км, фразы, титры [(с, по, крупно, мелко)]
X = [('1а', 'A', 0, 7.9, 9, 1, '', sen('1', 0, 1), [(.8, 8.6, '1 час Солнца', '≈ 1 год всего человечества')]), ('1б', 'B', 7.5, 11.1, 4.5, 1, 'км 131', sen('1', 1), [(.6, 4.1, 'Боомское ущелье', 'сейчас, ночью')]),
 ('2', 'gate', 0, 12.3, 12.3, 0, '', V['2'] and sen('2'), [(3, 11.8, run(0, 71, 3, 4.5, ' км'), 'ворота на Иссык-Куль')]), ('3', 'C', 14.4, 24.3, 14, 0, '', sen('3'), [(2.6, 7.4, lambda t: num(min(36, max(1, (t-3)*12)))+' подстанций', 'если тянуть сеть'), (7.6, 11.6, '7,6 млн сомов', 'за электричество, каждый год')]),
 ('4а', 'F', 46.8, 53.9, 11, 0, '', sen('4', 0, 4), []), ('4б', 'head', 0, 15.3, 15.3, 0, '', sen('4', 4), [(3.4, 7.7, '36 000 люмен', 'с одного светильника'), (12.4, 14.9, 'Гарантия 10 лет', 'ни кабеля, ни счётчика')]),
 ('5', 'D', 27.8, 41.9, 14.1, 0, 'км 131', sen('5'), [(7.3, 10.6, run(5680, 2840, 7.6, 1.4, ' опор'), 'одна светит в обе стороны'), (10.8, 13.8, '−100 млн сомов', 'опор вдвое меньше')]), ('6а', 'tight', 0, 15.2, 15.2, 0, 'км 131', sen('6а'), [(2.4, 6.2, 'Впритык', 'середина шириной около метра'), (8.4, 14.8, 'Опора в ограждении', 'предложение, ждёт расчёта')]),
 ('6б', 'stagger', 0, 11.8, 11.8, 1, 'км 171', sen('6б'), [(1, 4.6, 'Две полосы', 'середины нет'), (5, 11.4, 'Через одну', 'слева, справа, слева')]), ('6в', 'rocks', 0, 13.3, 13.3, 1, 'км 136, схема', sen('6в'), [(4.3, 12.9, 'Опору сдвигаем', 'с опасного места')]), ('7', 'heights', 0, 14.3, 14.3, 0, '', sen('7'), []),
 ('8', 'rays', 0, 25.3, 25.3, 1, 'км 161', sen('8'), [(12.8, 24.8, 'Норма 10 люкс', 'на полной мощности до 39')]), ('9', 'wind', 0, 18.3, 18.3, 0, '', sen('9'), []), ('10', 'dec', 0, 18.3, 18.3, 1, 'км 141', sen('10'), []), ('11', 'rivals', 0, 15.3, 15.3, 0, '', sen('11'), []),
 ('12', 'stage', 0, 11.8, 11.8, 1, '', sen('12'), [(1.9, 4.8, 'Первые 5–7 км', 'светят сразу после монтажа'), (6.2, 11.4, '18–22 месяца', 'вся дорога')]), ('13', 'I', 69.1, 71.4, 3, 1, 'км 172', [], []), ('14а', 'cabin', 0, 7.8, 7.8, 1, 'км 161', sen('14', 0, 3), []), ('14б', 'I', 71.4, 79.4, 8, 1, '', sen('14', 3, 5), [(1.5, 7.6, '71 километр света', 'и ни одного провода')]),
 ('14в', 'country', 0, 6.3, 6.3, 1, '', sen('14', 5), []), ('15', 'final', 0, 9.3, 9.3, 1, '', sen('15'), [(3.6, 8.9, 'Осталось ваше решение', 'первый участок: 5–7 км')])]
SUB = {'6а': (.35, 2.2, 6.3, 8.3), '6б': (.35, 3.6, 5.0), '12': (.35, 1.8, 5.0, 6.2), '11': (.35, 1.5, 4.9, 9.3), '7': (.35, 1.7, 5.5, 9.5)}   # начало фраз там, где титр и картинка жёстко связаны
T0 = np.r_[0, np.cumsum([x[4] for x in X])]; END = float(T0[-1]); N = int(END*FPS)
CNT, ST = {}, {}
for x in X:
    if x[1] not in CNT and os.path.exists(f'{SM}/{x[1]}/start'): CNT[x[1]] = len(os.listdir(f'{SM}/{x[1]}'))-1; a, f = map(int, open(f'{SM}/{x[1]}/start').read().split()); ST[x[1]] = a/f
def src(n, t):   # кадр сцены n в местное время t
    _, s, a, b, d = X[n][:5]; u = a+(b-a)*min(max(t/d, -XF/d), 1+XF/d); return Image.open(f'{SM}/{s}/{min(max(int((u-ST[s])*24)+1, 1), CNT[s]):05d}.jpg').convert('RGB')
def pts(n, t):
    s = X[n][1]; p = f'{NF}/{s}{min(max(int(t*8), 0), 9999):04d}.json'
    if not os.path.exists(p): return None
    a = json.load(open(p)); q = p.replace(f'{int(t*8):04d}', f'{int(t*8)+1:04d}'); b = json.load(open(q)) if os.path.exists(q) else a; k = t*8-int(t*8); return {i: ((a[i][0]*(1-k)+b[i][0]*k)*W, (1-a[i][1]*(1-k)-b[i][1]*k)*H) for i in a}
def pill(d, x, y, t, f, al=1., fill=(255, 255, 255), ink=INK):
    if al <= .02: return
    w = d.textlength(t, font=f)/2+20; x = min(max(x, w+16), W-w-16); h = f.size*.82; d.rounded_rectangle((x-w, y-h, x+w, y+h), h, fill=fill+(int(245*al),)); d.text((x, y), t, font=f, fill=ink+(int(255*al),), anchor='mm')
def extra(id_, d, P, t, D):
    f = fnt('SemiBold', 27); a = lambda s, e=99: min(ss((t-s)/.35), ss((min(e, D-.3)-t)/.25))
    def call(p, s, dx, dy, at):
        q = a(at)
        if q <= .02: return
        x, y = p; X_, Y_ = x+dx*K, y+dy*K; d.line((x, y, X_, Y_), fill=INK+(int(255*q),), width=2); d.ellipse((x-5, y-5, x+5, y+5), fill=(201, 138, 0, int(255*q))); w = d.textlength(s, font=f)/2+20; pill(d, X_+(w if dx > 0 else -w), Y_, s, f, q)
    if id_ == '4а':   # камера обходит опору, поэтому подписи стоят столбиком без выносок
        for i, (s, at) in enumerate((('Две панели по 500 Вт', 2.3), ('Два аккумулятора по 2 400 Вт·ч', 4.2), ('Два светильника по 200 Вт', 6.6))): pill(d, W-290, 200+i*66, s, f, a(at, 9.6))
    if id_ == '4б' and P: x, y = P['led']; q = a(4.8, 11); d.line((x, y, x, 96), fill=INK+(int(255*q),), width=2); pill(d, x, 96, '480 светодиодов, 100 000 часов', f, q)
    if id_ == '6а': pill(d, 230, 330, 'гора', f, a(2.6, 7.6)); pill(d, W-190, 330, 'рельсы и река', f, a(3.6, 7.6))
    if id_ == '7' and P:
        for h, s, at in ((8, 'слепит, свет пятнами', 1.9), (15, 'сильнее ветер, тяжелее', 5.7), (12, 'то, что нужно', 9.7)): x, y = P[f't{h}']; g = h == 12; at = at if -40 < x < W+40 else 1e9; pill(d, x, max(y-16, 46), f'{h} м', fnt('Bold', 38), a(at), (201, 138, 0) if g else (255, 255, 255), (255, 255, 255) if g else INK); x, y = P[f'b{h}']; pill(d, x, min(y+48, 612), s, fnt('SemiBold', 25), a(at+.8))
    if id_ == '8' and P:
        q = a(6.5, 12.6); x0, x1 = P['a'][0], P['b'][0]; y = max(P['a'][1], P['b'][1])+26; c = AM+(int(255*q),); d.line((x0, y, x1, y), fill=c, width=3); [d.line((x, y-9, x, y+9), fill=c, width=3) for x in (x0, x1)]; pill(d, (x0+x1)/2, y, '25 м на опору', f, q, AM); pill(d, P['b'][0], P['b'][1]-150, 'свет от двух соседей', f, a(11.2, 17))
    if id_ == '9' and P: call(P['wind'], 'ветер ≈ 130 км/ч', -20, 60, 2.9); call(P['st'], 'сталь Ø325 мм, 6 мм', -110, 0, 10); call(P['anc'], 'анкеры по 1 метру', -120, 0, 11.2); call(P['base'], 'фундамент 6,5 м³', 120, 0, 12.2); pill(d, W-230, 150, 'сейсмичность: 9 баллов', f, a(14))
    if id_ == '10':
        q = a(1.2)
        if q > .02:
            o = lambda c, k=1.: c+(int(255*q*k),); d.rounded_rectangle((48, 366, 720, 596), 24, fill=(18, 22, 30, int(205*q))); d.text((78, 382), 'Декабрьская ночь: '+('%.1f' % (14.5*ss((t-1.4)/2))).replace('.', ',')+' часа', font=fnt('Bold', 36), fill=o((255, 255, 255)))
            for i, (s, v, c, at) in enumerate((('собирает за день', 765, AM, 7), ('тратит за ночь', 744, (159, 176, 198), 9))):
                e = ss((t-at)/1.2); k = ss((t-at+.2)/.3); y = 446+i*46
                if k <= .02: continue
                d.text((78, y), s, font=fnt('Medium', 26), fill=o((223, 227, 234), k)); d.rounded_rectangle((320, y+4, 321+v*.3*e, y+30), 6, fill=o(c, k)); d.text((334+v*.3*e, y), f'{num(v*e)} Вт·ч', font=fnt('SemiBold', 26), fill=o((255, 255, 255), k))
            if t > 13.05: d.text((78, 546), 'полный аккумулятор: около 3 ночей без солнца', font=fnt('Medium', 26), fill=o(AM, ss((t-13)/.4)))
    if id_ == '11' and P:
        for x, at, r, c in ((P['a'][0], .5, ('Сеть', '36 подстанций', '7,6 млн сомов в год'), 0), (P['b'][0], 5.6, ('Обычный солнечный', '6 000 люмен', 'нужно не меньше 9 236'), 0), (P['c'][0], 9.8, ('Наша система', '36 000 люмен', '0 подстанций, 0 сомов в год'), 1)):
            q = a(at)
            if q <= .02: continue
            d.rounded_rectangle((x-184, 500, x+184, 630), 20, fill=((201, 138, 0) if c else (255, 255, 255))+(int(250*q),)); [d.text((x, y), s, font=fnt(w, z), fill=((255, 255, 255) if c else INK)+(int(255*q),), anchor='mm') for y, s, w, z in ((528, r[0], 'Bold', 30), (566, r[1], 'SemiBold', 26), (602, r[2], 'Medium', 22))]
    if id_ == '14в' and P: [d.text((P[k][0], P[k][1]-26), k, font=fnt('Medium', 24), fill=(201, 208, 219, int(255*a(2))), anchor='mm') for k in ('Бишкек', 'Ош', 'Каракол')]; x, y = P['boom']; pill(d, x, y-66, 'Боом', f, a(2.6), AM)
def subs(d, S, t, D, st=None):
    if not S: return
    w = np.array([len(s.split())+1.2 for s in S], float); e = np.r_[0, np.cumsum(w)/w.sum()]*(D-.8)+.35; e = np.r_[st, D-.4] if st else e; i = int(np.searchsorted(e, t, 'right'))-1
    if not 0 <= i < len(S): return
    f = fnt('Medium', 27); L, c = [], ''
    for a in S[i].split():
        if d.textlength(c+' '+a, font=f) > 1120: L.append(c); c = a
        else: c = (c+' '+a).strip()
    L.append(c); al = min(ss((t-e[i])/.18), ss((e[i+1]-t)/.15)); n = len(L); m = max(d.textlength(l, font=f) for l in L)/2+22; y = 700-n*36; d.rounded_rectangle((W/2-m, y-8, W/2+m, 706), 12, fill=(12, 15, 21, int(190*al))); [d.text((W/2, y+16+k*36), l, font=f, fill=(255, 255, 255, int(255*al)), anchor='mm') for k, l in enumerate(L)]
def draw(i):
    t = i/FPS; n = min(bisect.bisect_right(T0.tolist(), t)-1, len(X)-1); u = t-T0[n]; D = X[n][4]; im = src(n, u); id_, _, _, _, _, nt, km, S, C = X[n]
    for m, z in ((n-1, u), (n+1, D-u)):   # мягкий стык сцен
        if 0 <= m < len(X) and z < XF/2: o = src(m, X[m][4]+u if m < n else u-D); im = Image.blend(o, im, ss(.5+z/XF))
    im = im.resize((W, H), Image.LANCZOS)
    if id_ in ('14а', '14б', '15'):   # мягкое свечение вокруг ярких мест
        g = im.resize((W//4, H//4)); g = g.point(([0]*105+[int((v-105)*1.7) for v in range(105, 256)])*3); im = ImageChops.screen(im, ImageChops.multiply(g.filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR), Image.new('RGB', (W, H), (255, 196, 120))))
    im = im.convert('RGBA'); L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); lab = Image.new('RGBA', (W, H), (0, 0, 0, 0)); extra(id_, ImageDraw.Draw(lab), pts(n, u), u, D); im = Image.alpha_composite(im, lab)
    for a, b, big, small in C:
        if a <= u < b:
            q = min(ss((u-a)/.3), ss((b-u)/.25)); al = int(255*q); s = big(u) if callable(big) else big; y = 486+(1-ss((u-a)/.35))*20; k = (255, 255, 255) if nt else INK; w = max(d.textlength(s, font=fnt('Bold', 58)), d.textlength(small, font=fnt('Medium', 27))); d.rounded_rectangle((44, y-12, 44+w+66, y+116), 18, fill=((18, 22, 30) if nt else (244, 242, 238))+(int(170*q if nt else 220*q),)); d.rectangle((60, y+4, 65, y+100), fill=AM+(al,)); d.text((84, y-2), s, font=fnt('Bold', 58), fill=k+(al,)); d.text((86, y+70), small, font=fnt('Medium', 27), fill=k+(int(al*.85),))
    if km: pill(d, W, 52, km, fnt('SemiBold', 26), min(ss(u/.3), ss((D-u)/.3)))
    subs(d, S, u, D, SUB.get(id_)); d.text((48, 40), 'ЧЕРНОВИК', font=fnt('SemiBold', 18), fill=(255, 255, 255, 120) if nt else (0, 0, 0, 110)); im = Image.alpha_composite(im, L).convert('RGB'); f = min(1, t/.5, max(0, (END-t)/.6)); return im if f >= 1 else Image.blend(Image.new('RGB', (W, H)), im, f)
def music():
    sr = 44100; n = int(END*sr); m = np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', MUS, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).astype(float); xf = 4*sr; m = m[:len(m)-2*sr]; r = np.linspace(0, 1, xf); y = m.copy()
    while len(y) < n: y[-xf:] = y[-xf:]*np.sqrt(1-r)+m[:xf]*np.sqrt(r); y = np.r_[y, m[xf:]]
    y = y[:n]*.11/np.sqrt((y[:n]**2).mean()); t = np.arange(n)/sr; at = {x[0]: T0[i] for i, x in enumerate(X)}; off, go = at['13']-.1, at['13']+3; y *= np.interp(t, [0, 1, off-.1, off+.3, go, go+1.5, at['14б'], at['14б']+.6, END-2.5, END], [0, 1, 1, 0, 0, .6, .7, 1.2, 1.15, 0]); rng = np.random.default_rng(2); sp = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1/sr); lo = np.fft.irfft(sp*np.exp(-(f/300)**2), n); lo /= abs(lo).max()
    def hit(a, fq, g, dec): u = t-a; q = (u > 0) & (u < 1.6); y[q] += g*np.sin(2*np.pi*(fq*u[q]+fq*.12*(1-np.exp(-u[q]*30))))*np.exp(-u[q]*dec)
    def wh(c, w, g): y[:] += g*lo*np.exp(-((t-c)/w)**2)
    wh(at['3']+13.7, .6, .35); [wh(at['6в']+2.4, 1.2, .5)]; wh(at['9']+4, 3.5, .22); wh(at['14б']+1.8, 1.4, .45); hit(at['14б'], 62, .5, 4); hit(off, 90, .35, 9); [hit(at['6б']+2.7+k*.66, 170, .13, 22) for k in range(10)]; [hit(at['7']+s, 120, .2, 16) for s in (1.6, 5.4, 9.4)]; [hit(at['11']+s, 120, .2, 16) for s in (4.8, 9.2)]; hit(at['12']+1.2, 90, .25, 9); [hit(at['12']+5+k*.75, 140, .13, 20) for k in range(8)]; y = np.tanh(y*1.4)/1.4; return y/abs(y).max()*.9
if __name__ == '__main__':
    print('длина', round(END, 1), 'кадров', N, 'нет источников:', [x[1] for x in X if x[1] not in CNT])
    if OUT.endswith('.jpg'):
        ts = [float(x) for x in sys.argv[5].split(',')] if len(sys.argv) > 5 else [T0[i]+x[4]*q for i, x in enumerate(X) if x[1] in CNT for q in (.3, .85)]; S = Image.new('RGB', (5*404, math.ceil(len(ts)/5)*229), 'white')
        for n, x in enumerate(ts): S.paste(draw(int(x*FPS)).resize((400, 225)), (n % 5*404, n//5*229))
        S.save(OUT, quality=88); sys.exit()
    from multiprocessing import Pool; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '44100', '-ac', '1', '-i', '-', OUT+'.wav'], input=music().astype(np.float32).tobytes(), check=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT+'.wav', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(4) as po:
        for im in po.imap(draw, range(N), 16): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT+'.wav'); print('готово')
