"""Где ставить опоры: места по краям дороги через 25 м, км 101–171,7.
python3 place.py trace.npz TILECACHE DATA OUT.npz     (DATA: line.npz, houses.npy)"""
import sys; args = sys.argv[1:]; sys.argv = ['x']+args[:3]; HERE_ = __import__('os').path.dirname(__import__('os').path.abspath(__file__))
exec(open(HERE_+'/tiles.py').read().split('def level')[0])
D, OUTF = args[2], args[3]; H_ = np.load(D+'/houses.npy'); ht = cKDTree(H_[:, :2])
st = np.arange(0, 70700, 25.); c, h = np.interp(st, S, C), np.interp(st, S, Hw); off = np.r_[1:60.]   # м от кромки асфальта наружу
res = {}
for sg, nm in ((-1, 'L'), (1, 'R')):
    o = c[:, None]+sg*(h[:, None]+off[None]); p = W(np.repeat(st, len(off)), o.ravel()); z = elev(*ll(p[:, 0], p[:, 1]), 13).reshape(o.shape)
    e = W(st, c+sg*h); pr = W(st, c+sg*(h+2)); z0 = np.interp(st, S, rz)
    slope = (z[:, 29]-z[:, 1])/28.; slope = ndi.median_filter(slope, 5)             # уклон поперёк, 2–30 м от кромки: + вверх, - вниз; высоты около 30 м на точку
    far = (z[:, 58]-z[:, 1])/57.
    # рельсы: расстояние от кромки до оси пути с этой стороны
    drl, k = tl.query(e); side = np.sign(np.interp(st, rs, ro)-c); rail_d = np.where((side == sg) & (st > rs[0]) & (st < rs[-1]), drl, 999.)
    # вода: первая мокрая точка наружу
    j = np.clip((st/2).astype(int), 0, len(wm)-1)[:, None]; oo = c[:, None]+sg*(h[:, None]+np.arange(0, 120, 1.)[None]); i = np.clip(np.round((oo+450)/1.5).astype(int), 0, 599); wet = wm[np.repeat(j, oo.shape[1], 1), i]; wat = np.where(wet.any(1), wet.argmax(1), 999.)
    wat = ndi.minimum_filter(ndi.median_filter(wat, 3), 1)
    # дома: ближайшая стена от линии опоры
    q = ht.query_ball_point(pr, 45); bd = np.full(len(st), 999.)
    for n, L_ in enumerate(q):
        for b in L_:
            v = H_[b, :2]-e[n]; t = W(np.array([st[n]]), np.array([c[n]+sg*(h[n]+1)]))[0]-e[n]; lat = v@t
            if lat > 0: bd[n] = min(bd[n], lat-min(H_[b, 2:4])/2)
    res.update({nm+'slope': slope, nm+'far': far, nm+'rail': rail_d, nm+'wat': wat, nm+'bld': bd})
# радиус в плане и уклон
pt = W(st, c); ps = np.stack([ndi.gaussian_filter1d(pt[:, i], 2.5) for i in (0, 1)], 1); d1_, d2_ = np.gradient(ps, 25., axis=0), np.gradient(np.gradient(ps, 25., axis=0), 25., axis=0); curv = (d1_[:, 0]*d2_[:, 1]-d1_[:, 1]*d2_[:, 0]); res['R'] = 1/np.maximum(abs(curv), 1e-5)
zz = np.interp(st, S, rz); res['grade'] = np.gradient(ndi.gaussian_filter1d(zz, 10), 25.)*1000
br = np.array([bool(wm[min(int(a/2), len(wm)-1), np.clip(int((cc+450)/1.5)-3, 0, 599):int((cc+450)/1.5)+4].all()) for a, cc in zip(st, c)]); res['bridge'] = br
np.savez(OUTF, st=st, c=c, h=h, **res)
for nm in 'LR': print(nm, 'уклон', np.percentile(res[nm+'slope'], [5, 25, 50, 75, 95]).round(2), 'рельсы<15', (res[nm+'rail'] < 15).mean().round(2), 'вода<15', (res[nm+'wat'] < 15).mean().round(2), 'дом<8', (res[nm+'bld'] < 8).mean().round(3))
print('мосты км', np.unique((101+st[br]/1000).round(1))); print('R<600, м', (res['R'] < 600).sum()*25, 'R<300', (res['R'] < 300).sum()*25, 'уклон >40‰, м', (abs(res['grade']) > 40).sum()*25)
