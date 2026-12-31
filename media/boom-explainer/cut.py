"""Сборка чернового ролика: python3 cut.py FRAMES VOICE_DIR TIME.json MUSIC.mp3 OUT.mp4  (кадры из boom-look/blender/anim.py)"""
import sys, json, os, subprocess, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
F, V, TJ, MUS, OUT = sys.argv[1:6]; FPS, W, H, XF = 12, 1280, 720, .3
T = {int(k): v for k, v in json.load(open(TJ)).items()}; END = T[15][1]; N = int(END*FPS)
R = dict(A=(1, 1), B=(2, 2), C=(3, 4), D=(5, 7), E=(8, 8), F=(9, 9), G=(10, 10), H=(11, 11), I=(12, 15)); DIVE = 1.5
a0 = {k: T[a][0]+(DIVE if k == 'D' else 0) for k, (a, b) in R.items()}; K = list(R); INTER = '/usr/share/fonts/opentype/inter/Inter-%s.otf'
fnt = lambda n, s, c={}: c.setdefault((n, s), ImageFont.truetype(INTER % n, s)); ss = lambda x: (lambda q: q*q*(3-2*q))(min(max(x, 0.), 1.)); v0 = lambda k: T[k][2]; end = lambda k: T[k][1]
frac = lambda k, u: v0(k)+(T[k][1]-v0(k))*u; num = lambda x: f'{int(round(x)):,}'.replace(',', '\u202f')
def ramp(a, b, t0, d): return lambda t: num(a+(b-a)*ss((t-t0)/d))
# сцена: начало, конец, крупно, мелко
C = [(v0(1)+.4, end(1)-.2, '1 час Солнца', '≈ 1 год всего человечества'), (v0(2), end(2)-.2, 'Боомское ущелье', 'сейчас, ночью'), (v0(3)+1.2, end(3)-.1, lambda t: ramp(0, 71, v0(3)+1.2, 1.9)(t)+' км', 'от км 101 до Иссык-Куля'),
     (T[4][0]+1.1, frac(4, .5), lambda t: num(min(36, max(1, (t-T[4][0]-1.1)/.055)))+' подстанций', 'если тянуть провода'), (frac(4, .5)+.1, end(4)-.1, lambda t: ('%.1f' % (7.6*ss((t-frac(4, .5))/1.4))).replace('.', ',')+' млн сомов', 'за электричество, каждый год'),
     (v0(5)+.3, end(5)-.1, 'Без подстанций', 'каждая опора сама собирает солнце'), (v0(6)+1.7, v0(6)+2.65, 'Слева скала', 'по краям нельзя'), (v0(6)+2.7, end(6)-.05, 'Справа рельсы и река', 'по краям нельзя'),
     (v0(7)+.3, frac(7, .68), lambda t: ramp(5680, 2840, v0(7)+.7, 1.4)(t)+' опор', 'одна опора светит в обе стороны'), (frac(7, .68)+.1, end(7)-.2, '−100 млн сомов', 'опор вдвое меньше'),
     (v0(8)+.9, end(8)-.1, lambda t: ('%.1f' % (14.5*ss((t-v0(8)-.9)/1.8))).replace('.', ',')+' часа', 'декабрьская ночь'), (v0(9)+.9, end(9)-.3, '765 Вт·ч', 'на ночь нужно 744'), (v0(10)+2.4, end(10)-.2, '25 метров = 1 секунда', 'на скорости 90 км/ч'),
     (v0(11)+.7, end(11)-.8, 'Через одну', 'узкая дорога, 2 полосы'), (v0(14), end(14)-.2, '2 840 опор', '0 подстанций   ·   0 сомов за электричество'), (v0(15), END-.35, 'Осталось ваше решение', 'Боомское ущелье, км 101–172')]
def km(t):
    if t < T[2][0]: return None
    if t < T[3][0]: return 131
    if t < T[4][1]: return 101+71*ss((t-T[3][0]-.6)/2.9) if t < T[5][0]-.1 else 131
    for k, v in ((8, 131), (10, 141), (11, 161), (12, 171)):
        if t < T[k][0]: return v
    go = T[13][0]+.25; return 172-71*ss((t-go)/(T[13][1]-go+.5))
seen = {}
def frame(s, i):
    j = i
    while not os.path.exists(f'{F}/{s}{j:04d}.png'):
        j -= 1
        if j < i-3: j = i+1; break
    if j != i: seen[(s, i)] = j
    return Image.open(f'{F}/{s}{j:04d}.png').convert('RGB')
def pic(i):
    t = i/FPS; k = max(n for n, s in enumerate(K) if a0[s] <= t+1e-6 or n == 0)
    for n in (k, k+1):   # перетекание на стыке
        if 0 < n < len(K) and abs(t-a0[K[n]]) < XF-.05: return Image.blend(frame(K[n-1], i), frame(K[n], i), ss((t-a0[K[n]]+XF)/(2*XF)))
    return frame(K[k], i)
def music():
    sr = 44100; n = int(END*sr); rd = lambda p: np.frombuffer(subprocess.run(['ffmpeg', '-loglevel', 'error', '-i', p, '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)
    v = np.zeros(n+sr*3)
    for k in T:
        if k == 12: continue
        x = rd(f'{V}/{k}f.wav'); s = int(T[k][2]*sr); v[s:s+len(x)] += x*.09/max(1e-6, np.sqrt((x**2).mean()))
    v = v[:n]; m = rd(MUS)[:n].astype(float); m *= .09/np.sqrt((m**2).mean()); t = np.arange(n)/sr; env = np.convolve(np.abs(v)[::441], np.ones(40)/40, 'same'); duck = np.interp(np.arange(n), np.arange(len(env))*441, np.clip(1-env*9, .38, 1))
    off, go = T[12][0]-.3, T[13][0]+.25; g = np.interp(t, [0, .8, off-.15, off+.25, go, go+.5, END-1.8, END], [0, .8, .8, 0, 0, 1.05, 1.0, 0]); fx = np.zeros(n); rng = np.random.default_rng(2); w = rng.standard_normal(n)
    sp = np.fft.rfft(w); f = np.fft.rfftfreq(n, 1/sr); lo = np.fft.irfft(sp*np.exp(-(f/300)**2), n); lo /= np.abs(lo).max()
    for c, wd, a in ((T[5][0]+.9, .55, .45), (go+1.6, 1.3, .5)): fx += a*lo*np.exp(-((t-c)/wd)**2)
    def hit(at, fq, a, dec): u = t-at; q = (u > 0) & (u < 1.5); fx[q] += a*np.sin(2*np.pi*(fq*u[q]+fq*.12*(1-np.exp(-u[q]*30))))*np.exp(-u[q]*dec)
    hit(go, 62, .55, 4); hit(off, 90, .3, 9); hit(T[5][0]+2.65, 140, .2, 22)
    for i in range(int(T[10][1]-T[10][0])): hit(T[10][0]+.24+i, 190, .07, 26)   # опора каждую секунду
    y = v+m*g*duck*.75+fx; y = np.tanh(y*1.5)/1.5; return y/np.abs(y).max()*.9
def draw(i):
    t = i/FPS; im = pic(i).resize((W, H), Image.LANCZOS); dark = t < T[3][0]+.3 or T[8][0]+.8 < t < T[9][0] or t >= T[10][0]; ink = (250, 247, 240) if dark else (30, 33, 38); L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(L); act = [c for c in C if c[0] <= t < c[1]]
    if act:   # подложка: мягкая тень или свет под текстом
        a = min(ss((t-act[-1][0])/.3), ss((act[-1][1]-t)/.25)); y = np.clip((np.arange(H)-430)/290, 0, 1)**1.2; x = np.clip(1-(np.arange(W)-420)/620, 0, 1); g = (np.outer(y, x)*a*(190 if dark else 215)).astype(np.uint8); P = Image.new('RGBA', (W, H), (10, 13, 20, 0) if dark else (240, 238, 232, 0)); P.putalpha(Image.fromarray(g)); im = Image.alpha_composite(im.convert('RGBA'), P)
    for a, b, big, small in act:
        q = min(ss((t-a)/.3), ss((b-t)/.25)); y = 560+(1-ss((t-a)/.35))*22; al = int(255*q); s = big(t) if callable(big) else big
        d.rectangle((64, y+6, 69, y+104), fill=(255, 176, 32, al)); d.text((90, y), s, font=fnt('Bold', 62), fill=ink+(al,)); d.text((92, y+76), small, font=fnt('Medium', 27), fill=ink+(int(al*.78),))
    k = km(t)
    if k and t < T[14][0]+.8: s = f'км {int(round(k))}'; w = d.textlength(s, font=fnt('SemiBold', 26)); d.rounded_rectangle((W-64-w-36, 40, W-64, 84), 22, fill=(255, 255, 255, 235)); d.text((W-64-18-w, 46), s, font=fnt('SemiBold', 26), fill=(30, 33, 38, 255))
    d.text((64, 44), 'ЧЕРНОВИК', font=fnt('SemiBold', 18), fill=((255, 255, 255, 120) if np.asarray(im.crop((60, 40, 190, 70)).convert('L')).mean() < 120 else (0, 0, 0, 110))); im = Image.alpha_composite(im.convert('RGBA'), L).convert('RGB')
    f = min(1, t/.5, max(0, (END-t)/.45)); return im if f >= 1 else Image.blend(Image.new('RGB', (W, H)), im, f)
if __name__ == '__main__':
    if OUT.endswith('.jpg'):   # проверка: контрольный лист
        ts = [float(x) for x in sys.argv[6].split(',')]; S = Image.new('RGB', (4*484, math.ceil(len(ts)/4)*276), 'white')
        for n, x in enumerate(ts): S.paste(draw(int(x*FPS)).resize((480, 270)), (n % 4*484, n//4*276))
        S.save(OUT, quality=88); print('замен', len(seen)); sys.exit()
    au = music(); p = subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '44100', '-ac', '1', '-i', '-', OUT+'.wav'], input=au.astype(np.float32).tobytes(), check=True)
    from multiprocessing import Pool
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT+'.wav', '-c:v', 'libx264', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', '24', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(4) as po:
        for im in po.imap(draw, range(N), 8): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT+'.wav'); print('готово', N)
