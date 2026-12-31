"""Всё ущелье квадратами в одних координатах (метры от 75,98; 42,605).
python3 tiles.py trace.npz TILECACHE OUT  -> near/ (500 м: высоты 5 м, вода, деревья, снимок 0,5 м), mid/ (2 км: 20 м, снимок 2 м), far (100 м, снимок 12 м), line.npz (дорога, рельсы)"""
import sys; from axis import *; from scipy import ndimage as ndi; from scipy.spatial import cKDTree; from multiprocessing import Pool
TR, T, OUT = dict(np.load(sys.argv[1])), os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]); [os.makedirs(f'{OUT}/{d}', exist_ok=True) for d in ('near', 'mid')]
_g = dict(__file__=HERE+'/../blender/prep.py'); cwd = os.getcwd(); exec(open(HERE+'/../blender/prep.py').read().split('out = {}')[0], _g); os.chdir(cwd); elev = _g['elev']; ll = lambda E, N: (LO+E/kx, LA+N/ky)
S, C, Hw = TR['s'], TR['c'], TR['h']; g1 = ndi.gaussian_filter1d; road = W(S, C); rz = g1(g1(elev(*ll(road[:, 0], road[:, 1]), 13), 18), 10)
wm = np.unpackbits(TR['water'], axis=1)[:, :600].astype(bool)[:TR['wshape'][0]]; P_ = TR['path']; pc = np.interp(P_[:, 0], S, C); ph = np.interp(P_[:, 0], S, Hw)
near_road = abs(P_[:, 1]-pc) < ph+16   # под мостами вода продолжается
for a, b in P_[near_road & (abs(P_[:, 1]-pc) < ph+16)]:
    if np.any((np.sign(P_[:, 1]-pc) != np.sign(P_[0, 1]-pc[0])) & (abs(P_[:, 0]-a) < 60)) and np.any((np.sign(P_[:, 1]-pc) == np.sign(P_[0, 1]-pc[0])) & (abs(P_[:, 0]-a) < 60)): j, i = int(a/2), int((b+450)/1.5); wm[max(0, j-6):j+7, max(0, i-9):i+10] = 1
# уровень воды по длине трассы: низ долины, не поднимается вниз по течению, под дорогой ниже полотна
sb = np.arange(0, len(wm)*2, 50.); lv = np.full(len(sb), np.nan)
for n, a in enumerate(sb):
    w = wm[int(a/2):int(a/2)+25]; j, i = np.nonzero(w)
    if len(j) > 40: p = W(a+j[::7]*2., -450+i[::7]*1.5); v = elev(*ll(p[:, 0], p[:, 1]), 13); lv[n] = np.percentile(v, 15); d = np.median(abs(-450+i*1.5-np.interp(a, S, C))); lv[n] = min(lv[n], np.interp(a, S, rz)-3.5-2.5*min(1, d/60))
k = ~np.isnan(lv); lv = np.interp(sb, sb[k], lv[k]); lv = np.minimum.accumulate(g1(lv, 4)[::-1])[::-1]; lv = g1(lv, 5)-.6
pw = W(P_[:, 0], P_[:, 1]); pw = np.stack([g1(pw[:, i], 2) for i in (0, 1)], 1); pl = np.interp(P_[:, 0], sb, lv); pl = g1(np.minimum.accumulate(g1(pl, 20)[::-1])[::-1], 12); tp = cKDTree(pw); te = cKDTree(pw[abs(P_[:, 1]) < 430])   # уровень вдоль самой реки
rs, ro = TR['rs'], TR['ro']; rail = W(rs, ro); bz = g1(elev(*ll(rail[:, 0], rail[:, 1]), 13), 14); r0 = np.interp(rs, S, rz); f = np.clip((abs(ro-np.interp(rs, S, C))-20)/45, 0, 1); lz = g1(r0+.4+f*np.clip(bz-r0-.4, -12, 30), 12)
fs = np.arange(-600, s[-1]-1, 2.); tree = cKDTree(W(fs, 0*fs)); tr = cKDTree(road); tl = cKDTree(rail)
def so(p): d, k = tree.query(p); v = p-W(fs[k], 0*k); ux_, uy_ = np.interp(fs[k], s, ux), np.interp(fs[k], s, uy); return fs[k]+v[:, 0]*ux_+v[:, 1]*uy_, v[:, 0]*uy_-v[:, 1]*ux_
rng = np.random.default_rng(3); NZ = ndi.gaussian_filter(rng.standard_normal((512, 512)), 1.6, mode='wrap'); NZ += 2.2*ndi.gaussian_filter(rng.standard_normal((512, 512)), 4, mode='wrap')*2.5; NZ /= NZ.std()
def level(p): d, k = tp.query(p, 8); w = 1/(d+3)**2; return (pl[k]*w).sum(1)/w.sum(1)
def ground(X, Y, cell):
    """высота земли с дорогой, рельсами и рекой; X, Y одного вида (любая сетка)"""
    Z = elev(*ll(X, Y), 13); Z = ndi.gaussian_filter(Z, 12/cell, mode='nearest') if cell < 12 else Z; gy, gx = np.gradient(Z, cell); sl = np.clip((np.hypot(gx, gy)-.45)/.6, 0, 1); p = np.c_[X.ravel(), Y.ravel()]; D, K = [v.reshape(X.shape) for v in tr.query(p)]; H = np.interp(S[K], S, Hw)+5
    if cell < 12: Z = Z+NZ[(np.round(Y/5).astype(int)) % 512, (np.round(X/5).astype(int)) % 512]*1.3*sl*np.clip((D-60)/60, 0, 1)   # лёгкая неровность скал: украшение, не съёмка
    sm = lambda b: b*b*(3-2*b); b = sm(np.clip((D-H-max(cell-5, 0))/34, 0, 1)); Z = Z*b+(rz[K]-.5)*(1-b); d1, k1 = [v.reshape(X.shape) for v in tl.query(p)]; b = sm(np.clip((d1-3.5)/16, 0, 1)); Z = np.where(D > H, Z*b+(lz[k1]-.5)*(1-b), Z)
    q, o = so(p); L = level(p).reshape(X.shape); j, i = np.round(q/2).astype(int), np.round((o+450)/1.5).astype(int); ok = (j >= 0) & (j < len(wm)) & (i >= 0) & (i < 600); w = np.zeros(len(p), bool); w[ok] = wm[j[ok], i[ok]]; return Z, L, w.reshape(X.shape), D, d1, H
def near(t):
    f = f'{OUT}/near/{t[0]}_{t[1]}'
    x0, y0 = t[0]*500., t[1]*500.; M = 12; a = np.arange(-M, 101+M)*5.; X, Y = np.meshgrid(x0+a, y0+a); Z, L, w, D, d1, H = ground(X, Y, 5.)
    # вода по мелкой сетке: расстояние до берега
    b = np.arange(-60, 560, 2.5); XX, YY = np.meshgrid(x0+b, y0+b); q, o = so(np.c_[XX.ravel(), YY.ravel()]); j, i = np.round(q/2).astype(int), np.round((o+450)/1.5).astype(int); ok = (j >= 0) & (j < len(wm)) & (i >= 0) & (i < 600); w = np.zeros(len(q), bool); w[ok] = wm[j[ok], i[ok]]; w = w.reshape(XX.shape); sd = (ndi.distance_transform_edt(~w)-ndi.distance_transform_edt(w))*2.5 if w.any() else np.full(w.shape, 999.); sd = sd[::2, ::2][:len(a), :len(a)] if sd.shape[0] >= 2*len(a)-1 else sd[np.ix_(np.minimum(np.arange(len(a))*2, len(b)-1), np.minimum(np.arange(len(a))*2, len(b)-1))]
    sd = np.minimum(sd, te.query(np.c_[X.ravel(), Y.ravel()])[0].reshape(X.shape)-9)   # пороги с белой пеной: русло не прерывается
    bk = np.clip((sd-1)/15, 0, 1); bk = bk*bk*(3-2*bk); br = (D > H-1) | (sd < 9); Z = np.where(br & ((d1 > 4) | (sd < 4)), np.minimum(Z, (L-2)*(1-bk)+Z*bk), Z); c_ = slice(M, M+101); Z, L, sd, D, X, Y = [v[c_, c_] for v in (Z, L, sd, D, X, Y)]
    px = np.arange(1024)*500/1023.; im = np.asarray(Image.open(f+'.jpg').convert('RGB')) if os.path.exists(f+'.jpg') else sample(T, np.stack(np.meshgrid(x0+px, y0+500-px), -1), 18, ThreadPoolExecutor(5)); os.path.exists(f+'.jpg') or Image.fromarray(im).save(f+'.jpg', quality=90)
    # деревья по тёмной зелени
    v = im.astype(float); R_, G_, B_ = [ndi.uniform_filter(v[..., n], 7) for n in range(3)]; g = (G_-R_ > 12) & (G_-B_ > 6) & ((R_+G_+B_)/3 < 74); n = 12; den = g[:1020, :1020].reshape(85, n, 85, n).mean((1, 3)); r = np.random.default_rng(abs(t[0])*1000+abs(t[1])); jj, ii = np.nonzero((den > .55) & (r.random(den.shape) < .6)); tx, ty = (ii+r.random(len(ii)))*n*500/1023, 500-(jj+r.random(len(jj)))*n*500/1023; at = lambda A: ndi.map_coordinates(A, [ty/5, tx/5], order=1); k = (at(D) > np.interp(1, [0, 1], [0, 14])) & (at(sd) > 3) & (tl.query(np.c_[x0+tx, y0+ty])[0] > 6) if len(tx) else np.zeros(0, bool); col = np.array([v[int((500-b_)*1023/500), int(a_*1023/500)] for a_, b_ in zip(tx[k], ty[k])]).reshape(-1, 3)
    np.savez_compressed(f+'.npz', Z=Z.astype(np.float32), L=L.astype(np.float32), sd=sd.astype(np.float32), trees=np.c_[x0+tx[k], y0+ty[k], at(Z)[k], col].astype(np.float32) if len(tx) else np.zeros((0, 6), np.float32)); return int(k.sum())
def mid(t):
    f = f'{OUT}/mid/{t[0]}_{t[1]}'; x0, y0 = t[0]*2000., t[1]*2000.; a = np.arange(-2, 103)*20.; X, Y = np.meshgrid(x0+a, y0+a); Z, *_ = ground(X, Y, 20.); px = np.arange(1024)*2000/1023.; Image.fromarray(sample(T, np.stack(np.meshgrid(x0+px, y0+2000-px), -1), 16, ThreadPoolExecutor(5))).save(f+'.jpg', quality=88); np.savez_compressed(f+'.npz', Z=Z[2:103, 2:103].astype(np.float32))
def lists():
    c = lambda st, r: sorted({(int(i), int(j)) for e_, n_ in road[::10] for i in range(int((e_-r)//st), int((e_+r)//st)+1) for j in range(int((n_-r)//st), int((n_+r)//st)+1) if np.hypot(max(i*st-e_, e_-(i+1)*st, 0), max(j*st-n_, n_-(j+1)*st, 0)) < r}); return c(500, 480), c(2000, 2600)
if __name__ == '__main__':
    part = sys.argv[4] if len(sys.argv) > 4 else 'all'; A, B = lists(); print('ближних', len(A), 'средних', len(B), 'уровень воды', lv[0].round(), lv[-1].round(), 'дорога', rz[0].round(), rz[-1].round(), flush=True)
    if part == 'test': A = [t for t in A if any(np.hypot(*(np.array(t)*500+250-road[np.searchsorted(S, 30300+d)])) < 520 for d in (0, 400, 800))]; B = []; print(A)
    np.savez(f'{OUT}/line.npz', s=S, road=np.c_[road, rz], h=Hw, md=TR['md'], rail=np.c_[rail, lz], rs=rs, near=A, mid=B)
    todo = lambda L, d: [t for t in L if part in ('test', 'near') or not os.path.exists(f'{OUT}/{d}/{t[0]}_{t[1]}.npz')]
    with Pool(4) as p:
        n = 0
        for i, k in enumerate(p.imap_unordered(near, todo(A, 'near'), 2)): n += k; (i % 40 == 0) and print('ближний', i, flush=True)
        for i, k in enumerate(p.imap_unordered(mid, [] if part == 'near' else todo(B, 'mid'), 2)): (i % 40 == 0) and print('средний', i, flush=True)
    print('деревьев', n)
    if part != 'test' and not os.path.exists(f'{OUT}/far.npz'):
        x = np.arange(np.floor((road[:, 0].min()-16000)/2000)*2000, road[:, 0].max()+16000, 100.); y = np.arange(np.floor((road[:, 1].min()-14000)/2000)*2000, road[:, 1].max()+14000, 100.); X, Y = np.meshgrid(x, y); Z = elev(*ll(X, Y), 12); np.savez_compressed(f'{OUT}/far.npz', x=x, y=y, Z=Z.astype(np.float32)); a = np.arange(x[0], x[-1], 12.); b = np.arange(y[-1], y[0], -12.); im = np.concatenate([sample(T, np.stack(np.meshgrid(a, b[k:k+300]), -1), 13, ThreadPoolExecutor(8)) for k in range(0, len(b), 300)]); Image.MAX_IMAGE_PIXELS = None; Image.fromarray(im).save(f'{OUT}/far.jpg', quality=88); print('дальний', Z.shape, im.shape)
