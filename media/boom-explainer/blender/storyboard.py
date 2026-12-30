"""Раскадровка объясняющего рилса по Боому: белые макеты, ущелье из слоёв картона.
python storyboard.py OUTDIR 1,2,3 540x960 32"""
import sys, os, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../clay-kit'))
from clay import *
from mathutils import noise

def strip(a, b, z0, z1, m, Y, c=lambda y: 0, n=None):
    """полоса вдоль дороги: смещения a(y)..b(y) от оси c(y), высота z0..z1"""
    n = n or max(2, int((Y[1]-Y[0])/2)); fa = a if callable(a) else (lambda y: a); fb = b if callable(b) else (lambda y: b)
    bm = bmesh.new(); R = []
    for i in range(n+1):
        y = Y[0]+(Y[1]-Y[0])*i/n; R.append([bm.verts.new((c(y)+o, y, z)) for o, z in ((fa(y), z0), (fb(y), z0), (fb(y), z1), (fa(y), z1))])
    for p, q in zip(R, R[1:]): [bm.faces.new((p[k], p[(k+1) % 4], q[(k+1) % 4], q[k])) for k in range(4)]
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free(); me.materials.append(m); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o); return o
def canyon(Y, c=lambda y: 0, left=9, right=7, wl=42, wr=46, river=True, zb=-7, step=3.2, seed=0):
    M.road = mat('road', '#8d8f92', .9); M.water = mat('water', '#a9c3cc', .25); M.rock = mat('rock', '#e6e3dc', .9)
    strip(-14 if left else -13, 13, zb, 0, M.l, Y, c); strip(-10.6, 10.6, 0, .12, M.road, Y, c); strip(-.7, .7, .12, .4, M.w, Y, c)
    for o in (-10.1, 10.1): strip(o-.1, o+.1, .12, .15, M.w, Y, c)
    y = Y[0]+1
    while y < Y[1]-3:
        for o in (-5.4, 5.4): strip(o-.11, o+.11, .12, .15, M.w, (y, y+3), c, 2)
        y += 8
    if river: strip(13, 30, zb, -2.6, M.water, Y, c)
    def edge(base, k, sg):
        return lambda y: sg*(base+k*2.7+5.0*noise.noise(Vector((y*.045, k*.35, seed+sg)))+1.6*noise.noise(Vector((y*.2, k*.8, seed+sg*3)))+2)
    for k in range(left): strip(lambda y, e=edge(14, k, -1), : max(-wl, min(-14, e(y))), -wl-.01*k, zb if k == 0 else k*step-.02, (k+1)*step, M.rock, Y, c, int((Y[1]-Y[0])/1.2))
    for k in range(right): strip(lambda y, e=edge(27, k, 1): min(wr, max(26, e(y))), wr+.01*k, zb if k == 0 else k*step-.02, (k+1)*step, M.rock, Y, c, int((Y[1]-Y[0])/1.2))
def cone_mat():
    m = bpy.data.materials.new('cone'); m.use_nodes = True; t = m.node_tree; n = t.nodes; n.clear()
    o = n.new('ShaderNodeOutputMaterial'); mx = n.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .13; tr = n.new('ShaderNodeBsdfTransparent'); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = lin('#ffc34a'); e.inputs[1].default_value = 1
    t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0]); return m
def pole(x, y, t=1.0, on=False, cones=False, watt=0, z=.4, m=None, panel=True):
    w = m or M.w; lathe([(0, 0), (.34*t, 0), (.34*t, .5), (.13*t, .55), (.09*t, 12), (0, 12)], (x, y, z), w)
    for sg in (-1, 1):
        tube([(x, y, z+9.6), (x+sg*.55, y, z+10.9), (x+sg*1.5, y, z+11.2)], .05*t, w)
        box((x+sg*1.95, y, z+11.27), (1.12*t**.5, .34*t, .13*t), w, .03, (0, -sg*.12, 0)); box((x+sg*1.98, y, z+11.27-.075*t), (.92*t**.5, .26*t, .03), M.aglow if on else (m or M.g), 0, (0, -sg*.12, 0))
        if cones:
            o = lathe([(.14, 0), (7.2, -11)], (x+sg*2.4, y, z+11.15), M.cone); o.scale = (.85, 1.95, 1); o.visible_shadow = False
        if watt:
            L = bpy.data.lights.new('s', 'SPOT'); L.energy = watt; L.color = (1, .72, .32); L.spot_size = math.radians(125); L.spot_blend = .8; L.shadow_soft_size = .3
            o = bpy.data.objects.new('s', L); o.location = (x+sg*2.4, y, z+11); bpy.context.collection.objects.link(o)
    if panel:
        r = (.42, 0, 0); n = Vector((0, -math.sin(.42), math.cos(.42))); u = Vector((0, math.cos(.42), math.sin(.42))); cyl((x, y, z+12.1), .085*t, .5, w)
        if not m:
            for k in range(-3, 4): box(Vector((x+k*.25*t**.5, y, z+12.75))+n*.037, (.05 if k == 0 else .01, 1.22*t**.5, .004), M.l if k == 0 else M.g, 0, r)
            for k in (-.3, 0, .3): box(Vector((x, y, z+12.75))+n*.037+u*k*t**.5, (1.72*t**.5, .01, .004), M.g, 0, r)
        box((x, y, z+12.75), (1.75*t**.5, 1.25*t**.5, .07), M.pv if not m else m, .01, r); box((x, y+.1, z+12.35), (.95*t**.5, .42, .28), M.d if not m else m, .04, r)
def car(x, y, d=1, light=False, col=None):
    m = col or M.w; box((x, y, .72), (1.8, 4.4, .75), m, .22); box((x, y-.2*d, 1.3), (1.55, 2.3, .65), M.d, .22)
    for a in (-.8, .8):
        for b in (-1.35, 1.35): cyl((x+a, y+b, .42), .36, .26, M.d, .04, (0, math.pi/2, 0))
    if light:
        for a in (-.6, .6):
            ball((x+a, y+d*2.2, .78), .13, M.aglow); L = bpy.data.lights.new('h', 'SPOT'); L.energy = 9000; L.color = (1, .8, .5); L.spot_size = math.radians(38); L.spot_blend = .7
            o = bpy.data.objects.new('h', L); o.location = (x+a, y+d*2.5, .9); o.rotation_euler = Vector((0, d, -.05)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o)
def night(sun=.35, world=.2):
    sc = base('#6b717c', sun=sun, world=world, sun_rot=(40, 25, 20), sun_col=(.7, .82, 1), catch=False); M.floor.location.z = -7.02; M.cone = cone_mat(); return sc
def day(**k):
    sc = base(**k); M.floor.location.z = -7.02; M.cone = cone_mat(); return sc
curve = lambda y: 16*math.sin(y/52)+.0007*y*y

def f1():
    sc = night(.5, .22); canyon((-30, 330), curve, 13, 12, 90, 90, seed=3); car(curve(18)+5.4, 18, 1, True)
    camera(sc, (3, -52, 30), (9, 40, 10), 40); return sc, {}
def f2():
    sc = day(); canyon((-30, 30), left=6, right=4, wl=30, wr=34, seed=1)
    M.o = mat('trench', '#5b5e63', .9); strip(-13.4, -12.0, 0, .06, M.o, (-30, 30)); tube([(-12.7, -30, .2), (-12.7, 30, .2)], .22, M.a)
    for y in (-20, 6): box((-17.2+4.6, y+2, 1.5), (2.6, 3.2, 3), M.g, .1); box((-12.6, y+.36, 1.5), (1.7, .06, 2.1), M.d, .03); box((-12.6, y+2, 3.1), (3, 3.6, .22), M.w, .05)
    P = []
    for y in (-26, -4, 18):
        x = 11.9; tube([(x, y, 0), (x, y, 14)], .22, M.g); box((x, y, 12.6), (5.2, .25, .25), M.g, .03); box((x, y, 10.9), (3.8, .25, .25), M.g, .03); P.append((x, y))
    for dx, h in ((-2.4, 12.8), (2.4, 12.8), (-1.7, 11.1), (1.7, 11.1)):
        q = []
        for (x, a), (_, b) in zip(P, P[1:]): q += [(x+dx, a+(b-a)*i/12, h-1.3*(1-(2*i/12-1)**2)) for i in range(12)]
        q.append((P[-1][0]+dx, P[-1][1], h)); tube(q, .06, M.a)
    camera(sc, (-36, -92, 52), (2, 0, 8), 46); return sc, {'sub': (-12.6, -17, 3.6), 'line': (11.9, -4, 14), 'tr': (-12.7, -29, .3)}
def f3():
    sc = day(); canyon((-24, 24), left=5, right=4, wl=30, wr=36, seed=2, zb=-7)
    M.red = mat('red', '#d9553b', .5)
    for y in (-18, 7): pole(-16.5, y, 2.6, m=M.red, z=2.9, panel=False); pole(15.5, y, 2.6, m=M.red, z=-2.7, panel=False)
    camera(sc, (-14, -122, 62), (2.5, 0, 9), 52); return sc, {'l': (-16.5, -18, 9), 'r': (15.5, -18, 3), 'rock': (-22, -24, -3), 'river': (21.5, -24, -4.8)}
def f4():
    sc = day(); canyon((-24, 24), left=5, right=4, wl=30, wr=36, seed=2, zb=-7)
    [pole(0, y, 2.4, True, True) for y in (-18, 7)]; car(5.6, -9, -1); car(-5.6, 0, 1)
    camera(sc, (-14, -122, 62), (2.5, 0, 9), 52); return sc, {'top': (0, 7, 14)}
def f5():
    sc = day(); M.floor.hide_render = True
    pole(0, 0, 1.25, True); S = Vector((-2.0, .6, 15.75)); ball(S, .5, M.aglow)
    for i in range(4):
        e = Vector(((i-1.5)*.42, 0, 13.35)); d = (e-S).normalized(); a = S+d*.85; L = (e-a).length
        for k in range(5): tube([a+d*L*k/5, a+d*L*(k+.55)/5], .022, M.a)
    # путь энергии: аккумулятор -> светильники
    box((0, -.23, 12.62), (.75, .06, .16), M.aglow, .02, (.42, 0, 0))
    for sg in (-1, 1): tube([(sg*.05, -.17, 12.35), (sg*.05, -.17, 10.05), (sg*.58, -.12, 11.27), (sg*1.45, -.12, 11.56)], .028, M.a)
    camera(sc, (3.0, -15.6, 14.4), (0, 0, 13.7), 50); return sc, {'panel': (.8, -.3, 13.1), 'bat': (.3, -.27, 12.6), 'lamp': (-2.0, 0, 11.5)}
def f6():
    sc = base(); lab = {}
    for i, (x, v, w) in enumerate(((-1.25, 612, 1.0), (1.25, 765, 1.12))):
        R = .85; h = v/744*2.5; cyl((x, 0, .1), 1.08, .2, M.l, .04); lathe([(0, .2), (R, .2), (R, 3.25), (R+.05, 3.25)], (x, 0, 0), M.gl)
        lathe([(R-.02, 3.22), (R+.06, 3.22), (R+.06, 3.31), (R-.02, 3.31), (R-.02, 3.22)], (x, 0, 0), M.w); cyl((x, 0, .22+h/2), R-.04, h, M.a, .02)
        cyl((x, 0, (.2+h+4.5)/2), .09, 4.5-.2-h, M.a); box((x, 0, 4.65), (1.7*w, 1.25*w, .09), M.l, .02, (.75, 0, 0)); n = Vector((0, -math.sin(.75), math.cos(.75))); box(Vector((x, 0, 4.65))+n*.03, (1.6*w, 1.15*w, .08), M.pv, .01, (.75, 0, 0))
        for k in range(-2, 3): box(Vector((x+k*.32*w, 0, 4.65))+n*.075, (.012, 1.15*w, .004), M.g, 0, (.75, 0, 0))
        for k in (-.3, 0, .3): box(Vector((x, 0, 4.65))+n*.075+Vector((0, math.cos(.75), math.sin(.75)))*k*w, (1.6*w, .012, .004), M.g, 0, (.75, 0, 0))
        lab[f'j{i}'] = (x, 0, 0)
    lab |= {'n0': (-2.25, -R, .22+2.5), 'n1': (2.25, -R, .22+2.5)}
    camera(sc, (0, -16, 3.6), (0, 0, 3.0), 50); return sc, lab
def f7():
    sc = night(.35, .2); canyon((-60, 140), lambda y: 0, 6, 5, 70, 70, seed=5)
    for i in range(-2, 6): pole(0, i*25, 2.0, True, True, 5200)
    car(5.6, 4, -1); car(-5.4, 34, 1)
    camera(sc, (-34, -52, 46), (3, 22, 6), 42); return sc, {'a': (0, 0, 14.2), 'b': (0, 25, 14.2)}
def f8():
    sc = night(.42, .24); canyon((-30, 420), curve, 13, 12, 110, 110, seed=3)
    for i in range(-1, 17): y = i*25; pole(curve(y), y, 2.6, True, False, 9000)
    camera(sc, (-4, -70, 62), (12, 70, 12), 40); return sc, {}

run({i: globals()[f'f{i}'] for i in range(1, 9)})
