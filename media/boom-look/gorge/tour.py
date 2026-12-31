"""Проверочные кадры по всей трассе: python3 tour.py DATA OUTDIR ШxВ SPP N k  (каждый N-й список, доля k)  км..."""
from gorge import *; import time
D, OUT, res, spp = sys.argv[1:5]; R = tuple(map(int, res.split('x')))
for v in sys.argv[5:]:
    kind, k = v[0], km(v[1:]); t0 = time.time(); G = Gorge(D, k, k, 'фото', reach=1700); hh, mm = G.w(k)
    if kind == 'н': G.cam(G.P(k, (hh+mm)/2, 3.2), G.P(k+200, 0, 7), 25)
    else: G.cam(G.P(k, 40, 55), G.P(k+380, 0, 0), 26)
    G.render(f'{OUT}/{v}.png', R, int(spp)); print('ok', v, round(time.time()-t0), flush=True)
