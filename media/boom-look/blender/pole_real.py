"""«Фото» одной опоры с двумя светильниками: 4 панели, 4 блока батареи, на настоящем рельефе Боома (данные in_*).
LAMP=lamp2.blend BOOM=boom.npz python pole_real.py OUT.png ВИД [spp] [ШхВ]; виды: full top back side drive dusk near joint; варианты крепления панелей на юг: v1 v2 v3 v4 и ряд опор zig
Крепёж двух комплектов к одной мачте условный: у завода показан только один комплект."""
import os, sys, numpy as np
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit_real.py')).read().split('\nTI = math.radians')[0]; exec(src)   # детали берём из kit_real.py
RX, RY = map(int, (sys.argv[4] if len(sys.argv) > 4 else '960x640').split('x')); D = np.load(os.environ['BOOM']); NIGHT = V in ('dusk', 'final'); SV = V if V in ('v1', 'v2', 'v3', 'v4', 'zig', 'final') else None; Y0 = 900 if not SV else 2290 if V == 'zig' else 1500 if V == 'final' else 2160; NORTH = -3.75   # NORTH: направление на юг в осях in_*, градусы от +Y (совмещено с трассой, ошибка < 1°)
def nmat(n, cols, scale, rough=.95, bumpd=.3, slope=False):   # пятнистый материал: камень, трава, асфальт
    m = mat(n, cols[0], rough); t = m.node_tree; b = t.nodes['Principled BSDF']; g = t.nodes.new('ShaderNodeNewGeometry'); q = t.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = 12; q.inputs['Roughness'].default_value = .65; r = t.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .32; r.color_ramp.elements[1].position = .68
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = lin(cols[0]), lin(cols[1]); t.links.new(g.outputs['Position'], q.inputs['Vector']); t.links.new(q.outputs['Fac'], r.inputs['Fac']); out = r.outputs['Color']
    if slope: s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Normal'], s.inputs[0]); k = t.nodes.new('ShaderNodeMapRange'); k.inputs[1].default_value = .74; k.inputs[2].default_value = .93; t.links.new(s.outputs[2], k.inputs[0]); x = t.nodes.new('ShaderNodeMixRGB'); x.inputs[2].default_value = lin(cols[2]); t.links.new(k.outputs[0], x.inputs[0]); t.links.new(out, x.inputs[1]); out = x.outputs[0]
    t.links.new(out, b.inputs['Base Color']); u = t.nodes.new('ShaderNodeBump'); u.inputs['Distance'].default_value = bumpd; u.inputs['Strength'].default_value = .7; t.links.new(q.outputs['Fac'], u.inputs['Height']); t.links.new(u.outputs['Normal'], b.inputs['Normal']); return m
ROCK = nmat('rock', ('#dcd8d0', '#f1eee8', '#e9e6df') if V == 'final' else ('#6e5f50', '#a08d78', '#a39a72'), .06, .95, 6., True); ROAD = nmat('road', ('#45474a', '#585a5d'), 3., .85, .004); PAINT = mat('paint', '#e9e9e4', .6); CONC = nmat('conc', ('#a9a69f', '#bdbab2'), 2., .9, .01); GRAV = nmat('grav', ('#7b7468', '#938b7d'), 1.5, .95, .03); ZINC = mat('zinc', '#b9bec2', .38, .75)
# --- рельеф: точка опоры в начале координат, дорога вдоль Y
rd = D['in_road']; i0 = int(np.argmin(abs(rd[:, 1]-Y0))); p0 = rd[i0]; tv = rd[i0+12]-rd[i0-12]; a = math.atan2(tv[0], tv[1]); ca, sa = math.cos(a), math.sin(a); rot = lambda x, y: ((x-p0[0])*ca-(y-p0[1])*sa, (x-p0[0])*sa+(y-p0[1])*ca)
gx, gy = np.meshgrid(D['in_x'], D['in_y']); Z = D['in_Z'].copy(); dist = np.full(Z.shape, 1e9); zr = np.zeros(Z.shape)
for q in rd[::2]: d = np.hypot(gx-q[0], gy-q[1]); k = d < dist; dist[k] = d[k]; zr[k] = q[2]
f = np.clip((dist-20)/30, 0, 1); f = f*f*(3-2*f); Z = zr-.35+(Z-zr+.35)*f; X, Y = rot(gx, gy); Z = Z-p0[2]; ny, nx = Z.shape; idx = np.arange(ny*nx).reshape(ny, nx)
me = bpy.data.meshes.new('rel'); me.from_pydata(np.stack([X, Y, Z], -1).reshape(-1, 3).tolist(), [], np.stack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]], -1).reshape(-1, 4).tolist()); me.materials.append(ROCK); [setattr(p, 'use_smooth', True) for p in me.polygons]; rel = bpy.data.objects.new('rel', me); sc.collection.objects.link(rel)
R3 = np.stack([*rot(rd[:, 0], rd[:, 1]), rd[:, 2]-p0[2]], -1); s = np.r_[0, np.cumsum(np.hypot(*np.diff(R3[:, :2], axis=0).T))]; s0 = s[i0]; u = np.arange(max(-300, -s0), 900, 3.); C = np.stack([np.interp(u+s0, s, np.convolve(np.pad(R3[:, k], 6, 'edge'), np.ones(13)/13, 'valid')) for k in range(3)], -1); C -= C[np.argmin(abs(u))]; T = np.gradient(C[:, :2], axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([T[:, 1], -T[:, 0]], -1)
def strip(o1, o2, z, m, dash=0):
    A = np.c_[C[:, :2]+N*o1, C[:, 2]+z]; B = np.c_[C[:, :2]+N*o2, C[:, 2]+z]; n = len(C); mesh('strip', np.r_[A, B].tolist(), [(i, i+n, i+n+1, i+1) for i in range(n-1) if not dash or i % 4 < 2], m)
strip(-13, 13, -.12, GRAV); [(strip(g*1.4, g*10.4, 0, ROAD), strip(g*1.75, g*1.9, .012, PAINT), strip(g*9.6, g*9.75, .012, PAINT), strip(g*5.7, g*5.85, .012, PAINT, 1)) for g in (-1, 1)]; strip(-1.4, 1.4, .1, CONC)
for g in (-1, 1): mesh('curb', np.r_[np.c_[C[:, :2]+N*g*1.4, C[:, 2]-.01], np.c_[C[:, :2]+N*g*1.4, C[:, 2]+.1]].tolist(), [(i, i+1, len(C)+i+1, len(C)+i) for i in range(len(C)-1)], CONC)
SA = math.radians(NORTH)-a; SOUTH = Vector((math.sin(SA), math.cos(SA), 0)) if SV else Vector((0, -1, 0)); YAW = math.atan2(SOUTH.x, -SOUTH.y)   # поворот голов вокруг мачты
# --- опора: ствол 325 -> 140 мм, 12 м, фланец на бетоне
def pole(top=12.05):
    box((0, 0, .2), (1.1, 1.1, .3), CONC, None, .03); box((0, 0, .365), (.56, .56, .03), ZINC, None, .004); [(tube([(x, y, .38), (x, y, .47)], .015, ZINC), tube([(x, y, .38), (x, y, .405)], .027, ZINC)) for x in (-.22, .22) for y in (-.22, .22)]; ring([(.1625, .38), (.07, top)], ZINC); [box((.21*math.cos(q), .21*math.sin(q), .47), (.012, .012, .18), ZINC) for q in (0, 1.57, 3.14, 4.71)]; box((0, -.155, 1.3), (.12, .02, .4), ZINC, None, .004)
    with bpy.data.libraries.load(os.environ['LAMP']) as (a, b): b.objects = list(a.objects)
    skip = {'cam', 'cyc', 'key', 'strip_l', 'strip_r', 'top', 'under', 'arm'}; c = bpy.data.collections.new('lamp'); [c.objects.link(o) for o in b.objects if o and o.name.split('.')[0] not in skip]; ph = next(m for m in bpy.data.materials if m.name.startswith('phosphor')); ph.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 14 if NIGHT else 0
    for g in (-1, 1):
        o = bpy.data.objects.new('L', None); o.instance_type = 'COLLECTION'; o.instance_collection = c; o.location = (g*1.45, 0, 11.2); o.rotation_euler = (0, math.radians(-8), 0 if g > 0 else math.pi); sc.collection.objects.link(o)
        tube([(0, 0, 9.75), (g*.12, 0, 10.2), (g*.45, 0, 10.8), (g*.95, 0, 11.1), (g*1.52, 0, 11.24)], .03, ZINC); tube([(g*.07, 0, 9.6), (g*.07, 0, 9.95)], .06, ZINC)
        if NIGHT: l = bpy.data.lights.new('sp', 'AREA'); l.shape = 'RECTANGLE'; l.size = .7; l.size_y = .2; l.energy = 420; l.color = (1, .86, .66); l.spread = math.radians(150); q = bpy.data.objects.new('sp', l); q.location = (g*2.0, 0, 11.2); q.rotation_euler = (0, g*math.radians(-8), 0); sc.collection.objects.link(q); q.visible_camera = False
    if not SV: head1()
def ring(P, m, v=48): mesh('lathe', [(r*math.cos(2*math.pi*i/v), r*math.sin(2*math.pi*i/v), z) for r, z in P for i in range(v)], [(i+a*v, (i+1) % v+a*v, (i+1) % v+(a+1)*v, i+(a+1)*v) for a in range(len(P)-1) for i in range(v)], m); [setattr(p, 'use_smooth', True) for p in sc.collection.objects[-1].data.polygons]
def head1(extra=0):   # extra: добавочный наклон патрубков, 18 + 27 = 45 градусов
    # траверса: фланец на верху ствола, балка 120 x 100, два патрубка под заводские гильзы, подкосы
    ring([(.07, 12.05), (.15, 12.05), (.15, 12.07), (0, 12.07)], ZINC); ring([(.15, 12.074), (.15, 12.094), (0, 12.094)], ZINC); ring([(.15, 12.072), (.15, 12.074)], ZINC); [tube([(.118*math.cos(q), .118*math.sin(q), 12.03), (.118*math.cos(q), .118*math.sin(q), 12.118)], .011, STEEL) for q in [math.pi/3*i+.3 for i in range(6)]]
    box((0, 0, 12.15), (2*XK+.16, .12, .11), ZINC, None, .008); [tube([(g*.07, 0, 11.62), (g*.62, 0, 12.1)], .026, ZINC) for g in (-1, 1)]; ring([(.082, 11.52), (.082, 11.7)], ZINC)
    for g in (-1, 1): tilted(lambda: (ring2(g*XK, [(.075, 12.205), (.075, 12.217), (.038, 12.217), (.038, 12.6)], ZINC), factory(g*XK)), extra, 12.2)
def tilted(fn, deg, z, y=0., par=None):   # всё, что создаёт fn, наклонить вокруг оси X на высоте z
    old = set(bpy.data.objects); fn(); T = empty(par, (0, y, z), (math.radians(deg), 0, 0)); bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o not in old and o is not T and not o.parent: o.parent = T; o.matrix_parent_inverse = Matrix.Translation((0, 0, -z))
def swivel(z, slots=1): ring([(.105, z), (.17, z), (.17, z+.022), (0, z+.022)], ZINC); ring([(.17, z+.026), (.17, z+.048), (0, z+.048)], ORG); [tube([(.14*math.cos(q), .14*math.sin(q), z-.02), (.14*math.cos(q), .14*math.sin(q), z+.07)], .011, STEEL) for q in [math.pi/4*i+.3 for i in range(8)]]
def square(z, tilt):   # 4 панели квадратом на своей раме
    K = empty(None, (0, 0, z), (math.radians(tilt), 0, 0)); [kit(K, 0, y) for y in (-.616, .616)]
    for x in (-.41, .41): box((x, 0, -.145), (.06, 2.36, .05), ZINC, K, .004)
    for y in (-1.0, -.3, .3, 1.0): box((0, y, -.19), (1.6, .05, .04), ZINC, K, .004)
    box((0, 0, -.225), (.4, .7, .02), ZINC, K, .003); n = K.matrix_basis@Vector((0, 0, -.235)); tube([(0, 0, 12.1), (0, 0, z-.45), tuple(n)], .06, ZINC); [tube([(0, 0, z-.75), tuple(K.matrix_basis@Vector((g*.41, .6, -.17)))], .02, ZINC) for g in (-1, 1)]
def head(v):
    if v == 'v1': swivel(12.03); head1(27)
    if v == 'v2': swivel(12.03); square(13.35, 45)
    if v == 'v3':
        swivel(14.0); tilted(lambda: (ring2(0, [(.075, 14.05), (.038, 14.06), (.038, 14.45)], ZINC), up(1.85)), 27, 14.05)
        ring([(.09, 11.95), (.125, 11.95), (.125, 12.17), (.09, 12.17)], ORG); box((0, -.55, 12.06), (.1, .95, .1), ZINC, None, .006); tube([(0, -.1, 11.7), (0, -.8, 12.02)], .024, ZINC); tilted(lambda: (ring2(0, [(.075, 12.1), (.038, 12.11), (.038, 12.5)], ZINC), up(-.1)), 27, 12.1, -.95)
    if v == 'v4': swivel(12.03); ring([(.2, 12.09), (.2, 12.3), (.12, 12.34)], ORG); tube([(.12, 0, 12.2), (.42, 0, 12.2)], .055, BLK); square(13.45, 58); tube([(0, .18, 12.5), (0, .52, 13.25)], .035, BLK)
def up(dz): old = set(bpy.data.objects); factory(0); [setattr(o.location, 'z', o.location.z+dz) for o in bpy.data.objects if o not in old and not o.parent]
ORG = mat('org', '#e8952b', .45)
def ring2(x, P, m, v=40): mesh('lathe', [(x+r*math.cos(2*math.pi*i/v), r*math.sin(2*math.pi*i/v), z) for r, z in P for i in range(v)], [(i+a*v, (i+1) % v+a*v, (i+1) % v+(a+1)*v, i+(a+1)*v) for a in range(len(P)-1) for i in range(v)], m); [setattr(p, 'use_smooth', True) for p in sc.collection.objects[-1].data.polygons]
XK = .87   # половина расстояния между осями комплектов: ширина комплекта 1670 мм и зазор 70 мм
def factory(x):   # заводское крепление по листовке: плита, две фигурные рейки, гильза с болтами и косынками
    K = empty(None, (x, 0, 12.86), (math.radians(18), 0, 0)); kit(K); z = -.128
    box((0, 0, z), (.54, .62, .012), ZINC, K, .003); [box((0, y, z-.012), (.54, .03, .02), ZINC, K, .003) for y in (-.295, .295)]
    for g in (-1, 1):
        for y in (-.262, .262):
            P = [(g*.265, y-.047), (g*.40, y-.04), (g*.62, y-.032), (g*.836, y-.045), (g*.836, y+.045), (g*.62, y+.032), (g*.40, y+.04), (g*.265, y+.047)]; n = len(P); mesh('rail', [(a, b, z+c) for c in (-.012, .012) for a, b in P], [tuple(range(n)), tuple(range(n, 2*n))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], ZINC, K, .002); box((g*.829, y, -.06), (.016, .09, .13), ZINC, K, .003); box((g*.66, y, z-.013), (.13, .02, .003), GR, K); tube([(g*.42, y, z-.012), (g*.42, y, z-.02)], .010, STEEL, K)
    [tube([(p, q, z-.02), (p, q, z-.03)], .008, STEEL, K) for p in (-.22, -.15, -.08, .08, .15, .22) for q in (-.295, .295)]
    ring2(x, [(.0405, 12.34), (.05, 12.34), (.05, 12.72)], ZINC); [tube([(x+d*.045, -.03 if d == 0 else 0, h), (x+d*.062, 0, h)], .008, STEEL) for d in (-1, 1) for h in (12.40, 12.48, 12.56)]
    for d in (-1, 1): mesh('gus', [(x+d*.05, e, h) for e in (-.004, .004) for h in (12.46, 12.70)]+[(x+d*.19, e, 12.71) for e in (-.004, .004)], [(0, 1, 4), (2, 5, 3), (0, 4, 5, 2), (1, 3, 5, 4), (0, 2, 3, 1)], ZINC)
def pack(fn, name):
    old = set(bpy.data.objects); fn(); c = bpy.data.collections.new(name)
    for o in [o for o in bpy.data.objects if o not in old and o.name in sc.collection.objects]: [k.objects.unlink(o) for k in list(o.users_collection)]; c.objects.link(o)
    return c
def put(c, p, rz): o = bpy.data.objects.new('i', None); o.instance_type = 'COLLECTION'; o.instance_collection = c; o.location = p; o.rotation_euler = (0, 0, rz); sc.collection.objects.link(o)
if not SV: pole()
else:
    m, h = pack(lambda: pole(14.0 if V == 'v3' else 12.05), 'mast'), pack(lambda: head('v1' if V in ('zig', 'final') else V), 'head'); c0 = int(np.argmin(abs(u))); arc = np.r_[0, np.cumsum(np.hypot(*np.diff(C[:, :2], axis=0).T))]; arc -= arc[c0]
    for q in (range(-150, 176, 25) if V == 'zig' else range(0, 700, 25) if V == 'final' else (0,)): x, y, z = (np.interp(q, arc, C[:, k]) for k in range(3)); tx, ty = np.interp(q, arc, T[:, 0]), np.interp(q, arc, T[:, 1]); put(m, (x, y, z), -math.atan2(tx, ty)); put(h, (x, y, z), YAW+(math.radians(-62) if V == 'v4' else 0))
# --- свет и камера
sun = (Matrix.Rotation(math.radians(-62 if V == 'v4' else -22), 3, 'Z')@SOUTH*.85+Vector((0, 0, .42 if V == 'v4' else .6))).normalized() if SV else Vector((-.55, -.75, .72)).normalized(); l = bpy.data.lights.new('sun', 'SUN'); l.energy = .02 if NIGHT else 4.2; l.angle = .009; l.color = (1, .95, .87); o = bpy.data.objects.new('sun', l); o.rotation_euler = (-sun).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; tc = t.nodes.new('ShaderNodeTexCoord'); sp = t.nodes.new('ShaderNodeSeparateXYZ'); rp = t.nodes.new('ShaderNodeValToRGB'); t.links.new(tc.outputs['Generated'], sp.inputs[0]); t.links.new(sp.outputs[2], rp.inputs[0]); E = rp.color_ramp.elements
if NIGHT: E[0].position, E[0].color, E[1].position, E[1].color = 0, lin('#c98a62'), .6, lin('#16244a'); e = E.new(.16); e.color = lin('#5a6390'); bg.inputs[1].default_value = .3
else: E[0].position, E[0].color, E[1].position, E[1].color = 0, lin('#dbe6ee'), .75, lin('#3f78b8'); e = E.new(.2); e.color = lin('#9fc3e2'); bg.inputs[1].default_value = .95
no = t.nodes.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.6; no.inputs['Detail'].default_value = 9; no.inputs['Roughness'].default_value = .58; mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 3.2); t.links.new(tc.outputs['Generated'], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs['Vector']); cr = t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .52; cr.color_ramp.elements[1].position = .78; t.links.new(no.outputs['Fac'], cr.inputs[0]); mx = t.nodes.new('ShaderNodeMixRGB'); mx.inputs[2].default_value = lin('#8b7f92' if NIGHT else '#f5f7f9'); t.links.new(cr.outputs[0], mx.inputs[0]); t.links.new(rp.outputs[0], mx.inputs[1]); t.links.new(mx.outputs[0], bg.inputs[0])
cam, tgt, lens = {'full': ((8.6, -17.5, 1.7), (0, 0, 6.7), 27), 'top': ((-3.4, -7.4, 16.6), (0, 0, 11.9), 46), 'back': ((1.7, 3.5, 9.9), (0, .0, 12.4), 38), 'joint': ((1.0, 2.2, 11.35), (.12, 0, 12.45), 34), 'side': ((-6.6, 2.0, 11.2), (0, 0, 11.75), 46), 'drive': ((5.2, -24, 1.4), (1.2, 0, 7.0), 30), 'dusk': ((8.6, -17.5, 1.7), (0, 0, 6.7), 27), **{k: (tuple(Matrix.Rotation(math.radians(-36), 3, 'Z')@SOUTH*8.4+Vector((0, 0, 12.0))), (0, 0, 12.45), 37) for k in ('v1', 'v2', 'v3', 'v4')}, 'final': ((7.5, -15, 5.2), (-1.5, 30, 9.5), 30), 'zig': (tuple(Matrix.Rotation(.35, 3, 'Z')@SOUTH*74+Vector((0, 0, 44))), (-6, 6, 5), 40), 'near': ((3.4, -6.6, 13.6), (.1, 0, 11.9), 44)}[V]
cd = bpy.data.cameras.new('c'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = lens*24/36*1.15; cd.clip_end = 9000; o = bpy.data.objects.new('c', cd); o.location = cam; o.rotation_euler = (Vector(tgt)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 2.1 if NIGHT else .15; sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wc
import json; json.dump({k: [round(q, 4) for q in wc(sc, sc.camera, Vector(p))] for k, p in dict(trav=(-.45, .06, 12.15), pat=(-XK, .04, 12.28), gil=(XK, .05, 12.45), plate=(XK-.1, .12, 12.76), rail=(-XK+.5, .28, 12.8), flange=(0, .15, 12.07), bat=(XK+.42, .3, 12.85), o=(0, 0, 10.2), s=tuple(SOUTH*2.2+Vector((0, 0, 10.2))), g0=(0, 0, .2), g1=tuple(SOUTH*14+Vector((0, 0, .2)))).items()}, open(OUT[:-4]+'.json', 'w')); print('ok', V)
