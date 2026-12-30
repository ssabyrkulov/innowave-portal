"""Раскадровка объясняющего ролика про электричество для частного дома: 6 кадров, белые макеты.
Правило стиля: янтарный цвет = электричество, всё остальное белое или серое.
python storyboard.py OUTDIR 1,2,3 540x960 32   -> OUTDIR/f1.png + f1.json (точки подписей в долях кадра)"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../clay-kit'))
from clay import *

# ---------- предметы
def kettle(c, s=1, lid=True):
    x, y, z = c
    lathe([(0, 0), (.62, 0), (.64, .05), (.64, .1), (0, .1)], c, M.g, s)
    lathe([(0, .12), (.56, .12), (.6, .2), (.5, .95), (.44, 1.12), (.4, 1.12), (.45, .95), (.5, .25), (0, .25)], c, M.w, s)
    if lid: lathe([(0, 1.24), (.1, 1.24), (.12, 1.16), (.42, 1.13), (.42, 1.1), (0, 1.1)], c, M.g, s)
    tube([(x+.42*s, y, z+.78*s), (x+.62*s, y, z+.9*s), (x+.74*s, y, z+1.1*s)], .085*s, M.w)
    tube([(x-.44*s, y, z+1.0*s), (x-.92*s, y, z+1.0*s), (x-.92*s, y, z+.35*s), (x-.55*s, y, z+.35*s)], .06*s, M.g)
def bulb(c, s=1, up=True, m=None):
    # цоколем вверх, если up
    p = [(0, 0), (.18, .015), (.34, .1), (.43, .25), (.45, .42), (.4, .6), (.27, .8), (.2, .95), (.19, 1.05)]
    q = [(.19, 1.05), (.2, 1.07), (.2, 1.13), (.18, 1.15), (.2, 1.17), (.2, 1.23), (.18, 1.25), (.2, 1.27), (.2, 1.33), (.1, 1.42), (0, 1.42)]
    if not up: p = [(r, 1.42-z) for r, z in p]; q = [(r, 1.42-z) for r, z in q]
    lathe(p, c, m or M.aglow, s); lathe(q, c, M.g, s)
def tap(x, y, z, r, side=1):
    """кран: труба приходит сбоку, носик смотрит вниз в точке (x,y,z)"""
    h = z+r*1.6+.45; tube([(x+side*5, y, h), (x, y, h), (x, y, z)], r, M.w); cyl((x, y, z+.04), r*1.18, .12, M.g, .02)
    v = x+side*(r*2+.35); cyl((v, y, h), r*1.25, r*1.3, M.g, .03, (0, math.pi/2, 0)); cyl((v, y, h+r+.17), max(r*.3, .05), .36, M.g); box((v, y, h+r+.36), (r*2.2+.3, .14, .12), M.d, .05)
def house(open_=False, panels=False, lit=False, x=0, y=0, s=1, dark=False):
    keep = set(bpy.data.objects); win = M.aglow if lit else (M.d if dark else M.g)
    box((0, 3, -.02), (8.6, 6.6, .24), M.l)
    box((0, 5.9, 1.6), (8, .2, 3), M.w); box((-3.9, 3.0, 1.6), (.2, 5.6, 3), M.w); box((3.9, 3.0, 1.6), (.2, 5.6, 3), M.w)
    if not open_:
        box((0, .1, 1.6), (8, .2, 3), M.w)
        box((0, -.02, 1.2), (1.1, .12, 2.1), M.g); ball((.38, -.12, 1.15), .06, M.d)
        for wx in (-2.4, 2.4):
            box((wx, -.02, 1.75), (1.75, .1, 1.35), M.l); box((wx, -.05, 1.75), (1.5, .1, 1.1), win, .01)
            box((wx, -.1, 1.75), (.07, .08, 1.1), M.l, .01); box((wx, -.1, 1.75), (1.5, .08, .07), M.l, .01)
    roof0 = set(bpy.data.objects)
    ang = math.atan2(2.2, 3.5); Lr = math.hypot(2.2, 3.5)
    for sg, yc in ((1, 1.25), (-1, 4.75)): box((0, yc, 4.2), (8.9, Lr+.1, .2), M.w if not dark else M.l, .03, (sg*ang, 0, 0))
    bm = bmesh.new()   # фронтоны
    for gx in (-3.9, 3.9):
        a = [bm.verts.new((gx+dx, yy, zz)) for dx in (-.1, .1) for yy, zz in ((0, 3.05), (6, 3.05), (3, 4.95))]
        bm.faces.new(a[:3]); bm.faces.new(a[3:]); [bm.faces.new((a[i], a[(i+1)%3], a[(i+1)%3+3], a[i+3])) for i in range(3)]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('g'); bm.to_mesh(me); bm.free(); me.materials.append(M.w); bpy.context.collection.objects.link(bpy.data.objects.new('g', me))
    box((2.6, 4.2, 5.2), (.7, .7, 1.5), M.w)
    if panels:
        n = Vector((0, -math.sin(ang), math.cos(ang))); u = Vector((0, math.cos(ang), math.sin(ang))); c0 = Vector((0, 1.25, 4.2))
        for i in range(5):
            for j in range(2):
                p = c0 + n*.2 + Vector(((i-2)*1.42, 0, 0)) + u*((j-.5)*1.82)
                box(p, (1.34, 1.74, .07), M.l, .01, (ang, 0, 0)); box(p+n*.03, (1.26, 1.66, .06), M.pv, .005, (ang, 0, 0))
                for k in (-.21, .21): box(p+n*.062+Vector((k, 0, 0)), (.012, 1.66, .004), M.g, 0, (ang, 0, 0))
                for k in (-.415, 0, .415): box(p+n*.062+u*k, (1.26, .012, .004), M.g, 0, (ang, 0, 0))
    if open_:
        for o in set(bpy.data.objects)-roof0: o.location.z += 2.3
    if (x, y, s) != (0, 0, 1):
        e = bpy.data.objects.new('H', None); bpy.context.collection.objects.link(e)
        for o in set(bpy.data.objects)-keep-{e}: o.parent = e
        e.location = (x, y, 0); e.scale = (s,)*3
def interior():
    box((.3, 3.2, 1.6), (.14, 5.3, 3), M.w)
    # кухня слева
    box((-3.2, 4.9, 1.1), (.95, .9, 1.95), M.w, .06); box((-3.2, 4.44, 1.35), (.93, .02, .025), M.d, 0); box((-2.86, 4.41, 1.75), (.05, .06, .5), M.g, .015)
    box((-1.2, 5.1, .55), (2.6, 1.0, .9), M.l, .03); box((-1.2, 5.08, 1.04), (2.7, 1.1, .09), M.w, .02)
    for k in (-1.85, -1.2, -.55): box((k, 4.58, .75), (.35, .04, .04), M.g, .01)
    kettle((-1.75, 5.0, 1.09), .55)
    # гостиная справа
    box((2.1, 5.72, 1.95), (2.0, .08, 1.15), M.d, .03); box((2.1, 5.4, .4), (2.4, .6, .45), M.l, .03)
    box((2.2, 2.0, .45), (2.2, .9, .45), M.g, .12); box((2.2, 1.55, .8), (2.2, .28, .8), M.g, .1)
    for lx in (-.55, 2.75):
        tube([(lx, 5.76, 3.0), (lx, 3, 3.0), (lx, 3, 2.55)], .035, M.a); bulb((lx, 3, 2.0), .42, True)
        L = bpy.data.lights.new('p', 'POINT'); L.energy = 45; L.color = (1, .78, .42); L.shadow_soft_size = .3; o = bpy.data.objects.new('p', L); o.location = (lx, 2.7, 1.9); bpy.context.collection.objects.link(o)
    # янтарные провода от щитка к приборам
    yb = 5.76
    box((-.05, 5.7, 2.35), (.34, .14, .46), M.a, .03)
    tube([(-.2, yb, 2.75), (-3.2, yb, 2.75), (-3.2, yb, 1.9)], .035, M.a); tube([(-1.75, yb, 2.75), (-1.75, yb, 1.5), (-1.75, 5.35, 1.15)], .035, M.a)
    tube([(-.05, yb, 2.55), (-.05, yb, 2.85), (2.1, yb, 2.85), (2.1, yb, 2.5)], .035, M.a)
def tree(x, y, s=1):
    cyl((x, y, .5*s), .08*s, 1*s, M.g); ball((x, y, 1.5*s), .75*s, M.l)

LAB = {}
def f1():
    sc = base(); house(open_=True); interior(); tree(-6.2, 3, 1.3); tree(6.3, 5, 1.6)
    camera(sc, (-3.2, -25, 11.5), (0, 2.6, 3.9), 46); return sc, {'холодильник': (-3.2, 4.4, 2.1), 'чайник': (-1.75, 5, 1.75), 'телевизор': (2.1, 5.6, 2.5)}
def f2():
    sc = base()
    for x in (-1.15, 1.15): cyl((x, 0, .12), .95, .24, M.l, .04)
    r2 = .2; r1 = r2/math.sqrt(200)   # площади струй в честном масштабе 10 Вт : 2000 Вт
    tap(-1.15, 0, 3.6, .1, -1); tap(1.05, 0, 3.6, .28, 1)
    bulb((-1.15, 0, .24), .85); kettle((1.05, 0, .24), 1.05, lid=False)
    cyl((-1.15, 0, (3.6+1.42)/2), r1, 3.6-1.42, M.a); cyl((1.05+.0, 0, (3.62+.6)/2), r2, 3.62-.6, M.a)
    camera(sc, (0, -14, 3.9), (0, 0, 3.0), 50); return sc, {'bulb': (-1.15, 0, .0), 'kettle': (1.15, 0, .0)}
def f3():
    sc = base(); R = 1.05; cyl((0, 0, .1), 1.45, .2, M.l, .04)
    lathe([(0, .2), (R, .2), (R, 3.2), (R+.05, 3.2)], (0, 0, 0), M.gl)
    lathe([(R-.02, 3.17), (R+.07, 3.17), (R+.07, 3.27), (R-.02, 3.27), (R-.02, 3.17)], (0, 0, 0), M.w)
    cyl((0, 0, .22+.45), R-.04, .9, M.a, .02); cyl((0, 0, (4.42+1.1)/2), .2, 3.32, M.a); tap(0, 0, 4.4, .3)
    for i in range(1, 4):
        a = math.radians(-58); z = .22+.9*i; tube([((R+.02)*math.cos(math.radians(d)), (R+.02)*math.sin(math.radians(d)), z) for d in range(-75, -38, 6)], .018, M.d)
    kettle((-2.0, -.9, 0), .62)
    camera(sc, (0, -16, 4.6), (0, 0, 3.4), 50); return sc, {f't{i}': ((R+.02)*math.cos(math.radians(-40)), (R+.02)*math.sin(math.radians(-40)), .22+.9*i) for i in (1, 2, 3)} | {'kettle': (-2.0, -.9, 0)}
def f4():
    sc = base(sun=2.4, sun_rot=(50, 0, 40)); house(panels=True); tree(-6.4, 3, 1.4); tree(6.0, 6, 1.6)
    S = Vector((-3.0, -1.5, 10.6)); ball(S, .95, M.aglow)
    for i in range(5):
        e = Vector(((i-2)*1.42, 1.0, 4.35)); d = (e-S).normalized(); a = S+d*1.5; n = 7; L = (e-a).length
        for k in range(n): tube([a+d*L*(k/n), a+d*L*((k+.55)/n)], .045, M.a)
    camera(sc, (-3.5, -27, 10), (-.1, 2, 6.4), 46); return sc, {'panel': (3.55, 1.8, 4.7)}
def f5():
    sc = base(sun=2.4, sun_rot=(50, 0, 40)); house(panels=True); tree(-6.4, 4, 1.4)
    # накопитель: белый шкаф с окном уровня
    x, y = 5.5, -.6
    box((x, y, .1), (2.0, 1.3, .2), M.l); box((x, y+.12, 1.75), (1.6, .8, 3.1), M.w, .1)
    box((x, y-.29, 1.75), (1.05, .06, 2.5), M.d, .04); box((x, y-.32, .55+.95), (.93, .08, 1.9), M.aglow, .03)
    tube([(3.2, 0, 3.2), (3.2, -.12, 2.95), (4.25, -.12, 2.95), (4.25, -.12, 2.6), (4.8, -.12, 2.6)], .07, M.a)
    tube([(4.8, -.2, .5), (4.25, -.2, .5), (3.2, -.12, .5), (3.2, -.12, 1.05)], .07, M.a)
    camera(sc, (4.0, -27.5, 9), (1.3, 1.5, 4.6), 46); return sc, {'bat': (x, y-.3, 3.3), 'panel': (-2.8, 1.8, 4.7)}
def f6():
    sc = base('#7d828c', sun=.7, world=.32, sun_rot=(55, 0, 50), sun_col=(.75, .85, 1), catch=False)
    for hx, hy in ((-10.5, 1), (10.5, 1), (-10.5, 14), (0, 14), (10.5, 14), (-10.5, 27), (0, 27), (10.5, 27)): house(x=hx, y=hy, dark=True)
    house(panels=True, lit=True); box((5.3, .5, 1.2), (1.1, .7, 2.2), M.w, .08); box((5.3, .12, 1.2), (.7, .06, 1.7), M.d, .03); box((5.3, .09, .85), (.62, .06, .95), M.aglow, .02)
    for wx in (-2.4, 2.4):
        L = bpy.data.lights.new('a', 'AREA'); L.energy = 260; L.size = 1.4; L.color = (1, .7, .3); o = bpy.data.objects.new('a', L); o.location = (wx, -.3, 1.75); o.rotation_euler = (math.radians(65), 0, 0); bpy.context.collection.objects.link(o); o.visible_camera = False
    camera(sc, (-8, -31, 24), (.3, 5.5, 4.6), 46); return sc, {}

run({i: globals()[f'f{i}'] for i in range(1, 7)})
