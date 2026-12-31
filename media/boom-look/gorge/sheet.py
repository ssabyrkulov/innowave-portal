"""Листы проверки: python3 sheet.py STRIPS TRACE.npz OUT km0 [n=8]: по n километров в ряд, ±75 м, масштаб 1 м = 1 пиксель по длине, 2 по ширине"""
import sys; from axis import *; from PIL import ImageDraw
D, TR, OUT, k0 = sys.argv[1:4]+[int(sys.argv[4])]; N = int(sys.argv[5]) if len(sys.argv) > 5 else 8; t = dict(np.load(TR)); RL = np.load(sys.argv[6]) if len(sys.argv) > 6 else None; H = 75; w = H*2*2; Wd = Image.new('RGB', (N*(w+8), 1016)); d = ImageDraw.Draw(Wd)
for i in range(N):
    f = f'{D}/n{k0+i}.npy'
    if not os.path.exists(f): continue
    a = np.load(f)[:, 300-H*2:300+H*2][::-1]; im = Image.fromarray(a); g = ImageDraw.Draw(im); L = len(a); x0 = i*(w+8)
    v = np.arange(0, L, 5); S = (k0+i-101)*1000+v
    for sg in (-1, 1): q = np.interp(S, t['s'], t['c']+sg*t['h']); g.line([((o_+H)*2, L-1-y) for o_, y in zip(q, v)], fill='#ff7a00')
    if 'm' in t: 
        for sg in (-1, 1): m = np.interp(S, t['s'], t['m']); q = np.interp(S, t['s'], t['c'])+sg*m; [g.point(((o_+H)*2, L-1-y), fill='yellow') for o_, y, z in zip(q, v, m) if z > .3]
    if 'r' in t: q = np.interp(S, t['s'], t['r']); g.line([((o_+H)*2, L-1-y) for o_, y in zip(q, v) if abs(o_) < 200], fill='red')
    if RL is not None: q = np.interp(S, RL['s'], RL['o'], left=999, right=999); [g.line([((a+H)*2, L-1-y), ((b+H)*2, L-6-y)], fill='red') for a, b, y in zip(q[::2], q[1::2], v[::2]) if max(a, b) < H]
    Wd.paste(im, (x0, 1016-L)); d.text((x0+2, 2), f'km {k0+i}', fill='white'); [d.text((x0+w-22, 1016-y-6), str(y), fill='yellow') for y in range(100, 1000, 100)]; [d.text((x0+(q+H)*2-6, 2), str(q), fill='cyan') for q in (-50, -25, 25, 50)]
Wd.save(OUT, quality=88)
