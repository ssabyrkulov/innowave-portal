"""Снимки Esri, выпрямленные вдоль дороги, для точек через 10 км: python3 sat_all.py OUTDIR"""
import sys, os, math, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.abspath(sys.argv[1]); os.makedirs(OUT+'/t', exist_ok=True); os.chdir(HERE+'/../../boom-flyover'); ns = {}; exec(open('make_tour.py').read().split('# когда загорается')[0], ns); at, K0, cum = ns['at'], ns['K0'], ns['cum']
R = 6371008.8; LO, LA = 75.98, 42.605; kx = math.radians(1)*R*math.cos(math.radians(LA)); ky = math.radians(1)*R; Z = int(os.environ.get('Z', 18)); HW = float(os.environ.get('HW', 150)); S1 = float(os.environ.get('S1', 1700)); m = 2**Z*256; KMS = list(range(101, 172, 10)); o = np.arange(-HW, HW, HW/300)
def get(a):
    p = f'{OUT}/t/{Z}_{a[0]}_{a[1]}.jpg'
    if not os.path.exists(p): b = urllib.request.urlopen(urllib.request.Request(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{Z}/{a[1]}/{a[0]}', headers={'User-Agent': 'map-client'}), timeout=20).read(); open(p, 'wb').write(b)
    return a, np.asarray(Image.open(p).convert('RGB'))
if __name__ == '__main__':
    for km in KMS:
        s = np.arange(-300, min(S1, cum[-1]-K0-(km-101)*1000-10), 2.); q = np.array([at(K0+(km-101)*1000+v) for v in np.arange(s[0]-40, s[-1]+41, 2.)]); ker = np.ones(21)/21
        e, n = [np.convolve(np.pad((q[:, i]-c)*k, 10, 'edge'), ker, 'valid')[20:20+len(s)] for i, c, k in ((0, LO, kx), (1, LA, ky))]; ux, uy = np.gradient(e), np.gradient(n); l = np.hypot(ux, uy); ux /= l; uy /= l
        E = e[:, None]+uy[:, None]*o; N = n[:, None]-ux[:, None]*o; lo, la = LO+E/kx, np.radians(LA+N/ky); X = ((lo+180)/360*m).astype(int); Y = ((1-np.log(np.tan(la)+1/np.cos(la))/math.pi)/2*m).astype(int); need = {tuple(v) for v in np.unique(np.stack([X[::4, ::20]//256, Y[::4, ::20]//256], -1).reshape(-1, 2), axis=0).tolist()} | {tuple(v) for v in np.unique(np.stack([X//256, Y//256], -1).reshape(-1, 2), axis=0).tolist()}
        im = np.zeros(X.shape+(3,), np.uint8)
        for k, t in ThreadPoolExecutor(16).map(get, need): w = (X//256 == k[0]) & (Y//256 == k[1]); im[w] = t[Y[w] % 256, X[w] % 256]
        np.savez(f'{OUT}/{km}.npz', img=im, s=s, o=o, e=e, n=n, ux=ux, uy=uy)
    for a, ks in enumerate(()) if HW != 150 else enumerate((KMS[:4], KMS[4:])):
        W = Image.new('RGB', (4*610, 1040)); d = ImageDraw.Draw(W)
        for k, km in enumerate(ks):
            im = np.load(f'{OUT}/{km}.npz')['img'][::-1]; W.paste(Image.fromarray(im), (k*610, 40)); d.text((k*610+4, 2), f'km {km}', fill='white')
            for v in range(-150, 150, 25): d.text((k*610+(v+150)*2-6, 16), str(v), fill='yellow'); d.line((k*610+(v+150)*2, 30, k*610+(v+150)*2, 44), fill='yellow')
            H = len(im); [d.text((k*610+3, 40+H-1-j//2), str(j-300), fill='yellow') for j in range(100, 2*H, 100)]
        W.save(f'{OUT}/sheet{a}.jpg', quality=88)
