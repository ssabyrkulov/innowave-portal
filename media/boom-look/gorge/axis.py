"""Общая система для всего ущелья: метры от (75,98; 42,605), ось маршрута через 1 м. s = метры от км 101, o = метры вправо от оси (по ходу к Балыкчы)."""
import os, math, json, numpy as np, urllib.request, time
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); R = 6371008.8; LO, LA = 75.98, 42.605; kx = math.radians(1)*R*math.cos(math.radians(LA)); ky = math.radians(1)*R; K0 = 8388.
c = np.array(json.load(open(HERE+'/../../boom-flyover/route-osrm.geojson'))['geometry']['coordinates']); la = np.radians(c[:, 1]); lo = np.radians(c[:, 0])
h = np.sin(np.diff(la)/2)**2+np.cos(la[:-1])*np.cos(la[1:])*np.sin(np.diff(lo)/2)**2; cum = np.r_[0, np.cumsum(2*R*np.arcsin(np.sqrt(h)))]
s = np.arange(-600., math.floor(cum[-1]-K0)-1); box = lambda v, n: np.convolve(np.pad(v, n//2, 'edge'), np.ones(n)/n, 'valid')
e = box((np.interp(s+K0, cum, c[:, 0])-LO)*kx, 41); n = box((np.interp(s+K0, cum, c[:, 1])-LA)*ky, 41)
def tangent(e, n): a, b = np.gradient(e), np.gradient(n); l = np.hypot(a, b); return box(a/l, 21), box(b/l, 21)
ux, uy = tangent(e, n); l = np.hypot(ux, uy); ux /= l; uy /= l
def W(S, O): return np.stack([np.interp(S, s, e)+np.interp(S, s, uy)*O, np.interp(S, s, n)-np.interp(S, s, ux)*O], -1)
def merc(p, Z): m = 2**Z*256; lon = LO+p[..., 0]/kx; lat = np.radians(LA+p[..., 1]/ky); return (lon+180)/360*m, (1-np.log(np.tan(lat)+1/np.cos(lat))/math.pi)/2*m
def tile(T, Z, x, y):
    p = f'{T}/{Z}_{x}_{y}.jpg'
    if not os.path.exists(p):
        for i in range(5):
            try: b = urllib.request.urlopen(urllib.request.Request(f'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{Z}/{y}/{x}', headers={'User-Agent': 'map-client'}), timeout=20).read(); break
            except Exception as err: er = err; time.sleep(1+i)
        else: raise er
        q = f'{p}.{os.getpid()}'; open(q, 'wb').write(b); os.replace(q, p)
    return p
def sample(T, p, Z, pool):   # снимок в точках p (H,W,2)
    u, v = merc(p, Z); u -= .5; v -= .5; a, b = np.floor(u/256).astype(int), np.floor(v/256).astype(int); K = [(int(i), int(j)) for i, j in np.unique(np.stack([np.r_[a.ravel(), a.ravel()+0], np.r_[b.ravel(), b.ravel()]], 1), axis=0)]; x0, y0 = min(k[0] for k in K), min(k[1] for k in K); x1, y1 = max(k[0] for k in K)+1, max(k[1] for k in K)+1; M = np.zeros(((y1-y0+1)*256, (x1-x0+1)*256, 3), np.uint8)
    for k, f in zip(K, pool.map(lambda k: tile(T, Z, *k), K)): M[(k[1]-y0)*256:(k[1]-y0+1)*256, (k[0]-x0)*256:(k[0]-x0+1)*256] = np.asarray(Image.open(f).convert('RGB'))
    u -= x0*256; v -= y0*256; i, j = v.astype(int), u.astype(int); fu, fv = (u-j)[..., None].astype(np.float32), (v-i)[..., None].astype(np.float32); return ((M[i, j]*(1-fu)+M[i, j+1]*fu)*(1-fv)+(M[i+1, j]*(1-fu)+M[i+1, j+1]*fu)*fv+.5).astype(np.uint8)
