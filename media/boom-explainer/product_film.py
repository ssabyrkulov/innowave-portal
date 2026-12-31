"""Сборка ролика-презентации светильника: python product_film.py КАДРЫ OUT.mp4 [ШАГ]   (ШАГ 2 = есть только чётные кадры)
         python product_film.py КАДРЫ OUT.jpg ШАГ t1,t2,...   (лист проверки)
3D-кадры считает boom-look/blender/film.py. Звук синтезирован здесь же: чужой музыки нет."""
import sys, os, json, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
D, OUT = sys.argv[1:3]; ST = int(sys.argv[3]) if len(sys.argv) > 3 else 1; W, H, FPS = 1920, 1080, 24
INK, AM, OFF = (28, 31, 36), (224, 134, 20), (250, 249, 246); FC = {}
def F(s, b='SemiBold'):
    if (s, b) not in FC: FC[s, b] = ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{b}.otf', s)
    return FC[s, b]
ss = lambda x: (lambda q: q*q*(3-2*q))(min(max(x, 0), 1)); eo = lambda x: 1-(1-min(max(x, 0), 1))**4
S = [('tower', 18), ('panel', 10), ('battery', 10), ('plug', 5), ('lamp', 14), ('turn', 7), ('night', 12)]; XF = .5; T0 = []; t = 0
for n, d in S: T0.append(t); t += d-XF
FREEZE = 5.5; END = t+XF+FREEZE; AT = dict(zip([s[0] for s in S], T0)); N = int(END*FPS)
def frame(n, u): i = int(round(u*FPS)); i = min(max(i, 0), dict(S)[n]*FPS-1); return i-i % ST
def load(n, u): return Image.open(f'{D}/{n}_{frame(n, u):04d}.png').convert('RGB')
def pts(n, u): return {k: (v[0]*W, (1-v[1])*H) for k, v in json.load(open(f'{D}/{n}_{frame(n, u):04d}.json')).items()}
# заголовки: сцена, начало, конец, крупно, мелко, светлый текст?
TT = [('tower', .5, 5.2, 'Автономный светильник', 'Blue Carbon · BCT-SESM-1.0', 0), ('tower', 5.6, 13.2, 'Всё на одной опоре', 'питание и свет, без кабеля от сети', 0), ('tower', 13.7, 17.45, 'Опора 12 метров', 'сталь 6 мм, внизу Ø325, вверху Ø140 мм', 0),
      ('panel', .5, 6.6, 'Солнечная панель', 'днём собирает энергию', 0), ('panel', 7.5, 9.45, '400 Вт', 'две панели на каждый светильник', 0),
      ('battery', .5, 3.2, 'Аккумулятор', 'стоит прямо за панелью', 0), ('battery', 3.4, 9.45, None, '2 блока по 1 280 Вт·ч на светильник', 0),
      ('plug', .4, 4.45, 'Быстрый разъём', 'панель подключается без пайки', 0), ('lamp', .5, 7.9, 'Светильник', 'корпус сам отводит тепло', 0), ('lamp', 9.8, 13.45, '36 000 люмен', 'при мощности 200 Вт', 1),
      ('turn', .4, 6.45, 'Панели смотрят на юг', 'дорога поворачивает, траверса компенсирует', 0), ('night', .6, 5.2, 'Наступает вечер', 'свет включается сам', 1), ('night', 5.8, 11.4, 'Боомское ущелье', 'накопили днём, светим ночью', 1)]
# подписи на деталях: сцена, точка, начало, конец, текст, смещение
PL = [('tower', 'base', 1.0, 3.0, 'Анкерный фундамент', (330, 40)), ('tower', 'trav', 7.4, 9.6, 'Поворотная траверса', (260, 40)), ('tower', 'l2', 8.6, 10.6, 'Светильник', (-40, 150)), ('tower', 'bat', 10.0, 11.7, '4 аккумулятора', (300, 60)), ('tower', 'pan', 11.9, 13.9, '4 панели', (330, -60)),
      ('panel', 'glass', 2.7, 5.9, 'Стекло', (70, -150)), ('panel', 'cells', 3.0, 5.9, 'Солнечные элементы', (260, -70)), ('panel', 'back', 3.3, 5.9, 'Подложка', (330, 20)), ('panel', 'frame', 3.6, 5.9, 'Алюминиевая рама', (180, 90)),
      ('lamp', 'rad', 3.7, 6.4, 'Радиатор', (330, -90)), ('lamp', 'led', 3.9, 6.4, 'Светодиоды', (270, -30)), ('lamp', 'len', 4.1, 6.4, 'Линзы', (400, 60)), ('lamp', 'cov', 4.3, 6.4, 'Защитное стекло', (330, 130)), ('turn', 's', .8, 6.4, 'Юг', (-150, -10))]
def title(d, u, a, b, big, small, nt):
    q = min(ss((u-a)/.45), ss((b-u)/.35))
    if q <= 0: return
    x, y = 90, 90; A = int(255*q); wd = max(d.textlength(big, font=F(84, 'Bold')), d.textlength(small, font=F(38, 'Medium')))+88; r = eo((u-a)/.7); x -= int(60*(1-r)); k = (255, 255, 255) if nt else INK
    d.rounded_rectangle((x-28, y-26, x-28+wd*(.25+.75*r), y+172), 26, fill=((14, 17, 24) if nt else OFF)+(int((150 if nt else 235)*q),)); d.rectangle((x, y+4, x+9, y+4+138*r), fill=AM+(A,)); A2 = int(255*min(ss((u-a-.2)/.4), ss((b-u)/.35))); d.text((x+36, y-8), big, font=F(84, 'Bold'), fill=k+(A2,)); A3 = int(255*min(ss((u-a-.35)/.4), ss((b-u)/.35))); d.text((x+38, y+98), small, font=F(38, 'Medium'), fill=k+(int(A3*.86),))
def pill(d, p, u, a, b, s, o):
    q = min(ss((u-a)/.3), ss((b-u)/.3))
    if q <= 0: return
    r = eo((u-a)/.5); f = F(36); w = d.textlength(s, font=f)/2+30; cx, cy = p[0]+o[0], p[1]+o[1]; cx = min(max(cx, w+30), W-w-30); cy = min(max(cy, 50), H-50); A = int(255*q); ex = cx-w if p[0] < cx-w else cx+w if p[0] > cx+w else p[0]; ey = cy if ex != p[0] else cy+(34 if p[1] > cy else -34)
    d.line((p[0], p[1], p[0]+(ex-p[0])*r, p[1]+(ey-p[1])*r), fill=(60, 64, 70, A), width=3); d.ellipse((p[0]-10, p[1]-10, p[0]+10, p[1]+10), fill=AM+(A,), outline=(255, 255, 255, A), width=3); d.rounded_rectangle((cx-w, cy-34, cx+w, cy+34), 34, fill=(255, 255, 255, A)); d.text((cx, cy), s, font=f, fill=INK+(int(255*min(q, ss((u-a-.12)/.3))),), anchor='mm')
def fillwh(u):   # та же кривая заряда, что и в 3D: восемь элементов по очереди
    e = lambda x: (lambda q: q*q*q*(q*(6*q-15)+10))(min(max(x, 0), 1)); return sum(e((u-3.6-j*.5)/.7) for j in range(8))/8*2560
def draw(i):
    t = i/FPS; n = max(k for k in range(len(S)) if T0[k] <= t+1e-9); nm, dur = S[n]; u = t-T0[n]; im = load(nm, u)
    if n and u < XF: im = Image.blend(load(S[n-1][0], t-T0[n-1]), im, ss(u/XF))
    im = im.resize((W, H), Image.LANCZOS)
    if nm in ('night', 'lamp') and (nm == 'night' or u > 9):   # мягкое свечение вокруг ламп
        from PIL import ImageChops
        g = im.resize((W//6, H//6)).point(([0]*150+[int((v-150)*1.5) for v in range(150, 256)])*3).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BILINEAR); im = ImageChops.screen(im, ImageChops.multiply(g, Image.new('RGB', (W, H), tuple(int(c*(ss((u-XF)/.8) if nm == 'night' else 1)) for c in (255, 205, 140)))))
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); P = pts(nm, u)
    for s, k, a, b, tx, o in PL:
        if s == nm and a <= u <= b and k in P: pill(d, P[k], u, a, b, tx, o)
    if nm == 'tower' and 14.0 < u:   # размер 12 м вдоль опоры
        r = eo((u-14.4)/1.0)*(u > 14.4); q = min(ss((u-14.4)/.3), ss((dur-XF-.05-u)/.3)); a, b = P['g'], P['top']; x = max(a[0], b[0])+230; A = int(255*q)
        if q > 0: y1 = a[1]+(b[1]-a[1])*r; d.line((x, a[1], x, y1), fill=INK+(A,), width=5); [d.line((x-20, y, x+20, y), fill=INK+(A,), width=5) for y in (a[1], y1)]; d.text((x+34, (a[1]+b[1])/2), f'{12*r:.0f} м', font=F(64, 'Bold'), fill=INK+(A,), anchor='lm')
    for s, a, b, big, sm, nt in TT:
        if s == nm and a <= u <= b: title(d, u, a, b, big or f'{fillwh(u):,.0f}'.replace(',', ' ')+' Вт·ч', sm, nt)
    if nm == 'battery' and 3.6 < u < 9.4: d.text((90, H-70), 'Внутреннее устройство показано условно', font=F(26, 'Medium'), fill=INK+(150,), anchor='lm')
    im = Image.alpha_composite(im.convert('RGBA'), L).convert('RGB'); e = t-(END-FREEZE)
    if e > -.6:   # финальная карточка
        q = ss((e+.6)/.9); im = Image.blend(im, Image.blend(im.filter(ImageFilter.GaussianBlur(14)), Image.new('RGB', (W, H), (12, 15, 22)), .62), q); L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); a = lambda s: int(255*ss((e-s)/.5)); dy = lambda s: int(36*(1-eo((e-s)/.8)))
        d.text((W/2, 250+dy(.1)), 'Одна опора', font=F(104, 'Bold'), fill=(255, 255, 255, a(.1)), anchor='mm'); d.text((W/2, 348+dy(.25)), 'два светильника, свет без подключения к сети', font=F(42, 'Medium'), fill=(255, 255, 255, int(a(.25)*.85)), anchor='mm')
        for k, (v, s) in enumerate((('4', 'панели, 800 Вт'), ('4', 'аккумулятора, 5 120 Вт·ч'), ('72 000 лм', 'два светильника'), ('12 м', 'высота опоры'))): x = W/2+(k-1.5)*430; s0 = .5+k*.18; d.rounded_rectangle((x-200, 470+dy(s0), x+200, 700+dy(s0)), 28, fill=(255, 255, 255, int(a(s0)*.11))); d.rectangle((x-28, 494+dy(s0), x+28, 500+dy(s0)), fill=AM+(a(s0),)); d.text((x, 570+dy(s0)), v, font=F(68, 'Bold'), fill=(255, 255, 255, a(s0)), anchor='mm'); d.text((x, 645+dy(s0)), s, font=F(30, 'Medium'), fill=(255, 255, 255, int(a(s0)*.85)), anchor='mm')
        d.text((W/2, 850), 'Blue Carbon', font=F(58, 'Bold'), fill=AM+(a(1.4),), anchor='mm'); d.text((W/2, 915), 'BCT-SESM-1.0', font=F(32, 'Medium'), fill=(255, 255, 255, int(a(1.5)*.8)), anchor='mm'); im = Image.alpha_composite(im.convert('RGBA'), L).convert('RGB')
    f = min(1, (t+.05)/.5, (END-t)/.7); return im if f >= 1 else Image.blend(Image.new('RGB', (W, H), OFF if t < 1 else (0, 0, 0)), im, max(f, 0))
def music():   # спокойная электроника 96 уд/мин: подложка, бас, арпеджио; удары и шорохи привязаны к действию
    sr = 44100; n = int(END*sr); t = np.arange(n)/sr; L, R = np.zeros(n), np.zeros(n); rng = np.random.default_rng(4); bt = 60/96; bar = 4*bt; hz = lambda m: 440*2**((m-69)/12); CH = [(45, 60, 64, 67, 71), (41, 57, 60, 64, 69), (48, 60, 64, 67, 74), (43, 59, 62, 67, 69)]
    lvl = np.interp(t, [0, 2, AT['panel'], AT['lamp'], AT['lamp']+8.4, AT['lamp']+9.3, AT['lamp']+9.7, AT['night'], AT['night']+3, END-3, END], [.35, .6, .8, .9, .75, .12, 1, .75, 1.15, 1, 0])
    def add(a, s, pan=0, g=1.):
        i = int(a*sr)
        if i < 0 or i >= n: return
        s = s[:n-i]*g; L[i:i+len(s)] += s*math.cos((pan+1)*math.pi/4); R[i:i+len(s)] += s*math.sin((pan+1)*math.pi/4)
    for b in range(int(END/bar)+1):
        c = CH[b % 4]; u = np.arange(int((bar+1.6)*sr))/sr; env = np.minimum(u/1.2, 1)*np.minimum((bar+1.6-u)/1.6, 1)
        for k, m in enumerate(c[1:]):
            for dt, pn in ((-.4, -.7), (.35, .7)): f = hz(m)+dt; add(b*bar, sum(np.sin(2*np.pi*f*h*u+k+h)/h**2.1 for h in (1, 2, 3, 4))*env, pn, .035)
        v = np.arange(int(bar*sr))/sr; add(b*bar, (np.sin(2*np.pi*hz(c[0]-12)*v)+.35*np.sin(4*np.pi*hz(c[0]-12)*v))*np.minimum(v/.02, 1)*np.exp(-v*.7), 0, .15)
        for k in range(16):
            a = b*bar+k*bt/4
            if a < 5: continue
            m = c[1:][(k*3+b) % 4]+12*(1+(k % 8 == 5)); w = np.arange(int(.5*sr))/sr; add(a, (np.sin(2*np.pi*hz(m)*w)+.3*np.sin(4*np.pi*hz(m)*w))*np.exp(-w*9)*np.minimum(w/.004, 1), .6*math.sin(k*1.7), .05*(1.25 if k % 4 == 0 else .8)); add(a+bt*.75, np.sin(2*np.pi*hz(m)*w)*np.exp(-w*10)*np.minimum(w/.004, 1), -.6*math.sin(k*1.7), .018)
        if AT['panel']-.1 < b*bar < END-4:
            for k in range(4):
                a = b*bar+k*bt
                if AT['lamp']+8.2 < a < AT['lamp']+9.6: continue
                w = np.arange(int(.35*sr))/sr; add(a, np.sin(2*np.pi*(48*w+9*(1-np.exp(-w*28))))*np.exp(-w*11), 0, .26); h = rng.standard_normal(int(.05*sr)); add(a+bt/2, np.diff(h, prepend=0)*np.exp(-np.arange(len(h))/sr*90), .25, .035)
    L *= lvl; R *= lvl
    def hit(a, f=70, g=.4, dec=7): w = np.arange(int(1.2*sr))/sr; add(a, np.sin(2*np.pi*(f*w+f*.1*(1-np.exp(-w*30))))*np.exp(-w*dec), 0, g)
    def click(a, g=.25): w = np.arange(int(.09*sr))/sr; add(a, (np.sin(2*np.pi*1900*w)*np.exp(-w*90)+np.sin(2*np.pi*620*w)*np.exp(-w*50)+.4*rng.standard_normal(len(w))*np.exp(-w*160)), .1, g)
    def whoosh(a, d=.9, g=.12, pan=0):   # шум, отфильтрованный по полосе, с подъёмом и спадом
        m = int(d*sr); s = np.fft.rfft(rng.standard_normal(m)); f = np.fft.rfftfreq(m, 1/sr); s = np.fft.irfft(s*np.exp(-((f-700)/600)**2), m); add(a, s/abs(s).max()*np.sin(np.pi*np.arange(m)/m)**2, pan, g)
    q = AT['tower']; whoosh(q+1.9, 2.6, .16); whoosh(q+5.6, 1.2, .16); hit(q+6.5, 60, .4); [whoosh(q+7.0+k*.25, .8, .12, (-.7, .7)[k]) for k in (0, 1)]; [click(q+8.0+k*.25, .2) for k in (0, 1)]; [click(q+8.75+k*.32, .16) for k in range(4)]; [click(q+10.55+k*.36, .22) for k in range(4)]; hit(q+11.7, 55, .3)
    [whoosh(a-.45, 1.0, .13) for a in T0[1:]]; q = AT['panel']; whoosh(q+1.6, 1.4, .13); whoosh(q+5.8, 1.2, .12); click(q+6.95, .22); whoosh(q+7.0, 1.0, .12, .6); click(q+7.8, .2)
    q = AT['battery']; whoosh(q+2.2, 1.2, .1)
    for k in range(8): w = np.arange(int(.5*sr))/sr; add(q+3.9+k*.5, np.sin(2*np.pi*hz(69+(0, 2, 4, 7, 9, 12, 14, 16)[k])*w)*np.exp(-w*8), 0, .13)
    q = AT['plug']; whoosh(q+.2, .9, .12); click(q+2.22, .6); hit(q+2.24, 95, .35, 14); q = AT['lamp']; whoosh(q+2.6, 1.4, .13); whoosh(q+6.4, 1.3, .13); click(q+7.75, .3); click(q+9.62, .45); hit(q+9.66, 52, .7, 3.2)
    q = AT['turn']; whoosh(q+.8, 2.2, .12, -.4); whoosh(q+3.5, 2.7, .12, .4); q = AT['night']; [hit(q+1.9+k*.42, 62+k*2, .22*.93**k, 9) for k in range(12)]; whoosh(q+1.6, 6, .16); hit(END-FREEZE, 50, .5, 3)
    m = np.stack([L, R], 1); d = int(.31*sr); w = m.copy(); [w.__setitem__(slice(d*k, None), w[d*k:]+m[:-d*k, ::(1 if k % 2 else -1)]*.22/k) for k in (1, 2, 3)]; w = np.tanh(w*1.3); w *= np.minimum(1, (END-t)/2.0).clip(0)[:, None]; return (w/abs(w).max()*.88).astype(np.float32)
if __name__ == '__main__':
    print('длина', round(END, 1), 'с');
    if OUT.endswith('.jpg'):
        ts = [float(x) for x in sys.argv[4].split(',')]; c = 4; w = 480; A = Image.new('RGB', (c*(w+4), math.ceil(len(ts)/c)*274))
        for k, x in enumerate(ts):
            try: A.paste(draw(int(x*FPS)).resize((w, 270), Image.LANCZOS), (k % c*(w+4), k//c*274))
            except FileNotFoundError as e: print('нет кадра', x, e.filename[-15:])
        A.save(OUT, quality=88); sys.exit()
    from multiprocessing import Pool
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', '-', OUT+'.wav'], input=music().tobytes(), check=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT+'.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(4) as po:
        for im in po.imap(draw, range(N), 8): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT+'.wav'); print('готово')
