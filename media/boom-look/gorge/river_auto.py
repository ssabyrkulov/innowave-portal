"""Маски воды вдоль трассы: python3 river_auto.py STRIPS OUTDIR -> m###.npy (сетка w###.npy), путь реки river.npy (s, o)"""
import sys; from axis import *; from scipy import ndimage as ndi; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra; from multiprocessing import Pool
D, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True); RD = dict(np.load(sys.argv[3])); K = [k for k in range(101, 165) if os.path.exists(f'{D}/w{k}.npy')]
def score(k):
    a = np.load(f'{D}/w{k}.npy').astype(np.float32); R_, G_, B_ = [ndi.uniform_filter(a[..., i], 5) for i in range(3)]; lum = a.mean(2); L = ndi.uniform_filter(lum, 5); sd = np.sqrt(np.maximum(ndi.uniform_filter(lum**2, 5)-L**2, 0)); sg = lambda v, c, w: 1/(1+np.exp(-(v-c)/w)); br, gr = B_-R_, G_-R_
    cv = lambda v: 1-(1-v)*sg(-br, -14, 2); teal = sg(br, 7, 2)*sg(gr, 9, 2.5)*cv(sg(-sd, -7.5, 1.2)); silt = sg(gr, 5, 1.5)*sg(R_, 78, 6)*sg(br, -25, 3)*sg(-sd, -7, 1.5)*sg(-gr, -40, 4)*sg(-R_, -158, 4); dark = sg(-L, -48, 5)*sg(-sd, -9, 2)
    f = lambda x: float(np.clip(x, 0, 1)); w = silt*f((118.5-k)/2)+0; w = np.maximum(w, teal*f((k-112)/3)*1.); w = np.maximum(w, dark*f((k-157)/1.5)); S = (k-101)*1000+np.arange(len(a))*2.; o = np.arange(-450, 450, 1.5)[None]; c = np.interp(S, RD['s'], RD['c'])[:, None]; h = np.interp(S, RD['s'], RD['h'])[:, None]; w[abs(o-c) < h+4] *= .0; return w
if __name__ == '__main__':
    with Pool(4) as p: Wt = p.map(score, K)
    Wt = np.concatenate(Wt); q = Wt[:len(Wt)//3*3].reshape(-1, 3, 150, 4).mean((1, 3)); H, W_ = q.shape; cost = 1+14*(1-q)**1.5   # сетка 6×6 м
    idx = np.arange(H*W_).reshape(H, W_); I, J, V = [], [], []
    for a, b in ((0, 1), (1, 0), (1, 1), (1, -1)):
        A = idx[:H-a, max(0, -b):W_-max(0, b)]; B = idx[a:, max(0, b):W_-max(0, -b)]; I.append(A.ravel()); J.append(B.ravel()); V.append((cost.ravel()[A]+cost.ravel()[B]).ravel()/2*math.hypot(a, b))
    G_ = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (H*W_, H*W_)).tocsr()
    a = idx[2, 60:].ravel()[np.argmax(q[2, 60:])]; e = (63150)//6; b = idx[e, 100+np.argmax(q[e, 100:])]; _, pr = dijkstra(G_, directed=False, indices=int(a), return_predecessors=True); P_ = [int(b)]
    while P_[-1] != a: P_.append(int(pr[P_[-1]]))
    P_ = np.array(P_[::-1]); i, j = P_//W_, P_ % W_; np.save(f'{OUT}/river.npy', np.c_[i*6+3., -450+j*6+3.]); on = np.zeros_like(q, bool); on[i, j] = 1; near = ndi.distance_transform_edt(~on)*6 < np.where(np.arange(H) < 2700, 48, 30)[:, None]; near = np.repeat(np.repeat(near, 3, 0), 4, 1); m = np.zeros(Wt.shape, bool); m[:len(near)] = (Wt[:len(near)] > .45) & near
    m = ndi.binary_closing(m, np.ones((9, 7)), iterations=2) & np.pad(near, ((0, len(m)-len(near)), (0, 0))); m = ndi.binary_opening(m, np.ones((3, 3))); lab, n = ndi.label(m); sz = np.bincount(lab.ravel()); m = (sz[lab] > 400) & m; m = ndi.binary_fill_holes(m)
    for n, k in enumerate(K): np.save(f'{OUT}/m{k}.npy', m[n*500:(n+1)*500])
    print('длина реки в полосе', len(P_)*6/1000, 'доля воды на пути', q[i, j].mean().round(2), [(k, round(float(m[n*500:(n+1)*500].mean()*900), 1)) for n, k in enumerate(K)])
