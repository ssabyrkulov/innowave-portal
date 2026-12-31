"""Объединённый ролик: Земля -> тёмное ущелье -> макет Боома -> нырок к дороге -> цепочка «беда -> решение» -> всё ущелье, страна.
python story2_film.py КАДРЫ_STORY КАДРЫ_FILM КАДРЫ_ANIM КАДРЫ_A4 OUT.mp4 | OUT.jpg t1,t2,...
КАДРЫ_ANIM: ../boom-look/blender/anim.py (A..I), КАДРЫ_A4: папка с country####.png и final####.png (anim4.py). Середина целиком из story_film.py"""
import sys, os, math, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
DS, DF, DA, D4, OUT = sys.argv[1:6]; TS = sys.argv[6] if len(sys.argv) > 6 else ''; sys.argv = ['x', DS, DF, OUT]; import story_film as s
s.X['lamp'] = ('Наступает ночь', 'Не горит', 1.3, 'p'); s.X['clear'] = ('Дадим своё питание', '', 9, 's'); T0, TN, W, H, FPS = s.T0, s.TN, s.W, s.H, s.FPS
# имя, источник, кадры от-до, секунд, строка 1, строка 2, когда, тип, тёмный фон, км
G = [('earth', 'A', 18, 96, 3.6, '1 час Солнца', '≈ 1 год человечества', 1.3, 'n', 1, ''), ('car', 'B', 89, 134, 2.6, 'А здесь', 'ночью темно', .8, 'n', 1, 'км 131'), ('slab', 'C', 138, 194, 2.5, '71 километр', 'Боомское ущелье', 1.1, 'n', 0, ''), ('wires', 'C', 194, 272, 3.3, 'Тянем провода?', '36 подстанций', 1.3, 'p', 0, ''),
     ('dive', 'C', 273, 304, 1.25, 'Убираем провода', '', 9, 's', 0, ''), ('road', 'D', 300, 345, 1.7, 'Спускаемся к дороге', '', 9, 'n', 0, 'км 131'), ('edges', 'D', 346, 412, 2.8, 'Ставим по краям?', 'Скала и река', 1.2, 'p', 0, 'км 131'), ('mid', 'D', 413, 502, 3.5, 'Ставим в середину', 'Опор вдвое меньше', 1.4, 's', 0, 'км 131'),
     ('old', None, T0['lamp']+.17, T0['wires']-.17, 0), ('old', None, T0['clear']+.17, TN, 0),
     ('night', 'N', 12, 100, 3.4, 'А теперь', 'всё ущелье', .7, 'n', 1, ''), ('all', 'I', 852, 1000, 5.8, '', '', .3, 's', 1, ''), ('land', 'K', 0, 51, 3.2, 'Проводов', 'ноль', .8, 's', 1, ''), ('end', 'F', 0, 75, 4.8, '', '', 9, 'n', 1, '')]
P, t = [], 0.
for g in G: d = g[4] or g[3]-g[2]; P.append((t, d, g)); t += d
END = t; N = int(END*FPS); at = {g[0]: a for a, d, g in P}
PATH = dict(A=f'{DA}/A%04d.png', B=f'{DA}/B%04d.png', C=f'{DA}/C%04d.png', D=f'{DA}/D%04d.png', I=f'{DA}/I%04d.png', N=f'{DF}/night_%04d.png', K=f'{D4}/country%04d.png', F=f'{D4}/final%04d.png')
def img(g, u, d):
    if g[0] == 'old': return s.base(min(g[2]+u, g[3]-.05)).resize((960, 540), Image.LANCZOS)
    x = g[2]+(g[3]-g[2])*min(max(u/d, 0), 1); slow = (g[3]-g[2])/d < 18; a = int(x) if slow else int(round(x)); f = x-a if slow else 0; I = lambda n: Image.open(PATH[g[1]] % min(n, g[3])).convert('RGB').resize((960, 540), Image.LANCZOS); return I(a) if f < .08 else Image.blend(I(a), I(a+1), f)
def base(t):
    k = max(i for i, p in enumerate(P) if p[0] <= t+1e-6); a, d, g = P[k]; im = img(g, t-a, d)
    for j, b in ((k, a), (k+1, a+d)):
        e = abs(t-b)
        if 0 < j < len(P) and e < .17 and (P[j-1][2][0], P[j][2][0]) not in (('slab', 'wires'), ('wires', 'dive'), ('road', 'edges'), ('edges', 'mid')):
            o = img(P[j-1][2], P[j-1][1], P[j-1][1]) if j == k else img(P[j][2], 0, P[j][1]); im = Image.blend(im, o, .5*(1-e/.17)); w = int(90*(1-e/.17))|1; x = np.asarray(im, float); c = np.cumsum(np.pad(x, ((0, 0), (w//2+1, w//2), (0, 0)), 'edge'), 1); im = Image.fromarray(((c[:, w:]-c[:, :-w])/w).clip(0, 255).astype(np.uint8))
    return im, g, t-a, d
def draw(i):
    t = i/FPS; k = max(j for j, p in enumerate(P) if p[0] <= t+1e-6); a, d, g = P[k]
    if g[0] == 'old' and t-a >= .17: return s.draw(int(round((g[2]+t-a)*FPS)))
    im, g, u, d = base(t); im = im.resize((W, H), Image.LANCZOS)
    if g[0] == 'old': return im
    n, dk = g[0], g[9]
    if dk and n != 'earth': q = im.resize((W//6, H//6)).point(([0]*120+[int((v-120)*1.3) for v in range(120, 256)])*3).filter(ImageFilter.GaussianBlur(7)).resize((W, H), Image.BILINEAR); im = ImageChops.screen(im, ImageChops.multiply(q, Image.new('RGB', (W, H), (255, 195, 120))))
    L = Image.new('RGBA', (W, H), (0, 0, 0, 0)); D = ImageDraw.Draw(L); q = lambda x, b=99: min(1, max(0, (u-x)/.2))*s.ss((min(b, d-.1)-u)/.12); fm = lambda v: f'{v:,.0f}'.replace(',', ' '); im = im.convert('RGBA')
    if n != 'end':
        m = Image.new('L', (1, H)); m.putdata([int((150 if dk else 190)*max(0, 1-y/330)) for y in range(H)]); Z = Image.new('RGBA', (W, H), ((12, 16, 26) if dk else (228, 225, 218))+(0,)); Z.putalpha(m.resize((W, H))); im = Image.alpha_composite(im, Z)
        if n == 'all': v = s.ss((u-.5)/2.1); s.lines(D, n, u, d, f'{fm(2840*v)} опор', f'{71*v:.0f} км света', .3, 's', 1)
        else: s.lines(D, n, u, d, g[5], g[6], g[7], g[8], dk)
    if n == 'wires': v = min(36, max(0, int((u-.45)/.055))); s.pill(D, 1090, 560, f'{v} подстанций', q(.5), s.RED, 34); s.pill(D, 1090, 630, '7,6 млн сомов в год', q(1.7), s.RED, 34)
    if n == 'edges': s.pill(D, 330, 520, 'скала', q(1.3), s.RED, 32); s.pill(D, 1110, 520, 'рельсы и река', q(1.5), s.RED, 32)
    if n == 'mid': s.pill(D, 250, 560, f'{fm(5680-2840*s.ss((u-.5)/1.4))} опор', q(.4), s.AM, 36); s.pill(D, 250, 630, '−100 млн сомов', q(2.0), None, 32)
    if g[10]: s.pill(D, 1200, 76, g[10], q(.2), None, 24)
    if n == 'end':
        v = s.ss((u-.2)/.6); im = Image.blend(im.convert('RGB'), Image.blend(im.convert('RGB').filter(ImageFilter.GaussianBlur(5)), Image.new('RGB', (W, H), (10, 13, 20)), .58), v).convert('RGBA'); A = lambda x: int(255*s.ss((u-x)/.3)); F = s.F
        for y, tx, f, c, x in ((270, 'Вы только что осветили Боом', F(68, 'ExtraBold'), (255, 255, 255), .4), (360, 'Осталось построить', F(50, 'SemiBold'), (255, 255, 255), 1.3), (505, 'Blue Carbon', F(46), s.AM, 2.0), (556, 'BCT-SESM-1.0', F(24, 'Medium'), (215, 218, 224), 2.1), (H-26, 'Рельеф: SRTM, USGS, Mapzen · дорога: © участники OpenStreetMap · карта: Natural Earth, Esri', F(15, 'Medium'), (150, 153, 160), 2.1)): D.text((W/2, y), tx, font=f, fill=c+(A(x),), anchor='mm')
    im = Image.alpha_composite(im, L).convert('RGB')
    if n != 'end': ImageDraw.Draw(im, 'RGBA').text((W-24, 20), 'ЧЕРНОВИК', font=s.F(16, 'SemiBold'), fill=(255, 255, 255, 130) if dk else (0, 0, 0, 110), anchor='ra')
    f = min(1, (END-t)/.6, (t+.05)/.4); return im if f >= 1 else Image.blend(Image.new('RGB', (W, H)), im, max(f, 0))
def music():
    sr = 44100; s.TE = TN+sum(p[1] for p in P if p[2][0] in ('night', 'all', 'land')); s.END = s.TE+P[-1][1]; m = s.music(); n = int(END*sr); Y = np.zeros((n, 2)); w0 = np.arange(int(1.2*sr))/sr; rng = np.random.default_rng(3); hz = lambda k: 440*2**((k-69)/12)
    def put(a, x, g=1.):
        i = int(a*sr); x = np.asarray(x, float); x = np.stack([x, x], 1) if x.ndim == 1 else x; x = x[:max(0, n-i)]; Y[i:i+len(x)] += x*g
    for a, d, g in P:   # готовая дорожка середины и финала
        if g[0] == 'old' or g[0] == 'night':
            b = g[2] if g[0] == 'old' else TN; e = b+d if g[0] == 'old' else s.END; x = m[int(b*sr):int(e*sr)].astype(float).copy(); r = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1])/(.012*sr)); put(a, x*r[:, None])
    boom = lambda a, f=50, g=.5, k=5: put(a, np.sin(2*np.pi*(f*w0+f*.14*(1-np.exp(-w0*28))))*np.exp(-w0*k), g); tick = lambda a, g=.14, f=1700: put(a, (np.sin(2*np.pi*f*w0)*np.exp(-w0*95)+.5*np.sin(2*np.pi*f*.33*w0)*np.exp(-w0*60)), g)
    def wh(a, d=.5, g=.2): k = int(d*sr); x = np.fft.irfft(np.fft.rfft(rng.standard_normal(k))*np.exp(-((np.fft.rfftfreq(k, 1/sr)-700)/600)**2), k); put(max(0, a-d/2), x/abs(x).max()*np.sin(np.pi*np.arange(k)/k)**2, g)
    def pad(a, d, ks, g): w = np.arange(int(d*sr))/sr; put(a, sum(np.sin(2*np.pi*hz(k)*w)+.3*np.sin(4*np.pi*hz(k)*w) for k in ks)*np.minimum(w/.25, 1)*np.minimum((d-w)/.2, 1), g)
    E = {g[0]: (a, d) for a, d, g in P if g[0] != 'old'}; X = lambda k, o=0.: E[k][0]+o
    pad(0, X('slab'), (33, 45, 57, 60), .05); pad(X('slab'), 2.5, (45, 57, 60, 64), .05); pad(X('wires', .3), 3.0, (33, 34, 57), .08); pad(X('dive'), 3.1, (41, 57, 60, 65), .05); pad(X('edges', .9), 1.9, (33, 34, 57), .08); pad(X('mid', .2), 3.3, (48, 60, 64, 67), .055)
    for k in ('car', 'slab', 'dive', 'road', 'mid'): wh(X(k)); boom(X(k, .03), 48, .4)
    [tick(X('wires', .45+i*.055), .1, 700+i*18) for i in range(36)]; [boom(a, 44, .55, 4) for a in (X('wires', 1.3), X('edges', 1.2), X('car', .8))]; [tick(X(g[0], g[7])) for a, d, g in P if g[0] in E and g[7] < 5]; wh(X('dive', .9), 1.6, .4); [boom(X('edges', .3+i*.13), 95, .22, 14) for i in range(6)]; [tick(X('mid', .5+i*.1), .1, 900+40*i) for i in range(14)]; boom(X('mid', 2.0), 60, .5, 6)
    k0 = X('slab')
    while k0 < X('mid', 3.4): boom(k0, 52, .26, 11); [put(k0+j*.25, (rng.standard_normal(1800)*np.exp(-np.arange(1800)/250)), .025) for j in (0, 1)]; k0 += .5
    Y = np.tanh(Y*1.1); Y *= np.minimum(1, (END-np.arange(n)/sr)/1.3).clip(0)[:, None]; return (Y/abs(Y).max()*.89).astype(np.float32)
if __name__ == '__main__':
    print('длина', round(END, 1), {g[0]: round(a, 1) for a, d, g in P})
    if OUT.endswith('.jpg'):
        ts = [float(x) for x in TS.split(',')] if TS else [a+d*f for a, d, g in P if g[0] != 'old' for f in (.3, .8)]+[P[9][0]+o for o in (-1., -.05, .1, .6)]; w = 480; c = 5; A = Image.new('RGB', (c*(w+4), math.ceil(len(ts)/c)*274)); [A.paste(draw(int(x*FPS)).resize((w, 270), Image.LANCZOS), (k % c*(w+4), k//c*274)) for k, x in enumerate(ts)]; A.save(OUT, quality=88); sys.exit()
    from multiprocessing import Pool
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', '44100', '-ac', '2', '-i', '-', OUT+'.wav'], input=music().tobytes(), check=True)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', OUT+'.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    with Pool(4) as po:
        for im in po.imap(draw, range(N), 8): p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait(); os.remove(OUT+'.wav'); print('готово')
