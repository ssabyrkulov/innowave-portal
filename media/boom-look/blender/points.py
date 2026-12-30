"""Кадр в точке трассы, всё 1:1: BOOM=fly.npz python points.py PREPDIR KM OUT.png WxH SPP"""
import sys
from look import *
def barrier(r, o0, o1, z0, z1):
    t = np.gradient(r[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([t[:, 1], -t[:, 0]], 1); k = len(r); mesh('bar', np.vstack([np.c_[r[:, :2]+n*o0, r[:, 2]+z0], np.c_[r[:, :2]+n*o1, r[:, 2]+z1]]).tolist(), [(i, k+i, k+i+1, i+1) for i in range(k-1)], [M.w])
def pole1(g):   # g = сторона консоли; панель всегда смотрит одинаково
    lathe([(0, 0), (.5, 0), (.45, .28), (.2, .3), (.13, .34), (.075, 12.4), (0, 12.4)], (0, 0, 0), M.w); z = 12
    tube([(0, 0, z-2.1), (g*.12, 0, z-1.55), (g*.45, 0, z-1.05), (g*.95, 0, z-.78), (g*1.5, 0, z-.7)], .042, M.w); tube([(0, 0, z-2.65), (g*.08, 0, z-2.1), (g*.3, 0, z-1.45), (g*.62, 0, z-.97)], .026, M.w); lamp(g*1.42, 11.3, g, True); solar(12.72); box((0, -.02, 12.58), (.56, .3, .1), M.d, .01, (.314, 0, 0))
REG = {}
SKY = dict(day=dict(sun=2.3, world=.5, sun_rot=(52, 0, -48)), dusk=dict(bg='#5d6780', sun=.55, world=.42, sun_rot=(74, 0, -60), sun_col=(1, .74, .5)), night=dict(bg='#12161e', sun=.16, world=.34, sun_rot=(50, 0, -60), sun_col=(.6, .75, 1)))
def build(d, mode='mid', sky='day', view=None, lamps=0, traffic=True):
    """mode: mid (разделитель), bad (по краям, красные), first (одна опора), none; lamps: сколько ближних опор светят на дорогу"""
    K = SKY[sky]; bgc = K.get('bg', BG); sc = setup(**K); LP = []; x, y, Z = d['x'], d['y'], d['Z']; r, s, hw, md = d['road'], d['s'], d['hw'], d['md']
    M.rel = relief('near', '#f3f1ec', '#b3aea4', 20, .9, .4); [setattr(n.inputs[1], 'default_value', .24) for n in M.rel.node_tree.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN']
    H, W = Z.shape; X, Y = np.meshgrid(x, y); i = np.arange(H*W).reshape(H, W); mesh('rel', np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4).tolist(), [M.rel])
    k = (s > -900) & (s < 6000); r, s, hw, md = r[k], s[k], hw[k], md[k]; h = hw[:, None]; ribbon(r, -h, h, .12, M.road)
    for sg in (-1, 1): ribbon(r, sg*(h-.45)-.08, sg*(h-.45)+.08, .17, M.mark); barrier(r, sg*h, sg*h, .12, -1.2)
    t = np.gradient(r[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([t[:, 1], -t[:, 0]], 1); P = lambda v, o: np.array([np.interp(v, s, r[:, j]+(n[:, j]*o if j < 2 else 0)) for j in range(3)]); A = lambda v: math.atan2(-np.interp(v, s, t[:, 0]), np.interp(v, s, t[:, 1])); wd = lambda v: (np.interp(v, s, hw), np.interp(v, s, md))
    m = md > .3
    if m.any():
        j = np.where(m)[0]; rr, mm = r[j], md[j][:, None]; ribbon(rr, -mm, mm, .3, M.mark)
        for a, b, c, e in ((-.3, -.12, .12, .85), (-.12, .12, .85, .85), (.12, .3, .85, .12)): barrier(rr, a, b, c, e)
    V, F = [], []
    for v in np.arange(-150, 1800, 9):
        a, b = wd(v)
        for o in ((-(a+b)/2, (a+b)/2) if b > .3 else (0,)):
            k = len(V); V += [tuple(P(q, o+u)+[0, 0, .18]) for q, u in ((v, -.08), (v, .08), (v+3, .08), (v+3, -.08))]; F.append((k, k+1, k+2, k+3))
    mesh('dash', V, F, [M.mark])
    if 'rail' in d:
        q = d['rail']; M.ball = mat('ballast', '#c9c4ba', .95); M.sl = mat('sleeper', '#8a7f72', .9); M.st = mat('steel', '#5b5f66', .4); ribbon(q, -2.2, 2.2, .3, M.ball); [ribbon(q, a-.06, a+.06, .62, M.st) for a in (-.76, .76)]
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]; g = np.gradient(q[:, :2], axis=0); V, F = [], []
        for a in np.arange(0, L[-1], .8):
            p = np.array([np.interp(a, L, q[:, j]) for j in range(3)])
            if p[1] > 900 or p[1] < -80: continue
            u = np.array([np.interp(a, L, g[:, j]) for j in (0, 1)]); u /= np.hypot(*u); w = np.array([u[1], -u[0]]); k = len(V); V += [(*(p[:2]+w*e*1.35+u*f*.13), p[2]+.46) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F.append((k, k+1, k+2, k+3))
        mesh('sl', V, F, [M.sl])
    for k in range(int(d['nriv'])): h_ = d[f'half{k}'][:, None]+2.5; ribbon(d[f'river{k}'], -h_, h_, 0, M.water)
    if d['lake'][0] > -1e8: z = float(d['lake'][0]); mesh('lake', [(100, -3000, z), (30000, -3000, z), (30000, 30000, z), (100, 30000, z)], [(0, 1, 2, 3)], [M.water])
    M.hl = mat('hl', '#fff4dc', .5, 9); M.tl = mat('tl', '#d9342b', .5, 4); rnd = random.Random(1); c = [join(lambda s=s: ball((0, 0, s*.8), s, M.green), f'b{s}') for s in (1.3, 1.8, 2.4)]; tr = d['trees']; print('деревьев', len(tr))
    for p in tr: inst(rnd.choice(c), tuple(p), 0, rnd.uniform(.75, 1.2))
    V, F = [], []; M.house = mat('house', '#fbfaf6', .85)
    for a, b, w, l, rz, hh, z in d['builds']:
        k = len(V); ca, sa = math.cos(rz), math.sin(rz); q = [(a+ca*e*w/2-sa*f*l/2, b+sa*e*w/2+ca*f*l/2) for e, f in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; V += [(*u, z-1.5) for u in q]+[(*u, z+hh) for u in q]
        if hh < 5:   # двускатная крыша
            e = [((q[0][j]+q[1][j])/2, (q[2][j]+q[3][j])/2) for j in (0, 1)] if l > w else [((q[1][j]+q[2][j])/2, (q[3][j]+q[0][j])/2) for j in (0, 1)]; V += [(e[0][0], e[1][0], z+hh+min(w, l)*.22), (e[0][1], e[1][1], z+hh+min(w, l)*.22)]
            F += [tuple(k+u for u in f) for f in (((0, 1, 5, 8, 4), (1, 2, 6, 5), (2, 3, 7, 9, 6), (3, 0, 4, 7), (5, 6, 9, 8), (7, 4, 8, 9)) if l > w else ((0, 1, 5, 4), (1, 2, 6, 8, 5), (2, 3, 7, 6), (3, 0, 4, 9, 7), (4, 5, 8, 9), (6, 7, 9, 8)))]
        else: F += [tuple(k+u for u in f) for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7))]
    if V: mesh('houses', V, F, [M.house], smooth=False)
    np_ = 0; REG.clear(); REG.update(P=P, A=A, wd=wd, cars=[], lamps=[], edge=[], red=[], mid=[], zig=[])
    if mode in ('bad', 'anim'):
        keep = {n: getattr(M, n) for n in ('w', 'g', 'd', 'l', 'pv', 'line', 'aglow')}; [setattr(M, n, M.red) for n in keep]; e = {g: join(lambda: pole1(g), 'bad') for g in (-1, 1)}; [setattr(M, n, m) for n, m in keep.items()]
        for v in range(-100, 1500, 25):
            for sg in (-1, 1): REG['red'].append((v, sg, inst(e[-sg], tuple(P(v, sg*(wd(v)[0]+1.2))), A(v))))
    if mode == 'anim':
        e2 = {g: join(lambda: pole1(g), 'edge') for g in (-1, 1)}
        for v in range(-100, 1500, 25):
            for sg in (-1, 1): REG['edge'].append((v, sg, inst(e2[-sg], tuple(P(v, sg*(wd(v)[0]+1.2))), A(v))))
    if mode == 'first': inst(join(lambda: pole1(-1), 'one'), tuple(P(25, wd(25)[0]+1.2)), A(25))
    if mode in ('mid', 'anim'):
        c = join(lambda: pole(True, 1.), 'pole')
        for v in range(-100, 3000, 25):
            if wd(v)[1] > .3 and v < s[-1]: REG['mid'].append((v, 0, inst(c, tuple(P(v, 0)+[0, 0, .25]), A(v)))); np_ += v < 1000; LP += [(v, g*1.9) for g in (-1, 1)]
    if os.environ.get('NARROW') == 'zigzag' or mode == 'zigzag':   # узкая дорога: одна консоль, через 25 м, стороны чередуются
        e = {g: join(lambda: pole1(g), 'pole1') for g in (-1, 1)}
        for k, v in enumerate(range(-100, 3000, 25)):
            if wd(v)[1] <= .3 and v < s[-1]: sg = 1 if k % 2 else -1; REG['zig'].append((v, sg, inst(e[-sg], tuple(P(v, sg*(wd(v)[0]+1.2))), A(v)))); LP.append((v, sg*(wd(v)[0]-.7)))
    q, w = join(car, 'car'), join(lambda: car(M.d), 'car2')
    for v, lane, e in (() if not traffic else (traffic if traffic is not True else ((32, 1, q), (88, .5, w), (150, 1, q), (265, .5, q), (62, -1, q), (178, -.5, w), (330, -1, q), (470, 1, w)))):
        a, b = wd(v); e = e or q; o = math.copysign(b+(a-b)*(.75 if abs(lane) == 1 else .27) if b > .3 else a*.48, lane); REG['cars'].append((v, lane, inst(e, tuple(P(v, o)+[0, 0, .12]), A(v)+(math.pi if lane < 0 else 0))))
    def spot(pos, tgt, en, size, col, r=.15):
        L = bpy.data.lights.new('sp', 'SPOT'); L.energy = en; L.spot_size = math.radians(size); L.spot_blend = .7; L.color = col; L.shadow_soft_size = r; o = bpy.data.objects.new('sp', L); o.location = pos; o.rotation_euler = (Vector(tgt)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); return o
    if lamps:
        for v, o in [q for q in LP if q[0] > -40][:lamps]: g = P(v, o); REG['lamps'].append((v, spot(g+[0, 0, 11.0], g, 2600, 140, (1, .7, .33))))
    if sky != 'day' and traffic:
        for v, lane, c_ in REG['cars']:   # фары едут вместе с машиной
            for u in (-.6, .6):
                for o in (spot((u, 2.6, .9), (u, 36, 0), 5200, 44, (1, .93, .8)), ball((u, 2.3, .85), .13, M.hl), ball((u, -2.25, .95), .11, M.tl)): o.parent = c_
    if view: cam, tg, lens = view(P, wd)
    else: a = wd(0)[0]; cam, tg, lens = P(-58, -a*.8)+[0, 0, 25], P(270, 6)+[0, 0, -4], 30
    camera(sc, tuple(cam), tuple(tg), lens); sc.camera.data.clip_end = 90000; fog(*((1200, 45000) if sky == 'day' else (600, 16000)), bgc); return sc, np_
if __name__ == '__main__':
    pp, km, out, res, spp = sys.argv[-5:]; sc, k = build(np.load(f'{pp}/{km}.npz')); W, H = map(int, res.split('x')); cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = int(spp); cy.use_denoising = True; cy.max_bounces = 4; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.15; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = out; bpy.ops.render.render(write_still=True); print('ok', km, k)
