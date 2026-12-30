"""Раскадровка объясняющего ролика про электричество для частного дома: 6 кадров, белые макеты.
Правило стиля: янтарный цвет = электричество, всё остальное белое или серое.
python storyboard.py OUTDIR 1,2,3 540x960 32   -> OUTDIR/f1.png + f1.json (точки подписей в долях кадра)"""
import sys, math, json, os
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
out, which, res, spp = sys.argv[-4:]
os.makedirs(out, exist_ok=True)
W, H = map(int, res.split('x'))

def lin(h):
    c = [int(h[i:i+2], 16)/255 for i in (1, 3, 5)]
    return tuple(x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4 for x in c) + (1,)
def mat(name, col, rough=.75, emit=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = lin(col); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = lin(col); b.inputs['Emission Strength'].default_value = emit
    return m
def glass():
    m = bpy.data.materials.new('glass'); m.use_nodes = True; t = m.node_tree; n = t.nodes; n.clear()
    o = n.new('ShaderNodeOutputMaterial'); mx = n.new('ShaderNodeMixShader'); lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35
    tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.95, .96, .97, 1)
    d = n.new('ShaderNodeBsdfPrincipled'); d.inputs['Base Color'].default_value = lin('#aab0b6'); d.inputs['Roughness'].default_value = .15
    t.links.new(lw.outputs['Facing'], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(d.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
    return m

def put(ob, m, bevel=0):
    ob.data.materials.clear(); ob.data.materials.append(m)
    if bevel:
        b = ob.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'
    return ob
def box(c, s, m, bevel=.03, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=rot); o = bpy.context.object
    o.scale = s; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); return put(o, m, bevel)
def cyl(c, r, h, m, bevel=0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=c, rotation=rot, vertices=64); o = bpy.context.object
    bpy.ops.object.shade_auto_smooth(); return put(o, m, bevel)
def ball(c, r, m):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=64, ring_count=32); bpy.ops.object.shade_smooth(); return put(bpy.context.object, m)
def tube(pts, r, m):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 8; cu.use_fill_caps = True
    # скругление углов ломаной
    P = [Vector(p) for p in pts]; Q = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        k = min(r*3, (a-b).length*.45, (c-b).length*.45); u = b+(a-b).normalized()*k; v = b+(c-b).normalized()*k
        Q += [u*(1-t)**2 + b*2*t*(1-t) + v*t*t for t in [i/8 for i in range(9)]]
    Q.append(P[-1]); s = cu.splines.new('POLY'); s.points.add(len(Q)-1)
    for p, q in zip(s.points, Q): p.co = (*q, 1)
    o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); cu.materials.append(m); return o
def lathe(prof, c, m, s=1):
    bm = bmesh.new(); N = 72; rings = []
    for r, z in prof: rings.append([bm.verts.new((r*s*math.cos(a), r*s*math.sin(a), z*s)) for a in [2*math.pi*i/N for i in range(N)]])
    for a, b in zip(rings, rings[1:]):
        for i in range(N): bm.faces.new((a[i], a[(i+1)%N], b[(i+1)%N], b[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('l'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('l', me); bpy.context.collection.objects.link(o); o.location = c
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=math.radians(40)); o.select_set(False)
    me.materials.append(m); return o
class M: pass
def base(bg='#e9e7e2', sun=2.3, world=.62, sun_rot=(48, 8, -38), sun_col=(1, .97, .92), catch=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    M.w = mat('white', '#f4f2ee'); M.g = mat('grey', '#b9b8b4'); M.d = mat('dark', '#3a3d42', .4); M.l = mat('light', '#dddbd6')
    M.a = mat('amber', '#f5ac00', .35, .35); M.aglow = mat('aglow', '#000000', 1); q = M.aglow.node_tree.nodes['Principled BSDF']; q.inputs['Emission Color'].default_value = lin('#ffb414'); q.inputs['Emission Strength'].default_value = 1.12; M.bg = mat('bg', bg, .95); M.gl = glass(); M.pv = mat('pv', '#2b3442', .22)
    wo = bpy.data.worlds.new('w'); sc.world = wo; wo.use_nodes = True; b = wo.node_tree.nodes['Background']; b.inputs[0].default_value = lin(bg); b.inputs[1].default_value = world
    bpy.ops.mesh.primitive_plane_add(size=400); put(bpy.context.object, M.bg); M.floor = bpy.context.object; M.floor.is_shadow_catcher = catch; sc.render.film_transparent = catch; sc.cycles.film_transparent_glass = catch
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = sun; L.angle = math.radians(9); L.color = sun_col
    o = bpy.data.objects.new('sun', L); sc.collection.objects.link(o); o.rotation_euler = [math.radians(v) for v in sun_rot]
    return sc
def camera(sc, pos, tgt, lens=50):
    c = bpy.data.cameras.new('c'); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36; o = bpy.data.objects.new('c', c); sc.collection.objects.link(o)
    o.location = pos; o.rotation_euler = (Vector(tgt)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o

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

for k in which.split(','):
    sc, lab = globals()['f'+k](); bpy.context.view_layer.update()
    sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(spp); cy.use_denoising = True; cy.max_bounces = 6; cy.transparent_max_bounces = 12
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.15
    sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
    json.dump({n: [round(v, 4) for v in world_to_camera_view(sc, sc.camera, Vector(p))[:2]] for n, p in lab.items()}, open(f'{out}/f{k}.json', 'w'), ensure_ascii=False)
    sc.render.filepath = f'{out}/f{k}.png'; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); print('frame', k, flush=True)
