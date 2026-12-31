"""Ролик «беда -> решение» на настоящем рельефе Боома: LAMP=lamp2.blend TER=папка(ter121.blend, ter131.blend из terrain.py) PREP=папка точек python story.py ПАПКА SPP ШхВ НАЧАЛО КОНЕЦ ШАГ   (кадры 24/с)
Место: км 131 (x вправо склон, y назад по трассе, 0 = ось), узкое место км 121. Юг настоящий. Светильник и опора в настоящих размерах. Точки подписей в .json"""
import os, sys, json, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); a_ = sys.argv; sys.path.insert(0, HERE); from story_beats import S as T0, END3D
DIR_, F0, F1, FS = a_[1], int(a_[4]), int(a_[5]), int(a_[6]); sys.argv = ['x', a_[1], 'turn', a_[2], a_[3], '0', '1', '1']
exec(open(HERE+'/film.py').read().split("\nif SC == 'tower':")[0].replace('__file__', "HERE+'/x'"))
SHOW = lambda E, on: hide(E, not on); W1, W2 = world(); SUN = sunl(3.0, (-.55, -.8, .75)); lights((0, 0, 12), 3.2, .3); AL = [(o.data, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'AREA']
CONC = mat('conc2', '#efece6', .85); RED = emi(mat('red', '#d8322a', .5), '#d8322a', .35); GLS = mat('gls', '#30363d', .15); CARW = mat('carw', '#f4f4f1', .3); RAIL = mat('rl', '#b6bcc1', .4, .4); CLOUD = mat('cloud', '#a9adb3', 1.)
import numpy as np
class Place:   # кусок трассы: V0 = где стоит герой; местные оси: y назад по трассе, x вправо от этого направления
    def __init__(p, km, V0, south):
        d = p.d = np.load(f"{os.environ['PREP']}/{km}.npz"); p.V0, p.s, p.r = V0, d['s'], d['road']; t = np.gradient(p.r[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; p.n = np.stack([t[:, 1], -t[:, 0]], 1); p.O = p.raw(V0, 0)+[0, 0, .3]; T = np.array([np.interp(V0, p.s, t[:, k]) for k in (0, 1)]); T /= np.hypot(*T); p.ey, p.ex = -T, -np.array([T[1], -T[0]])
        p.X = Matrix(((*p.ex, 0, -float(p.ex@p.O[:2])), (*p.ey, 0, -float(p.ey@p.O[:2])), (0, 0, 1, -float(p.O[2])), (0, 0, 0, 1))); so = np.array(south); p.S = Vector((float(so@p.ex), float(so@p.ey), 0)).normalized(); p.yaw = math.atan2(p.S.x, -p.S.y)
        with bpy.data.libraries.load(f"{os.environ['TER']}/ter{km}.blend") as (a, b): b.objects = list(a.objects)
        c = p.c = bpy.data.collections.new(f'km{km}'); sc.collection.children.link(c); ins = {o for k in bpy.data.collections if k is not c for o in k.objects}
        for o in b.objects:
            if o is None or o in ins or o.type in ('LIGHT', 'CAMERA') or o.name.split('.')[0] == 'bar' and len(c.objects) and sum(q.name.startswith('bar') for q in c.objects) >= 2: continue
            c.objects.link(o); o.matrix_basis = p.X@o.matrix_basis
    def raw(p, v, o): return np.array([np.interp(v, p.s, p.r[:, j])+(np.interp(v, p.s, p.n[:, j])*o if j < 2 else 0) for j in range(3)])
    def __call__(p, x, y, z=0): q = p.raw(p.V0-y, -x); return p.X@Vector((q[0], q[1], q[2]+.3+z))
    def ang(p, y): a, b = p(0, y-2), p(0, y+2); return math.atan2(a.x-b.x, b.y-a.y)
    def wd(p, y): return float(np.interp(p.V0-y, p.s, p.d['hw'])), float(np.interp(p.V0-y, p.s, p.d['md']))
    def ground(p, x, y):   # высота земли над осью в этом месте, местная
        if abs(x) < p.wd(y)[0]+.5: return -.18
        q = p.raw(p.V0-y, -x); gx, gy, Z = p.d['x'], p.d['y'], p.d['Z']; i, j = np.interp(q[1], gy, range(len(gy))), np.interp(q[0], gx, range(len(gx))); a, b = int(i), int(j); u, v = i-a, j-b; return float((Z[a, b]*(1-v)+Z[a, b+1]*v)*(1-u)+(Z[a+1, b]*(1-v)+Z[a+1, b+1]*v)*u-q[2]-.3)
A131, A121 = Place(131, 250, (.46, .89)), Place(121, 140, (-.92, .39)); PL = A131
FOG = [n for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type == 'EMISSION']; sc.cycles.use_light_tree = False; [setattr(n.inputs[1], 'default_value', .06) for m in bpy.data.materials if m.name.startswith('near') for n in m.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY' and not n.inputs[1].is_linked and abs(n.inputs[1].default_value-.4) < 1e-4]; CONC = mat('conc2', '#f1eee7', .85)
POLES = (0, 25, 50, 121, 157)
def side(pl, y0, y1, pts, z, m):   # лента вдоль оси: точки сечения (x, z)
    ys = np.arange(y0, y1+.1, 3.); n = len(pts); V = [tuple(pl(x, y, q)) for y in ys for x, q in pts]; o = mesh('sec', V, [(i*n+k, i*n+k+1, (i+1)*n+k+1, (i+1)*n+k) for i in range(len(ys)-1) for k in range(n-1)], m); o.users_collection[0].objects.unlink(o); pl.c.objects.link(o)
side(A131, -120, 230, [(-.7, -.2), (-.7, 0), (.7, 0), (.7, -.2)], 0, CONC); e_ = [-120]
for y in (0, 25, 50, 75): e_ += [y-1.6, y+1.6]
for a, b in zip((e_+[119.4])[::2], (e_+[119.4])[1::2]): side(A131, a, b, [(-.3, 0), (-.12, .55), (.12, .55), (.3, 0)], 0, CONC)
side(A131, 158.6, 230, [(-.3, 0), (-.12, .55), (.12, .55), (.3, 0)], 0, CONC)
# --- герой: опора и её части
M, LG, HD = parts(); POLE = group([M, HD]+LG, 'pole'); LG = LG[::-1]; kids = [o for o in HD.children_recursive if o.type == 'EMPTY']; bpy.context.view_layer.update(); wx = lambda o: o.matrix_world.translation.x
pn = sorted([o for o in kids if abs(o.location.z) < 1e-4 and abs(abs(o.location.x)-.4225) < 1e-4], key=wx); bt = sorted([o for o in kids if abs(o.location.z+.078) < 1e-4], key=wx); TL = [o for o in kids if abs(o.rotation_euler[0]-math.radians(27)) < 1e-3]
PHM = next(m for m in bpy.data.materials if m.name.startswith('phosphor')).node_tree.nodes['Principled BSDF'].inputs; PHM['Emission Color'].default_value = lin('#ffd7a0')
BEAM = mat('beam', '#ffa21f', .9); q_ = BEAM.node_tree.nodes['Principled BSDF'].inputs; q_['Emission Color'].default_value = lin('#ffa21f'); q_['Emission Strength'].default_value = .8; SP, CN = [], []
for g in (-1, 1):
    l = bpy.data.lights.new('sp', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .7, .25; l.color = (1, .84, .62); l.spread = math.radians(140); q = bpy.data.objects.new('sp', l); q.location = (g*2.3, 0, 11.1); q.rotation_euler = (0, g*math.radians(-14), 0); q.visible_camera = False; sc.collection.objects.link(q); SP.append(l)
    CN.append(mesh('cone', [(g*2.0, 0, 11.2), (g*.4, -9, .05), (g*8.6, -9, .05), (g*8.6, 9, .05), (g*.4, 9, .05)], [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)], BEAM))
al(BEAM, .10)
# --- готовые опоры для ряда: по центру, сбоку, красная «сюда нельзя»
def arm(g, L, zz, m=None): m = m or ZINC; tube([(0, 0, zz-1.45), (g*.12, 0, zz-1.), (g*.45, 0, zz-.4), (g*max(.95, L*.55), 0, zz-.1), (g*(L+.07), 0, zz+.04)], .045, m)
LC = next(o for o in LG[0].children if o.instance_type == 'COLLECTION').instance_collection
def lampi(g, L, z): arm(g, L, z); o = bpy.data.objects.new('L', None); o.instance_type = 'COLLECTION'; o.instance_collection = LC; o.location = (g*L, 0, z); o.rotation_euler = (0, math.radians(-8), 0 if g > 0 else math.pi); sc.collection.objects.link(o)
def mk(kind):
    if kind == 'bad': ring([(.1625, 0), (.07, 12.05)], RED); [arm(g, 1.45, 11.2, RED) for g in (-1, 1)]; [box((g*1.95, 0, 11.25), (1.1, .32, .1), RED) for g in (-1, 1)]; b = box((0, 0, 0), (3.4, 1.2, .1), RED); b.location = (0, 0, 12.9); b.rotation_euler = (.785, 0, 0); return
    if kind == 'mid': swivel(12.03); head1(27); return
    if kind == 'one': swivel(12.03); tilted(lambda: (ring2(0, [(.075, 12.1), (.038, 12.11), (.038, 12.5)], ZINC), up(-.1)), 27, 12.1); return
    ring([(.1625, 0), (.07, 12.05)], ZINC); box((0, 0, .1), (1, 1, .3), CONC, None, .03); [lampi(g, 1.45, 11.2) for g in ((-1, 1) if kind == 'mast' else (1,))]
def pack2(kind): O = new(lambda: mk(kind)); c = bpy.data.collections.new(kind); [([k.objects.unlink(o) for k in list(o.users_collection)], c.objects.link(o)) for o in O]; return c
CL = {k: pack2(k) for k in ('mid', 'one', 'bad', 'mast', 'mast1')}
def inst(k, pl, x, y, rz=None): o = bpy.data.objects.new('i', None); o.instance_type = 'COLLECTION'; o.instance_collection = CL[k]; o['q'] = (x, y); o.rotation_euler = (0, 0, pl.ang(y) if rz is None else rz); sc.collection.objects.link(o); return o
def pole2(pl, x, y): one = x != 0; return [inst('mast1' if one else 'mast', pl, x, y, pl.ang(y)+(math.pi if x > 0 else 0)), inst('one' if one else 'mid', pl, x, y, pl.yaw)]
SX = lambda y: A121.wd(y)[0]+1.2
ROW = [(o, pl, k, at) for pl, x, y, k, at in ((A131, 0, 25, 'march', .15), (A131, 0, 50, 'march', .75), (A121, SX(38), 38, 'side', .3), (A121, -SX(63), 63, 'side', .65), (A121, SX(88), 88, 'side', 1.0), (A121, -SX(113), 113, 'side', 1.3), (A131, 0, 121, 'gap', .35), (A131, 0, 157, 'gap', .7)) for o in pole2(pl, x, y)]; BAD = inst('bad', A121, 0, 50); BAD2 = inst('bad', A131, 0, 139)
# --- машины, солнце, тучи, ветер, камни
def car(m=None): return group([box((0, 0, .62), (1.8, 4.5, .62), m or CARW, None, .16), box((0, -.1, 1.15), (1.55, 2.4, .55), GLS, None, .18)]+[tube([(s*.92, u*1.4, .33), (s*.7, u*1.4, .33)], .33, GLS) for s in (-1, 1) for u in (-1, 1)], 'car')
CA, CB = car(), car(AMB)
HL = []
for g in (-1, 1): l = bpy.data.lights.new('hl', 'SPOT'); l.spot_size = math.radians(50); l.spot_blend = .7; l.color = (1, .92, .78); l.shadow_soft_size = .1; o = bpy.data.objects.new('hl', l); o.location = (g*.65, 2.4, .75); o.rotation_euler = (math.radians(84), 0, 0); o.parent = CA; sc.collection.objects.link(o); HL.append(l)
TLG = emi(mat('tl', '#ff2a1a', .4), '#ff2a1a', 4); [setattr(box((g*.68, -2.27, .72), (.34, .05, .14), TLG), 'parent', CA) for g in (-1, 1)]; [setattr(box((g*.62, 2.27, .7), (.4, .05, .16), emi(mat('hlm', '#fff2d8', .4), '#fff2d8', 5)), 'parent', CA) for g in (-1, 1)]
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.5, segments=48, ring_count=24); SO = bpy.context.object; SO.data.materials.append(emi(mat('sunm', '#000000', .6), '#ffa21f', 1.)); bpy.ops.object.shade_smooth(); SO.visible_shadow = False; RAY = box((0, 0, .5), (.09, .09, 1), emi(mat('ray', '#000000', .6), '#ffa21f', 1.)); RAY.visible_shadow = False
CG = []
for cx, cy, s in ((-1.5, -1, 1.), (3.2, 1.5, .85), (-5, 3, .8), (7, 0, .7)):
    O = []
    for i in range(6): bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(.9, 1.5)*s, location=((i-2.5)*1.05*s, random.uniform(-.5, .5), random.uniform(-.2, .5)*s), segments=20, ring_count=12); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(CLOUD); O.append(o)
    g = group(O, 'cl'); g['p'] = (cx, cy, 15.9); CG.append(g)
random.seed(5); WND = [(box((0, 0, 0), (random.uniform(3, 7), .03, .03), mat('wnd', '#7f9db5', .8)), random.uniform(-7, 7), random.uniform(3, 15), random.random()) for i in range(26)]
STO = []
for i in range(16):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(.45, 1.35)); o = bpy.context.object; o.data.materials.append(mat('st%d' % i, random.choice(('#8d8478', '#a59b8d', '#776f65')), .95))
    for v in o.data.vertices: v.co *= random.uniform(.78, 1.12)
    STO.append((o, 139+random.uniform(-4.5, 4.5), random.uniform(0, .5), random.uniform(.95, 1.35), random.uniform(3, 9)))
def drop(t, at, d=.45, h=5.):   # падение с маленьким отскоком: высота над местом
    x = (t-at)/d; return h if x < 0 else h*(1-x*x) if x < 1 else .35*math.sin(min(x-1, .6)/.6*math.pi)*(1-min(x-1, .6)) if x < 1.6 else 0
b = lambda n, o=0.: T0[n]+o
CAMK = {'dark': [(0, (-1.6, -44, 2.6), (-4.6, -14, 1.2), 30), (3.6, (-1.6, -31, 2.3), (-4.4, 6, 1.4), 30)], 'lamp': [(0, (9.5, -19, 7.5), (.4, 0, 6.6), 27), (2.6, (9.0, -18.2, 7.3), (.4, 0, 6.6), 27)], 'wires': [(0, (25, -20, 15), (4, 14, 0), 27), (3.4, (28, -17, 19), (4, 26, 0), 27)], 'clear': [(0, (9.5, -19, 7.5), (.4, 0, 6.6), 27), (1.4, (8.5, -17, 8.5), (.4, 0, 7.4), 27)],
 'panel': [(0, (5.6, -7.6, 14.2), (.4, 0, 12.0), 27), (2.6, (5.0, -7.4, 13.8), (.4, 0, 12.0), 27)], 'sunset': [(0, (9.5, -19, 7.5), (.4, 0, 6.6), 27), (2., (9.2, -18.6, 7.3), (.4, 0, 6.6), 27)], 'batt': [(0, (5.6, 5.4, 11.0), (.4, 0, 12.1), 28), (1.5, (5.2, 5.0, 11.0), (.4, 0, 12.1), 28), (1.9, (9.5, -18, 8), (.4, 0, 6.6), 27), (2.6, (9.2, -17.6, 7.8), (.4, 0, 6.6), 27)],
 'cloudy': [(0, (8.0, -14, 12), (.2, 0, 12.6), 27), (3.4, (7.4, -13.4, 11.4), (.2, 0, 12.6), 27)], 'batt2': [(0, (4.6, 5.8, 10.6), (.5, 0, 12.1), 28), (2.4, (4.2, 5.2, 10.8), (.5, 0, 12.1), 28)], 'dec': [(0, (-9, -13, 13.5), (2.6, -2.4, 14.3), 25), (2.8, (-8.4, -13, 13.3), (2.6, -2.4, 14.3), 25)], 'turn': [(0, (-7.4, -10, 14.4), (2.2, -1.6, 14.1), 26), (3.4, (-6.6, -10.4, 14.2), (2.2, -1.6, 14.1), 26)],
 'half': [(0, (-15, -18, 9.5), (-1.6, 0, 5.2), 26), (2.6, (-14.4, -17.6, 9.2), (-1.6, 0, 5.2), 26)], 'double': [(0, (-5.2, -8.6, 14.2), (-.2, 0, 11.9), 27), (2.1, (-4.6, -8.4, 14.0), (-.2, 0, 11.9), 27), (2.5, (-1.2, -21, 10), (0, 0, 6.2), 27), (3.4, (-.8, -20.4, 9.8), (0, 0, 6.2), 27)], 'wind': [(0, (12, -17, 4.2), (0, 0, 7.2), 26), (3., (11.4, -16.6, 4.0), (0, 0, 7.2), 26)], 'thick': [(0, (3.6, -4.6, 2.3), (0, 0, 1.3), 28), (1.5, (3.4, -4.3, 2.2), (0, 0, 1.3), 28), (1.95, (12, -17, 4.2), (0, 0, 7.0), 26), (2.6, (11.6, -16.6, 4.0), (0, 0, 7.0), 26)],
 'march': [(0, (13, -18, 15), (0, 22, 4), 27), (2.6, (13, 2, 17), (0, 46, 3), 27)], 'narrow': [(0, (9, 60, 13), (0, 84, 5.4), 27), (2.4, (8.6, 62, 12.4), (0, 84, 5.6), 27)], 'side': [(0, (-6, 56, 13), (3.8, 90, 4.4), 27), (2.4, (-6, 59, 12.6), (3.8, 92, 4.6), 27)], 'rocks': [(0, (17, 114, 12), (-1, 139, 3.4), 26), (3., (16.6, 116, 11.6), (-1, 139, 3.4), 26)], 'gap': [(0, (-5, 104, 17), (4.4, 139, 2.2), 27), (3., (-5.4, 101, 19), (4.4, 139, 2.2), 27)]}
MX = lambda v: (-v[0], v[1], v[2]); CAMK = {k: [(t, MX(a), MX(c), l) for t, a, c, l in v] for k, v in CAMK.items()}
CAMK['narrow'] = [(0, (1.2, -40, 15), (0, 50, 1), 27), (2.4, (.8, 12, 12), (0, 52, 4.5), 27)]; CAMK['side'] = [(0, (.8, 13, 12), (0, 56, 4.5), 27), (2.4, (.5, 19, 13), (0, 62, 4.2), 27)]; CAMK['rocks'] = [(0, (-11, 110, 9.5), (5, 139, 5), 24), (3.4, (-10.6, 112, 9.2), (4.5, 139, 4.6), 24)]; CAMK['gap'] = [(0, (-9, 100, 15), (2.5, 139, 3), 25), (3.4, (-9.4, 97, 17), (2.5, 139, 2.6), 25)]
NM = list(T0); night = lambda t: ez(t, b('lamp', -.05), b('lamp', .15))*-1+1 if t < b('wires', -.2) else 0
def dark(t):   # 0 день .. 1 ночь
    if t < b('wires', -.12): return 1-.0*t
    v = 0
    for x, y in ((b('sunset', .3), b('batt', -.05)), (b('batt', .85), b('cloudy', -.1)), (b('cloudy', .75), b('cloudy', 1.45)), (b('cloudy', 2.1), b('batt2', -.08)), (b('batt2', 1.3), b('dec', -.08)), (b('half', -.1), b('wind', -.08))): v = max(v, ez(t, x, x+.35)*(1-ez(t, y, y+.12)))
    return v
def lit(t):   # горит ли первый светильник
    if b('batt', 1.05) < t < b('cloudy'): return 1 if t > b('batt', 1.2) or int(t*24) % 4 < 2 else .2
    if b('cloudy', .8) < t < b('cloudy', 1.4): return 1
    if b('cloudy', 2.15) < t < b('cloudy', 2.75): return 1 if t < b('cloudy', 2.5) or int(t*12) % 2 else .15
    if b('batt2', 1.35) < t < b('dec'): return 1
    return 1 if b('half', -.1) < t < b('wind', -.05) else 0
def apply(t):
    n = max((k for k in NM if T0[k] <= t+1e-6), key=T0.get); u = t-T0[n]; v = K(CAMK[n], u); i = NM.index(n)
    JP = lambda q: (n in ('narrow', 'side')) != (q in ('narrow', 'side'))
    if u < .16 and i and not JP(NM[i-1]): p = K(CAMK[NM[i-1]], 99); x = .5+.5*ez(u, -.16, .16)*2-.5; v = [p[k]+(v[k]-p[k])*ez(u, -.16, .16) for k in range(7)]
    if i+1 < len(NM) and not JP(NM[i+1]) and T0[NM[i+1]]-t < .16: q = K(CAMK[NM[i+1]], 0); v = [v[k]+(q[k]-v[k])*ez(t-T0[NM[i+1]], -.16, .16) for k in range(7)]
    ZM = {'lamp': 1.25, 'clear': 1.25, 'panel': 1.5, 'sunset': 1.2, 'batt': 1.3, 'cloudy': 1.3, 'batt2': 1.3, 'dec': 1.5, 'turn': 1.6, 'half': 1.05, 'double': 1.15, 'wind': 1.35}; pl = A121 if n in ('narrow', 'side') else A131; v = [*pl(*v[:3]), *pl(*v[3:6]), v[6]*ZM.get(n, 1)]; aim(v); CAM.data.clip_end = 60000; CAM.data.shift_x = -.05 if n in ('dec', 'turn') else 0 if n in ('narrow', 'side') else -.14; [setattr(p.c, 'hide_render', p is not pl) for p in (A131, A121)]
    d = dark(t); cl = ez(t, b('cloudy', .1), b('cloudy', .4))*(1-ez(t, b('batt2', -.1), b('batt2')))
    SUN.data.energy = 2.0*(1-d)*(1-.8*cl)+(.22 if n != 'dark' else .06)*d; W1.inputs[1].default_value = (.40*(1-d)+(.30 if n != 'dark' else .11)*d)*(1-.25*cl*(1-d)); c0, c1 = lin('#dfdcd5'), lin('#1b2540'); g_ = lin('#b4b6b9'); W2.inputs[0].default_value = [(c0[k]*(1-cl)+g_[k]*cl)*(1-d)+c1[k]*d for k in range(3)]+[1]; W2.inputs[1].default_value = .45 if n == 'dark' else 1; W1.inputs[0].default_value = [lin('#e4e2dd')[k]*(1-d)+lin('#6f86c4')[k]*d for k in range(3)]+[1]; [setattr(l, 'energy', e*(.6-.5*d)) for l, e in AL]; [setattr(f_.inputs[0], 'default_value', list(W2.inputs[0].default_value)) for f_ in FOG]
    # герой
    hero = t >= b('lamp', -.1) and pl is A131; SHOW(POLE, hero); th = .5+.5*out(t, b('thick', .35), b('thick', .75)); M.scale = (th, th, 1)
    SHOW(LG[1], hero and t >= b('lamp', .3)); LG[1].location.z = drop(t, b('lamp', .3)); SHOW(LG[0], hero and t >= b('double', .3)); LG[0].location.z = drop(t, b('double', .3), .3)
    HS = [o for o in HD.children_recursive if o not in SET]; hv = t >= b('clear', .5) and pl is A131; [setattr(o, 'hide_render', not hv) for o in HS]; HD.location.z = drop(t, b('clear', .5), .4)
    for k, (o, at) in enumerate(zip(pn, (b('panel', .35), b('panel', .7), b('double', .75), b('double', .95)))): SHOW(o, hero and t >= at); o.location.z = drop(t, at, .35, 3.5)
    for k, (o, at) in enumerate(zip(bt, (b('batt', .3), b('batt2', .3), b('double', 1.25), b('double', 1.45)))): SHOW(o, hero and t >= at); o.location.z = -.078-1.8*(1-out(t, at, at+.4))
    HD.rotation_euler[2] = A131.yaw*ez(t, b('turn', .35), b('turn', 1.15)); [setattr(o, 'rotation_euler', (math.radians(27*ez(t, b('turn', 1.6), b('turn', 2.3))), 0, 0)) for o in TL]
    w = (t-b('wind')); sh = ez(w, .1, .5)*(1-ez(t, b('thick', .4), b('thick', .8))) if w > 0 else 0; POLE.rotation_euler = (0, math.radians(-3.2*sh+2.2*sh*math.sin(w*13)), math.radians(1.2*sh*math.sin(w*9)))
    f = lit(t); g2 = 1 if b('double', .7) < t < b('wind', -.05) else 0; PHM['Emission Strength'].default_value = 9*f; SP[0].energy, SP[1].energy = 1500*f, 1500*g2; CN[0].hide_render, CN[1].hide_render = f < .5 or n == 'batt2' or (n == 'double' and u < 2.1), not g2 or (n == 'double' and u < 2.1)
    # машины
    q = (3.0, -9+(t-b('half'))*5.0) if n in ('half', 'double') else (3.0, -14+((t*7) % 60)); CA.location = pl(q[0], q[1], -.18); CA.rotation_euler = (0, 0, pl.ang(q[1])); q = (-3.0, 60-((t*9) % 90)); CB.location = pl(q[0], q[1], -.18); CB.rotation_euler = (0, 0, pl.ang(q[1])+math.pi); [setattr(l, 'energy', 6000*d) for l in HL]
    SHOW(CA, n in ('half', 'double', 'march')); SHOW(CB, n in ('batt', 'march', 'double') and u > .5)
    # солнце и луч к панели
    s_on = n in ('clear', 'panel', 'sunset', 'dec', 'turn') and t < b('sunset', .9); s_on = s_on or n in ('dec', 'turn'); low = n in ('dec', 'turn'); D_ = (A131.S+Vector((0, 0, .30))) if low else Vector((-.35, -.35, .75)); P_ = Vector((-.5, 0, 12.8))+D_*(5.4 if low else 8.4); P_.z -= 16*ez(t, b('sunset', .1), b('sunset', .8)) if n == 'sunset' else 0; SO.location = P_; SO.scale = [1 if not low else .42]*3; SO.hide_render = not s_on
    A_ = P_; C_ = Vector((-XK*.9, 0, 12.9)); RAY.location = A_; e_ = C_-A_; RAY.rotation_euler = e_.to_track_quat('Z', 'Y').to_euler(); r_ = {'panel': ez(u, .9, 1.4), 'dec': ez(u, .3, .8), 'turn': 1}.get(n, 0); RAY.scale = (1, 1, max(e_.length*r_, .01)); RAY.hide_render = r_ <= 0
    for g in CG: SHOW(g, cl > .01 and n == 'cloudy'); p = g['p']; g.location = (-p[0]-7*(1-cl)*(1 if p[0] > 0 else -1)-u*.25, p[1], p[2])
    for o, y, z, ph in WND: k = ((u*2.1+ph) % 1); o.hide_render = not (n == 'wind' or (n == 'thick' and u > 1.6)); o.location = (18-40*k, y, z)
    # ряд, «сюда нельзя», камни
    for o, p, k, at in ROW: o.hide_render = t < b(k, at) or p is not pl; o.location = p(*o['q'], drop(t, b(k, at), .4, 9))
    BAD.hide_render = not (b('narrow', 1.0) < t < b('side', .25)); BAD.location = A121(0, 50, -.18+drop(t, b('narrow', 1.0), .4, 9)+9*ez(t, b('side', -.05), b('side', .25))); BAD2.hide_render = not (b('rocks', .2) < t < b('gap', .05)); BAD2.location = A131(0, 139, drop(t, b('rocks', .2), .35, 9)); BAD2.rotation_euler = (0, math.radians(-78*ez(t, b('rocks', 2.1), b('rocks', 2.75))), 0)
    for o, y, dl, sp_, r0 in STO:
        rk = t-b('rocks', .5)-dl if n == 'rocks' else t-b('gap', .6)-dl; o.hide_render = rk < 0 or n not in ('rocks', 'gap'); x = 40-rk*sp_*21; y += (y-139)*.0; z = A131.ground(x, y) if x > -40 else -30; o.location = A131(x, y, z+.7+1.1*abs(math.sin(rk*7+r0))); o.rotation_euler = (rk*2, -rk*r0, .3*r0)
SET = {x for o in pn+bt for x in [o]+list(o.children_recursive)}
PTS = lambda t: dict(lampR=(-2.3, 0, 11.3), lampL=(2.3, 0, 11.3), pan=pn[0].matrix_world.translation, bat=bt[0].matrix_world.translation, sun=SO.location, car=CA.matrix_world@Vector((0, 0, 1.9)), base=(-.35, 0, .5), bad=A121(0, 50, .4), p1=A131(0, 121, .6), p2=A131(0, 157, .6), nar=A121(0, 40, 0), side2=A121(-SX(63), 63, 9))
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = int(SPP_); c.use_denoising = True; c.denoising_quality = 'FAST'; c.max_bounces = 4; c.transparent_max_bounces = 16; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.caustics_reflective = c.caustics_refractive = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.view_settings.view_transform = 'Standard'
from bpy_extras.object_utils import world_to_camera_view as wc
import time
for f in range(F0, min(F1, int(END3D*24)), FS):
    o = f'{DIR_}/story_{f:04d}'
    if os.path.exists(o+'.json'): continue
    t_ = time.time(); apply(f/24); bpy.context.view_layer.update(); sc.render.filepath = o+'.png'; bpy.ops.render.render(write_still=True); json.dump({k: [round(q, 5) for q in wc(sc, sc.camera, Vector(p))] for k, p in PTS(f/24).items()}, open(o+'.json', 'w')); print('кадр', f, round(time.time()-t_, 1), flush=True)
