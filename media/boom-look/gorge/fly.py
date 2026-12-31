"""Пролёт: python3 fly.py DATA OUTDIR ШxВ SPP N K [шаг]  -> кадры K, K+N, ... (24 к/с). Ключи: время, где камера (м от км 101, вправо, высота), куда смотрит"""
from gorge import *; import time
KEY = [(0, (26330, 60, 105), (26900, 0, 0)), (2.6, (26640, 25, 42), (27020, 2, 2)), (4.6, (26850, 7, 5.5), (27080, 3, 6)), (8.4, (27110, 6.5, 3.6), (27330, 3, 7)), (10.2, (27230, 16, 12), (27430, 4, 4)), (12.5, (27370, 62, 60), (27760, 4, 0))]
def smooth(T, V, t):
    """без выбросов за ключи (Фрич-Карлсон): камера не уйдёт ниже заданных высот"""
    T = np.array(T, float); V = np.array(V, float); h = np.diff(T)[:, None]; d = np.diff(V, axis=0)/h; m = np.zeros_like(V); a, b = d[:-1], d[1:]; w1, w2 = 2*h[1:]+h[:-1], h[1:]+2*h[:-1]; ok = a*b > 0; m[1:-1][ok] = ((w1+w2)/(w1/np.where(ok, a, 1)+w2/np.where(ok, b, 1)))[ok]; m[0], m[-1] = d[0]*.6, d[-1]*.6
    i = min(max(int(np.searchsorted(T, t, 'right'))-1, 0), len(T)-2); H = h[i, 0]; u = (t-T[i])/H; return (2*u**3-3*u*u+1)*V[i]+(u**3-2*u*u+u)*H*m[i]+(3*u*u-2*u**3)*V[i+1]+(u**3-u*u)*H*m[i+1]
if __name__ == '__main__':
    D, OUT, res, spp, N, K = sys.argv[1:7]; st = int(sys.argv[7]) if len(sys.argv) > 7 else 1; R = tuple(map(int, res.split('x'))); T = [k[0] for k in KEY]; os.makedirs(OUT, exist_ok=True); G = Gorge(D, KEY[0][1][0], KEY[-1][1][0], 'фото'); n = int(T[-1]*24)
    for f in range(0, n, st)[int(K)::int(N)]:
        o = f'{OUT}/{f:04d}.png'
        if os.path.exists(o): continue
        t = f/24; a, b = smooth(T, [k[1] for k in KEY], t), smooth(T, [k[2] for k in KEY], t); G.cam(G.P(*a), G.P(*b), 25)
        for c, (v, sg, of, ob) in enumerate(G.cars): q = v+sg*t*(20+c % 5*1.6); ob.location = G.P(q, of, .12); ob.rotation_euler[2] = G.A(q)+(math.pi if sg < 0 else 0)
        t0 = time.time(); G.render(o, R, int(spp)); print('кадр', f, round(time.time()-t0, 1), flush=True)
