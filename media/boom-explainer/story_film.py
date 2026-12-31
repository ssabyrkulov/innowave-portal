"""Сборка ролика «беда -> решение»: python story_film.py КАДРЫ_STORY КАДРЫ_FILM OUT.mp4 | OUT.jpg t1,t2,...
Такты в boom-look/blender/story_beats.py, 3D: story.py; вставки «что внутри» и настоящее ущелье: кадры film.py. Звук синтезирован здесь."""
import sys, os, json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../boom-look/blender')); from story_beats import B, S as T0, END3D
DS, DF, OUT = sys.argv[1:4]; W, H, FPS = 1280, 720, 24; INK, AM, RED = (24, 27, 33), (240, 142, 20), (214, 44, 36); FC = {}
def F(s, b='Bold'):
    if (s, b) not in FC: FC[s, b] = ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{b}.otf', s)
    return FC[s, b]
ss = lambda x: (lambda q: q*q*(3-2*q))(min(max(x, 0), 1)); eo = lambda x: 1-(1-min(max(x, 0), 1))**4
M = [('panel', 58, 96, '4 панели', '800 Вт'), ('battery', 96, 180, '4 аккумулятора', '5 120 Вт·ч'), ('plug', 30, 62, 'Щелчок', 'и подключено'), ('lamp', 62, 100, '480 светодиодов', 'в каждом светильнике'), ('lamp', 226, 262, '72 000 люмен', 'с одной опоры')]; MD = 1.25
TM = END3D; TN = TM+MD*len(M); TE = TN+9.4; END = TE+4.6; N = int(END*FPS)
# такт: (строка 1, строка 2, когда вторая, тип: p беда / s решение / n нейтрально)
X = {'dark': ('71 километр', 'темноты', 1.3, 'n'), 'lamp': ('Ставим фонарь', 'Не горит', 1.3, 'p'), 'wires': ('Тянем провода?', '36 подстанций', 1.0, 'p'), 'clear': ('Без проводов', '', 9, 's'), 'panel': ('Даём ему солнце', 'Заряжается', 1.3, 's'), 'sunset': ('Солнце село', '', 9, 'p'), 'batt': ('Копим днём', 'Светим ночью', 1.2, 's'),
     'cloudy': ('Пасмурно', 'Вторая ночь: погас', 2.5, 'p'), 'batt2': ('Второй аккумулятор', 'Запас вдвое больше', 1.2, 's'), 'dec': ('Декабрь', 'Солнца не хватает', 1.0, 'p'), 'turn': ('Поворачиваем на юг', 'Наклоняем к солнцу', 1.45, 's'), 'half': ('Полдороги', 'в темноте', .8, 'p'), 'double': ('Удваиваем всё', 'Светло обоим', 2.3, 's'),
     'wind': ('Ветер', '130 км/ч', .8, 'p'), 'thick': ('Опора толще', 'Стоит', 1.6, 's'), 'march': ('Ещё одна', 'И ещё', .8, 's'), 'narrow': ('Дорога сузилась', 'Места нет', .9, 'p'), 'side': ('Сдвигаем на край', 'Длинный кронштейн', 1.2, 's'), 'rocks': ('Здесь падают камни', 'Опору снесёт', 1.5, 'p'), 'gap': ('Перешагиваем', 'Камни мимо', 1.6, 's')}
dark = lambda n, t: n in ('dark', 'lamp', 'sunset', 'half', 'double', 'night', 'end') and not (n == 'sunset' and t < .45) or (n == 'batt' and t > 1.0) or (n == 'cloudy' and (.93 < t < 1.62 or t > 2.25)) or (n == 'batt2' and t > 1.45)
def scene(t):
    if t < END3D: n = max((k for k in T0 if T0[k] <= t+1e-6), key=T0.get); return n, t-T0[n], dict(B)[n]
    if t < TN: k = int((t-TM)/MD+1e-6); return 'm%d' % min(k, len(M)-1), t-TM-k*MD, MD
    return ('night', t-TN, TE-TN) if t < TE else ('end', t-TE, END-TE)
def raw(i): i = min(max(i, 0), int(END3D*FPS)-1); return Image.open(f'{DS}/story_{i:04d}.png').convert('RGB')
def base(t):
    n, u, d = scene(t); i = int(round(t*FPS))
    if t < END3D:
        im = raw(i); e = min(abs(t-x) for x in list(T0.values())[1:])
        if e < .15: k = 1-e/.15; a = np.mean([np.asarray(raw(i+j), float) for j in (-1, 0, 1)], 0) if k > .3 else np.asarray(im, float); w = int(28*k)|1; c = np.cumsum(np.pad(a, ((0, 0), (w//2+1, w//2), (0, 0)), 'edge'), 1); im = Image.fromarray(((c[:, w:]-c[:, :-w])/w).clip(0, 255).astype(np.uint8))   # смаз на перелёте камеры
        return im
    if t < TN: k = int(n[1]); s, a, b, *_ = M[k]; return Image.open(f'{DF}/{s}_{int(a+(b-a)*u/d):04d}.png').convert('RGB')
    f = min(12+int(min(t, TE)*FPS-TN*FPS)*1.15, 287); return Image.open(f'{DF}/night_{int(f):04d}.png').convert('RGB')
def pill(d, x, y, s, q=1., c=None, z=30):
    if q <= 0: return
    f = F(z, 'SemiBold'); w = d.textlength(s, font=f)/2+18; r = .7+.3*eo(q); h = z*.86; A = int(255*min(q*2, 1)); x = min(max(x, w+14), W-w-14); y = min(max(y, h+10), H-h-10); d.rounded_rectangle((x-w*r, y-h*r, x+w*r, y+h*r), 12, fill=(c or (255, 255, 255))+(A,)); d.text((x, y), s, font=f, fill=((255, 255, 255) if c else INK)+(A,), anchor='mm')
def bub(d, p, s, q, c=None, dy=-60):   # реплика с хвостиком
    if q <= 0: return
    x, y = p[0], p[1]+dy; A = int(255*min(q*2, 1)); d.polygon([(x-9, y+18), (x+9, y+18), (x, y+36)], fill=(c or (255, 255, 255))+(A,)); pill(d, x, y, s, q, c, 28)
def bar(d, x, y, v, m, lab, q, bad):   # счётчик энергии рядом с предметом
    if q <= 0: return
    A = int(255*q); w = 390; x = min(max(x, 20), W-w-24); d.rounded_rectangle((x-14, y-16, x+w+14, y+74), 16, fill=(255, 255, 255, int(240*q))); d.text((x, y-6), f'{v:,.0f}'.replace(',', ' ')+' Вт·ч', font=F(30), fill=(RED if bad else INK)+(A,)); d.text((x+w, y), lab, font=F(20, 'Medium'), fill=INK+(int(A*.7),), anchor='ra'); d.rounded_rectangle((x, y+38, x+w, y+58), 10, fill=(228, 226, 221, A)); k = min(v/m, 1)
    if k > .03: d.rounded_rectangle((x, y+38, x+w*k, y+58), 10, fill=(RED if bad else AM)+(A,))
def lines(d, n, u, D, a, b, at, kind, dk):   # две короткие строки: первая гаснет, когда приходит вторая
    c = (255, 255, 255) if dk else INK; o = ss((D-u)/.12) if n not in ('end',) else 1; two = b and u >= at; q1 = eo((u-.05)/.22); y = 46+(1-q1)*26; A1 = int(255*min(1, q1)*o*(.42 if two else 1)); x = 64; hc = {'p': RED, 's': AM}.get(kind)
    d.text((x, y), a, font=F(66, 'ExtraBold'), fill=c+(A1,))
    if two:
        q = eo((u-at)/.22); yy = 124+(1-q)*26; A = int(255*q*o)
        if hc: w = d.textlength(b, font=F(66, 'ExtraBold')); d.rounded_rectangle((x-14, yy-4, x+(w+16)*(.3+.7*q), yy+80), 12, fill=hc+(A,)); c = (255, 255, 255)
        d.text((x, yy), b, font=F(66, 'ExtraBold'), fill=c+(A,))
def draw(i):
    t = i/FPS; n, u, D = scene(t); im = base(t).resize((W, H), Image.LANCZOS)
    if n in ('night', 'end') or n == 'm4':
        from PIL import ImageChops
        g = im.resize((W//6, H//6)).point(([0]*150+[int((v-150)*1.5) for v in range(150, 256)])*3).filter(ImageFilter.GaussianBlur(8)).resize((W, H), Image.BILINEAR); im = ImageChops.screen(im, ImageChops.multiply(g, Image.new('RGB', (W, H), (255, 205, 140))))
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); P = {}
    if t < END3D: P = {k: (v[0]*W, (1-v[1])*H) for k, v in json.load(open(f'{DS}/story_{min(i, int(END3D*FPS)-1):04d}.json')).items()}
    q = lambda a, b=99: min(1, max(0, (u-a)/.2))*ss((min(b, D-.12)-u)/.12)
    if n == 'dark': bub(d, P['car'], 'ничего не видно', q(1.8))
    if n == 'lamp': bub(d, P['lampR'], 'а питание?', q(1.5), RED)
    if n == 'wires': k = min(36, max(0, int((u-.45)/.0475))); pill(d, 930, 560, f'{k} подстанций', q(.5), RED, 34); pill(d, 930, 630, f'траншея {71*ss((u-.2)/1.5):.0f} км', q(.5), RED, 34)
    if n == 'panel': pill(d, P['pan'][0]+190, P['pan'][1]-70, '400 Вт', q(1.0), AM, 36)
    if n == 'sunset': bub(d, P['lampR'], 'и всё?', q(.9), RED)
    if n == 'batt': bar(d, 820, 590, 1280*eo((u-.4)/.5), 1280, 'запас', q(.4, 1.55), 0)
    if n == 'cloudy': v = 1280-744*ss((u-.8)/.55)-536*ss((u-2.2)/.35); bar(d, 820, 590, v, 1280, 'запас' if u < .8 else '1-я ночь' if u < 1.45 else 'солнца нет' if u < 2.15 else '2-я ночь', q(.25), u > 2.1)
    if n == 'batt2': bar(d, 820, 590, 1280+1280*eo((u-.35)/.5), 2560, 'запас', q(.2), 0)
    if n == 'dec': bar(d, 820, 590, 612*eo((u-.5)/.7), 744, 'за день, нужно 744', q(.4), u > 1.0)
    if n == 'turn': v = 612+178*ss((u-1.6)/.7); bar(d, 820, 590, v, 744, 'за день, нужно 744', q(.1), v < 744)
    if n == 'half': bub(d, P['car'], 'а мы?', q(1.0), RED)
    if n == 'double': [pill(d, 1090, 250+k*62, s, q(a, 2.2), AM, 30) for k, (s, a) in enumerate((('+ светильник', .3), ('+ 2 панели', .8), ('+ 2 аккумулятора', 1.3)))]; bub(d, P['car'], 'видно!', q(2.6))
    if n == 'thick': pill(d, P['base'][0]+210, P['base'][1]-120, f'Ø {160+165*eo((u-.35)/.4):.0f} мм', q(.35, 1.6), AM, 36); pill(d, P['base'][0]+210, P['base'][1]-50, 'сталь 6 мм', q(.7, 1.6), None, 30)
    if n == 'march': pill(d, 1080, 620, 'шаг 25 м', q(.5), None, 34)
    if n == 'narrow' and u > .7: a, b = P['ml'], P['mr']; o = q(.7); d.line((*a, *b), fill=RED+(int(255*o),), width=6); pill(d, b[0]+150, b[1]+20, 'всего 2 м', o, RED, 34)
    if n == 'rocks': pill(d, 260, 640, '136-й километр', q(.4), None, 30)
    if n == 'gap' and u > .8: a, b = P['p1'], P['p2']; o = q(.9); d.line((*a, *b), fill=AM+(int(255*o),), width=6); pill(d, (a[0]+b[0])/2+110, (a[1]+b[1])/2+10, 'опасный участок', o, AM, 34)
    dk = dark(n, u)
    if n in X:
        g = Image.new('L', (1, H)); g.putdata([int((150 if dk else 175)*max(0, 1-y/330)) for y in range(H)]); L0 = Image.new('RGBA', (W, H), ((14, 18, 32) if dk else (228, 225, 218))+(0,)); L0.putalpha(g.resize((W, H))); im = Image.alpha_composite(im.convert('RGBA'), L0); a, b, at, kd = X[n]; lines(d, n, u, D, a, b, at, kd, dk)
    elif n[0] == 'm': k = int(n[1]); lines(d, n, u, D, M[k][3], M[k][4], .3, 's', k == 4)
    elif n == 'night':
        if u < 2.0: lines(d, n, u, 2.0, 'А теперь', 'всё ущелье', .7, 'n', 1)
        elif u < 6.2: lines(d, n, u-2, 4.2, f'{2840*ss((u-2)/2.6):,.0f}'.replace(',', ' ')+' опор', f'{71*ss((u-2)/2.6):.0f} км света', .5, 's', 1)
        else: lines(d, n, u-6.2, 3.2, 'Проводов', 'ноль', .8, 's', 1)
    im = Image.alpha_composite(im.convert('RGBA'), L).convert('RGB')
    if n == 'end':
        q_ = ss(u/.5); im = Image.blend(im, Image.blend(im.filter(ImageFilter.GaussianBlur(9)), Image.new('RGB', (W, H), (12, 15, 22)), .6), q_); L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); a = lambda s: int(255*ss((u-s)/.3)); d.text((W/2, 270), 'Вы только что осветили Боом', font=F(68, 'ExtraBold'), fill=(255, 255, 255, a(.2)), anchor='mm'); d.text((W/2, 360), 'Осталось построить', font=F(50, 'SemiBold'), fill=(255, 255, 255, a(1.1)), anchor='mm'); d.text((W/2, 505), 'Blue Carbon', font=F(46), fill=AM+(a(1.9),), anchor='mm'); d.text((W/2, 556), 'BCT-SESM-1.0', font=F(24, 'Medium'), fill=(255, 255, 255, int(a(2.)*.8)), anchor='mm'); d.text((W/2, H-26), 'Рельеф: SRTM, USGS, Mapzen · дорога: © участники OpenStreetMap', font=F(15, 'Medium'), fill=(255, 255, 255, int(a(2.)*.55)), anchor='mm'); im = Image.alpha_composite(im.convert('RGBA'), L).convert('RGB')
    if n != 'end': d = ImageDraw.Draw(im, 'RGBA'); d.text((W-24, 20), 'ЧЕРНОВИК', font=F(16, 'SemiBold'), fill=(255, 255, 255, 130) if dk or n in ('night', 'm4') else (0, 0, 0, 110), anchor='ra')
    f = min(1, (END-t)/.6); return im if f >= 1 else Image.blend(Image.new('RGB', (W, H)), im, max(f, 0))
def music():   # пульс 120 уд/мин; беда: низкий диссонанс и приглушённый пульс, решение: удар и мажорный аккорд, на каждый шаг выше
    sr = 44100; n = int(END*sr); t = np.arange(n)/sr; Y = np.zeros((n, 2)); rng = np.random.default_rng(7); hz = lambda m: 440*2**((m-69)/12)
    def add(a, s, g=1., p=0.):
        i = int(a*sr)
        if 0 <= i < n: s = s[:n-i]*g; Y[i:i+len(s), 0] += s*math.cos((p+1)*math.pi/4); Y[i:i+len(s), 1] += s*math.sin((p+1)*math.pi/4)
    L_ = lambda d: np.arange(int(d*sr))/sr
    def boom(a, f=52, g=.6, k=5): w = L_(1.); add(a, np.sin(2*np.pi*(f*w+f*.14*(1-np.exp(-w*28))))*np.exp(-w*k), g)
    def tick(a, g=.2, f=1900): w = L_(.07); add(a, np.sin(2*np.pi*f*w)*np.exp(-w*95)+.7*np.sin(2*np.pi*f*.33*w)*np.exp(-w*60)+.4*rng.standard_normal(len(w))*np.exp(-w*170), g)
    def slam(a, g=.5): boom(a, 68, g, 9); s = rng.standard_normal(int(.18*sr)); add(a, np.convolve(s, np.ones(6)/6, 'same')*np.exp(-np.arange(len(s))/sr*30), g*.5)
    def wh(a, d=.34, g=.16): m = int(d*sr); s = np.fft.rfft(rng.standard_normal(m)); f = np.fft.rfftfreq(m, 1/sr); s = np.fft.irfft(s*np.exp(-((f-900)/800)**2), m); add(a-d/2, s/abs(s).max()*np.sin(np.pi*np.arange(m)/m)**2, g)
    def chord(a, ms, d, g=.06): w = L_(d); [add(a, sum(np.sin(2*np.pi*hz(m)*h*w)/h**1.8 for h in (1, 2, 3))*np.minimum(w/.015, 1)*np.exp(-w*1.3), g, p) for m, p in zip(ms, (-.5, 0, .5, .2))]
    def low(a, d): w = L_(d); add(a, (np.sin(2*np.pi*hz(33)*w)+.8*np.sin(2*np.pi*hz(34)*w)+.25*np.sin(2*np.pi*hz(57.4)*w))*np.minimum(w/.05, 1)*np.minimum((d-w)/.12, 1), .13)
    up = [(57, 60, 64), (60, 64, 67), (62, 65, 69), (64, 67, 71), (65, 69, 72), (67, 71, 74), (69, 72, 76), (71, 74, 79), (72, 76, 79), (72, 76, 79, 84)]; k = 0
    for nm, d in B:
        a = T0[nm]; x = X[nm]; wh(a) if a else 0; tick(a+.06, .1, 1300)
        if x[1]: tick(a+x[2], .16)
        if x[3] == 'p': low(a+x[2] if x[1] else a+.3, d-(x[2] if x[1] else .3)); boom(a+(x[2] if x[1] else .3), 44, .5, 4)
        if x[3] == 's': chord(a+(x[2] if x[1] and nm not in ('march',) else .5), up[min(k, 9)], 1.8, .075); k += 1
        if x[3] != 'p' or nm in ('narrow', 'rocks'): [add(a+j*.25, np.sin(2*np.pi*hz(45)*L_(.16))*np.exp(-L_(.16)*22), .16 if j % 2 == 0 else .09) for j in range(int(d/.25))]
        [tick(a+j*.125, .025, 5200) for j in range(int(d/.125))]
    G = lambda nm, *o: [T0[nm]+v for v in o]
    for a in G('lamp', .72)+G('clear', .88)+G('panel', .7, 1.05)+G('double', .6, 1.1, 1.3)+G('march', .5, 1.1)+G('narrow', .7)+G('side', .7, 1.2)+G('rocks', .5)+G('gap', .72, 1.05): slam(a, .5)
    [tick(T0['wires']+.45+i*.045, .13, 700+i*18) for i in range(36)]; [tick(a, .5, 1500) for a in G('batt', .55, 1.1)+G('batt2', .6, 1.4)+G('double', 1.5, 1.7)+G('turn', 1.15, 2.3)]; slam(T0['thick']+.6, .8); w = L_(4.6); s = np.fft.irfft(np.fft.rfft(rng.standard_normal(len(w)))*np.exp(-((np.fft.rfftfreq(len(w), 1/sr)-500)/330)**2), len(w)); add(T0['wind'], s/abs(s).max()*np.sin(np.pi*np.minimum(w/4.6, 1))*(1+.4*np.sin(w*8)), .3)
    for c in ('rocks', 'gap'): [boom(T0[c]+(.9 if c == 'rocks' else 1.0)+j*.11+rng.uniform(0, .05), rng.uniform(60, 120), .22, 12) for j in range(16)]
    for j in range(len(M)): a = TM+j*MD; wh(a); slam(a+.05, .45); chord(a+.05, up[5+j], 1.3, .06); tick(a+.3, .15)
    tick(TM+2*MD+.75, .5, 1500); boom(TM+4*MD+.35, 50, .7, 3)
    for b in range(int((END-TN)/2)+1):
        a = TN+b*2; c = [(45, 60, 64, 69), (41, 60, 65, 69), (48, 64, 67, 72), (43, 62, 67, 71)][b % 4]; w = L_(2.6); chord(a, [m+12 for m in c[1:]], 2.6, .05); add(a, np.sin(2*np.pi*hz(c[0]-12)*w)*np.exp(-w*.8), .28); [boom(a+j*.5, 50, .38, 9) for j in range(4) if a+j*.5 < TE]; [add(a+j*.25, np.sin(2*np.pi*hz(c[1+j % 3]+24)*L_(.3))*np.exp(-L_(.3)*12), .06, math.sin(j*2)) for j in range(8)]
    boom(TN+6.95, 46, .7, 3); boom(TE, 42, .7, 2.5); boom(TE+1.1, 42, .5, 3); D_ = int(.27*sr); Y[D_:] += .16*Y[:-D_, ::-1].copy(); Y = np.tanh(Y*1.25); Y *= np.minimum(1, (END-t)/1.5).clip(0)[:, None]; return (Y/abs(Y).max()*.89).astype(np.float32)
if __name__ == '__main__':
    print('длина', round(END, 1), 'с')
    if OUT.endswith('.jpg'):
        ts = [float(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else [T0[n]+d*.82 for n, d in B]+[TM+MD*(k+.7) for k in range(5)]+[TN+1.5, TN+5, TN+8, TE+3]; c = 5; w = 480; A = Image.new('RGB', (c*(w+4), math.ceil(len(ts)/c)*274))
        for k, x in enumerate(ts):
            try: A.paste(draw(int(x*FPS)).resize((w, 270), Image.LANCZOS), (k % c*(w+4), k//c*274))
            except FileNotFoundError as e: print('нет', round(x, 2), e.filename[-15:])
        A.save(OUT, quality=88); sys.exit()
    from multiprocessing import Pool
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', '-', OUT+'.wav'], input=music().tobytes(), check=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT+'.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(4) as po:
        for im in po.imap(draw, range(N), 8): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT+'.wav'); print('готово')
