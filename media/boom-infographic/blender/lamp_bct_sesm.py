"""Фотореалистичная модель светильника Blue Carbon BCT-SESM-1.0 (Blender / Cycles).

Габариты по паспорту: голова 1117,8 × 323,8 × 109,4 мм, 480 LED в 4 модулях,
алюминиевый радиатор с продольными рёбрами, прозрачная крышка из поликарбоната.

Запуск (bpy из PyPI):  python lamp_bct_sesm.py --shot hero --out out/lamp_hero.png
Кадры: hero, top, bottom, side, macro, turn (анимация, --frames A-B).
"""
import argparse, math, sys
import bpy, bmesh
from mathutils import Vector, Matrix

ap = argparse.ArgumentParser()
ap.add_argument('--shot', default='hero')
ap.add_argument('--out', default='/tmp/lamp.png')
ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--res', default='1920x1080')
ap.add_argument('--on', type=float, default=0.0, help='яркость LED 0..1')
ap.add_argument('--frames', default='')
ap.add_argument('--blend', default='')
ap.add_argument('--norender', action='store_true', help='только сохранить .blend (для сцены дороги)')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

L, W, T = 1.1178, 0.3238, 0.1094
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- материалы
def mat(name, color, metal=0.0, rough=0.5, **kw):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16)/255 for i in (0, 2, 4)]
    return tuple(x/12.92 if x <= 0.04045 else ((x + 0.055)/1.055)**2.4 for x in c)

def brushed(m, scale=(400, 4, 4), strength=0.08):
    """тонкая «шлифовка» вдоль длины: шум, растянутый по X → в шероховатость и рельеф"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3; nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['To Min'].default_value = b.inputs['Roughness'].default_value - 0.06
    ramp.inputs['To Max'].default_value = b.inputs['Roughness'].default_value + 0.08
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Value']); nt.links.new(ramp.outputs['Result'], b.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength; bump.inputs['Distance'].default_value = 0.0004
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Anisotropic'].default_value = 0.6
    return m

M = {
    'radiator': brushed(mat('radiator', srgb('#c9ccd0'), 1.0, 0.26)),
    'body':     brushed(mat('body', srgb('#b9bcc0'), 0.85, 0.34), scale=(60, 60, 60), strength=0.03),
    'cap':      mat('cap', srgb('#4b4f55'), 0.2, 0.42),
    'pcb':      mat('pcb', srgb('#f3f2ee'), 0.0, 0.32, **{'Coat Weight': 0.3}),
    'ledpkg':   mat('ledpkg', srgb('#f6f5f1'), 0.0, 0.25),
    'gasket':   mat('gasket', srgb('#2e3034'), 0.0, 0.6),
    'steel':    mat('steel', srgb('#9a9ea3'), 1.0, 0.22),
    'pole':     mat('pole', srgb('#e9ebec'), 0.15, 0.3, **{'Coat Weight': 0.5, 'Coat Roughness': 0.15}),
    'sensor':   mat('sensor', srgb('#0b0b0d'), 0.0, 0.08),
}
# поликарбонат: прозрачный, слегка матовый по краям
pc = mat('pc', (1, 1, 1), 0.0, 0.03, **{'Transmission Weight': 1.0, 'IOR': 1.585})
M['pc'] = pc
rail = mat('rail', srgb('#dfe7ef'), 0.0, 0.12, **{'Transmission Weight': 0.92, 'IOR': 1.585}); M['rail'] = rail
# люминофор LED: жёлтый, при --on светится тёплым
ph = mat('phosphor', srgb('#f2cf63'), 0.0, 0.35)
pb = ph.node_tree.nodes['Principled BSDF']
pb.inputs['Emission Color'].default_value = (*srgb('#ffd7a3'), 1); pb.inputs['Emission Strength'].default_value = 140*args.on
M['phosphor'] = ph

# ---------------- геометрия
def outline(L0, L1, w, r0, r1, n=14):
    """контур в плане (XY): от x=L0 до x=L1, ширина 2w, скругления r0 (у хвоста) и r1 (дальний конец)"""
    pts = []
    def arc(cx, cy, r, a0, a1):
        for i in range(n + 1):
            a = a0 + (a1 - a0)*i/n; pts.append((cx + r*math.cos(a), cy + r*math.sin(a)))
    arc(L1 - r1, -w + r1, r1, -math.pi/2, 0)
    arc(L1 - r1, w - r1, r1, 0, math.pi/2)
    arc(L0 + r0, w - r0, r0, math.pi/2, math.pi)
    arc(L0 + r0, -w + r0, r0, math.pi, 1.5*math.pi)
    return pts

def slab(name, pts, z0, z1, material, bevel=0.004, seg=4):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vb = [bm.verts.new((x, y, z0)) for x, y in pts]; vt = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(vb[::-1]); bm.faces.new(vt)
    for i in range(len(pts)):
        j = (i + 1) % len(pts); bm.faces.new((vb[i], vb[j], vt[j], vt[i]))
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.data.materials.append(material)
    if bevel:
        bv = ob.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = seg; bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(40)
        ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def box(name, c, s, material, bevel=0.0, seg=3, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); ob = bpy.context.object; ob.name = name
    ob.scale = s; bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.append(material)
    if bevel:
        bv = ob.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = seg
        for p in ob.data.polygons: p.use_smooth = True
        ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
    if parent: ob.parent = parent
    return ob

def cyl(name, c, r, d, material, rot=(0, 0, 0), verts=32, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=c, rotation=rot, vertices=verts); ob = bpy.context.object; ob.name = name
    ob.data.materials.append(material)
    if bevel:
        bv = ob.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = 3
        ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
    for p in ob.data.polygons: p.use_smooth = True
    return ob

X0 = 0.20                    # начало широкой части (хвост 0..0.2)
w = W/2
zb, zm, zt = 0.0, 0.036, 0.074   # низ рамы, стык рамы и радиатора, верх основания радиатора (рёбра до T)

# нижняя рама (окрашенный алюминий), сверху — основание радиатора
slab('frame', outline(X0, L, w, 0.045, 0.15), zb, zm, M['body'], 0.006)
slab('rad_base', outline(X0 + 0.004, L - 0.004, w - 0.004, 0.04, 0.146), zm, zt, M['radiator'], 0.008)
# продольные рёбра: 13 шт., 3 мм, по всей длине оребрённой зоны, концы скруглены
nf = 13
for i in range(nf):
    y = -w + 0.03 + i*(W - 0.06)/(nf - 1)
    # рёбра у краёв короче — повторяют скругление торца
    shrink = 0.11*(abs(y)/w)**3
    x0, x1 = X0 + 0.12, L - 0.035 - shrink
    box(f'fin{i}', ((x0 + x1)/2, y, (zt + T)/2), (x1 - x0, 0.003, T - zt), M['radiator'], 0.0012, 2)
# поперечные перемычки между рёбрами (ниже кромки рёбер)
for x in (X0 + 0.24, X0 + 0.48, X0 + 0.72):
    box(f'rib{x:.2f}', (x, 0, zt + 0.012), (0.006, W - 0.06, 0.024), M['radiator'], 0.001, 2)
# хвостовая крышка радиатора (тёмная, с прорезями)
cap = slab('tailcap', outline(X0 + 0.004, X0 + 0.125, w - 0.004, 0.04, 0.02), zt - 0.004, zt + 0.03, M['cap'], 0.006)
for k in range(5):
    box(f'vent{k}', (X0 + 0.03 + k*0.018, 0, zt + 0.0305), (0.008, W*0.62, 0.004), M['gasket'], 0.0015, 2)
# хвостовик крепления: сужение к посадке на кронштейн Ø60 мм
tail = []
for i in range(17):
    t = i/16; tail.append((t*0.22, -(0.058 + 0.10*t**2.2)))
tail += [(x, -y) for x, y in reversed(tail)]
slab('tail', tail, 0.006, 0.05, M['body'], 0.006)
cyl('sleeve', (0.07, 0, 0.028), 0.036, 0.13, M['body'], rot=(0, math.pi/2, 0), bevel=0.003)
box('clamp', (0.07, 0, 0.062), (0.09, 0.07, 0.012), M['steel'], 0.002)
for dx in (-0.025, 0.025):
    for dy in (-0.022, 0.022):
        cyl('bolt', (0.07 + dx, dy, 0.072), 0.0065, 0.01, M['steel'], verts=6, bevel=0.0008)
cyl('arm', (-0.22, 0, 0.028), 0.03, 0.46, M['pole'], rot=(0, math.pi/2, 0))

# низ: углубление под модули, 4 LED-модуля, прокладки, крышка PC, ИК-датчик
ins = outline(X0 + 0.07, L - 0.03, w - 0.03, 0.02, 0.11)
slab('recess', ins, zb - 0.0005, zb + 0.004, M['gasket'], 0.0015)
mod_l, mod_w = 0.19, 0.236
led = None
for k in range(4):
    cx = X0 + 0.16 + k*0.2
    box(f'pcb{k}', (cx, 0, -0.002), (mod_l, mod_w, 0.003), M['pcb'], 0.002)
    box(f'frame{k}', (cx, 0, -0.0005), (mod_l + 0.008, mod_w + 0.008, 0.002), M['gasket'])
# один светодиод 2835: корпус + люминофор; размножение массивами
me = bpy.data.meshes.new('led'); bm = bmesh.new()
bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((0.0058, 0.0031, 0.0010, 1)))     # корпус 5730
nf0 = len(bm.faces)
bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((0, 0, -0.00055)) @ Matrix.Diagonal((0.0050, 0.0024, 0.0002, 1)))  # люминофор
bm.faces.ensure_lookup_table()
for i, fc in enumerate(bm.faces): fc.material_index = 0 if i < nf0 else 1
bm.to_mesh(me); bm.free()
pk = bpy.data.objects.new('led', me); me.materials.append(M['ledpkg']); me.materials.append(M['phosphor'])
leds = []
for k in range(4):
    ob = bpy.data.objects.new(f'leds{k}', me); sc.collection.objects.link(ob)
    cx = X0 + 0.16 + k*0.2
    ob.location = (cx - 0.0855, -0.105, -0.0042)
    a1 = ob.modifiers.new('ax', 'ARRAY'); a1.count = 10; a1.relative_offset_displace = (0, 0, 0); a1.use_constant_offset = True; a1.use_relative_offset = False; a1.constant_offset_displace = (0.019, 0, 0)
    a2 = ob.modifiers.new('ay', 'ARRAY'); a2.count = 12; a2.use_relative_offset = False; a2.use_constant_offset = True; a2.constant_offset_displace = (0, 0.0191, 0)
    leds.append(ob)
# крышка из поликарбоната: тонкая пластина по контуру углубления + прозрачные боковые рейки
slab('cover', outline(X0 + 0.065, L - 0.026, w - 0.026, 0.024, 0.114), -0.011, -0.007, M['pc'], 0.0015)
for s in (-1, 1):
    box(f'rail{s}', ((X0 + L)/2 + 0.03, s*(w - 0.012), zm*0.5), (L - X0 - 0.2, 0.012, zm*0.8), M['rail'], 0.003)
box('irsensor', (X0 + 0.04, 0, -0.004), (0.035, 0.022, 0.006), M['sensor'], 0.002)
for x, y in ((X0 + 0.02, 0.1), (X0 + 0.02, -0.1), (L - 0.06, 0.09), (L - 0.06, -0.09)):
    cyl('screw', (x, y, -0.001), 0.0045, 0.004, M['steel'], verts=16, bevel=0.0007)

# всё в одну группу; хвостом на кронштейн, LED вниз
root = bpy.data.objects.new('lamp', None); sc.collection.objects.link(root)
for ob in list(sc.collection.objects):
    if ob is not root and ob.parent is None and ob.type == 'MESH': ob.parent = root

# ---------------- студия
world = bpy.data.worlds.new('w'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.008, 0.009, 0.012, 1); bg.inputs['Strength'].default_value = 1
# циклорама: тёмный изогнутый фон с мягким градиентом
bpy.ops.mesh.primitive_plane_add(size=1); cyc = bpy.context.object; cyc.name = 'cyc'
me = cyc.data; bm = bmesh.new(); vs = []
prof = [(-8, -0.9)] + [(1.0 + 2*math.sin(t*math.pi/2), 1.1 - 2*math.cos(t*math.pi/2)) for t in [i/24 for i in range(25)]] + [(3.0, 6)]
for yv, zv in prof:
    vs.append((bm.verts.new((-8, yv, zv)), bm.verts.new((8, yv, zv))))
for i in range(len(vs) - 1):
    a, b = vs[i], vs[i + 1]; bm.faces.new((a[0], a[1], b[1], b[0]))
bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
cyc.data.materials.clear(); cyc.data.materials.append(mat('cyc', srgb('#16181c'), 0.0, 0.42, **{'Coat Weight': 0.25, 'Coat Roughness': 0.2}))

def area(name, loc, target, size, energy, color=(1, 1, 1), shape='RECTANGLE', sy=None):
    ld = bpy.data.lights.new(name, 'AREA'); ld.energy = energy; ld.color = color; ld.shape = shape; ld.size = size
    if sy: ld.size_y = sy
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob); ob.location = loc
    d = Vector(target) - Vector(loc); ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return ob

C = Vector((L/2, 0, 0.03))
area('key', (0.2, -1.6, 2.2), C, 2.4, 520, (1, 0.97, 0.93), sy=1.2)
area('strip_l', (L/2, 1.4, 0.5), C, 0.25, 240, (0.86, 0.92, 1.0), sy=2.6)
area('strip_r', (L/2, -1.5, -0.25), C, 0.25, 160, (1, 0.95, 0.9), sy=2.6)
area('top', (L/2, 0.2, 2.0), C, 1.6, 180, (0.95, 0.97, 1.0))
area('under', (L/2, -0.9, -1.2), C, 1.2, 120, (1, 0.98, 0.95))

# ---------------- камера и кадры
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 70; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6
def look(pos, tgt, lens=70, fstop=5.6):
    cam.location = pos; cam.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens; cam.data.dof.focus_distance = (Vector(tgt) - Vector(pos)).length; cam.data.dof.aperture_fstop = fstop

root.location = (0, 0, 0.0)
SH = {
    'hero':   lambda: (root.rotation_euler.__setitem__(0, 0) or look((1.75, -1.55, 0.62), (0.58, 0, 0.02), 62, 8)),
    'top':    lambda: look((0.9, -1.0, 1.25), (0.62, 0, 0.05), 70, 8),
    'bottom': lambda: look((1.35, -1.05, -0.75), (0.6, 0, -0.01), 62, 8),
    'side':   lambda: look((0.55, -2.4, 0.05), (0.55, 0, 0.03), 70, 11),
    'macro':  lambda: look((0.95, -0.33, -0.22), (0.66, 0.0, -0.01), 100, 4),
}
if args.shot in SH: SH[args.shot]()
if args.shot == 'turn':
    # облёт: сверху (радиатор) → сбоку → снизу (модули); LED загораются на 70–92 кадре
    sc.frame_start, sc.frame_end = 1, 120
    tg = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tg); tg.location = (0.6, 0, 0.02)
    con = cam.constraints.new('TRACK_TO'); con.target = tg; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    cam.data.lens = 62; cam.data.dof.use_dof = True; cam.data.dof.focus_object = tg; cam.data.dof.aperture_fstop = 8
    for f in range(1, 121, 4):
        t = (f - 1)/119; e = t*t*(3 - 2*t)
        az = math.radians(-112 + 50*e); el = math.radians(40 - 62*e); r = 1.9
        cam.location = (0.6 + r*math.cos(el)*math.cos(az), r*math.cos(el)*math.sin(az), 0.02 + r*math.sin(el))
        cam.keyframe_insert('location', frame=f)
    for f, v in ((1, 0), (70, 0), (72, 90), (73, 10), (76, 60), (92, 140), (120, 140)):
        pb.inputs['Emission Strength'].default_value = v; pb.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

# ---------------- рендер
sc.render.engine = 'CYCLES'; cy = sc.cycles
cy.device = 'CPU'; cy.samples = args.samples; cy.use_denoising = True; cy.use_adaptive_sampling = True
cy.max_bounces = 10; cy.transmission_bounces = 8; cy.glossy_bounces = 6
rw, rh = map(int, args.res.split('x')); sc.render.resolution_x, sc.render.resolution_y = rw, rh
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG' if args.out.endswith('.png') else 'JPEG'
if args.blend: bpy.ops.wm.save_as_mainfile(filepath=args.blend)
if args.norender: sys.exit(0)
if args.frames:
    a, b = map(int, args.frames.split('-'))
    for f in range(a, b + 1):
        sc.frame_set(f); sc.render.filepath = args.out.replace('####', f'{f:04d}'); bpy.ops.render.render(write_still=True)
else:
    sc.render.filepath = args.out; bpy.ops.render.render(write_still=True)
