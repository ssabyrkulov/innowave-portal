"""Фотореалистичная сцена дороги в Боомском ущелье (Blender / Cycles) для 3D-вставок ролика Boom.

Опора 12 м по оси дороги, две консоли 1,5 м, на каждой светильник BCT-SESM-1.0 (модель из lamp_bct_sesm.py),
сверху сдвоенная солнечная панель с отсеками аккумулятора. Шаг опор 25 м.
Свет каждого светильника — точечный источник с IES-кривой силы света (та же аналитическая кривая, что в
src/PoleModel.jsx: «крыло летучей мыши» вдоль дороги, отсечка 66–78°, в сторону опоры ×0,45),
поэтому пятна на асфальте и середина пролёта получаются расчётными, а не нарисованными.

Координаты кадров заданы как в three.js (x поперёк дороги, y вверх, z вдоль дороги) и переводятся в Blender функцией P().

Запуск:
  python lamp_bct_sesm.py --blend /tmp/lamp.blend --norender
  python road_scene.py --lamp /tmp/lamp.blend --shot span-side --frames 6-77 --out out/real/span-side/f####.jpg
"""
import argparse, math, sys, os
import bpy, bmesh
from mathutils import Vector, Matrix, Euler, noise

ap = argparse.ArgumentParser()
ap.add_argument('--lamp', required=True)
ap.add_argument('--shot', default='span-side')
ap.add_argument('--out', default='/tmp/road_####.jpg')
ap.add_argument('--frames', default='0-0')
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--res', default='1280x720')
ap.add_argument('--blend', default='')
ap.add_argument('--watt', type=float, default=12.0)
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

SPACING, H, ARM, ARM_Y = 25.0, 12.0, 1.5, 11.3
L = 1.1178
P = lambda x, y, z: Vector((x, -z, y))           # three.js → Blender
rad = math.radians

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = sc.collection

# ---------------- материалы
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16)/255 for i in (0, 2, 4)]
    return tuple(((v + 0.055)/1.055)**2.4 if v > 0.04045 else v/12.92 for v in c) + (1,)

def mat(name, color, metal=0.0, rough=0.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color; b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for k, v in kw.items(): b.inputs[k].default_value = v
    return m

def emis(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    nt.nodes.remove(nt.nodes['Principled BSDF'])
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes['Material Output'].inputs['Surface']); return m

def noisy(m, c1, c2, scale, rough=(0.8, 0.95), bump=0.3, bscale=None, detail=8):
    """цвет и шероховатость из шума + рельеф: асфальт, скалы, гравий"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = c1; r.color_ramp.elements[1].color = c2
    r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[1].position = 0.65
    nt.links.new(n.outputs['Fac'], r.inputs['Fac']); nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value, mr.inputs['To Max'].default_value = rough
    nt.links.new(n.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = bscale or scale*20; n2.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

M = {
    'asphalt': noisy(mat('asphalt', srgb('#2a2a2b'), 0, 0.85), srgb('#262627'), srgb('#323130'), 1.5, (0.72, 0.92), 0.25, 60),
    'paint':   noisy(mat('paint', srgb('#e6e3da'), 0, 0.6), srgb('#cfcbc0'), srgb('#efece4'), 2.0, (0.5, 0.7), 0.2, 80),
    'curb':    noisy(mat('curb', srgb('#8d8a83'), 0, 0.85), srgb('#7a7770'), srgb('#9b978f'), 3.0, (0.8, 0.95), 0.2, 40),
    'gravel':  noisy(mat('gravel', srgb('#5e574d'), 0, 0.95), srgb('#554e45'), srgb('#655d52'), 4.0, (0.85, 1.0), 0.6, 30),
    'rock':    noisy(mat('rock', srgb('#5b5247'), 0, 0.9), srgb('#3e3731'), srgb('#7a6d5e'), 0.06, (0.8, 0.95), 0.6, 1.2, 12),
    'concrete': noisy(mat('concrete', srgb('#9a978f'), 0, 0.9), srgb('#88857e'), srgb('#a8a59d'), 4, (0.85, 0.95), 0.2, 50),
    'pole':    mat('pole_paint', srgb('#c9ccd0'), 0.1, 0.32, **{'Coat Weight': 0.4, 'Coat Roughness': 0.2}),
    'galv':    mat('galv', srgb('#a7abaf'), 1.0, 0.38),
    'alu':     mat('alu_frame', srgb('#c3c7cc'), 1.0, 0.3),
    'battery': mat('battery', srgb('#3c4046'), 0.3, 0.5),
    'rail':    mat('guardrail', srgb('#b8bcc0'), 1.0, 0.33),
    'water':   mat('water', srgb('#1d2a2e'), 0, 0.06, **{'Transmission Weight': 0.0}),
    'dim':     emis('dim', srgb('#f2c14e'), 6.0),
}
# склоны: скала на крутом, сухая трава и щебень на пологом; трещины — Voronoi
def rock_mat():
    m = mat('rock', srgb('#5d564e'), 0, 0.9); nt = m.node_tree; b = nt.nodes['Principled BSDF']; N = nt.nodes.new; L = nt.links.new
    tc = N('ShaderNodeTexCoord')
    n1 = N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.08; n1.inputs['Detail'].default_value = 10; n1.inputs['Roughness'].default_value = 0.62
    L(tc.outputs['Object'], n1.inputs['Vector'])
    rc = N('ShaderNodeValToRGB'); e = rc.color_ramp.elements
    e[0].position, e[0].color = 0.3, srgb('#3f3934'); e[1].position, e[1].color = 0.7, srgb('#7a7067')
    L(n1.outputs['Fac'], rc.inputs['Fac'])
    gc = N('ShaderNodeValToRGB'); e = gc.color_ramp.elements
    e[0].position, e[0].color = 0.35, srgb('#4a412c'); e[1].position, e[1].color = 0.7, srgb('#6e6143')
    n2 = N('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 0.9; n2.inputs['Detail'].default_value = 6
    L(tc.outputs['Object'], n2.inputs['Vector']); L(n2.outputs['Fac'], gc.inputs['Fac'])
    geo = N('ShaderNodeNewGeometry'); sep = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs[0])
    fl = N('ShaderNodeMapRange'); fl.inputs['From Min'].default_value = 0.72; fl.inputs['From Max'].default_value = 0.86
    L(sep.outputs['Z'], fl.inputs['Value'])
    n3 = N('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 0.35; L(tc.outputs['Object'], n3.inputs['Vector'])
    mx0 = N('ShaderNodeMath'); mx0.operation = 'MULTIPLY'; L(fl.outputs['Result'], mx0.inputs[0]); L(n3.outputs['Fac'], mx0.inputs[1])
    mx1 = N('ShaderNodeMath'); mx1.operation = 'MULTIPLY'; mx1.use_clamp = True; mx1.inputs[1].default_value = 2.2; L(mx0.outputs[0], mx1.inputs[0])
    mix = N('ShaderNodeMix'); mix.data_type = 'RGBA'
    L(mx1.outputs[0], mix.inputs['Factor']); L(rc.outputs['Color'], mix.inputs[6]); L(gc.outputs['Color'], mix.inputs[7])
    L(mix.outputs[2], b.inputs['Base Color'])
    vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 0.35
    L(tc.outputs['Object'], vo.inputs['Vector'])
    n4 = N('ShaderNodeTexNoise'); n4.inputs['Scale'].default_value = 3.0; n4.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], n4.inputs['Vector'])
    add = N('ShaderNodeMath'); add.operation = 'ADD'; L(vo.outputs['Distance'], add.inputs[0]); L(n4.outputs['Fac'], add.inputs[1])
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; bp.inputs['Distance'].default_value = 0.5
    L(add.outputs[0], bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M['rock'] = rock_mat()

# солнечные ячейки: 6 × 10 тёмно-синих монокристаллических ячеек, серебристые промежутки, стекло с бликом
cells = mat('cells', srgb('#0d1630'), 0.0, 0.12, **{'Coat Weight': 1.0, 'Coat Roughness': 0.03})
nt = cells.node_tree; b = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (6, 10, 1)
br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
br.inputs['Color1'].default_value = srgb('#0e1934'); br.inputs['Color2'].default_value = srgb('#0b1329')
br.inputs['Mortar'].default_value = srgb('#9aa3b0'); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = 0.025
br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
M['cells'] = cells

# ---------------- примитивы
def link(ob, col=None): (col or COL).objects.link(ob); return ob

def mesh_ob(name, verts, faces, material, col=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    me.materials.append(material); return link(bpy.data.objects.new(name, me), col)

def box(name, c, s, material, col=None, bevel=0.0):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*s, 1)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(material)
    ob = link(bpy.data.objects.new(name, me), col)
    if bevel:
        m = ob.modifiers.new('b', 'BEVEL'); m.width = bevel; m.segments = 2
    return ob

def cone(name, c, r1, r2, h, material, col=None, verts=32):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r1, radius2=r2, depth=h, matrix=Matrix.Translation(c))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = len(p.vertices) == 4
    me.materials.append(material); return link(bpy.data.objects.new(name, me), col)

def tube(name, pts, r, material, col=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1); sp.order_u = 3; sp.use_endpoint_u = True; sp.resolution_u = 12
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    cu.materials.append(material); return link(bpy.data.objects.new(name, cu), col)

# ---------------- светильник из lamp.blend → коллекция для инстансов
with bpy.data.libraries.load(args.lamp) as (src, dst):
    dst.objects = [n for n in src.objects if n not in ('cyc', 'cam', 'tgt', 'key', 'strip_l', 'strip_r', 'top', 'under')]
LAMPC = bpy.data.collections.new('LAMP')
for ob in dst.objects:
    if ob and ob.type in ('MESH', 'EMPTY'): LAMPC.objects.link(ob)
phosphor = bpy.data.materials['phosphor']
PB = phosphor.node_tree.nodes['Principled BSDF']

# ---------------- IES: кривая силы света (как lampE в PoleModel.jsx)
def ies_text():
    vs = [i*2.5 for i in range(73)]              # γ 0..180
    hs = [i*5.0 for i in range(73)]              # C 0..360; 0° — наружу от опоры, 90° — вдоль дороги
    rows = []
    for hh in hs:
        ch, sh = math.cos(rad(hh)), math.sin(rad(hh))
        cosC2, sinC2 = sh*sh, ch*ch              # C из шейдера: 0 вдоль дороги
        back = 0.45 if ch < -1e-6 else 1.0
        row = []
        for g in vs:
            if g >= 78: row.append(0.0); continue
            t = min(1, max(0, (78 - g)/12)); cut = t*t*(3 - 2*t)
            sg2 = math.sin(rad(g))**2
            f = (0.55 + 1.6*sg2*cosC2 + 0.35*sg2*sinC2)*back
            row.append(round(10000*f*cut, 1))
        rows.append(row)
    out = ['IESNA:LM-63-2002', '[TEST] analytic batwing, BCT-SESM-1.0 approximation', 'TILT=NONE',
           f'1 36000 1 {len(vs)} {len(hs)} 1 2 0.3 1.1 0.1', '1 1 200',
           ' '.join(f'{v:g}' for v in vs), ' '.join(f'{h:g}' for h in hs)]
    out += [' '.join(f'{v:g}' for v in r) for r in rows]
    return '\n'.join(out) + '\n'
IES = bpy.data.texts.new('batwing.ies'); IES.from_string(ies_text())

LIGHTS = []
def lamp_light(pos, out_dir):
    """точечный источник под крышкой светильника; ось C=0 повернута наружу (out_dir = ±1 по x)"""
    ld = bpy.data.lights.new('lum', 'POINT'); ld.energy = 1.0; ld.shadow_soft_size = 0.18
    ld.color = (1.0, 0.86, 0.68)                         # тёплый ~3000 K
    ld.use_nodes = True; lnt = ld.node_tree
    ie = lnt.nodes.new('ShaderNodeTexIES'); ie.mode = 'INTERNAL'; ie.ies = IES
    em = lnt.nodes['Emission']; lnt.links.new(ie.outputs['Fac'], em.inputs['Strength'])
    ob = link(bpy.data.objects.new('lum', ld)); ob.location = pos
    ob.rotation_euler = (0, 0, 0 if out_dir > 0 else math.pi)
    ob.visible_camera = False; ob.visible_glossy = False
    LIGHTS.append(ld); return ob

# ---------------- опора
def build_pole_collection():
    pc = bpy.data.collections.new('POLE')
    cone('base', P(0, 0.125, 0), 0.5, 0.45, 0.25, M['concrete'], pc, 24)
    box('plate', P(0, 0.27, 0), (0.44, 0.44, 0.04), M['galv'], pc, 0.005)
    for a, b2 in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cone('bolt', P(a*0.17, 0.31, b2*0.17), 0.02, 0.02, 0.07, M['galv'], pc, 8)
    cone('mast', P(0, 0.29 + H/2, 0), 0.12, 0.07, H, M['pole'], pc, 32)
    cone('cap', P(0, H + 0.42, 0), 0.065, 0.05, 0.3, M['pole'], pc, 16)
    main = [(0, 9.9), (0.12, 10.45), (0.45, 10.95), (0.95, 11.22), (1.5, 11.3)]
    brace = [(0, 9.35), (0.08, 9.9), (0.3, 10.55), (0.62, 11.03)]
    for s in (-1, 1):
        tube('arm', [P(s*x, y, 0) for x, y in main], 0.03, M['pole'], pc)
        tube('brace', [P(s*x, y, 0) for x, y in brace], 0.02, M['pole'], pc)
        inst = link(bpy.data.objects.new('lamp', None), pc); inst.instance_type = 'COLLECTION'; inst.instance_collection = LAMPC
        inst.location = P(s*1.42, ARM_Y + 0.02, 0)
        inst.rotation_euler = Euler((0, -rad(8), 0 if s > 0 else math.pi))
    # панель: две половины 825 × 1212 мм, наклон 18°, под ними отсеки аккумулятора
    pg = link(bpy.data.objects.new('panel', None), pc); pg.location = P(0, H + 0.62, 0); pg.rotation_euler = (rad(18), 0, 0)
    def child(ob): ob.parent = pg; return ob
    child(box('pframe', (0, 0, -0.03), (0.36, 1.0, 0.025), M['alu'], pc))
    for s in (-1, 1):
        child(box('pan', (s*0.42, 0, 0), (0.825, 1.212, 0.035), M['alu'], pc, 0.004))
        me = bpy.data.meshes.new('cells')
        w2, l2 = 0.4, 0.595
        me.from_pydata([(-w2, -l2, 0), (w2, -l2, 0), (w2, l2, 0), (-w2, l2, 0)], [], [(0, 1, 2, 3)])
        uv = me.uv_layers.new(); [setattr(uv.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
        me.materials.append(M['cells']); ob = link(bpy.data.objects.new('cells', me), pc); ob.location = (s*0.42, 0, 0.0185); child(ob)
        child(box('bat', (s*0.47, -0.12, -0.075), (0.56, 0.3, 0.1), M['battery'], pc, 0.006))
        child(box('bat2', (s*0.47, 0.3, -0.06), (0.3, 0.18, 0.07), M['battery'], pc, 0.006))
    child(box('bracket', (0, 0, -0.12), (0.12, 0.3, 0.16), M['galv'], pc, 0.004))
    return pc
POLEC = build_pole_collection()

def place_poles(zs):
    for z in zs:
        ob = link(bpy.data.objects.new(f'pole{z:g}', None)); ob.instance_type = 'COLLECTION'; ob.instance_collection = POLEC
        ob.location = P(0, 0, z)
        for s in (-1, 1):
            lamp_light(P(s*2.07, ARM_Y - 0.06, z), s)

# ---------------- дорога и ущелье
Z0, Z1 = -320.0, 900.0
def strip(name, x0, x1, y, material, z0=Z0, z1=Z1):
    return mesh_ob(name, [P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)], [(0, 1, 2, 3)], material)

def build_road():
    strip('asphalt', -11, 11, 0, M['asphalt'])
    strip('shoulderL', -14, -11, -0.02, M['gravel']); strip('shoulderR', 11, 16, -0.02, M['gravel'])
    box('median', P(0, 0.09, (Z0 + Z1)/2), (1.2, Z1 - Z0, 0.18), M['curb'])
    for x in (-10.6, 10.6): strip('edge', x - 0.075, x + 0.075, 0.004, M['paint'])
    for x in (-5.3, 5.3):
        d = box('dash', P(x, 0.004, Z0 + 1.5), (0.12, 3, 0.002), M['paint'])
        a = d.modifiers.new('a', 'ARRAY'); a.count = int((Z1 - Z0)/6); a.use_relative_offset = False; a.use_constant_offset = True
        a.constant_offset_displace = (0, -6, 0)
    # отбойник со стороны реки
    r = box('rail', P(12.2, 0.62, (Z0 + Z1)/2), (0.05, Z1 - Z0, 0.32), M['rail'])
    post = box('post', P(12.3, 0.4, Z0), (0.1, 0.1, 0.8), M['galv'])
    a = post.modifiers.new('a', 'ARRAY'); a.count = int((Z1 - Z0)/4); a.use_relative_offset = False; a.use_constant_offset = True
    a.constant_offset_displace = (0, -4, 0)
    # река
    strip('river', 16, 40, -2.5, M['water'])

def terrain(name, x0, x1, side, nx=140, step=2.5):
    """склон ущелья: осыпь у дороги (~32°), выше скальный склон ~50° с гребнями, к вершине положе"""
    nz = int((Z1 - Z0)/step) + 1
    vs, fs = [], []
    for j in range(nz):
        z = Z0 + j*step
        for i in range(nx):
            t = (i/(nx - 1))**1.6; x = x0 + (x1 - x0)*t; d = abs(x - x0)
            h = min(d, 9)*0.62 + max(0, d - 9)*1.15 - max(0, d - 120)*0.7
            q = Vector((x*0.006, z*0.006, 0.37*side))
            ridge = noise.ridged_multi_fractal(q, 0.9, 2.0, 6, 1.0, 2.0)
            h += (34*ridge - 20)*min(1, max(0, d - 6)/30) + 3.0*noise.fractal(Vector((x*0.06, z*0.06, 3.1*side)), 0.6, 2.0, 5)*min(1, d/5)
            vs.append(P(x, h - (2.5 if side > 0 else 0)*(1 - min(1, d/4)), z))
    for j in range(nz - 1):
        for i in range(nx - 1):
            a = j*nx + i; fs.append((a, a + 1, a + nx + 1, a + nx) if side > 0 else (a, a + nx, a + nx + 1, a + 1))
    return mesh_ob(name, vs, fs, M['rock'], smooth=True)

build_road()
strip('vergeL', -19, -14, -0.05, M['gravel'])
terrain('slopeL', -19, -320, -1)
terrain('slopeR', 40, 340, 1)
mesh_ob('bankR', [P(16, -0.02, Z0), P(19, -2.6, Z0), P(19, -2.6, Z1), P(16, -0.02, Z1)], [(0, 1, 2, 3)], M['gravel'])

# ---------------- небо / настроение
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
wnt = world.node_tree; bg = wnt.nodes['Background']
sky = wnt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
wnt.links.new(sky.outputs['Color'], bg.inputs['Color'])
sun = link(bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')))
sun.data.angle = rad(0.6)

def mood(name):
    if name == 'dusk':
        # последние минуты солнца: тёплый свет только на гребнях, ущелье уже в тени, фонари включены
        e = rad(2.5); sky.sun_elevation = e; sky.sun_rotation = rad(float(os.environ.get('SUNROT', '180'))); sky.sun_disc = False
        bg.inputs['Strength'].default_value = 0.5
        sun.data.energy = 2.5; sun.data.color = (1.0, 0.55, 0.3)
        sun.rotation_euler = Vector((0, math.cos(e), -math.sin(e))).to_track_quat('-Z', 'Y').to_euler()   # с дальнего конца дороги
        sc.view_settings.exposure = float(os.environ.get('DEXP', '0.6'))
    elif name == 'night':
        sky.sun_elevation = rad(-9); sky.sun_rotation = rad(200); sky.sun_disc = False
        bg.inputs['Strength'].default_value = 0.35
        sun.data.energy = 0.012; sun.data.color = (0.62, 0.72, 1.0); sun.rotation_euler = (rad(50), 0, rad(30))
        sc.view_settings.exposure = 1.2
    elif name == 'day':
        sky.sun_elevation = rad(22); sky.sun_rotation = rad(150); sky.sun_disc = True
        bg.inputs['Strength'].default_value = 0.5
        sun.data.energy = 3.0; sun.rotation_euler = (rad(68), 0, rad(150 - 90))
        sc.view_settings.exposure = -1.2

# ---------------- подписи размеров (светятся, повернуты к камере)
def label(text, pos, size):
    cu = bpy.data.curves.new('lbl', 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.font = bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-Medium.otf') if os.path.exists('/usr/share/fonts/opentype/inter/Inter-Medium.otf') else None
    cu.materials.append(M['dim']); ob = link(bpy.data.objects.new('lbl', cu)); ob.location = pos
    con = ob.constraints.new('TRACK_TO'); con.target = cam; con.track_axis = 'TRACK_Z'; con.up_axis = 'UP_Y'
    ob.visible_shadow = False; return ob

def bar(a, b, th, col=None):
    a, b = Vector(a), Vector(b); c = (a + b)/2; d = b - a
    s = (max(abs(d.x), th), max(abs(d.y), th), max(abs(d.z), th))
    ob = box('dimbar', c, s, M['dim']); ob.visible_shadow = False; return ob

# ---------------- камера
cam = link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam
cam.data.sensor_fit = 'VERTICAL'; cam.data.clip_start = 0.05; cam.data.clip_end = 3000

def set_cam(p, t, fov):
    p, t = P(*p), P(*t)
    cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler()
    cam.data.angle_y = rad(fov)

def k01(f, a, b):
    t = min(1, max(0, (f - a)/(b - a))); return t*t*(3 - 2*t)
row = lambda a, b: [float(z) for z in range(a, b + 1, int(SPACING))]

# кадры = как SHOTS в PoleModel.jsx (dur, поза камеры от x = f/(dur-1), настроение, опоры)
SHOTS = {
    'panel-under': dict(dur=90, mood='dusk', poles=[0, -25, 25],
        cam=lambda x: ((math.sin(-0.6 + 0.7*x)*2.6, H - 0.9 + 0.2*x, math.cos(-0.6 + 0.7*x)*2.6), (0, H + 0.45, 0), 46)),
    'arms': dict(dur=90, mood='dusk', poles=[0, -25, 25], dims='arms',
        cam=lambda x: ((math.sin(0.35 + 0.5*x)*4.4, 8.4 + 0.6*x, math.cos(0.35 + 0.5*x)*4.4), (0, ARM_Y - 0.1, 0), 50)),
    'row-dolly': dict(dur=120, mood='dusk', poles=row(-100, 250), light=lambda f: k01(f, 20, 45),
        cam=lambda x: ((-2.6, 3.0 + 0.8*x, 6 - 58*x), (0, 7.5, 6 - 58*x - 14), 55)),
    'span-top': dict(dur=120, mood='night', poles=row(-50, 125), span=lambda f: k01(f, 42, 56),
        cam=lambda x: ((-7 + 2*x, 50 - 4*x, 14.5 + 2*x), (0, 0, 12.5), 44)),
    'span-side': dict(dur=90, mood='night', poles=row(-75, 125), span=lambda f: k01(f, 10, 34), air=True,
        cam=lambda x: ((36 - 3*x, 7, 12.5 + 3*x), (0, 7.6, 12.5), 40)),
    'span-drive': dict(dur=120, mood='night', poles=row(-100, 400),
        cam=lambda x: ((5.3, 1.35, 40 - 38*x), (4.2, 3.6, 40 - 38*x - 30), 52)),
    'row-tele': dict(dur=90, mood='night', poles=row(0, 600),
        cam=lambda x: ((7.5, 7.5, -30 + 10*x), (0, 8.5, 200), 13)),
    'row-low': dict(dur=90, mood='dusk', poles=row(-25, 300),
        cam=lambda x: ((9.8, 0.9, -12 + 30*x), (-1, 9.5, -12 + 30*x + 22), 62)),
}
S = SHOTS[args.shot]
mood(S['mood'])
place_poles(S['poles'])

# размеры
span_objs = []
if S.get('dims') == 'arms':
    y = ARM_Y + 0.75
    bar(P(-ARM, y, 0), P(ARM, y, 0), 0.025)
    for x in (-ARM, 0, ARM): bar(P(x, y - 0.12, 0), P(x, y + 0.12, 0), 0.025)
    for x in (-ARM/2, ARM/2): label('1,5 м', P(x, y + 0.3, 0), 0.32)
if 'span' in S:
    if S.get('air'):
        span_objs = [bar(P(0, 13.4, 0), P(0, 13.4, SPACING), 0.08),
                     bar(P(0, 13.0, 0), P(0, 13.8, 0), 0.08), bar(P(0, 13.0, SPACING), P(0, 13.8, SPACING), 0.08),
                     label('25 м', P(0, 14.6, SPACING/2), 1.6)]
    else:
        span_objs = [bar(P(11.4, 0.05, 0), P(11.4, 0.05, SPACING), 0.12),
                     bar(P(10.8, 0.05, 0), P(12.0, 0.05, 0), 0.12), bar(P(10.8, 0.05, SPACING), P(12.0, 0.05, SPACING), 0.12),
                     label('25 м', P(13.8, 0.3, SPACING/2), 3.2)]
        span_objs[-1].constraints.clear(); span_objs[-1].rotation_euler = (0, 0, rad(-90))   # лежит на обочине

# ---------------- рендер
sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = args.samples; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 4; cy.sample_clamp_indirect = 6
cy.use_light_tree = True
sc.render.use_persistent_data = True
rw, rh = map(int, args.res.split('x')); sc.render.resolution_x, sc.render.resolution_y = rw, rh
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG' if args.out.endswith('.png') else 'JPEG'
if sc.render.image_settings.file_format == 'JPEG': sc.render.image_settings.quality = 93

# свечение вокруг светильников добавляется после рендера (glow.py): композитор bpy без GPU падает
WATT = args.watt    # мощность источника (условные единицы Cycles)
if args.blend: bpy.ops.wm.save_as_mainfile(filepath=args.blend)
a, b = map(int, args.frames.split('-'))
for f in range(a, b + 1, args.step):
    x = f/max(1, S['dur'] - 1)
    p, t, fov = S['cam'](x); set_cam(p, t, fov)
    on = S['light'](f) if 'light' in S else 1.0
    for ld in LIGHTS: ld.energy = WATT*on
    PB.inputs['Emission Strength'].default_value = 900*on
    if span_objs:
        k = S['span'](f)
        for ob in span_objs: ob.hide_render = k < 0.02
        span_objs[0].scale = (1, max(k, 0.01), 1)
    sc.frame_set(f)
    sc.render.filepath = args.out.replace('####', f'{f:04d}')
    bpy.ops.render.render(write_still=True)
