"""Трейлерный саундтрек для черновика «Боом» — синтез с нуля (numpy), 120 BPM, 60 с.
Удары, райзеры и тишина стоят ровно на тех же секундах, что и склейки (см. TrailerCut.jsx).
Выход: public/boom-trailer-music.wav (44.1 кГц, стерео)."""
import numpy as np, wave, sys
SR, DUR = 44100, 61.0
N = int(SR*DUR); L = np.zeros(N); R = np.zeros(N)
rng = np.random.default_rng(7)
T = lambda n: np.arange(n)/SR

def add(sig, t0, gain=1.0, pan=0.0):
    i = int(t0*SR); j = min(N, i+len(sig)); s = sig[:j-i]*gain
    L[i:j] += s*np.sqrt(0.5*(1-pan)); R[i:j] += s*np.sqrt(0.5*(1+pan))
def env(n, a=0.005, d=0.3):
    t = T(n); return np.minimum(1, t/a)*np.exp(-t/d)
def lp(x, k):   # простой однополюсный ФНЧ
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += k*(x[i]-acc); y[i] = acc
    return y
def lpf(x, k):  # быстрый ФНЧ через свёртку с экспонентой
    n = int(4/k); h = np.exp(-np.arange(n)*k); h /= h.sum()
    return np.convolve(x, h)[:len(x)]

def kick(g=1.0, d=0.45):
    n = int(SR*1.2); t = T(n); f = 45 + 90*np.exp(-t/0.04)
    return g*np.sin(2*np.pi*np.cumsum(f)/SR)*env(n, 0.002, d)
def braam(g=1.0, d=2.5, root=55.0):   # «брааам»: низкий аккорд пилой + перегруз + саб
    n = int(SR*(d+1)); t = T(n); s = np.zeros(n)
    for m, a in ((1, 1), (1.5, 0.6), (2, 0.5), (2.997, 0.3), (1.003, 0.8)):
        ph = (root*m*t) % 1.0; s += a*(2*ph-1)
    s = np.tanh(2.5*lpf(s, 0.02)) * env(n, 0.01, d*0.5)
    sub = np.sin(2*np.pi*np.cumsum(38 + 30*np.exp(-t/0.2))/SR)*env(n, 0.005, d*0.6)
    nz = lpf(rng.standard_normal(n), 0.15)*env(n, 0.001, 0.12)
    return g*(0.5*s + 0.9*sub + 0.5*nz)
def tick(g=0.25, f=3500):
    n = int(SR*0.05); t = T(n); return g*np.sin(2*np.pi*f*t)*env(n, 0.0005, 0.008)
def clap(g=0.5):
    n = int(SR*0.4); x = rng.standard_normal(n); x = x - lpf(x, 0.08)
    return g*x*env(n, 0.002, 0.09)
def whoosh(d=1.0, g=0.4, rev=False):
    n = int(SR*d); x = lpf(rng.standard_normal(n), 0.05); e = (np.linspace(0, 1, n)**3)
    s = x*e*g; return s[::-1] if rev else s
def riser(t0, t1, f0=180, f1=3300, g=0.35):
    n = int(SR*(t1-t0)); t = T(n); x = t/(t1-t0)
    f = f0*(f1/f0)**(x**1.6); ph = 2*np.pi*np.cumsum(f)/SR
    tone = np.sin(ph) + 0.4*np.sin(2*ph+0.3)
    nz = rng.standard_normal(n); nz = nz - lpf(nz, 0.02 + 0.3*x.mean())
    s = (0.6*tone*x**1.5 + 0.5*nz*x**2.5)*g
    add(s, t0, 1.0, -0.3); add(s*0.9, t0+0.012, 1.0, 0.3)
def drone(t0, t1, g=0.12, root=55.0, fade=2.0):
    n = int(SR*(t1-t0)); t = T(n)
    s = sum(np.sin(2*np.pi*root*m*t + np.sin(2*np.pi*0.07*m*t)*2) * a for m, a in ((1, 1), (2, 0.5), (3, 0.25), (1.5, 0.35)))
    wind = lpf(rng.standard_normal(n), 0.004)*6
    e = np.minimum(1, np.minimum(t/1.5, (t1-t0-t)/fade))
    add((s*0.6 + wind*0.4)*e*g, t0)
def bass_ostinato(t0, t1, g=0.22, root=55.0):
    t = t0
    while t < t1 - 0.01:
        n = int(SR*0.25); tt = T(n); ph = (root*tt) % 1.0
        add(np.tanh(3*lpf(2*ph-1, 0.05))*env(n, 0.003, 0.12)*g, t); t += 0.25

# --- вступление: слова ---
for t0, g in ((0.0, 0.5), (0.56, 0.35), (1.04, 0.25), (1.36, 0.35), (2.04, 0.6)):
    add(kick(g, 0.6), t0); add(tick(0.15, 2200), t0)
drone(0.0, 11.0, 0.24, 55, fade=3)
add(whoosh(1.2, 0.35), 9.8)
# --- главный удар вступления ---
add(braam(1.0, 3.0), 11.0); add(kick(1.0, 0.8), 11.0)
# --- акт 1: общий план, пульс ---
drone(11.4, 28.5, 0.09, 55)
for k in range(int((17.24-11.5)/1.0)+1):
    add(kick(0.55, 0.35), 11.5 + k*1.0)
for k in range(int((28.0-11.5)/0.25)):
    t = 11.5 + k*0.25; add(tick(0.10 if k % 2 else 0.18), t, pan=0.4 if k % 2 else -0.4)
# чередование кадров 17–27: удар на каждой склейке
CUTS1 = [17.24, 18.08, 18.56, 19.56, 20.04, 20.60, 21.08, 21.56, 22.04, 22.60, 23.04, 23.56, 23.80, 24.08, 24.56, 25.08, 25.48, 25.64, 25.80, 26.20, 26.44, 26.64, 26.84, 27.04, 27.20]
for c in CUTS1: add(kick(0.7, 0.3), c); add(clap(0.18), c)
riser(17.2, 27.44, 160, 3300, 0.3)
add(braam(0.9, 2.2, 55), 27.44)
# 29–31: тишина; обратный свист в 31.08
add(whoosh(0.9, 0.45, rev=False), 30.18)
# --- акт 2 ---
add(braam(0.8, 1.2, 55), 31.08)
drone(31.0, 47.3, 0.08, 55*1.2)   # на терцию выше — «надежда»
bass_ostinato(31.08, 47.24, 0.20, 55)
for k in range(int((47.24-31.08)/0.5)):
    t = 31.08 + k*0.5; add(kick(0.65, 0.28), t)
    if k % 2: add(clap(0.25), t)
for c in (31.52, 32.52, 33.48, 34.00, 36.56, 37.60, 38.52, 39.00, 39.28, 39.52, 41.56, 42.04, 42.60, 43.00):
    add(kick(0.9, 0.35), c); add(tick(0.2, 1500), c)
add(braam(0.7, 1.5, 55*1.2), 34.56)   # «25 метров»
add(braam(0.7, 1.2, 55), 39.60)
riser(37.0, 47.24, 200, 3500, 0.32)
for c in (46.32, 46.52, 46.72, 46.84, 46.96, 47.08):   # строб
    n = int(SR*0.06); add(rng.standard_normal(n)*env(n, 0.001, 0.02)*0.5, c)
# --- кульминация ---
add(braam(1.25, 3.5, 41.2), 47.24); add(kick(1.2, 1.0), 47.24); add(whoosh(0.5, 0.5), 46.74)
# 49–51.4 почти тишина; финальный низкий удар
add(braam(1.0, 6.0, 41.2), 51.38); add(kick(1.0, 1.5), 51.38)
drone(51.4, 60.5, 0.07, 41.2*1.5, fade=6)

# --- ревербератор: свёртка с затухающим шумом ---
def reverb(x, d=2.2, mix=0.28):
    n = int(SR*d); ir = rng.standard_normal(n)*np.exp(-T(n)/(d/5)); ir = lpf(ir, 0.25); ir /= np.abs(ir).sum()**0.5*8
    m = 1 << int(np.ceil(np.log2(len(x)+n)))
    y = np.fft.irfft(np.fft.rfft(x, m)*np.fft.rfft(ir, m), m)[:len(x)]
    return x*(1-mix) + y*mix*3
L2, R2 = reverb(L), reverb(R)
# тишина 29.0–31.0 и 49.0–51.3: гасим всё, кроме хвоста свиста
def duck(a, b, floor=0.02):
    i, j = int(a*SR), int(b*SR); r = int(0.25*SR)
    g = np.ones(N); g[i:j] = floor; g[i-r:i] = np.linspace(1, floor, r)
    for X in (L2, R2): X *= g
duck(29.0, 30.15); duck(49.0, 51.30, 0.05)
mx = max(np.abs(L2).max(), np.abs(R2).max())
L2, R2 = np.tanh(1.2*L2/mx)/np.tanh(1.2)*0.9, np.tanh(1.2*R2/mx)/np.tanh(1.2)*0.9
fo = int(SR*1.5); L2[-fo:] *= np.linspace(1, 0, fo); R2[-fo:] *= np.linspace(1, 0, fo)
out = sys.argv[1] if len(sys.argv) > 1 else 'public/boom-trailer-music.wav'
with wave.open(out, 'w') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.stack([L2, R2], 1)*32767).astype(np.int16).tobytes())
print('ok', out)
