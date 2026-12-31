"""Любое место ущелья: G = Gorge(ПАПКА из tiles.py, s0, s1, look='фото'|'белый'), s = метры от км 101. Камера: G.P(s, o, h).
python3 gorge.py DATA км+м,вправо,высота км+м,вправо,высота линза OUT.png ШxВ SPP фото|белый"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE+'/../blender'); os.environ.setdefault('BOOM', os.environ.get('S', '/tmp/claude-0/s/888223475182/scratchpad')+'/fly.npz')
from look import *; import points as PT
def grid(name, x, y, Z, m, uv=None, cut=None):
    H, W = Z.shape; X, Y = np.meshgrid(x, y); i = np.arange(H*W).reshape(H, W); q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    if cut is not None: q = q[~cut.ravel()]
    if not len(q): return None
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(q)*4); me.loops.foreach_set('vertex_index', q.astype(np.int32).ravel()); me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, len(q)*4, 4, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.ones(len(q), bool))
    if uv: x0, y0, w, h = uv; l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', np.stack([(X-x0)/w, (Y-y0)/h], -1).reshape(-1, 2)[q.ravel()].astype(np.float32).ravel())
    me.materials.append(m); me.update(); me.validate(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def skirt(x, y, Z, m, uv, d, cut=None):   # юбка по краям квадрата прячет щели
    X, Y = np.meshgrid(x, y)
    for a in ((0, slice(None)), (-1, slice(None)), (slice(None), 0), (slice(None), -1)):
        keep = np.ones(len(x)-1, bool) if cut is None else ~cut[a]
        if not keep.any(): continue
        p = np.c_[X[a], Y[a], Z[a]]; n = len(p); me = bpy.data.meshes.new('sk'); b = p.copy(); b[:, 2] -= d; f = [(k, k+1, n+k+1, n+k) for k in range(n-1) if keep[k]]; me.from_pydata(np.vstack([p, b]).tolist(), [], f); me.materials.append(m)
        if uv: l = me.uv_layers.new(name='uv'); q = np.array(f).ravel(); V = np.vstack([p, b]); l.data.foreach_set('uv', np.c_[(V[q, 0]-uv[0])/uv[2], (V[q, 1]-uv[1])/uv[3]].astype(np.float32).ravel())
        bpy.context.collection.objects.link(bpy.data.objects.new('sk', me))
def node(t, k, **v): n = t.nodes.new('ShaderNode'+k); [setattr(n, a, b) for a, b in v.items()]; return n
def noise(t, scale, det=8): n = node(t, 'TexNoise'); g = node(t, 'NewGeometry'); t.links.new(g.outputs['Position'], n.inputs['Vector']); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = det; return n.outputs[0]
def bump(t, h, st, d=1., b=None): n = node(t, 'Bump'); n.inputs['Strength'].default_value = st; n.inputs['Distance'].default_value = d; t.links.new(h, n.inputs['Height']); t.links.new(n.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
def mul(t, a, b): m = node(t, 'Mix', data_type='RGBA', blend_type='MULTIPLY'); m.inputs[0].default_value = 1; [t.links.new(v, m.inputs[i]) if hasattr(v, 'links') else setattr(m.inputs[i], 'default_value', v) for v, i in ((a, 6), (b, 7))]; return m.outputs[2]
GAIN = (1.62, 1.47, 1.33)
def photomat(name, path, px):
    """снимок + мелкая фактура камня; на крутых склонах, где снимок сверху растянут, фактура сильнее"""
    m = mat(name, '#ffffff', .95); t = m.node_tree; b = t.nodes['Principled BSDF']; b.inputs['Specular IOR Level'].default_value = .15; i = node(t, 'TexImage', extension='EXTEND'); i.image = bpy.data.images.load(path, check_existing=True); g = node(t, 'NewGeometry'); n = node(t, 'SeparateXYZ'); t.links.new(g.outputs['Normal'], n.inputs[0]); st = math_(t, 'MINIMUM', math_(t, 'MAXIMUM', math_(t, 'DIVIDE', math_(t, 'SUBTRACT', .93, n.outputs[2]), .22), 0), 1)
    n1, n2 = noise(t, 1.7, 9), noise(t, .11, 14); k = math_(t, 'ADD', math_(t, 'MULTIPLY', math_(t, 'SUBTRACT', n1, .5), math_(t, 'ADD', .5, math_(t, 'MULTIPLY', st, .9))), math_(t, 'ADD', 1, math_(t, 'MULTIPLY', math_(t, 'SUBTRACT', n2, .5), math_(t, 'MULTIPLY', st, 1.1)))); kc = node(t, 'CombineColor'); [t.links.new(math_(t, 'MULTIPLY', k, v), kc.inputs[j]) for j, v in enumerate(GAIN)]
    hs = node(t, 'HueSaturation'); hs.inputs['Saturation'].default_value = 1.08; t.links.new(i.outputs[0], hs.inputs['Color']); t.links.new(mul(t, hs.outputs[0], kc.outputs[0]), b.inputs['Base Color']); lum = node(t, 'RGBToBW'); t.links.new(i.outputs[0], lum.inputs[0])
    bump(t, math_(t, 'ADD', math_(t, 'MULTIPLY', lum.outputs[0], 3), math_(t, 'MULTIPLY', st, math_(t, 'ADD', math_(t, 'MULTIPLY', n2, 9.), math_(t, 'MULTIPLY', n1, 1.1)))), .8); return m
def ndi_(A, x, y): i, j = np.clip((y/5).astype(int), 0, 100), np.clip((x/5).astype(int), 0, 100); return A[i, j]
class Gorge:
    def __init__(G, D, s0, s1, look='фото', sky='day', poles=True, cars=True, reach=2600, sun=(48, 150)):
        """s0..s1: где будет камера; reach: сколько метров дороги вперёд и назад делать подробно"""
        [delattr(M, a) for a in ('leaf', 'glass') if hasattr(M, a)]
        G.look = look; ph = look == 'фото'; L = dict(np.load(D+'/line.npz')); r, S = L['road'], L['s']; k0 = np.argmin(abs(S-(s0+s1)/2)); G.O = O = np.array([*np.round(r[k0, :2]/500)*500, 0.]); G.sc = sc = setup(**PT.SKY[sky]); G.S, G.r, G.h, G.md = S, r-O, L['h'], L['md']; t = np.gradient(r[:, :2], axis=0); G.t = t/np.linalg.norm(t, axis=1)[:, None]; G.n = np.stack([G.t[:, 1], -G.t[:, 0]], 1)
        a, b = s0-reach, s1+reach; q = r[(S >= a) & (S <= b)][::10, :2]; dist = lambda t_, st: np.min(np.hypot(np.maximum(np.maximum(t_[0]*st-q[:, 0], q[:, 0]-(t_[0]+1)*st), 0), np.maximum(np.maximum(t_[1]*st-q[:, 1], q[:, 1]-(t_[1]+1)*st), 0)))
        G.kit(ph); M.wat = water(ph); G.Zt = {}; G.SD = {}; NR = [tuple(t_) for t_ in L['near'] if dist(t_, 500) < 480 and os.path.exists(f'{D}/near/{t_[0]}_{t_[1]}.npz')]; MD = [tuple(t_) for t_ in L['mid'] if dist(t_, 2000) < 2600 and os.path.exists(f'{D}/mid/{t_[0]}_{t_[1]}.npz')]; T = []; ns = set(NR)
        if not ph: M.rel = relief('near', '#f3f1ec', '#b3aea4', 20, .9, .4)
        for i, j in NR:
            d = np.load(f'{D}/near/{i}_{j}.npz'); x, y = i*500-O[0]+np.arange(101)*5., j*500-O[1]+np.arange(101)*5.; m = photomat(f'n{i}_{j}', f'{D}/near/{i}_{j}.jpg', .5) if ph else M.rel; uv = (x[0], y[0], 500, 500); Z = d['Z']; grid('near', x, y, Z, m, uv)
            ed = [(i-1, j), (i+1, j), (i, j-1), (i, j+1)]
            if any(e_ not in ns for e_ in ed): skirt(x, y, Z, m, uv, 25)
            w = d['sd'] < 9
            if w.any(): grid('wat', x, y, d['L'], M.wat, None, ~(w[:-1, :-1] | w[1:, 1:] | w[:-1, 1:] | w[1:, :-1]))
            T.append(np.c_[d['trees'], ndi_(d['L'], d['trees'][:, 0]-i*500, d['trees'][:, 1]-j*500)]); G.Zt[(i, j)] = Z; G.SD[(i, j)] = d['sd']
        for i, j in MD:
            x, y = i*2000-O[0]+np.arange(101)*20., j*2000-O[1]+np.arange(101)*20.; cut = np.zeros((100, 100), bool)
            for u in range(4):
                for v in range(4): 
                    if (i*4+u, j*4+v) in ns: cut[v*25:v*25+25, u*25:u*25+25] = 1
            Z = np.load(f'{D}/mid/{i}_{j}.npz')['Z']; m = photomat(f'm{i}_{j}', f'{D}/mid/{i}_{j}.jpg', 2) if ph else M.rel; uv = (x[0], y[0], 2000, 2000); grid('mid', x, y, Z, m, uv, cut); skirt(x, y, Z, m, uv, 60, cut)
        if os.path.exists(D+'/far.npz'):
            d = np.load(D+'/far.npz'); x, y, Z = d['x'], d['y'], d['Z']; cx, cy = np.meshgrid(x[:-1]+50, y[:-1]+50); ms = set(MD); cut = np.zeros(cx.shape, bool)
            for i, j in MD: cut |= (cx//2000 == i) & (cy//2000 == j)
            for i, j in NR:
                if (i//4, j//4) not in ms: cut |= (cx//500 == i) & (cy//500 == j)
            m = photomat('far', D+'/far.jpg', 12) if ph else M.rel; grid('far', x-O[0], y-O[1], Z-2, m, (x[0]-O[0], y[-1]-O[1]-12*0, 0, 0) and (x[0]-O[0], y[0]-O[1], x[-1]-x[0], y[-1]-y[0]), cut)
        G.line(a, b, ph, L); G.trees(np.concatenate(T) if T else np.zeros((0, 7)), ph, r[(S >= s0-150) & (S <= s1+reach)]); G.poles = []; G.cars = []
        if poles: G.pole_row(a, b)
        G.houses(D, ph, (s0+s1)/2, reach+1500+(s1-s0)/2)
        if ph: G.scatter(s0-60, s1+650, L)
        if cars: G.car_row(s0-400, s1+1500)
        G.finish(ph, sky, sun)
    def kit(G, ph):
        """мелкие детали лепим до рельефа: в пустой сцене это в сотни раз быстрее"""
        def mast(sides):
            lathe([(0, 0), (.5, 0), (.45, .28), (.2, .3), (.1625, .34), (.09, 12.4), (0, 12.4)], (0, 0, 0), M.w); z = 12
            for g in sides: tube([(0, 0, z-2.1), (g*.12, 0, z-1.55), (g*.45, 0, z-1.05), (g*.95, 0, z-.78), (g*1.5, 0, z-.7)], .042, M.w); tube([(0, 0, z-2.65), (g*.08, 0, z-2.1), (g*.3, 0, z-1.45), (g*.62, 0, z-.97)], .026, M.w); lamp(g*1.42, 11.3, g, G.on)
        G.on = getattr(G, 'on', False); G.kc = {s_: join(lambda: mast(s_), 'mast') for s_ in ((-1, 1), (-1,), (1,))}; G.kt = join(lambda: (solar(12.72), [box((s_*.47, -.02, 12.58), (.56, .3, .1), M.d, .01, (.314, 0, 0)) for s_ in (-1, 1)]), 'top')   # панели всегда на юг: ось Y сцены = север
        G.kv = [join(lambda c=c: (sedan if ph else car)(mat('c'+c, c, .25)), 'car'+c) for c in ('#e9e9e6', '#e9e9e6', '#3b3f45', '#8f969c', '#7a2620', '#2d4a6b')]
        M.rock = mat('rock', '#8d8273', .95); t = M.rock.node_tree; bump(t, noise(t, 5, 8), .9, .15); G.rk = [join(lambda k=k: rock(k), f'rock{k}') for k in range(5)]; G.tf = [join(lambda k=k: tuft(k), f'tuft{k}') for k in range(4)]
        G.kk = [treekind(k, ph) for k in range(6)] if ph else [join(lambda s=s: ball((0, 0, s*.8), s, M.green), f'b{s}') for s in (1.3, 1.8, 2.4)]
    def P(G, s, o=0, h=0): s = np.asarray(s, float); return np.stack([np.interp(s, G.S, G.r[:, 0])+np.interp(s, G.S, G.n[:, 0])*o, np.interp(s, G.S, G.r[:, 1])+np.interp(s, G.S, G.n[:, 1])*o, np.interp(s, G.S, G.r[:, 2])+h], -1)
    def A(G, s): return math.atan2(-np.interp(s, G.S, G.t[:, 0]), np.interp(s, G.S, G.t[:, 1]))
    def w(G, s): return float(np.interp(s, G.S, G.h)), float(np.interp(s, G.S, G.md))
    def line(G, a, b, ph, L):
        k = (G.S >= a) & (G.S <= b); f = np.arange(max(a, G.S[0]), min(b, G.S[-1]), 2.5); r = np.stack([np.interp(f, G.S, G.r[:, j]) for j in range(3)], 1); h = np.interp(f, G.S, G.h)[:, None]; md = np.interp(f, G.S, G.md); M.asf = asphalt() if ph else M.road; con = mat('beton', '#a29e95', .9) if ph else M.w
        if ph: M.shoulder = mat('shl', '#8d867a', .97); bump(M.shoulder.node_tree, noise(M.shoulder.node_tree, 6), .5, .1); ribbon(r, -h-1.6, h+1.6, .05, M.shoulder)
        ribbon(r, -h, h, .12, M.asf); M.mk = mat('mk', '#d9d7d0', .8) if ph else M.mark
        for sg in (-1, 1): e = h if not ph else h+1.6; ribbon(r, sg*(h-.45)-.08, sg*(h-.45)+.08, .15, M.mk); PT.barrier(r, sg*e, sg*e, .05, -1.6); bpy.context.collection.objects[-1].data.materials[0] = M.shoulder if ph else M.w
        m = md > .28
        for u in np.split(np.arange(len(f)), np.where(np.diff(m.astype(int)))[0]+1):
            if len(u) > 3 and m[u[0]]:
                rr, mm = r[u], md[u][:, None]; ribbon(rr, -mm, mm, .2, M.mk if not ph else con)
                for o0, o1, z0, z1 in ((-.3, -.12, .12, .85), (-.12, .12, .85, .85), (.12, .3, .85, .12)): PT.barrier(rr, o0, o1, z0, z1); bpy.context.collection.objects[-1].data.materials[0] = con
        V, F = [], []
        for v in np.arange(f[0], f[-1]-4, 9):
            hh, mm = G.w(v)
            for o in ((-(hh+mm)/2, (hh+mm)/2) if mm > .28 else (0,)): n = len(V); V += [tuple(G.P(q, o+u, .16)) for q, u in ((v, -.08), (v, .08), (v+3, .08), (v+3, -.08))]; F.append((n, n+1, n+2, n+3))
        mesh('dash', V, F, [M.mk]); k = (L['rs'] >= a) & (L['rs'] <= b)
        if k.sum() > 5:
            q = L['rail'][k]-G.O; M.ball = mat('ballast', '#8b8073' if ph else '#c9c4ba', .95); ph and bump(M.ball.node_tree, noise(M.ball.node_tree, 14), .35, .06); M.sl = mat('sleeper', '#6f675c' if ph else '#8a7f72', .9); M.st = mat('steel', '#5b5550', .35); ribbon(q, -2.2, 2.2, .3, M.ball); [PT.barrier(q, sg*2.2, sg*3.6, .3, -1.) for sg in (-1, 1)]; [setattr(o_.data, 'materials', None) if 0 else o_.data.materials.__setitem__(0, M.ball) for o_ in list(bpy.context.collection.objects)[-2:]]; [ribbon(q, u-.05, u+.05, .62, M.st) for u in (-.76, .76)]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]; g = np.gradient(q[:, :2], axis=0); g /= np.linalg.norm(g, axis=1)[:, None]; e = np.arange(0, l[-1], .6); p = np.stack([np.interp(e, l, q[:, j]) for j in range(3)], 1); u = np.stack([np.interp(e, l, g[:, j]) for j in (0, 1)], 1); w = np.stack([u[:, 1], -u[:, 0]], 1); V = np.concatenate([np.c_[p[:, :2]+w*c1*1.35+u*c2*.12, p[:, 2]+.46] for c1, c2 in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); n = len(e); mesh('sl', V.tolist(), [(i, n+i, 2*n+i, 3*n+i) for i in range(n)], [M.sl], smooth=False)
    def trees(G, T, ph, r):
        if not len(T): return
        T = np.array(T, float); T[:, :3] -= G.O; rnd = np.random.default_rng(2); R_ = r[::4, :2]-G.O[:2]; d = np.min(np.hypot(T[:, None, 0]-R_[None, ::3, 0], T[:, None, 1]-R_[None, ::3, 1]), 1); T = T[(d < 450)]
        if len(T) > 14000: T = T[rnd.permutation(len(T))[:14000]]
        kinds = G.kk
        for p in T:
            low = p[2]+G.O[2]-p[6] < 9; k = rnd.integers(len(kinds)) if not ph else (rnd.choice(6, p=(.18, .17, .25, .2, .12, .08)) if low else rnd.integers(2)); inst(kinds[k], tuple(p[:3]), rnd.uniform(0, 6.28), rnd.uniform(.7, 1.25)*(1 if low or not ph else .75))
        print('деревьев', len(T))
    def gz(G, x, y):
        X, Y = x+G.O[0], y+G.O[1]; i, j = int(X//500), int(Y//500); Z = G.Zt.get((i, j))
        if Z is None: return None
        u, v = (X-i*500)/5, (Y-j*500)/5; a, b = min(int(u), 99), min(int(v), 99); u -= a; v -= b; return Z[b, a]*(1-u)*(1-v)+Z[b, a+1]*u*(1-v)+Z[b+1, a]*(1-u)*v+Z[b+1, a+1]*u*v
    def scatter(G, a, b, L, seed=5):
        """камни и сухие кустики вдоль обочин"""
        rnd = np.random.default_rng(seed); rk, tf = G.rk, G.tf; rl = L['rail'][:, :2]-G.O[:2]
        for kind, N, far, lo, hi in ((rk, .55, 45, .12, .9), (tf, 2.6, 75, .5, 1.3)):
            for q in rnd.uniform(max(a, G.S[0]), min(b, G.S[-1]), int(N*(b-a))):
                sg = rnd.choice((-1, 1)); o = sg*(G.w(q)[0]+2.6+far*rnd.random()**1.8); p = G.P(q, o); z = G.gz(p[0], p[1])
                if z is None or np.min(np.hypot(*(rl[::4]-p[:2]).T)) < 14 and np.min(np.hypot(*(rl-p[:2]).T)) < 5: continue
                w = G.wet(p[0], p[1])
                if w < 2: continue
                s_ = lo*(hi/lo)**(rnd.random()**(2 if kind is rk else 1)); inst(kind[rnd.integers(len(kind))], (p[0], p[1], z-.05), rnd.uniform(0, 6.28), s_)
    def wet(G, x, y): X, Y = x+G.O[0], y+G.O[1]; i, j = int(X//500), int(Y//500); d = G.SD.get((i, j)); return 99 if d is None else d[min(int((Y-j*500)/5+.5), 100), min(int((X-i*500)/5+.5), 100)]
    def pole_row(G, a, b, step=25):
        c, top = G.kc, G.kt
        for k, v in enumerate(np.arange(math.ceil(a/step)*step, min(b, G.S[-1]), step)):
            hh, mm = G.w(v)
            if mm > .28: p, q = G.P(v, 0, .25), (-1, 1)
            else: sg = 1 if k % 2 else -1; p, q = G.P(v, sg*(hh+1.2)), (-sg,)
            G.poles.append((v, inst(c[q], tuple(p), G.A(v)), inst(top, tuple(p), 0)))
    def houses(G, D, ph, s, far):
        if not os.path.exists(D+'/houses.npy'): return
        H = np.load(D+'/houses.npy'); H = H[abs(H[:, -1]-s) < far]
        if not len(H): return
        wl = [mat('wl'+c, c, .9) for c in (('#cfc8ba', '#b9ad98', '#dcd8cf') if ph else ('#fbfaf6',)*3)]; rc = [mat('rf'+c, c, .6) for c in (('#b8b4aa', '#7e98ab', '#9b4a3a', '#8a8d8c') if ph else ('#ffffff',)*4)]; wn = mat('win', '#2b3238' if ph else '#c9cdd0', .2); V, F, I = [], [], []
        for x, y, w, l, a, h, z, r, g, b, _ in H:
            x -= G.O[0]; y -= G.O[1]; c, q = math.cos(a), math.sin(a); 
            if w > l: w, l, c, q = l, w, -q, c   # l вдоль конька
            f = lambda u, v, z_: (x+c*u-q*v, y+q*u+c*v, z+z_); k = len(V); e = .35; R_ = min(w*.24, 2.2) if h < 5 else .25; ri = 2 if r > g+40 else 1 if b > r+8 else (3 if int(x) % 3 == 0 else 0); wi = int(abs(y)) % 3
            V += [f(-w/2, -l/2, -2), f(w/2, -l/2, -2), f(w/2, l/2, -2), f(-w/2, l/2, -2), f(-w/2, -l/2, h), f(w/2, -l/2, h), f(w/2, l/2, h), f(-w/2, l/2, h), f(0, -l/2, h+R_), f(0, l/2, h+R_), f(-w/2-e, -l/2-e, h-.1), f(w/2+e, -l/2-e, h-.1), f(w/2+e, l/2+e, h-.1), f(-w/2-e, l/2+e, h-.1), f(0, -l/2-e, h+R_+.12), f(0, l/2+e, h+R_+.12)]
            for q_, m_ in (((0, 1, 5, 8, 4), wi), ((1, 2, 6, 5), wi), ((2, 3, 7, 9, 6), wi), ((3, 0, 4, 7), wi), ((10, 14, 15, 13), 3+ri), ((14, 11, 12, 15), 3+ri)): F.append(tuple(k+j for j in q_)); I.append(m_)
            for sg in (-1, 1):
                for v in np.arange(-l/2+1.4, l/2-1.2, 2.8):
                    for fl in range(1 if h < 5 else 2): k = len(V); X_ = sg*(w/2+.03); V += [f(X_, v-.55, 1+fl*2.6), f(X_, v+.55, 1+fl*2.6), f(X_, v+.55, 2.2+fl*2.6), f(X_, v-.55, 2.2+fl*2.6)]; F.append((k, k+1, k+2, k+3)); I.append(7)
        mesh('houses', V, F, wl+rc+[wn], I, smooth=False); print('домов', len(H))
    def car_row(G, a, b, seed=4):
        rnd = random.Random(seed); K = G.kv
        for sg in (-1, 1):
            v = a+rnd.uniform(0, 60)
            while v < b and v < G.S[-1]: hh, mm = G.w(v); o = sg*(mm+(hh-mm)*(.7 if rnd.random() < .65 else .27) if mm > .28 else hh*.48); G.cars.append((v, sg, o, inst(rnd.choice(K), tuple(G.P(v, o, .12)), G.A(v)+(math.pi if sg < 0 else 0)))); v += rnd.uniform(35, 170)
    def finish(G, ph, sky, sun):
        sc = G.sc; fog(*((900, 60000) if ph else (1200, 45000)), BG)
        if not ph: return
        W = sc.world.node_tree; o = next(n for n in W.nodes if n.type == 'OUTPUT_WORLD'); bg = node(W, 'Background'); sk = node(W, 'TexSky'); sk.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in [e.identifier for e in sk.bl_rna.properties['sky_type'].enum_items] else 'NISHITA'; sk.sun_disc = False; sk.sun_elevation = math.radians(sun[0]); sk.sun_rotation = math.radians(sun[1]); sk.altitude = 1500; W.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .10; W.links.new(bg.outputs[0], o.inputs[0])
        for l in bpy.data.objects:
            if l.type == 'LIGHT': 
                if l.data.type == 'SUN': l.data.energy = 3.5; l.data.angle = .009; l.data.color = (1, .94, .84); e, z = math.radians(sun[0]), math.radians(sun[1]); l.rotation_euler = Vector((-math.sin(z)*math.cos(e), -math.cos(z)*math.cos(e), -math.sin(e))).to_track_quat('-Z', 'Y').to_euler()
                elif l.data.type == 'AREA': l.data.energy = 0
        for m in bpy.data.materials:
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'EMISSION': n.inputs[0].default_value = (.42, .53, .68, 1)
                    if n.type == 'MAP_RANGE': n.interpolation_type = 'LINEAR'; n.inputs[1].default_value = 200; n.inputs[2].default_value = 26000; n.inputs[4].default_value = .85
    def cam(G, pos, tgt, lens): camera(G.sc, tuple(pos), tuple(tgt), lens); G.sc.camera.data.clip_end = 90000; G.sc.camera.data.clip_start = .3
    def render(G, out, res, spp, threads=1):
        sc = G.sc; W, H = res; cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = spp; cy.use_denoising = True; cy.max_bounces = 4; sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = threads; ph = G.look == 'фото'; sc.view_settings.view_transform = 'AgX' if ph else 'Standard'
        if ph: sc.view_settings.look = next((e for e in ('AgX - Medium High Contrast', 'AgX - Base Contrast') if e in [i.identifier for i in sc.view_settings.bl_rna.properties['look'].enum_items]), 'None')
        sc.view_settings.exposure = .35 if ph else -.15; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = out; bpy.ops.render.render(write_still=True)
def water(ph):
    m = mat('river', '#2f6f66' if ph else '#7fb4c4', .12 if ph else .2)
    if not ph: return m
    t = m.node_tree; b = t.nodes['Principled BSDF']; n1, n2 = noise(t, .22, 6), noise(t, 1.1, 5); r = node(t, 'ValToRGB'); r.color_ramp.elements[0].position = .50; r.color_ramp.elements[0].color = lin('#17564e'); r.color_ramp.elements[1].position = .80; r.color_ramp.elements[1].color = lin('#cfe4de'); t.links.new(math_(t, 'ADD', math_(t, 'MULTIPLY', n1, .55), math_(t, 'MULTIPLY', n2, .45)), r.inputs[0]); t.links.new(r.outputs[0], b.inputs['Base Color']); bump(t, math_(t, 'ADD', n1, math_(t, 'MULTIPLY', n2, .5)), .7, .5); return m
def asphalt():
    m = mat('asf', '#5d5f61', .82); t = m.node_tree; r = node(t, 'ValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[0].color = lin('#5b5b5a'); r.color_ramp.elements[1].position = .68; r.color_ramp.elements[1].color = lin('#6d6c6a'); t.links.new(noise(t, .35, 10), r.inputs[0]); t.links.new(r.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color']); bump(t, noise(t, 40, 3), .25, .01); return m
def treekind(k, ph):
    """дерево из лоскутов листвы: 0-1 круглые кусты, 2-3 ивы и тополя, 4-5 высокие тополя"""
    rnd = np.random.default_rng(k+11); H, R_ = ((2.6, 1.7), (3.4, 2.1), (6., 2.6), (7.5, 2.8), (11, 1.6), (13, 1.9))[k]; n = (900, 1100, 1700, 2000, 1900, 2200)[k]; u = rnd.normal(size=(n, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; c = u*rnd.uniform(.45, 1, (n, 1))**.5*(1+.35*np.sin(u[:, :1]*5+k)*np.cos(u[:, 1:2]*4)); c = c*[R_, R_, H*.42]+[0, 0, H*.56]; d = rnd.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.cross(d, rnd.normal(size=(n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; z = rnd.uniform(.16, .34, (n, 1))*(1 if k < 2 else 1.35); V = np.stack([c-d*z, c+e*z*.7, c+d*z, c-e*z*.7], 1).reshape(-1, 3)
    if not hasattr(M, 'leaf'):
        M.leaf = []; M.bark = mat('bark', '#5a4c3e', .95)
        for a in ('#7d9a48', '#688a42', '#93a556'):
            m = mat('leaf'+a, a, .7); t = m.node_tree; g = node(t, 'NewGeometry'); q = node(t, 'ValToRGB'); q.color_ramp.elements[0].color = [x*.7 for x in lin(a)[:3]]+[1]; q.color_ramp.elements[1].color = [min(1, x*1.5) for x in lin(a)[:3]]+[1]; t.links.new(g.outputs['Random Per Island'], q.inputs[0]); t.links.new(q.outputs[0], t.nodes['Principled BSDF'].inputs['Base Color']); M.leaf.append(m)
    def f(): mesh('lv', V.tolist(), np.arange(n*4).reshape(-1, 4).tolist(), [M.leaf[k % 3]], smooth=False); tube([(0, 0, -.5), (.05, 0, H*.3), (0, .05, H*.7)], .05+.012*H, M.bark)
    return join(f, f'tree{k}')
def rock(k):
    rnd = np.random.default_rng(k); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; me = o.data; V = np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    for _ in range(14): n = rnd.normal(size=3); n /= np.linalg.norm(n); h = rnd.uniform(.5, .85); d = V@n-h; V -= np.outer(np.maximum(d, 0), n)
    V *= [1, rnd.uniform(.6, 1), rnd.uniform(.5, .8)]; me.vertices.foreach_set('co', V.ravel()); me.materials.append(M.rock); me.update()
def tuft(k):
    rnd = np.random.default_rng(k); n = 170; a = rnd.uniform(0, 6.28, n); r0 = rnd.uniform(0, .16, n); l = rnd.uniform(.25, .6, n); s_ = rnd.uniform(.3, 1.1, n); d = np.stack([np.cos(a)*s_, np.sin(a)*s_, np.ones(n)], 1); d /= np.linalg.norm(d, axis=1)[:, None]; b = np.stack([np.cos(a)*r0, np.sin(a)*r0, 0*a], 1); w = np.stack([-np.sin(a), np.cos(a), 0*a], 1)*.014; V = np.stack([b-w, b+w, b+d*l[:, None]], 1).reshape(-1, 3); c = ('#9c9461', '#8b8f63', '#a8996b', '#77804f')[k]
    mesh('tf', V.tolist(), np.arange(n*3).reshape(-1, 3).tolist(), [mat('tuft'+c, c, .9)], smooth=False)
def sedan(m):
    """машина по боковому силуэту: кузов, остекление, колёса, фары"""
    if not hasattr(M, 'glass'): M.glass = mat('glass', '#15191d', .06); M.tyre = mat('tyre', '#1b1b1c', .8); M.rim = mat('rim', '#a9adb0', .3); M.hlp = mat('hlp', '#e9edf0', .1); M.tlp = mat('tlp', '#8e1712', .2)
    def loft(P, mt, bev):   # P: (y, z, полуширина)
        V = [(sg*x, y, z) for sg in (-1, 1) for y, z, x in P]; n = len(P); F = [tuple(range(n))[::-1], tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]; o = mesh('b', V, F, [mt], smooth=True); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 3; b.limit_method = 'ANGLE'; b.angle_limit = .35; return o
    loft([(-2.2, .32, .84), (-2.28, .62, .88), (-2.2, .98, .84), (-1.75, 1.03, .84), (.75, .98, .86), (1.9, .84, .82), (2.22, .68, .78), (2.25, .36, .8)], m, .07); loft([(-1.72, 1., .74), (-1.05, 1.4, .60), (.05, 1.43, .60), (.95, .97, .74)], M.glass, .05); loft([(-1.12, 1.395, .60), (-1., 1.45, .57), (.0, 1.475, .57), (.12, 1.42, .60)], m, .03)
    for y in (-1.38, 1.38):
        for x in (-.8, .8): cyl((x, y, .33), .33, .21, M.tyre, .03, (0, math.pi/2, 0)); cyl((x*1.04, y, .33), .2, .19, M.rim, .02, (0, math.pi/2, 0))
    for x in (-.6, .6): box((x, 2.17, .66), (.34, .12, .13), M.hlp, .03); box((x, -2.23, .8), (.34, .08, .14), M.tlp, .03)
def km(v): a, b = v.split('+'); return (int(a)-101)*1000+float(b)
if __name__ == '__main__':
    import time; D, A_, B_, lens, out, res, spp, look_ = sys.argv[1:9]; t0 = time.time(); a, b = [(km(v.split(',')[0]), *map(float, v.split(',')[1:])) for v in (A_, B_)]; G = Gorge(D, a[0], a[0], look_); G.cam(G.P(*a), G.P(*b), float(lens)); t1 = time.time(); G.render(out, tuple(map(int, res.split('x'))), int(spp)); print('ok', out, 'сборка', round(t1-t0), 'с, кадр', round(time.time()-t1), 'с')
