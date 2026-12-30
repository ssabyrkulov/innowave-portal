"""Местные макеты 1:1 для точек points_data: python3 points_prep.py SAT_NARROW SAT_WIDE OUTDIR  (снимки готовит sat_all.py)"""
import sys, os, math
import numpy as np
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from PIL import Image, ImageDraw
NAR, WID, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]; os.makedirs(OUT, exist_ok=True); HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from points_data import P
src = open(HERE+'/prep.py').read().split('out = {}')[0]; g = dict(__file__=HERE+'/prep.py'); exec(src, g); elev, at, K0 = g['elev'], g['at'], g['K0']; cum = g['ns']['cum']; R = 6371008.8; LO, LA = 75.98, 42.605; kx = math.radians(1)*R*math.cos(math.radians(LA)); ky = math.radians(1)*R
box = lambda v, n: np.convolve(np.pad(v, n//2, 'edge'), np.ones(n)/n, 'valid')
sat = lambda f, km: np.load(f'{f}/{km}.npz')
def grow(a, b, st, far, k=1.09):
    v = list(np.arange(a, b+.1, st)); lo, hi = [], []; d = st; p = v[-1]
    while p < far[1]: d *= k; p += d; hi.append(p)
    d = st; p = v[0]
    while p > far[0]: d *= k; p -= d; lo.append(p)
    return np.array(lo[::-1]+v+hi)
def one(km):
    q = P[km]; Lm = min(9000, cum[-1]-K0-(km-101)*1000-12); s = np.arange(-600, Lm, 2.); w = np.array([at(K0+(km-101)*1000+v)[:2] for v in np.arange(s[0]-20, s[-1]+21, 2.)]); e = box((w[:, 0]-LO)*kx, 21)[10:10+len(s)]; n = box((w[:, 1]-LA)*ky, 21)[10:10+len(s)]
    ux, uy = np.gradient(e), np.gradient(n); l = np.hypot(ux, uy); ux /= l; uy /= l
    W = lambda S, O: np.stack([np.interp(S, s, e)+np.interp(S, s, uy)*O, np.interp(S, s, n)-np.interp(S, s, ux)*O], -1)
    # ось полотна: по серому цвету внутри коридора вокруг размеченного центра
    A = np.array(q['road'], float); c0, hw, md = [np.interp(s, A[:, 0], A[:, i]) for i in (1, 2, 3)]; z = sat(NAR, km); im = z['img'].astype(float); gray = 255-3*(im.max(2)-im.min(2))-.6*np.abs(im.mean(2)-125); zs, zo = z['s'], z['o']; best = []
    gray = ndi.uniform_filter1d(gray, 15, axis=0); C = np.cumsum(np.pad(gray, ((0, 0), (1, 0))), 1); f = lambda i, a, b: (C[i, int((b+150)*2)]-C[i, int((a+150)*2)])/max(1, (b-a)*2)
    for i, v in enumerate(zs): a = np.interp(v, s, c0); h = np.interp(v, s, hw); ds = np.arange(-4, 4.1, .5); best.append(ds[np.argmax([f(i, a+d-h, a+d+h)-.5*f(i, a+d-h-3, a+d-h)-.5*f(i, a+d+h, a+d+h+3)-abs(d)*1.5 for d in ds])])
    dv = box(box(ndi.median_filter(np.array(best), 61, mode='nearest'), 61), 41); c = c0+np.interp(s, zs, dv); print(km, 'поправка оси', dv.min().round(1), dv.max().round(1), end=' ')
    road = W(s, c); 
    cam = q['cam']; O = W(np.array([cam]), np.interp([cam], s, c))[0]; T = W(np.array([cam+320.]), np.interp([cam+320.], s, c))[0]-O; T /= np.hypot(*T); loc = lambda p: np.stack([(p[..., 0]-O[0])*T[1]-(p[..., 1]-O[1])*T[0], (p[..., 0]-O[0])*T[0]+(p[..., 1]-O[1])*T[1]], -1)
    ll = lambda p: (LO+p[..., 0]/kx, LA+p[..., 1]/ky); h = elev(*ll(road), 13); h = box(box(h, 151), 101); z0 = float(np.interp(cam, s, h)); r = np.c_[loc(road), h-z0]
    x = grow(-600, 600, 5, (-30000, 30000)); y = grow(-260, 2300, 5, (-700, 42000)); X, Y = np.meshgrid(x, y); E = O[0]+X*T[1]+Y*T[0]; N = O[1]-X*T[0]+Y*T[1]; ZZ = elev(LO+E/kx, LA+N/ky, 11); i = np.where(abs(x) < 2600)[0]; j = np.where(y < 6000)[0]; sl = np.ix_(j, i); near = elev(LO+E[sl]/kx, LA+N[sl]/ky, 13); m = np.clip(np.minimum((2600-abs(X[sl]))/600, (6000-Y[sl])/1200), 0, 1); ZZ[sl] = ZZ[sl]*(1-m)+near*m; Z = ZZ-z0
    cell = np.maximum(np.gradient(x)[None, :], np.gradient(y)[:, None]); pts = np.c_[X.ravel(), Y.ravel()]; D, K = [v.reshape(X.shape) for v in cKDTree(r[:, :2]).query(pts)]; lake = None
    if km == 171: lk = (Z < 1609-z0) & (X > 150); lk = ndi.gaussian_filter(lk.astype(float), 2.5); lake = 1607.8-z0; Z = Z*(1-np.clip(lk/.2, 0, 1))+(lake+(.5-lk)*8)*np.clip(lk/.2, 0, 1)
    H = hw[K]+5; b = np.clip((D-H-np.maximum(cell-5, 0))/34, 0, 1); b = b*b*(3-2*b); Z = Z*b+(r[K, 2]-.5)*(1-b); out = {}
    if q['rail']:
        a = np.array(q['rail'], float); S = np.arange(-300, 2600, 4.); o = box(np.interp(S, a[:, 0], a[:, 1]), 31); p = loc(W(S, o)); rz = np.interp(S, s, h)-z0; gz = ndi.map_coordinates(Z, [np.interp(p[:, 1], y, range(len(y))), np.interp(p[:, 0], x, range(len(x)))], order=1); f = np.clip((abs(o-np.interp(S, s, c))-20)/45, 0, 1); lz = box(box(rz+1+f*np.clip(box(gz, 61)-rz-1, -5, 14), 51), 31); out['rail'] = np.c_[p, lz]; d1, k1 = [v.reshape(X.shape) for v in cKDTree(p).query(pts)]; b = np.clip((d1-3.5)/16, 0, 1); b = b*b*(3-2*b); Z = np.where(D > H, Z*b+(lz[k1]-.5)*(1-b), Z)
    else: d1 = np.full(X.shape, 1e9)
    for t, v in enumerate(q['river']):
        a = np.array(v, float); u = np.r_[0, np.cumsum(np.hypot(*np.diff(a[:, :2], axis=0).T))]; k = np.arange(0, u[-1], 4.); from_ = __import__('scipy.interpolate', fromlist=['x']).PchipInterpolator(u, a); a = from_(k); p = loc(W(a[:, 0], a[:, 1])); hv = a[:, 2]; p = np.stack([box(p[:, 0], 15), box(p[:, 1], 15)], 1)
        gz = ndi.map_coordinates(ndi.minimum_filter(Z, 7), [np.interp(p[:, 1], y, range(len(y))), np.interp(p[:, 0], x, range(len(x)))], order=1, mode='nearest'); rd, rk = cKDTree(r[:, :2]).query(p); cap = r[rk, 2]-3-3*np.clip(rd/60, 0, 1); wz = np.minimum(box(gz, 101) if len(gz) > 101 else gz*0+gz.min(), cap)-1; wz = box(box(np.minimum(wz, cap-1), 151), 101) if len(wz) > 151 else wz*0+wz.min(); d2, k2 = [v.reshape(X.shape) for v in cKDTree(p).query(pts)]; b = np.clip((d2-hv[k2]-1)/15, 0, 1); b = b*b*(3-2*b); under = d2 < hv[k2]+9; Z = np.where(((D > H-1) | under) & (d1 > 4), np.minimum(Z, (wz[k2]-2)*(1-b)+Z*b), Z); out[f'river{t}'] = np.c_[p, wz]; out[f'half{t}'] = hv
    # деревья: тёмная зелень; дома: светлые и цветные пятна крыш
    G = sat(WID, km); im = G['img'].astype(float); gs, go = G['s'], G['o']; a, bl = np.meshgrid(go, gs); Rr, Gg, Bb = [ndi.uniform_filter(im[..., i], (3, 5)) for i in range(3)]; lum = (Rr+Gg+Bb)/3; green = (Gg-Rr > 15) & (Gg-Bb > 6) & (lum < 78); rnd = np.random.default_rng(km); cy, cx = 3, 6; HH, WW = [v//c*c for v, c in zip(green.shape, (cy, cx))]; den = green[:HH, :WW].reshape(HH//cy, cy, WW//cx, cx).mean((1, 3)); jj, ii = np.where((den > .55) & (rnd.random(den.shape) < .62)); sS = gs[0]+(jj*cy+rnd.uniform(0, cy, len(jj)))*2; oO = go[0]+(ii*cx+rnd.uniform(0, cx, len(ii)))*1.5; ro = np.interp(sS, s, c); rw = np.interp(sS, s, hw); k = (abs(oO-ro) > rw+3) & (sS > cam-60)
    tr = loc(W(sS[k], oO[k])); keep = np.ones(len(tr), bool)
    for t in range(len(q['river'])): keep &= cKDTree(out[f'river{t}'][:, :2]).query(tr)[0] > np.array([1])*(out[f'half{t}'].mean()+3)
    if q['rail']: keep &= cKDTree(out['rail'][:, :2]).query(tr)[0] > 5
    tr = tr[keep]; bs = []
    U = G if km in (141, 171, 161) else z; im = ndi.uniform_filter(U['img'].astype(float), (1, 3, 1)); us, uo = U['s'], U['o']; mx, mn = im.max(2), im.min(2); roof = ((mn > 158) | ((im[..., 2]-im[..., 0] > 14) & (mx > 120)) | ((im[..., 0]-im[..., 1] > 55) & (mx > 130))); reg = np.zeros(roof.shape, bool)
    for s0, s1, o0, o1 in q['build']: reg |= (us[:, None] >= s0) & (us[:, None] <= s1) & (uo[None] >= o0) & (uo[None] <= o1)
    cc = np.interp(us, s, c)[:, None]; reg &= abs(uo[None]-cc) > np.interp(us, s, hw)[:, None]+4; lab, nl = ndi.label(roof & reg); po = uo[1]-uo[0]
    for a, b in ndi.find_objects(lab):
        ls, lo_ = (a.stop-a.start)*2., (b.stop-b.start)*po
        if ls < 4 or lo_ < 4 or ls*lo_ < 36: continue
        for u in range(int(ls//32)+1):
            for v in range(int(lo_//40)+1):
                a0, a1 = a.start+u*16, min(a.stop, a.start+(u+1)*16); b0, b1 = b.start+int(v*40/po), min(b.stop, b.start+int((v+1)*40/po)); fr = (lab[a0:a1, b0:b1] > 0).mean() if a1 > a0 and b1 > b0 else 0
                if fr < .3: continue
                L1, L2 = (a1-a0)*2*max(.7, fr**.5), (b1-b0)*po*max(.7, fr**.5)
                if min(L1, L2) < 3.5: continue
                S_, O_ = us[0]+(a0+a1), uo[0]+(b0+b1)/2*po; pp = loc(W(np.array([S_, S_+4]), np.array([O_, O_]))); d = pp[1]-pp[0]; bs.append((*pp[0], L2, L1, math.atan2(-d[0], d[1]), 3.2 if L1*L2 < 260 else 6.5))
    bs = np.array(bs).reshape(-1, 6); gzf = lambda p: ndi.map_coordinates(Z, [np.interp(p[:, 1], y, range(len(y))), np.interp(p[:, 0], x, range(len(x)))], order=1)
    print('деревьев', len(tr), 'домов', len(bs), 'горы до', round(ZZ.max()), 'м, дорога', round(z0), 'м')
    np.savez_compressed(f'{OUT}/{km}.npz', x=x, y=y, Z=Z, road=r, s=s-cam, hw=hw, md=md, trees=np.c_[tr, gzf(tr)] if len(tr) else np.zeros((0, 3)), builds=np.c_[bs, gzf(bs)] if len(bs) else np.zeros((0, 7)), z0=z0, lake=np.array([lake if lake is not None else -1e9]), nriv=len(q['river']), **out)
    # контроль: разметка поверх снимка
    sh = Image.fromarray(G['img'][::-1]).resize((900, len(gs))); d = ImageDraw.Draw(sh); px = lambda S, O: (O+450, len(gs)-1-(S-gs[0])/2)
    for off in (-1, 1): d.line([px(a, b) for a, b in zip(s, c+off*hw) if gs[0] < a < gs[-1]], fill='orange')
    for v in q['river']: a = np.array(v, float); [d.line([px(p[0], p[1]+k*p[2]) for p in a], fill='cyan') for k in (-1, 1)]
    if q['rail']: d.line([px(*p) for p in q['rail']], fill='red')
    for a, b in list(zip(sS[k], oO[k]))[::3]: d.point(px(a, b), fill='yellow')
    sh.save(f'{OUT}/chk{km}.png')
if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(4) as p: p.map(one, list(P), chunksize=1)
    W = Image.new('RGB', (8*455, 725))
    for k, km in enumerate(P): i = Image.open(f'{OUT}/chk{km}.png'); W.paste(i.resize((450, i.height//2)), (k*455, 0))
    W.save(OUT+'/check.png')
