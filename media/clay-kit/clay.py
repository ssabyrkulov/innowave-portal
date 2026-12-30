"""Набор «белый макет»: материалы, примитивы, камера, рендер. Янтарный = электричество и свет."""
import sys, math, json, os
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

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

def run(frames):
    """frames: {номер: функция -> (scene, {подпись: точка})}; аргументы: OUTDIR 1,2,3 540x960 SPP"""
    out, which, res, spp = sys.argv[-4:]; os.makedirs(out, exist_ok=True); W, H = map(int, res.split('x'))
    for k in which.split(','):
        sc, lab = frames[int(k)](); bpy.context.view_layer.update()
        sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = int(spp); cy.use_denoising = True; cy.max_bounces = 6; cy.transparent_max_bounces = 12
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.15
        sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.resolution_percentage = 100
        json.dump({n: [round(v, 4) for v in world_to_camera_view(sc, sc.camera, Vector(p))[:2]] for n, p in lab.items()}, open(f'{out}/f{k}.json', 'w'), ensure_ascii=False)
        sc.render.filepath = f'{out}/f{k}.png'; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True); print('frame', k, flush=True)
