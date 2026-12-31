"""Спутниковый снимок Esri на местный макет точки: python3 photo_tex.py PREPDIR KM OUTDIR  -> KM_near.jpg (0,4 м) и KM_far.jpg (4 м), границы в KM_tex.json"""
import sys, os, math, json, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); PP, KM, OUT = os.path.abspath(sys.argv[1]), int(sys.argv[2]), os.path.abspath(sys.argv[3]); os.makedirs(OUT+'/t', exist_ok=True); sys.path.insert(0, HERE); from points_data import P
os.chdir(HERE+'/../../boom-flyover'); ns = {}; exec(open('make_tour.py').read().split('# когда загорается')[0], ns); at, K0 = ns['at'], ns['K0']
R = 6371008.8; LO, LA = 75.98, 42.605; kx = math.radians(1)*R*math.cos(math.radians(LA)); ky = math.radians(1)*R; d = np.load(f'{PP}/{KM}.npz'); q = P[KM]; cam = q['cam']
s = np.arange(0, 1500, 10.); g = np.array([at(K0+(KM-101)*1000+cam+v)[:2] for v in np.arange(-30, 1530, 10.)]); g = np.c_[(g[:, 0]-LO)*kx, (g[:, 1]-LA)*ky]; g = np.stack([np.convolve(g[:, i], np.ones(5)/5, 'same') for i in (0, 1)], 1); t = np.gradient(g, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; A = np.array(q['road'], float); c = np.interp(s+cam, A[:, 0], A[:, 1]); G = g[3:3+len(s)]+np.c_[t[3:3+len(s), 1], -t[3:3+len(s), 0]]*c[:, None]
L = np.stack([np.interp(s, d['s'], d['road'][:, i]) for i in (0, 1)], 1); a, b = L.mean(0), G.mean(0); U, _, V = np.linalg.svd((L-a).T@(G-b)); M = V.T@np.diag([1, np.sign(np.linalg.det(V.T@U.T))])@U.T; res = np.linalg.norm((L-a)@M.T+b-G, axis=1); print('совмещение, м:', res.mean().round(1), res.max().round(1))
def get(k):
    p = f'{OUT}/t/{k[2]}_{k[0]}_{k[1]}.jpg'
    if not os.path.exists(p):
        for i in range(4):
            try: b_ = urllib.request.urlopen(urllib.request.Request(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{k[2]}/{k[1]}/{k[0]}', headers={'User-Agent': 'map-client'}), timeout=20).read(); break
            except Exception as e: err = e
        else: raise err
        open(p, 'wb').write(b_)
    return k, np.asarray(Image.open(p).convert('RGB'))
def make(name, x0, x1, y0, y1, px, Z):
    xs = np.arange(x0, x1, px); ys = np.arange(y1, y0, -px); X, Y = np.meshgrid(xs, ys); p = np.stack([X-a[0], Y-a[1]], -1)@M.T+b; m = 2**Z*256; lo = LO+p[..., 0]/kx; la = np.radians(LA+p[..., 1]/ky); u = (lo+180)/360*m-.5; v = (1-np.log(np.tan(la)+1/np.cos(la))/math.pi)/2*m-.5; tx0, ty0 = int(u.min()//256), int(v.min()//256); tx1, ty1 = int(u.max()//256)+1, int(v.max()//256)+1; mos = np.zeros(((ty1-ty0+1)*256, (tx1-tx0+1)*256, 3), np.uint8)
    need = np.unique(np.stack([u//256, v//256], -1).reshape(-1, 2).astype(int)[::7], axis=0)
    for k, im in ThreadPoolExecutor(16).map(get, [(int(i), int(j), Z) for i, j in need]): mos[(k[1]-ty0)*256:(k[1]-ty0+1)*256, (k[0]-tx0)*256:(k[0]-tx0+1)*256] = im
    u -= tx0*256; v -= ty0*256; i, j = np.floor(v).astype(int).clip(0, mos.shape[0]-2), np.floor(u).astype(int).clip(0, mos.shape[1]-2); fu, fv = (u-j)[..., None], (v-i)[..., None]; im = (mos[i, j]*(1-fu)+mos[i, j+1]*fu)*(1-fv)+(mos[i+1, j]*(1-fu)+mos[i+1, j+1]*fu)*fv; Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(f'{OUT}/{KM}_{name}.jpg', quality=93); print(name, im.shape, 'плиток', len(need)); return [x0, y0, x1-x0, y1-y0]
json.dump(dict(near=make('near', -600, 600, -260, 1800, .4, 18), far=make('far', -7000, 7000, -700, 13000, 4., 15)), open(f'{OUT}/{KM}_tex.json', 'w'))
