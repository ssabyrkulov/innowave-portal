"""Дома по крышам на снимках ближних квадратов: python3 houses.py DATA -> houses.npy (x, y, ширина, длина, угол, высота, z, r, g, b)"""
import sys; from axis import *; from scipy import ndimage as ndi; from scipy.spatial import cKDTree; from multiprocessing import Pool
D = sys.argv[1]; L = dict(np.load(D+'/line.npz')); tr = cKDTree(L['road'][:, :2]); tl = cKDTree(L['rail'][:, :2]); px = 500/1023
# где на листах видны постройки: м от км 101 (от, до), вправо от оси (от, до); с 66,8 км (город) ищем везде
Z_ = [(-200, 420, -60, 110), (1440, 1640, 12, 130), (11080, 11330, 15, 90), (15880, 15960, -50, -10), (16600, 16800, 5, 60), (19800, 21540, -75, 85), (22780, 23000, 8, 60), (34430, 34730, -90, -18), (35250, 35450, -90, -18), (35730, 35920, -90, -18), (36520, 36700, -110, -40), (36750, 36900, 12, 60), (37040, 37180, -90, -18), (37820, 37980, -90, -18), (38150, 38270, -90, -18), (39470, 39650, -90, -20), (43680, 44010, -110, 100), (43900, 46600, 60, 450), (45540, 45930, -80, 60), (49210, 49300, -80, 60), (54700, 54820, -80, -12), (57100, 59000, 55, 330), (58800, 59900, 55, 440), (61850, 63100, 75, 180), (63600, 64000, 12, 110)]
road = L['road'][:, :2]; tn = np.gradient(road, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]
def zone(x, y, k): s_ = L['s'][k]; o = (x-road[k, 0])*tn[k, 1]-(y-road[k, 1])*tn[k, 0]; return s_ > 66800 or any(a <= s_ <= b and c <= o <= d for a, b, c, d in Z_)
def one(t):
    f = f'{D}/near/{t[0]}_{t[1]}'; d = np.load(f+'.npz'); im = np.asarray(Image.open(f+'.jpg')).astype(np.float32); v = ndi.uniform_filter(im, (3, 3, 1)); mx, mn = v.max(2), v.min(2); r, g, b = v[..., 0], v[..., 1], v[..., 2]
    loc = ndi.uniform_filter(v.mean(2)[::4, ::4], 25).repeat(4, 0).repeat(4, 1)[:1024, :1024]; white = ((mn > 172) & (mx-mn < 34)) | ((loc < 118) & (v.mean(2) > loc+30) & (mn > 100) & (mx-mn < 50)); blue = (b-r > 8) & (mx > 105) & (g-r < 60) & (g+b-2*r > 14); red = (r-g > np.where(loc < 118, 48, 62)) & (r > 125) & (abs(g-b) < 38); gy, gx = np.gradient(ndi.gaussian_filter(d['Z'], 1), 5.); sl = np.hypot(gx, gy); out = []
    for m in (white, blue, red):
        m = ndi.binary_opening(ndi.binary_closing(m, np.ones((3, 3))), np.ones((7, 7))); lab, n = ndi.label(m)
        for k, s_ in enumerate(ndi.find_objects(lab), 1):
            j, i = np.nonzero(lab[s_] == k); A = len(j)*px*px
            if A < 34 or A > 2600: continue
            q = np.c_[i, -j]*px; c = q.mean(0); best = min(((np.ptp(q@[math.cos(a), math.sin(a)])*np.ptp(q@[-math.sin(a), math.cos(a)]), a) for a in np.arange(0, math.pi/2, math.pi/36))); a = best[1]; u, w = q@[math.cos(a), math.sin(a)], q@[-math.sin(a), math.cos(a)]; W_, H_ = np.ptp(u)+px, np.ptp(w)+px
            if A/best[0] < .58 or min(W_, H_) < 4.2 or max(W_, H_)/min(W_, H_) > 7: continue
            cu, cw = (u.max()+u.min())/2, (w.max()+w.min())/2; x = t[0]*500+(s_[1].start)*px+cu*math.cos(a)-cw*math.sin(a); y = t[1]*500+500-(s_[0].start)*px+cu*math.sin(a)+cw*math.cos(a); jj, ii = int(np.clip((y-t[1]*500)/5, 0, 100)), int(np.clip((x-t[0]*500)/5, 0, 100))
            if sl[jj, ii] > .2 or d['sd'][jj, ii] < 22: continue
            dr, kr = tr.query((x, y))
            if not zone(x, y, kr) or dr < np.interp(L['s'][kr], L['s'], L['h'])+4+min(W_, H_)/2 or tl.query((x, y))[0] < 7: continue
            out.append((x, y, W_, H_, a, 3.0 if A < 260 else 5.5, d['Z'][jj, ii], *np.median(im[s_][lab[s_] == k], 0), L['s'][kr]))
    return out
if __name__ == '__main__':
    with Pool(4) as p: R_ = [h for o in p.imap_unordered(one, [tuple(t) for t in L['near']], 8) for h in o]
    R_ = np.array(R_)
    # одиночные светлые пятна вдали от других построек чаще камни и отмели: оставляем только группы
    n = cKDTree(R_[:, :2]).query_ball_point(R_[:, :2], 130, return_length=True); keep = (n >= np.where(R_[:, -1] < 66000, 1, 4)); R_ = R_[keep]; np.save(D+'/houses.npy', R_); k, c = np.unique((101+R_[:, -1]//1000).astype(int), return_counts=True); print('домов', len(R_), dict(zip(k.tolist(), c.tolist())))
