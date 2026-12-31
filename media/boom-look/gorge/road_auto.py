"""Полотно дороги на снимках: центр и полуширина через 10 м. python3 road_auto.py STRIPS OUT.npz"""
import sys; from axis import *; from scipy import ndimage as ndi; from multiprocessing import Pool
sys.path.insert(0, HERE+'/../blender'); from points_data import P as KN
D, OUT = sys.argv[1:3]; o = np.arange(-150, 150, .5); HW = np.arange(4.5, 12.1, .5); CC = np.arange(-26, 27, .5)
def feat(km):
    a = np.load(f'{D}/n{km}.npy').astype(np.float32); lum = a.mean(2); sat = a.max(2)-a.min(2); grn = a[..., 1]-a[..., 0]; g = ndi.uniform_filter1d(lum, 25, axis=0)
    loc = np.sqrt(np.maximum(ndi.uniform_filter1d(lum**2, 25, axis=0)-g**2, 0)); ed = np.abs(ndi.gaussian_filter1d(ndi.uniform_filter1d(lum, 31, axis=0), 1.2, axis=1, order=1)); f = 1.2*np.minimum(sat, 60)+.7*np.minimum(loc, 40)+1.5*np.clip(ndi.uniform_filter1d(grn, 9, axis=0)-4, 0, 30)
    n = len(a)//10; f = f[:n*10].reshape(n, 10, -1).mean(1); ed = ed[:n*10].reshape(n, 10, -1).mean(1); C = np.c_[np.zeros(n), np.cumsum(f, 1)]; idx = lambda x: np.clip(np.round((x+150)*2).astype(int), 0, 599); c, h = np.meshgrid(CC, HW, indexing='ij'); A, B = idx(c-h), idx(c+h); m = lambda a, b: (C[:, b]-C[:, a])/np.maximum(b-a, 1); w = 8
    return -(m(A+1, B)-.35*m(A-w, A)-.35*m(B, B+w))+4.*np.minimum(ed[:, A], 12)+4.*np.minimum(ed[:, B], 12)+.8*h
if __name__ == '__main__':
    K = sorted(int(f[1:-4]) for f in os.listdir(D) if f[0] == 'n')
    with Pool(4) as p: F = np.concatenate(p.map(feat, K))
    N = len(F); nc, nh = len(CC), len(HW); V = np.arange(N)*10+5.
    for km, q in KN.items():   # известные участки: мягкая подсказка
        r = np.array(q['road'], float); 
        for i in np.where((V >= (km-101)*1000-300) & (V < (km-101)*1000+2600))[0]: v = V[i]-(km-101)*1000; F[i] -= 12*np.minimum(abs(CC-np.interp(v, r[:, 0], r[:, 1])), 6)[:, None]+8*np.minimum(abs(HW-np.interp(v, r[:, 0], r[:, 2])), 3)[None]
    i = (V > 56100) & (V < 60900); F[i] -= 12*np.minimum(abs(CC-np.interp(V[i], [56100, 56500, 56800, 57000, 57400, 58000, 59000, 60300, 60900], [-7, -9, -10.5, -7, -5.5, -7, -6.5, -4, -5])[:, None]), 6)[..., None]
    F[(V > 15000) & (V < 69000) & ~((V > 19650) & (V < 20500))] -= 14*np.maximum(8.5-HW, 0)[None, None]; F[V <= 15000] -= 14*np.maximum(7.5-HW, 0)[None, None]   # 4 полосы: уже не бывает
    F[(V > 57000) & (V < 66500)] -= 10*np.maximum(9.5-HW, 0)[None, None]
    # динамика: центр до 1 м за 10 м, ширина меняется редко
    J = F[0].copy(); bk = np.zeros((N, nc, nh), np.int32); mv = [(a, b) for a in range(-3, 4) for b in (-1, 0, 1)]
    for t in range(1, N):
        best = np.full((nc, nh), -1e18); arg = np.zeros((nc, nh), np.int32)
        for q, (a, b) in enumerate(mv):
            s_ = np.full((nc, nh), -1e18); s_[max(0, a):nc+min(0, a), max(0, b):nh+min(0, b)] = J[max(0, -a):nc-max(0, a), max(0, -b):nh-max(0, b)]; s_ -= 3*abs(a)**1.5+14*abs(b); u = s_ > best; best[u] = s_[u]; arg[u] = q
        J = best+F[t]; bk[t] = arg
    i, j = np.unravel_index(J.argmax(), J.shape); R_ = np.zeros((N, 2))
    for t in range(N-1, -1, -1): R_[t] = CC[i], HW[j]; a, b = mv[bk[t, i, j]] if t else (0, 0); i -= a; j -= b
    np.savez(OUT, s=V, c=R_[:, 0], h=R_[:, 1]); print(N, 'полуширина', np.percentile(R_[:, 1], [5, 25, 50, 75, 95]), 'центр', np.percentile(R_[:, 0], [1, 50, 99]))
