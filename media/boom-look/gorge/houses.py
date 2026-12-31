"""Дома по крышам на снимках ближних квадратов: python3 houses.py DATA -> houses.npy (x, y, ширина, длина, угол, высота, z, r, g, b)"""
import sys; from axis import *; from scipy import ndimage as ndi; from scipy.spatial import cKDTree; from multiprocessing import Pool
D = sys.argv[1]; L = dict(np.load(D+'/line.npz')); tr = cKDTree(L['road'][:, :2]); tl = cKDTree(L['rail'][:, :2]); px = 500/1023
def one(t):
    f = f'{D}/near/{t[0]}_{t[1]}'; d = np.load(f+'.npz'); im = np.asarray(Image.open(f+'.jpg')).astype(np.float32); v = ndi.uniform_filter(im, (3, 3, 1)); mx, mn = v.max(2), v.min(2); r, g, b = v[..., 0], v[..., 1], v[..., 2]
    white = (mn > 172) & (mx-mn < 34); blue = (b-r > 12) & (mx > 105) & (g-r < 60); red = (r-g > 62) & (r > 125) & (abs(g-b) < 38); gy, gx = np.gradient(ndi.gaussian_filter(d['Z'], 1), 5.); sl = np.hypot(gx, gy); out = []
    for m in (white, blue, red):
        m = ndi.binary_opening(ndi.binary_closing(m, np.ones((3, 3))), np.ones((7, 7))); lab, n = ndi.label(m)
        for k, s_ in enumerate(ndi.find_objects(lab), 1):
            j, i = np.nonzero(lab[s_] == k); A = len(j)*px*px
            if A < 34 or A > 2600: continue
            q = np.c_[i, -j]*px; c = q.mean(0); best = min(((np.ptp(q@[math.cos(a), math.sin(a)])*np.ptp(q@[-math.sin(a), math.cos(a)]), a) for a in np.arange(0, math.pi/2, math.pi/36))); a = best[1]; u, w = q@[math.cos(a), math.sin(a)], q@[-math.sin(a), math.cos(a)]; W_, H_ = np.ptp(u)+px, np.ptp(w)+px
            if A/best[0] < .62 or min(W_, H_) < 4.2 or max(W_, H_)/min(W_, H_) > 7: continue
            cu, cw = (u.max()+u.min())/2, (w.max()+w.min())/2; x = t[0]*500+(s_[1].start)*px+cu*math.cos(a)-cw*math.sin(a); y = t[1]*500+500-(s_[0].start)*px+cu*math.sin(a)+cw*math.cos(a); jj, ii = int(np.clip((y-t[1]*500)/5, 0, 100)), int(np.clip((x-t[0]*500)/5, 0, 100))
            if sl[jj, ii] > .2 or d['sd'][jj, ii] < 22: continue
            dr, kr = tr.query((x, y))
            if dr < np.interp(L['s'][kr], L['s'], L['h'])+4+min(W_, H_)/2 or tl.query((x, y))[0] < 7: continue
            out.append((x, y, W_, H_, a, 3.0 if A < 260 else 5.5, d['Z'][jj, ii], *np.median(im[s_][lab[s_] == k], 0), L['s'][kr]))
    return out
if __name__ == '__main__':
    with Pool(4) as p: R_ = [h for o in p.imap_unordered(one, [tuple(t) for t in L['near']], 8) for h in o]
    R_ = np.array(R_)
    # одиночные светлые пятна вдали от других построек чаще камни и отмели: оставляем только группы
    n = cKDTree(R_[:, :2]).query_ball_point(R_[:, :2], 130, return_length=True); keep = (n >= 4); R_ = R_[keep]; np.save(D+'/houses.npy', R_); k, c = np.unique((101+R_[:, -1]//1000).astype(int), return_counts=True); print('домов', len(R_), dict(zip(k.tolist(), c.tolist())))
