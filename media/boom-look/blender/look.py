"""Образы «макет на настоящем рельефе Боома». BOOM=boom.npz python look.py OUTDIR 1,2,3 540x960 32"""
import sys, os, random
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../clay-kit'))
from clay import *
D = np.load(os.environ['BOOM']); BG = '#e8e6e1'

def math_(t, op, a, b=0, c=0):
    n = t.nodes.new('ShaderNodeMath'); n.operation = op
    for i, v in enumerate((a, b, c)):
        if hasattr(v, 'links') or not isinstance(v, (int, float)): t.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]
def relief(name, col, line, step, lw, amp=.55, rough=.9):
    """белый рельеф с тонкими горизонталями одинаковой толщины на любом уклоне"""
    m = mat(name, col, rough); t = m.node_tree; g = t.nodes.new('ShaderNodeNewGeometry'); p = t.nodes.new('ShaderNodeSeparateXYZ'); n = t.nodes.new('ShaderNodeSeparateXYZ')
    t.links.new(g.outputs['Position'], p.inputs[0]); t.links.new(g.outputs['Normal'], n.inputs[0])
    sl = math_(t, 'SQRT', math_(t, 'MAXIMUM', math_(t, 'SUBTRACT', 1, math_(t, 'MULTIPLY', n.outputs[2], n.outputs[2])), 0))
    f = math_(t, 'ABSOLUTE', math_(t, 'SUBTRACT', math_(t, 'FLOORED_MODULO', p.outputs[2], step), step/2)); hit = math_(t, 'LESS_THAN', f, math_(t, 'MULTIPLY', sl, lw/2)); hit = math_(t, 'MULTIPLY', hit, math_(t, 'GREATER_THAN', sl, .06))
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(math_(t, 'MULTIPLY', hit, amp), mx.inputs[0]); mx.inputs[6].default_value = lin(col); mx.inputs[7].default_value = lin(line)
    t.links.new(mx.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); return m
def floor(z, size, cell, lw, bg=BG, line='#d3d0ca'):
    m = mat('grid', bg, .95); t = m.node_tree; g = t.nodes.new('ShaderNodeNewGeometry'); p = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Position'], p.inputs[0])
    h = [math_(t, 'LESS_THAN', math_(t, 'FLOORED_MODULO', p.outputs[i], cell), lw) for i in (0, 1)]; mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(math_(t, 'MAXIMUM', *h), mx.inputs[0]); mx.inputs[6].default_value = lin(bg); mx.inputs[7].default_value = lin(line)
    t.links.new(mx.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z)); put(bpy.context.object, m)
def fog(a, b, col=BG, top=1.0):
    bpy.context.scene.cycles.use_light_tree = False   # иначе туман считается лампой и гасит солнце
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        if m != M.aglow: m.cycles.emission_sampling = 'NONE'
        t = m.node_tree; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); s = o.inputs[0].links[0].from_socket
        c = t.nodes.new('ShaderNodeCameraData'); r = t.nodes.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; r.inputs[1].default_value = a; r.inputs[2].default_value = b; r.inputs[4].default_value = top; t.links.new(c.outputs['View Distance'], r.inputs[0])
        lp = t.nodes.new('ShaderNodeLightPath'); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = lin(col); mx = t.nodes.new('ShaderNodeMixShader')
        t.links.new(math_(t, 'MULTIPLY', r.outputs[0], lp.outputs['Is Camera Ray']), mx.inputs[0]); t.links.new(s, mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
def mesh(name, v, f, mats, idx=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); [me.materials.append(m) for m in mats]
    if idx is not None: me.polygons.foreach_set('material_index', np.asarray(idx, np.int32))
    me.polygons.foreach_set('use_smooth', np.full(len(me.polygons), smooth)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def slab(x, y, Z, zb, top, side, special=None, sm=None):
    """кусок рельефа с ровными боками; special = (маска вершин, материал)"""
    H, W = Z.shape; X, Y = np.meshgrid(x, y); v = np.stack([X, Y, Z], -1).reshape(-1, 3); i = np.arange(H*W).reshape(H, W)
    q = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); idx = np.zeros(len(q), int)
    if special is not None: k = special[0]; idx = (k[:-1, :-1] & k[:-1, 1:] & k[1:, 1:] & k[1:, :-1]).reshape(-1).astype(int)
    mesh('relief', v.tolist(), q.tolist(), [top]+([special[1]] if special else []), idx)
    for r in (i[0], i[-1][::-1], i[:, 0][::-1], i[:, -1]):
        a = v[r]; b = a.copy(); b[:, 2] = zb; n = len(a); mesh('side', np.vstack([a, b]).tolist(), [(k+1, k, n+k, n+k+1) for k in range(n-1)], [side], smooth=False)
def ribbon(r, off0, off1, dz, m, z=None):
    t = np.gradient(r[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([t[:, 1], -t[:, 0]], 1); a = np.c_[r[:, :2]+n*off0, r[:, 2]+dz]; b = np.c_[r[:, :2]+n*off1, r[:, 2]+dz]; k = len(r)
    return mesh('ribbon', np.vstack([a, b]).tolist(), [(i, k+i, k+i+1, i+1) for i in range(k-1)], [m])
def path(r):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(r[:, :2], axis=0), axis=1))]; y0 = np.interp(0, r[np.argsort(r[:, 1]), 1], s[np.argsort(r[:, 1])])
    def at(d, side=0):
        d = d+y0; p = np.array([np.interp(d, s, r[:, i]) for i in range(3)]); q = np.array([np.interp(d+2, s, r[:, i]) for i in range(2)]); u = q-p[:2]; u /= np.hypot(*u); return Vector((p[0]+u[1]*side, p[1]-u[0]*side, p[2])), math.atan2(-u[0], u[1])
    return at, y0, s[-1]-y0
def join(fn, name):
    old = set(bpy.data.objects); fn(); new = [o for o in bpy.data.objects if o not in old]; c = bpy.data.collections.new(name)
    for o in new:
        for k in list(o.users_collection): k.objects.unlink(o)
        c.objects.link(o)
    return c
def inst(c, p, rz=0, s=1):
    o = bpy.data.objects.new('i', None); o.instance_type = 'COLLECTION'; o.instance_collection = c; o.location = p; o.rotation_euler = (0, 0, rz); o.scale = (s,)*3; bpy.context.collection.objects.link(o); return o

# ---------- опора по размерам проекта: мачта 12 м, вылет 1,5 м, две панели 825×1212 мм под 18°, батареи под ними
def lamp(x, z, sg, on, w=None):
    r = (0, -sg*math.radians(8), 0); w = w or M.w; T = lambda dx, dz: (x+sg*dx*math.cos(.14)-0*dz, 0, z+dx*math.sin(.14)+dz)
    box(T(.56, 0), (1.118, .324, .07), w, .03, r)
    for k in range(9): box(T(.56, .055), (.86, .009, .05), w, 0, r) if False else None
    for k in range(-5, 6): o = box((T(.6, .052)[0], k*.026, T(.6, .052)[2]), (.8, .008, .045), w, 0, r)
    box(T(.6, -.04), (.86, .25, .012), M.aglow if on else M.g, .004, r)
def arms(z, t=1):
    for sg in (-1, 1):
        tube([(0, 0, z-2.1+0), (sg*.12, 0, z-1.55), (sg*.45, 0, z-1.05), (sg*.95, 0, z-.78), (sg*1.5, 0, z-.7)], .032*t, M.w); tube([(0, 0, z-2.65), (sg*.08, 0, z-2.1), (sg*.3, 0, z-1.45), (sg*.62, 0, z-.97)], .02*t, M.w)
def solar(z, dz=0, big=1):
    a = math.radians(18); n = Vector((0, -math.sin(a), math.cos(a))); u = Vector((0, math.cos(a), math.sin(a))); c = Vector((0, 0, z)); r = (a, 0, 0)
    for s in (-1, 1):
        q = c+Vector((s*.42*big, 0, 0)); box(q, (.825*big, 1.212*big, .035), M.l, .004, r); box(q+n*.018, (.79*big, 1.177*big, .006), M.pv, 0, r)
        for k in range(1, 6): box(q+n*.0215+u*(k/6-.5)*1.177*big, (.79*big, .006, .002), M.line, 0, r)
        for k in range(1, 5): box(q+n*.0215+Vector(((k/5-.5)*.79*big, 0, 0)), (.006, 1.177*big, .002), M.line, 0, r)
def pole(on=False, fat=1.0):
    lathe([(0, 0), (.5, 0), (.45, .28), (.2, .3), (.13*fat, .34), (.075*fat, 12.4), (0, 12.4)], (0, 0, 0), M.w); arms(12, fat*1.3)
    for sg in (-1, 1): lamp(sg*1.42, 11.3, sg, on)
    solar(12.72); [box((s*.47, -.02, 12.58), (.56, .3, .1), M.d, .01, (.314, 0, 0)) for s in (-1, 1)]
def car(col=None):
    m = col or M.w; box((0, 0, .72), (1.8, 4.4, .75), m, .22); box((0, -.2, 1.3), (1.55, 2.3, .65), M.d, .22); [cyl((a, b, .42), .36, .26, M.d, .04, (0, math.pi/2, 0)) for a in (-.8, .8) for b in (-1.35, 1.35)]
def setup(bg=BG, **k):
    sc = base(bg, catch=False, **k); bpy.data.objects.remove(M.floor); wt = sc.world.node_tree; b = wt.nodes['Background']; b2 = wt.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = lin(bg); lp = wt.nodes.new('ShaderNodeLightPath'); mx = wt.nodes.new('ShaderNodeMixShader')
    wt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); wt.links.new(b.outputs[0], mx.inputs[1]); wt.links.new(b2.outputs[0], mx.inputs[2]); wt.links.new(mx.outputs[0], next(n for n in wt.nodes if n.type == 'OUTPUT_WORLD').inputs[0]); M.line = mat('ln', '#8c97a6', .5); M.road = mat('road', '#7d8085', .9); M.mark = mat('mark', '#f7f5f0', .8); M.water = mat('water', '#7fb4c4', .2); M.green = mat('green', '#98a355', .9); M.rel = relief('rel', '#f3f1ec', '#b9b4aa', 40, 1.5); M.side = mat('side', '#dedbd5', .95); M.red = mat('red', '#d9553b', .6); return sc
def local(n, crop=None, zb=None, special=None):
    x, y, Z = D[f'{n}_x'], D[f'{n}_y'], D[f'{n}_Z'].copy(); r = D[f'{n}_road']; v = D[f'{n}_river']
    if crop: i = (x >= crop[0]) & (x <= crop[1]); j = (y >= crop[2]) & (y <= crop[3]); x, y, Z = x[i], y[j], Z[np.ix_(j, i)]; r = r[(r[:, 1] >= y[0]) & (r[:, 1] <= y[-1])]; v = v[(v[:, 1] >= y[0]) & (v[:, 1] <= y[-1])]
    slab(x, y, Z, zb if zb is not None else Z.min()-30, M.rel, M.side, special(x, y, Z) if special else None)
    from numpy import interp
    def gz(a, b):
        i = min(max(np.searchsorted(x, a), 1), len(x)-1); j = min(max(np.searchsorted(y, b), 1), len(y)-1); tx = (a-x[i-1])/(x[i]-x[i-1]); ty = (b-y[j-1])/(y[j]-y[j-1]); return (Z[j-1, i-1]*(1-tx)+Z[j-1, i]*tx)*(1-ty)+(Z[j, i-1]*(1-tx)+Z[j, i]*tx)*ty
    ribbon(r, -10.6, 10.6, .05, M.road); ribbon(r, -1, 1, .32, M.mark); [ribbon(r, o-.12, o+.12, .1, M.mark) for o in (-10.1, 10.1)]
    at, y0, L = path(r)
    if len(v): ribbon(v, -12, 12, 0, M.water)
    return at, gz, v, L
def dashes(at, a, b):
    V, F = [], []
    for d in np.arange(a, b, 9):
        for o in (-5.5, 5.5): k = len(V); V += [tuple(at(q, o+w)[0]+Vector((0, 0, .11))) for q, w in ((d, -.1), (d, .1), (d+3.5, .1), (d+3.5, -.1))]; F.append((k, k+1, k+2, k+3))
    mesh('dash', V, F, [M.mark])
def bushes(v, gz, n, far, y1, seed=3, lo=16):
    rnd = random.Random(seed); c = [join(lambda s=s: ball((0, 0, s*.6), s, M.green), f'b{s}') for s in (1.6, 2.3, 3.0)]
    for _ in range(n):
        k = rnd.randrange(len(v)); 
        if v[k, 1] > y1: continue
        a = v[k, 0]+rnd.choice((-1, 1))*rnd.uniform(lo, far); b = v[k, 1]+rnd.uniform(-5, 5)
        yield_ok = abs(a) < 1e5 and near(a, b) > 24
        if yield_ok: inst(rnd.choice(c), (a, b, gz(a, b)))
near = None
def near_fn(r):
    global near; near = lambda a, b: np.hypot(r[:, 0]-a, r[:, 1]-b).min()

def whole(night=False, haze=(95, 260), strip=False, lit=(0, 1), ex=1.35):
    sc = setup('#14181f', sun=.75, world=.24, sun_col=(.6, .75, 1), sun_rot=(50, 0, 60)) if night else setup(sun=2.7, world=.55, sun_rot=(52, 0, 40), sun_col=(1, .97, .92))
    k = .001; x, y, Z = D['x']*k, D['y']*k, D['Z']; z = (Z-1100)*k*ex; lake = (Z < 1609.5) & (np.meshgrid(x, y)[0] > D['rx'][-1]*k-3)
    M.rel = relief('rel2', '#8e95a1' if night else '#f3f1ec', '#5d6572' if night else '#bdb8ae', .1*ex, .028, .5); zb = -1.3
    if night: M.side = mat('side2', '#6b727e'); M.water = mat('w2', '#31506a', .2); M.road = M.aglow
    # озеро: сглаженный берег и ровная вода
    f = lake.astype(float); g = np.exp(-np.arange(-9, 10)**2/18.); g /= g.sum()
    for ax in (0, 1): f = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 9, 'edge'), g, 'valid'), ax, f)
    lv = (1609.5-1100)*k*ex; w = np.clip(f/.15, 0, 1); z = z*(1-w)+(lv+(.5-f)*.12)*w; xl = D['rx'][-1]*k-3
    mesh('lake', [(xl, y[0], lv), (x[-1], y[0], lv), (x[-1], y[-1], lv), (xl, y[-1], lv)], [(0, 1, 2, 3)], [M.water])
    slab(x, y, z, zb, M.rel, M.side); floor(zb, 400, 4, .035, '#1b2028' if night else BG, '#262c36' if night else '#d3d0ca')
    H = lambda px, py: z[np.clip(np.searchsorted(y, py), 0, len(y)-1), np.clip(np.searchsorted(x, px), 0, len(x)-1)]
    rv = D['river']*k; ker = np.ones(9)/9; rv = np.stack([np.convolve(np.pad(rv[:, i], 4, 'edge'), ker, 'valid') for i in (0, 1)], 1)[::3]; tube([(a, b, H(a, b)+.02) for a, b in rv], .055, M.water)
    rx, ry = D['rx']*k, D['ry']*k; zz = np.convolve(np.pad((D['rz']-1100)*k*ex, 6, 'edge'), np.ones(13)/13, 'valid'); pts = M.pts = np.array([(a, b, max(c, H(a, b))+.09) for a, b, c in zip(rx, ry, zz)])[::6]
    if night:
        i0, i1 = int(lit[0]*len(pts)), int(lit[1]*len(pts)); tube(pts.tolist(), .045, mat('dim', '#4a5160'))
        if i1-i0 > 2: M.lit_ob = tube(pts[i0:i1].tolist(), .075, M.aglow)
        for p in pts[i0:i1:4]:
            L = bpy.data.lights.new('p', 'POINT'); L.energy = 9; L.color = (1, .66, .24); L.shadow_soft_size = .12; o = bpy.data.objects.new('p', L); o.location = p+np.array([0, 0, .35]); bpy.context.collection.objects.link(o)
    elif strip:
        q = np.array([(a, b, max(c, max(H(a+u, b+v) for u in (-.1, 0, .1) for v in (-.1, 0, .1)))) for a, b, c in zip(rx, ry, zz)])[::3]; q[:, 2] = np.convolve(np.pad(q[:, 2], 10, 'edge'), np.ones(21)/21, 'valid')
        for i in (0, 1): q[:, i] = np.convolve(np.pad(q[:, i], 4, 'edge'), np.ones(9)/9, 'valid')
        ribbon(q, -.17, .17, .05, M.road); ribbon(q, -.022, .022, .062, M.a); [ribbon(q, o-.012, o+.012, .06, M.mark) for o in (-.145, .145)]; M.pts = q+np.array([0, 0, .13])
    else:
        i1 = int(lit[1]*len(pts)); M.day_ob = tube(pts[:i1].tolist(), .1, M.a)
        if i1 < len(pts)-2: tube(pts[i1:].tolist(), .05, M.g)
    camera(sc, (-17, -72, 84), (2.6, 5.5, 0), 43); fog(*haze, '#14181f' if night else BG)
    return sc, {'k101': pts[0].tolist(), 'k172': pts[-1].tolist(), 'lake': (rx[-1]+2.2, ry[-1]+1.5, (1609-1100)*k*ex)}
def f1(): return whole()
def f6(): return whole(True)
def f2():
    sc = setup(sun=2.4, world=.5, sun_rot=(52, 0, -48)); M.rel = relief('r2', '#f1efea', '#b3aea4', 15, 1.0, .55); at, gz, v, L = local('in'); near_fn(D['in_road']); dashes(at, -100, 900)
    c = join(lambda: pole(True, 1.5), 'pole'); [inst(c, *at(d)) for d in range(-50, 2600, 25)]
    q, w = join(car, 'car'), join(lambda: car(M.d), 'car2')
    for d, o, e in ((38, 5.5, q), (96, 3, w), (150, 8, q), (240, 5, q), (70, -5.5, q), (180, -8, w), (330, -4, q)): p, a = at(d, o); inst(e, p, a+(math.pi if o < 0 else 0))
    bushes(v, gz, 420, 60, 1500); p, a = at(-62, -19); t, _ = at(230, -4); camera(sc, p+Vector((0, 0, 24)), t+Vector((0, 0, 40)), 32); fog(500, 3400); return sc, {'a': at(50)[0]+Vector((0, 0, 1)), 'b': at(75)[0]+Vector((0, 0, 1))}
def f3():
    sc = setup(sun=2.4, world=.55, sun_rot=(48, 0, -40)); M.rel = relief('r3', '#f1efea', '#b9b4aa', 4, .16, .6); at, gz, v, L = local('cut', (-104, 62, 0, 66), -46); floor(-46, 3000, 20, .22); near_fn(D['cut_road'])
    M.rel.node_tree  # горизонтали через 40 м здесь слишком редкие
    dashes(at, 3, 60); c = join(lambda: pole(True, 1.7), 'pole'); [inst(c, *at(d)) for d in (12, 37, 62)]
    w, g = M.w, M.g; keep = {n: getattr(M, n) for n in ('w', 'g', 'd', 'l', 'pv', 'line', 'aglow')}; [setattr(M, n, M.red) for n in keep]; bad = join(lambda: pole(False, 1.7), 'bad'); [setattr(M, n, m) for n, m in keep.items()]
    P = {}
    for n, o in (('l', -24), ('r', 25)): p, a = at(12, o); p.z = gz(p.x, p.y); inst(bad, p, a); P[n] = p+Vector((0, 0, 6))
    p, a = at(24, 5.5); inst(join(car, 'car'), p, a); p, a = at(40, -5.5); inst(join(lambda: car(M.d), 'c2'), p, a+math.pi)
    camera(sc, (-52, -205, 112), (-17, 30, 12), 57); fog(400, 900); P['c'] = at(12)[0]+Vector((0, 0, 12.8)); return sc, P
def f4():
    """выход из ущелья: тот же большой макет, камера над озером, опоры условно увеличены (стоят через 1 км)"""
    sc, lab = whole(haze=(16, 62), strip=True); k = .001; sc.cycles.use_light_tree = False
    c = join(lambda: pole(True, 2.2), 'pole'); pts = M.pts; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    for d in np.arange(s[-1]-.3, s[-1]-40, -1.0):
        p, q = [np.array([np.interp(v, s, pts[:, i]) for i in range(3)]) for v in (d, d+.3)]; inst(c, p-np.array([0, 0, .08]), math.atan2(-(q-p)[0], (q-p)[1]), .075)
    e = pts[-1]; camera(sc, e+np.array([6.2, -3.6, 4.6]), e+np.array([-9, 1.9, 0]), 36); return sc, {'lake': (e+np.array([2.2, -.6, 0])).tolist()}
def f5():
    sc = setup(sun=2.5, world=.68, sun_rot=(42, 0, -36)); floor(0, 300, 1, .008)
    lathe([(0, 0), (.13, 0), (.105, 2.35), (0, 2.35)], (0, 0, 0), M.w); arms(3.0, 1.35)
    for sg in (-1, 1): lamp(sg*1.72, 2.32, sg, True); tube([(sg*1.5, 0, 2.3), (sg*1.72, 0, 2.32)], .006, M.g)
    zb, zs = 3.35, 4.55
    for s in (-1, 1): box((s*.36, 0, zb), (.62, .42, .2), M.d, .02); [box((s*.36+(k-1.5)*.13, -.213, zb), (.1, .012, .12), M.aglow, .004) for k in range(4)]
    solar(zs)
    for x in (-.5, .5): tube([(x, 0, zb+.13), (x, 0, zs-.12)], .006, M.g)
    tube([(0, 0, 2.36), (0, 0, 3.24)], .006, M.g)
    camera(sc, (3.4, -12.4, 6.4), (0, 0, 3.05), 43); fog(17, 50); return sc, {'panel': (.8, -.4, 4.45), 'bat': (.68, -.2, 3.35), 'lamp': (-2.2, -.1, 2.42)}
if __name__ == '__main__': run({1: f1, 2: f2, 3: f3, 4: f4, 5: f5, 6: f6})
