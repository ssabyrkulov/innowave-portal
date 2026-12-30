"""Рельеф и трасса Боома для макета: python3 prep.py OUT.npz
Высоты: открытые тайлы AWS Terrain (terrarium). Трасса: ../boom-flyover. Русло реки проведено по самым низким точкам рельефа (приближённо)."""
import sys, os, json, math, io, heapq, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); FLY = os.path.join(HERE, '../../boom-flyover'); os.chdir(FLY)
ns = {}; exec(open('make_tour.py').read().split('# когда загорается')[0], ns); at, K0 = ns['at'], ns['K0']
CACHE = os.path.join(FLY, '.dem-cache'); os.makedirs(CACHE, exist_ok=True); R = 6371008.8
def tile(a):
    z, x, y = a; p = f'{CACHE}/{z}_{x}_{y}.png'
    if not os.path.exists(p):
        b = urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png', timeout=30).read(); open(p, 'wb').write(b)
    i = np.asarray(Image.open(p).convert('RGB')).astype(float); return a, i[..., 0]*256+i[..., 1]+i[..., 2]/256-32768
def elev(lo, la, z):
    n = 2**z*256; fx = (lo+180)/360*n-.5; r = np.radians(la); fy = (1-np.log(np.tan(r)+1/np.cos(r))/math.pi)/2*n-.5
    x0, x1, y0, y1 = [int(v)//256 for v in (fx.min(), fx.max()+1, fy.min(), fy.max()+1)]
    T = dict(ThreadPoolExecutor(12).map(tile, [(z, x, y) for x in range(x0, x1+1) for y in range(y0, y1+1)]))
    A = np.block([[T[(z, x, y)] for x in range(x0, x1+1)] for y in range(y0, y1+1)]); fx = fx-x0*256; fy = fy-y0*256
    X = np.floor(fx).astype(int); Y = np.floor(fy).astype(int); tx, ty = fx-X, fy-Y
    return A[Y, X]*(1-tx)*(1-ty)+A[Y, X+1]*tx*(1-ty)+A[Y+1, X]*(1-tx)*ty+A[Y+1, X+1]*tx*ty
out = {}
# ---- весь участок ----
LO, LA = 75.98, 42.605; kx = math.radians(1)*R*math.cos(math.radians(LA)); ky = math.radians(1)*R
road = np.array([at(K0+s) for s in range(0, 71001, 25)]); rx, ry = (road[:, 0]-LO)*kx, (road[:, 1]-LA)*ky
x = np.arange(rx.min()-3500, rx.max()+7500, 60); y = np.arange(ry.min()-3500, ry.max()+3000, 60); X, Y = np.meshgrid(x, y); Z = elev(LO+X/kx, LA+Y/ky, 12)
rz = elev(road[:, 0], road[:, 1], 12)
print('весь участок', X.shape, 'высоты', Z.min().round(), Z.max().round(), 'дорога', rz[0].round(), rz[-1].round())
# русло: дерево стока от самой низкой точки у северо-западного конца
def trace(Z, seed, start):
    H, W = Z.shape; par = np.full((H, W, 2), -1); done = np.zeros((H, W), bool); q = [(Z[seed], seed)]; done[seed] = 1
    while q:
        h, (j, i) = heapq.heappop(q)
        if (j, i) == start: break
        for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            u, v = j+a, i+b
            if 0 <= u < H and 0 <= v < W and not done[u, v]: done[u, v] = 1; par[u, v] = (j, i); heapq.heappush(q, (max(h, Z[u, v]), (u, v)))
    P = [start]
    while P[-1] != seed: P.append(tuple(par[P[-1]]))
    return np.array(P)
j0, i0 = np.searchsorted(y, ry[0]), np.searchsorted(x, rx[0]); wj, wi = slice(j0-30, j0+66), slice(0, i0); s = np.unravel_index(np.argmin(Z[-1:, :i0+40]), (1, i0+40)); edge = [(Z[j, 0], (j, 0)) for j in range(len(y)) if y[j] > ry[0]-3000]+[(Z[-1, i], (len(y)-1, i)) for i in range(i0+40)]
seed = min(edge)[1]; k = 59000//25; st = (np.searchsorted(y, ry[k])-6, np.searchsorted(x, rx[k])); st = min(((Z[a, b], (a, b)) for a in range(st[0]-20, st[0]+20) for b in range(st[1]-10, st[1]+10)))[1]
P = trace(Z, seed, st); river = np.stack([x[P[:, 1]], y[P[:, 0]]], 1); print('река: точек', len(P), 'исток', st, 'медиана расстояния до дороги, м', np.median([np.hypot(rx-a, ry-b).min() for a, b in river[::20]]).round())
out.update(x=x, y=y, Z=Z, rx=rx, ry=ry, rz=rz, river=river)
# ---- где скала с одной стороны, а река с другой ----
def frame(km, L=60):
    s = K0+(km-101)*1000; a, b = at(s-L), at(s+L); lo, la = at(s); t = np.array([(b[0]-a[0])*kx, (b[1]-a[1])*ky]); t /= np.hypot(*t); return lo, la, t
if len(sys.argv) > 2:
    best = []
    for km in np.arange(104, 152, .1):
        lo, la, t = frame(km); o = np.arange(-120, 121, 10.); n = np.array([t[1], -t[0]]); h = elev(lo+o*n[0]/kx, la+o*n[1]/ky, 13); c = h[12]
        l, r = h[4]-c, h[20]-c; best.append((min(max(l, r), 70)+min(60, -3*min(l, r)), round(float(km), 1), round(l), round(r)))
    print('кандидаты разреза (км, слева +80 м, справа)', sorted(best)[::-1][:12])
# ---- местные сцены: ось y вдоль дороги, метры ----
SAT = json.load(open(os.path.join(HERE, 'km127-satellite.json')))
for name, km, xr, yr, st in (('real', 127.5, (-1000, 1000), (-900, 3200), 8), ('in', 127.5, (-1000, 1000), (-900, 3200), 8), ('cut', float(os.environ.get('CUT', 122.6)), (-130, 130), (-90, 130), 3), ('exit', 168.3, (-3500, 6500), (-500, 11000), 25)):
    lo, la, t = frame(km); n = np.array([t[1], -t[0]]); x = np.arange(xr[0], xr[1]+1, st, float); y = np.arange(yr[0], yr[1]+1, st, float); X, Y = np.meshgrid(x, y)
    E = X*n[0]+Y*t[0]; N = X*n[1]+Y*t[1]; Z = elev(lo+E/kx, la+N/ky, 13)
    p = np.array([at(K0+(km-101)*1000+s) for s in range(-600, 13000, 5) if K0+(km-101)*1000+s < K0+72000]); e, m = (p[:, 0]-lo)*kx, (p[:, 1]-la)*ky
    # плавная ось и плавный продольный профиль
    ker = np.ones(17)/17; sm = lambda v, k=ker: np.convolve(np.pad(v, len(k)//2, 'edge'), k, 'valid'); e, m = sm(e), sm(m); h = sm(sm(elev(lo+e/kx, la+m/ky, 13), np.ones(61)/61), np.ones(31)/31)
    r = np.stack([e*n[0]+m*n[1], e*t[0]+m*t[1], h], 1); z0 = h[120]; Z -= z0; r[:, 2] -= z0
    r0 = r.copy(); r = r[(r[:, 1] > yr[0]-50) & (r[:, 1] < yr[1]+50) & (abs(r[:, 0]) < xr[1]+50)]
    if name == 'real':   # ось дороги, река и рельсы по спутниковому снимку
        q = np.array(SAT['road'])
        i = [int(np.hypot(*(r0[:, :2]-a).T).argmin()) for a in q]; r = np.c_[q, sm(r0[i, 2], np.ones(31)/31)]; r[:15, 2] = r[15, 2]; r[-15:, 2] = r[-16, 2]
    D = np.full(X.shape, 1e9); K = np.zeros(X.shape, int)
    for a in range(0, len(r), 2):
        d = np.hypot(X-r[a, 0], Y-r[a, 1]); w = d < D; D[w] = d[w]; K[w] = a
    # полотно: полка ±17 м, дальше сопряжение с рельефом
    q = np.clip((D-17)/(38 if name != 'exit' else 60), 0, 1); q = q*q*(3-2*q); Z = Z*q+(r[K, 2]-.4)*(1-q)
    # русло внутри сцены: самый низкий путь снизу вверх, не ближе 34 м к оси
    riv = np.zeros((0, 3))
    if name == 'real':
        v, hw, rl = np.array(SAT['river']), np.array(SAT['river_half']), np.array(SAT['rail']); near = lambda P, Q: np.array([np.hypot(*(Q[:, :2]-a).T).argmin() for a in P])
        def dist(P, w):
            d = np.full(X.shape, 1e9); k = np.zeros(X.shape, int)
            for a in range(len(P)): e_ = np.hypot(X-P[a, 0], Y-P[a, 1]); u = e_ < d; d[u] = e_[u]; k[u] = a
            return d, k
        rz = r[near(rl, r), 2]; far = np.clip((np.hypot(*(rl-r[near(rl, r), :2]).T)-18)/40, 0, 1); gz = np.array([Z[np.clip(np.searchsorted(y, b), 0, len(y)-1), np.clip(np.searchsorted(x, a), 0, len(x)-1)] for a, b in rl]); lz = rz+1.2+far*np.clip(sm(gz, np.ones(41)/41)[:len(gz)]-rz, -4, 12); lz = sm(lz, np.ones(25)/25); rail = np.c_[rl, lz]
        d1, k1 = dist(rail, 0); q = np.clip((d1-5)/22, 0, 1); q = q*q*(3-2*q); Z = np.where(D > 14, Z*q+(rail[k1, 2]-.5)*(1-q), Z)
        wz = sm(np.minimum(r[near(v, r), 2]-7, 1e9), np.ones(41)/41); d2, k2 = dist(v, 0); q = np.clip((d2-hw[k2]-1)/14, 0, 1); q = q*q*(3-2*q); Z = np.where((D > 13) & (d1 > 5), np.minimum(Z, (wz[k2]-2)*(1-q)+Z*q), Z); riv = np.c_[v, wz]; out['real_half'], out['real_rail'] = hw, rail
    elif name != 'exit':
        C = Z+np.where(D < 36, 400, 0); H, W = C.shape; c = C[0].copy(); B = np.zeros((H, W), int); S = 3
        for j in range(1, H):
            opt = np.stack([np.roll(c, s)+abs(s)*1.5+(1e6*((np.arange(W)-s < 0) | (np.arange(W)-s >= W))) for s in range(-S, S+1)]); a = opt.argmin(0); B[j] = np.arange(W)-(a-S); c = opt.min(0)+C[j]
        i = int(c.argmin()); path = [i]
        for j in range(H-1, 0, -1): i = B[j, i]; path.append(i)
        g = max(5, int(90/st)) | 1; px = x[path[::-1]]; px = sm(sm(px, np.ones(g)/g), np.ones(g)/g); pz = np.array([Z[j, np.clip(np.searchsorted(x, px[j]), 0, W-1)] for j in range(H)]); pz = np.minimum(pz, np.interp(y, *(lambda u: (u[:, 1], u[:, 2]))(r[np.argsort(r[:, 1])]))-6); pz = sm(pz, np.ones(g)/g)
        dx = abs(X-px[:, None]); w = np.clip((dx-13)/16, 0, 1); w = w*w*(3-2*w); keep = D > 19; Zn = np.minimum(Z, (pz[:, None]-1.5)*(1-w)+Z*w); Z = np.where(keep, Zn, Z); riv = np.stack([px, y, pz], 1)
    print(name, 'км', km, X.shape, 'высоты', Z.min().round(), Z.max().round(), 'река x', riv[::max(1, len(riv)//8), 0].round() if len(riv) else '-')
    out.update({f'{name}_x': x, f'{name}_y': y, f'{name}_Z': Z, f'{name}_road': r, f'{name}_river': riv, f'{name}_z0': z0, f'{name}_frame': np.array([(lo-LO)*kx, (la-LA)*ky, t[0], t[1]]), f'{name}_D': D})
np.savez_compressed(sys.argv[1], **out)
