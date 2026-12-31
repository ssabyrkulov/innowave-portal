"""Панель и блок аккумулятора BCT-SESM-1.0 по видео настоящих образцов и паспорту: LAMP=lamp2.blend python kit_real.py OUT.png ВИД [spp]
Комплект на ОДИН светильник: 2 панели (вместе 1670 x 1212 мм) = 400 Вт и 2 блока 12,8 В / 1280 Вт·ч (A + B последовательно). Опора с двумя светильниками = 2 комплекта.
Толщина батареи и крепёж к мачте на глаз: в паспорте их нет. Виды: face back bat pole0 rowA gridB"""
import bpy, math, sys, os
from mathutils import Vector, Matrix
OUT, V = sys.argv[1:3]; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 24
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
lin = lambda h: tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in (int(h[i:i+2], 16)/255 for i in (1, 3, 5)))+(1,)
def mat(n, c, rough=.5, metal=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin(c); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m
FR = mat('frame', '#d3d7da', .35, .5); CELL = mat('cell', '#10131d', .12); BACK = mat('back', '#eceeec', .5); BUS = mat('bus', '#8f97a3', .4); BLK = mat('blk', '#17181a', .5); BLU = mat('blu', '#1746b8', .4); YEL = mat('yel', '#f0b21a', .4)
WH = mat('white', '#f1f2f1', .28); GR = mat('grey', '#8d9294', .45, .2); STEEL = mat('steel', '#c9ccd0', .2, 1.); LAB = mat('label', '#e7ebee', .4); INK = mat('ink', '#2a2f7c', .5); POLE = mat('pole', '#eeece7', .5)
def mesh(n, VV, F, m, par=None, bev=0.):
    me = bpy.data.meshes.new(n); me.from_pydata(VV, [], F); me.materials.append(m); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); o.parent = par
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = 3; q.limit_method = 'ANGLE'; q.angle_limit = .7
    return o
def box(c, s, m, par=None, bev=0.):
    a, b, d = (v/2 for v in s); return mesh('b', [(c[0]+i*a, c[1]+j*b, c[2]+k*d) for k in (-1, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, par, bev)
def rr(w, h, r, n=8): return [(cx+r*math.cos(a), cy+r*math.sin(a)) for cx, cy, s in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 1), (-w/2+r, -h/2+r, 2), (w/2-r, -h/2+r, 3)) for a in [math.pi/2*(s+i/n) for i in range(n+1)]]
def tube(P, r, m, par=None):
    c = bpy.data.curves.new('t', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.use_fill_caps = True; s = c.splines.new('NURBS' if len(P) > 2 else 'POLY'); s.points.add(len(P)-1)
    for q, p in zip(s.points, P): q.co = (*p, 1)
    if len(P) > 2: s.use_endpoint_u = True; s.order_u = 3
    c.materials.append(m); o = bpy.data.objects.new('t', c); sc.collection.objects.link(o); o.parent = par; return o
def text(s, z, loc, m, par, rot=(0, 0, 0)):
    c = bpy.data.curves.new('x', 'FONT'); c.body = s; c.size = z; c.extrude = .0002; c.align_x = c.align_y = 'CENTER'; c.font = bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'); c.materials.append(m); o = bpy.data.objects.new('x', c); o.location = loc; o.rotation_euler = rot; sc.collection.objects.link(o); o.parent = par
def empty(par=None, loc=(0, 0, 0), rot=(0, 0, 0)): o = bpy.data.objects.new('e', None); sc.collection.objects.link(o); o.parent = par; o.location = loc; o.rotation_euler = rot; return o
W, H = .825, 1.212
def panel(par):   # лицо +Z, верх +Y: рама со скруглёнными углами, 4 столбца по 6+6 половинок, светлая полоса посередине
    A, B = rr(W, H, .028), rr(W-.03, H-.03, .014); n = len(A); Z = .017
    mesh('frame', [(x, y, z) for q, z in ((A, -Z), (A, Z), (B, Z), (B, -Z)) for x, y in q], [(i+a*n, (i+1) % n+a*n, (i+1) % n+((a+1) % 4)*n, i+((a+1) % 4)*n) for a in range(4) for i in range(n)], FR, par)
    box((0, 0, .012), (W-.028, H-.028, .005), BACK, par); cw, ch = .1855, .0925; g = .0022
    VV, F, L, G = [], [], [], []
    def add(P, a, x0, y0, x1, y1, z, c=0.): k = len(P); q = [(x0+c, y0), (x1-c, y0), (x1, y0+c), (x1, y1-c), (x1-c, y1), (x0+c, y1), (x0, y1-c), (x0, y0+c)] if c else [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; P += [(x, y, z) for x, y in q]; a.append(tuple(range(k, k+len(q))))
    for i in range(4):
        for j in range(12):
            x = (i-1.5)*(cw+g); y = (j-5.5)*(ch+g)+(.009 if j > 5 else -.009); add(VV, F, x-cw/2, y-ch/2, x+cw/2, y+ch/2, .0149, .006)
            for b in range(10): u = x+(b-4.5)*cw/10; add(L, G, u-.0005, y-ch/2, u+.0005, y+ch/2, .0151)
    mesh('cells', VV, F, CELL, par); mesh('bus', L, G, BUS, par)
    for x in (-.2, .2):   # четыре коробки, у верхних длинный кабель с сине-жёлтым разъёмом
        for y, l in ((-.10, 1), (-.21, -1)): box((x, y, -.004), (.075, .06, .024), BLK, par, .006); [box((x+s*.04, y+t*.016, -.004), (.008, .011, .018), BLK, par) for s in (-1, 1) for t in (-1, 1)]; P = [(x, y+l*.03, -.006), (x, y+l*.09, -.012), (x-.05, y+l*.135, -.018), (x-.125, y+.07, -.016)] if l > 0 else [(x, y-.03, -.006), (x, y-.1, -.012), (x-.012, y-.19, -.012)]; tube(P, .0045, BLK, par); a, b = Vector(P[-2]), Vector(P[-1]); d = (b-a).normalized(); tube([b, b+d*.04], .009, BLU, par); tube([b+d*.04, b+d*.05], .007, YEL if l > 0 else BLU, par)
def battery(par, tag='A'):   # длина вдоль Y 1212 мм, ширина с ушами 356 мм; лицо с наклейкой -Z
    bw, t = .285, .085; box((0, 0, 0), (bw, 1.13, t), WH, par, .012)
    for s in (-1, 1): box((0, s*.577, 0), (bw+.012, .034, t+.006), GR, par, .004); box((0, s*.5975, .006), (bw-.05, .017, t-.03), GR, par, .003); [box((q*(bw/2-.012), s*.597, -t/2+.022), (.026, .018, .03), GR, par, .004) for q in (-1, 1)]; [tube([(q*(bw/2-.022), s*.545, -t/2-.0002), (q*(bw/2-.022), s*.545, -t/2-.0025)], .0055, STEEL, par) for q in (-1, 1)]
    for s in (-1, 1):
        for y in (-.2, .2): box((s*(bw/2+.017), y, t/2-.02), (.036, .062, .036), WH, par, .003); [tube([(s*(bw/2+.019), y+q*.015, t/2-.0385), (s*(bw/2+.019), y+q*.015, t/2-.037)], .008, BLK, par) for q in (-1, 1)]
        for y in (-.1, .06): box((s*(bw/2+.003), y, 0), (.01, .044, .02), YEL, par, .003); box((s*(bw/2+.008), y, 0), (.01, .036, .012), BLK, par, .003)
    z = -t/2-.0006; R = (math.pi, 0, 0); box((0, .40, z), (.036, .018, .001), BLK, par); box((0, .315, z), (.17, .115, .0008), LAB, par); text('Blue Carbon', .014, (-.034, .272, z-.001), INK, par, R); text('BCT-SESM-1.0-'+tag, .0085, (-.03, .312, z-.001), INK, par, R); text('12.8V   100Ah   1280Wh', .007, (-.026, .33, z-.001), BLK, par, R)
def kit(par, x0=0, y0=0): [(panel(empty(par, (x0+s*.4225, y0, 0))), battery(empty(par, (x0+s*.4225, y0, -.078)), t)) for s, t in ((-1, 'A'), (1, 'B'))]
def lamps(z):
    with bpy.data.libraries.load(os.environ['LAMP']) as (a, b): b.objects = list(a.objects)
    skip = {'cam', 'cyc', 'key', 'strip_l', 'strip_r', 'top', 'under', 'arm'}; c = bpy.data.collections.new('lamp'); [c.objects.link(o) for o in b.objects if o and o.name.split('.')[0] not in skip]
    for s in (-1, 1): o = bpy.data.objects.new('L', None); o.instance_type = 'COLLECTION'; o.instance_collection = c; o.location = (s*1.42, 0, z); o.rotation_euler = (0, math.radians(-8), 0 if s > 0 else math.pi); sc.collection.objects.link(o); tube([(0, 0, z-2.0), (s*.12, 0, z-1.4), (s*.45, 0, z-.7), (s*.95, 0, z-.2), (s*1.5, 0, z+.03)], .035, POLE)
def mast(ztop): mesh('mast', [(r*math.cos(a), r*math.sin(a), z) for r, z in ((.1, 8.0), (.075, ztop)) for a in [2*math.pi*i/32 for i in range(32)]], [(i, (i+1) % 32, 32+(i+1) % 32, 32+i) for i in range(32)], POLE)
TI = math.radians(18)
if V == 'face': panel(empty()); cam, tgt, lens = (-.3, -1.2, 2.5), (0, 0, 0), 60
elif V == 'back': panel(empty()); cam, tgt, lens = (.35, -1.2, -2.5), (0, 0, 0), 56
elif V == 'bat': battery(empty()); cam, tgt, lens = (.35, 1.75, -1.35), (0, .02, 0), 62
elif V == 'kitback': kit(empty()); cam, tgt, lens = (.9, -1.3, -3.1), (0, 0, 0), 55
else:
    lamps(11.3); zt = {'pole0': 12.7, 'rowA': 12.7, 'gridB': 13.0}[V]; mast(zt); R = empty(None, (0, 0, zt+.12), (TI, 0, 0))
    if V == 'pole0': kit(R)
    if V == 'rowA': [kit(R, x) for x in (-.85, .85)]; [box((0, y, -.05), (3.2, .06, .05), GR, R) for y in (-.35, .35)]
    if V == 'gridB': [kit(R, 0, y) for y in (-.616, .616)]; [box((x, 0, -.05), (.05, 2.3, .05), GR, R) for x in (-.18, .18)]
    cam, tgt, lens = (2.6, -8.2, 17.2), (0, 0, 11.75), 64
sgn = -1 if V in ('back', 'bat', 'kitback') else 1; big = V in ('pole0', 'rowA', 'gridB'); k = 4 if big else 1
for p, e in (((-1.6, -1.6, 2.2*sgn), 60), ((2, .6, 1.6*sgn), 35), ((0, -2.4, .3), 14)):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = e*k*k*(.8 if big or V == 'face' else .3); l.size = 1.4*k; o = bpy.data.objects.new('a', l); c = Vector(tgt); o.location = c+Vector(p)*k; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.visible_glossy = V != 'face'; sc.collection.objects.link(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#dddad4'); w.node_tree.nodes['Background'].inputs[1].default_value = .75
cd = bpy.data.cameras.new('c'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.lens = lens; o = bpy.data.objects.new('c', cd); o.location = cam; o.rotation_euler = (Vector(tgt)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = 800, 600; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('ok', V)
