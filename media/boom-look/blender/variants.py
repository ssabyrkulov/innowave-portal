"""Три варианта, где поставить опоры при узкой полосе (около 3 м по снимку): LAMP=lamp2.blend python variants.py OUT.png A|B|C [spp] [ШхВ]
A: по центру, опора внутри бетонного ограждения; B: один ряд сбоку; C: смешанно. Глубина и форма фундамента, длина кронштейнов условные, расчёта нет."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/kit_real.py').read().split('\nTI = math.radians')[0]); q = open(HERE+'/pole_real.py').read()
RX, RY = map(int, (sys.argv[4] if len(sys.argv) > 4 else '960x540').split('x')); NIGHT = False; SV = 'v1'; ZINC = mat('zinc', '#a9afb4', .4, .5); CONC = mat('conc', '#f3f1ec', .8); exec('def ring('+q.split('\ndef ring(')[1].split('\ndef put(')[0])
ROAD = mat('road', '#74777b', .9); PAINT = mat('paint', '#ffffff', .6); SOIL = mat('soil', '#cdbfa9', .95); LAND = mat('land', '#e6e1d7', .95); ROCK = mat('rock', '#dcd6ca', .95); FND = mat('fnd', '#8e9092', .8); WAT = mat('wat', '#4d8fc4', .15); CAR = mat('car', '#f6f6f4', .25); GLS = mat('gls', '#30363d', .1); RAIL = mat('rl', '#b6bcc1', .4, .4)
def beam(n, al):
    m = mat(n, '#ff9d1c', .9); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = lin('#ff9d1c'); b.inputs['Emission Strength'].default_value = .9; b.inputs['Alpha'].default_value = al; return m
B1, B2 = beam('b1', .26), beam('b2', .11)
LONG = V == 'C'; Y1 = 165 if LONG else 34; YS = np = None
CW, SH = 6.75, 1.6
def hm(y): t = min(max((y-58)/14, 0), 1) if LONG else 0; return 1.5-.55*t*t*(3-2*t)   # половина полосы: 1.5 -> 0.95 м
ys = [Y1*i/80 for i in range(81)]
def strip(f1, f2, z, m, dash=0):
    n = len(ys); mesh('s', [(f1(y), y, z) for y in ys]+[(f2(y), y, z) for y in ys], [(i, i+n, i+n+1, i+1) for i in range(n-1) if not dash or i % 6 < 3], m)
E_ = hm(0)+CW+SH   # край земляного полотна
box((0, Y1/2, -3.05), (2*E_+3, Y1, 6.0), SOIL)
strip(lambda y: -E_-1.5, lambda y: E_+1.5, -.03, LAND)
for g in (-1, 1):
    strip(lambda y: g*hm(y), lambda y: g*(hm(y)+CW), 0, ROAD); strip(lambda y: g*(hm(y)+.08), lambda y: g*(hm(y)+.22), .012, PAINT); strip(lambda y: g*(hm(y)+CW-.22), lambda y: g*(hm(y)+CW-.08), .012, PAINT); strip(lambda y: g*(hm(y)+CW/2-.07), lambda y: g*(hm(y)+CW/2+.07), .012, PAINT, 1)
box((0, -.02, -.2), (2*(hm(0)+CW), .05, .4), ROAD); strip(lambda y: -hm(y), hm, .07, CONC)
import random; random.seed(3)
# скала слева, берег и река справа
nx, ny = 14, 60; x0 = -E_-1.5; VV = []
for j in range(ny+1):
    for i in range(nx+1): VV.append((x0-i*.95-random.random()*.3*(i > 0), Y1*j/ny, (0 if i == 0 else (i**1.08)*1.05+random.uniform(-.45, .6))))
mesh('rock', VV+[(v[0], v[1], -6.05) for v in VV[:nx+1]], [(j*(nx+1)+i, (j+1)*(nx+1)+i, (j+1)*(nx+1)+i+1, j*(nx+1)+i+1) for j in range(ny) for i in range(nx)]+[(i, i+1, len(VV)+i+1, len(VV)+i) for i in range(nx)], ROCK)
x1 = E_+1.5; mesh('bank', [(x1, 0, -.03), (x1+4.5, 0, -3.6), (x1+4.5, Y1, -3.6), (x1, Y1, -.03), (x1, 0, -6.05), (x1+4.5, 0, -6.05)], [(0, 1, 2, 3), (0, 4, 5, 1)], ROCK); box((x1+4.5+5, Y1/2, -4.85), (10, Y1, 2.4), WAT)
def jersey(x, a, b, s=1):   # бетонное ограждение, 0,6 м внизу, 0,81 м высотой
    P = [(-.3, .07), (-.3, .15), (-.13, .36), (-.09, .88), (.09, .88), (.13, .36), (.3, .15), (.3, .07)]; n = len(P); mesh('nj', [(x+p*s, y, z) for y in (a, b) for p, z in P], [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)], CONC)
def rail(x, a, b): box((x, (a+b)/2, .62), (.07, b-a, .3), RAIL, None, .02); [box((x+.07, a+.4+i*2, .33), (.08, .1, .75), RAIL) for i in range(int((b-a)/2))]
with bpy.data.libraries.load(os.environ['LAMP']) as (a, b): b.objects = list(a.objects)
skip = {'cam', 'cyc', 'key', 'strip_l', 'strip_r', 'top', 'under', 'arm'}; LC = bpy.data.collections.new('lamp'); [LC.objects.link(o) for o in b.objects if o and o.name.split('.')[0] not in skip]
def arm(g, L, zz):   # кронштейн длиной L в сторону g, светильник на конце
    tube([(0, 0, zz-1.45), (g*.12, 0, zz-1.), (g*.45, 0, zz-.4), (g*max(.95, L*.55), 0, zz-.1), (g*(L+.07), 0, zz+.04)], .04, ZINC); o = bpy.data.objects.new('L', None); o.instance_type = 'COLLECTION'; o.instance_collection = LC; o.location = (g*L, 0, zz); o.rotation_euler = (0, math.radians(-8), 0 if g > 0 else math.pi); sc.collection.objects.link(o)
def mast2(arms): ring([(.1625, 0), (.07, 12.05)], ZINC); [arm(*k) for k in arms]; swivel(12.03); head1(27)
mid, side = None, None
if V in 'AC': mid = pack(lambda: mast2([(-1, 1.45, 11.2), (1, 1.45, 11.2)]), 'mid')
if V in 'BC': side = pack(lambda: mast2([(-1, 1.45, 11.2), (-1, 4.6, 11.0)]), 'side')
def put(c, p): o = bpy.data.objects.new('i', None); o.instance_type = 'COLLECTION'; o.instance_collection = c; o.location = p; sc.collection.objects.link(o)
def cone(p, xa, xb, m, y, d=0): mesh('c', [(p[0], y, p[1]), (xa, y, .03), (xb, y, .03)], [(0, 1, 2)], m)
def pile(x, r, dep, y): ring([(r, -dep), (r, .1), (0, .1)], FND); o = sc.collection.objects[-1]; o.location = (x, y, 0)
XS = E_-.35; yp = .75
C_ = [yp] if not LONG else [6, 31, 56]; S_ = [yp+25*0] if V == 'B' else [81, 106, 131, 156] if LONG else []
if V == 'A': C_ = [yp, yp+25]
if V == 'B': S_ = [yp, yp+25]
PT = {}
def niche(x, y):   # паз в торце макета, чтобы был виден фундамент
    pass
if V != 'B':
    for y in C_: put(mid, (0, y, .1)); box((0, y, .48), (.9, 2.2, .82), CONC, None, .06)
    e = [0]+[k for y in C_ for k in (y-1.1, y+1.1)]+[Y1]; [jersey(0, a, b) for a, b in zip(e[::2], e[1::2]) if b-a > .1]
    if V == 'A': box((0, -.06, -2.2), (.9, .1, 4.4), FND); cone((-1.95, 11.25), -hm(0)-CW-.4, -.6, B1, yp); cone((1.95, 11.25), .6, hm(0)+CW+.4, B1, yp)
else: jersey(0, 0, Y1)
for y in S_: put(side, (XS, y, 0)); box((XS, y, .1), (.8, .8, .25), CONC, None, .03)
if V == 'B': box((XS, -.06, -1.2), (1.9, .1, 2.2), FND); rail(XS-.75, .1, Y1); cone((XS-5.1, 11.05), -hm(0)-CW, hm(0)+1.5, B2, yp); cone((XS-1.95, 11.25), hm(0), XS-.6, B1, yp)
if LONG:
    rail(XS-.75, 66, Y1)
    for y in C_: cone((-1.95, 11.25), -hm(y)-CW-.4, -.6, B1, y); cone((1.95, 11.25), .6, hm(y)+CW+.4, B1, y)
    for y in S_: cone((XS-5.1, 11.05), -hm(y)-CW, hm(y)+1.5, B2, y); cone((XS-1.95, 11.25), hm(y), XS-.6, B1, y)
def car(x, y, L=4.5): w = 1.8; box((x, y, .62), (w, L, .62), CAR, None, .16); box((x, y-.1, 1.15), (w*.86, L*.52, .55), GLS, None, .18); [tube([(x+s*.92, y+t*L*.31, .33), (x+s*.7, y+t*L*.31, .33)], .33, GLS) for s in (-1, 1) for t in (-1, 1)]
[car(x, y) for x, y in ([(-6.5, 12), (3.2, 20), (-3.2, 27)] if not LONG else [(-6.4, 22), (3.3, 40), (6.3, 14), (-3.0, 62), (2.8, 95), (-5.8, 112), (-2.6, 140)])]
sun = Vector((.45, -.8, .85)).normalized(); l = bpy.data.lights.new('sun', 'SUN'); l.energy = 3.0; l.angle = .05; o = bpy.data.objects.new('sun', l); o.rotation_euler = (-sun).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#e6e3dc'); w.node_tree.nodes['Background'].inputs[1].default_value = .82
cam, tgt, lens = ((5.5, -34, 11.5), (.6, 0, 4.75), 36) if not LONG else ((17, -34, 36), (4, 42, 1), 36)
cd = bpy.data.cameras.new('c'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = lens; cd.clip_end = 900; o = bpy.data.objects.new('c', cd); o.location = cam; o.rotation_euler = (Vector(tgt)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.transparent_max_bounces = 16; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.12; sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wc
PT = dict(ml=(-hm(0), 0, .1), mr=(hm(0), 0, .1), cl=(-hm(0)-CW, 0, .1), cr=(hm(0)+CW, 0, .1), bar=(.3, 2.6, .7), fA=(.45, -.1, -2.2), fB=(XS+.95, -.1, -1.2), arm=(XS-3.2, yp, 11.0), farl=(-hm(0)-CW*.6, yp, 1.5), top=(XS+1.7, yp, 12.7), topm=(1.7, yp, 12.8), m1=(0, 31, 9), s1=(XS, 81, 9), nar=(0, 76, .9), wid=(0, 18, .9))
json.dump({k: [round(q, 4) for q in wc(sc, sc.camera, Vector(p))] for k, p in PT.items()}, open(OUT[:-4]+'.json', 'w')); print('ok', V)
