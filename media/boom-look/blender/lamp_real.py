"""Светильник BCT-SESM-1.0 по фотографиям настоящего образца: python lamp_real.py OUT.blend
Оси: X от крепления (0) к носу (1.1178), Z вверх к радиатору, светодиоды смотрят вниз. Габариты по паспорту 1117,8 x 323,8 x 109,4 мм."""
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix
OUT = sys.argv[-1]; L, w, T = 1.1178, .1619, .1094
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
lin = lambda h: tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in (int(h[i:i+2], 16)/255 for i in (1, 3, 5)))+(1,)
def mat(n, c, metal=0., rough=.5, **k):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = lin(c); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    for a, v in k.items(): b.inputs[a.replace('_', ' ')].default_value = v
    return m
def bump(m, kind, scale, strength, dist=.0006):   # мелкая фактура: краска или насечка линзы
    t = m.node_tree; b = t.nodes['Principled BSDF']; c = t.nodes.new('ShaderNodeTexCoord'); n = t.nodes.new(kind); n.inputs['Scale'].default_value = scale; q = t.nodes.new('ShaderNodeBump'); q.inputs['Strength'].default_value = strength; q.inputs['Distance'].default_value = dist
    t.links.new(c.outputs['Object'], n.inputs['Vector']); t.links.new(n.outputs[0] if kind != 'ShaderNodeTexNoise' else n.outputs['Fac'], q.inputs['Height']); t.links.new(q.outputs['Normal'], b.inputs['Normal']); return m
ALU = mat('alu', '#c6cacd', 1., .3); CAP = bump(mat('cap', '#8f9492', .25, .45), 'ShaderNodeTexNoise', 900, .12); STEEL = mat('steel', '#c9ccd0', 1., .14); PCB = mat('pcb', '#c3c8ce', 0., .4); DARK = mat('gap', '#2a2d31', 0., .7)
PC = mat('pc', '#e6edf3', 0., .1, Alpha=.42); RIB = mat('prism', '#dfe6ec', .1, .16, Alpha=.8); LENS = mat('lens', '#f3f7fa', 0., .04, Alpha=.34); PH = mat('phosphor', '#f0c63c', 0., .4); PH.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = lin('#ffae1e'); PH.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0
def ob(n, V, F, m, bev=0., smooth=False):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V], [], F); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(m)
    if bev: q = o.modifiers.new('b', 'BEVEL'); q.width = bev; q.segments = 2; q.limit_method = 'ANGLE'; q.angle_limit = .7
    if smooth: bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.shade_auto_smooth(angle=.6); o.select_set(False)
    return o
def ext(n, P, a, b, m, ax='x', bev=0., smooth=False):   # выдавить контур: ax x (точки y,z) или z (точки x,y)
    f = (lambda p, t: (t, p[0], p[1])) if ax == 'x' else (lambda p, t: (p[0], p[1], t)); k = len(P); return ob(n, [f(p, a) for p in P]+[f(p, b) for p in P], [list(range(k)), list(range(k, 2*k))]+[(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)], m, bev, smooth)
def box(n, c, s, m, bev=0.): x, y, z = (v/2 for v in s); return ext(n, [(c[0]-x, c[1]-y), (c[0]+x, c[1]-y), (c[0]+x, c[1]+y), (c[0]-x, c[1]+y)], c[2]-z, c[2]+z, m, 'z', bev)
def cyl(n, c, r, d, m, ax='x', v=24): bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=d, location=c, vertices=v, rotation=(0, math.pi/2, 0) if ax == 'x' else (0, 0, 0)); o = bpy.context.object; o.name = n; o.data.materials.append(m); [setattr(p, 'use_smooth', len(p.vertices) == 4 and v > 8) for p in o.data.polygons]; return o
def cut(o, k): q = o.modifiers.new('c', 'BOOLEAN'); q.operation = 'DIFFERENCE'; q.object = k; k.hide_render = k.hide_viewport = True; bpy.context.view_layer.objects.active = o; k.hide_viewport = False; bpy.ops.object.modifier_apply(modifier='c'); bpy.data.objects.remove(k)
def rr(x0, x1, y0, y1, r, n=6): return [(cx+r*math.cos(a), cy+r*math.sin(a)) for cx, cy, s in ((x1-r, y1-r, 0), (x0+r, y1-r, 1), (x0+r, y0+r, 2), (x1-r, y0+r, 3)) for a in [math.pi/2*(s+i/n) for i in range(n+1)]]
yk, zk = .118, .070
def top(y): y = abs(y); return T-(T-zk)*(y/yk)**2 if y <= yk else .012+(zk-.012)*math.sqrt(max(0, 1-((y-yk)/(w-yk))**2))
arc = lambda y0, y1, n, d=0.: [(y0+(y1-y0)*i/n, top(y0+(y1-y0)*i/n)+d) for i in range(n+1)]
# --- радиатор: один профиль, гладкие крылья по бокам, рёбра по дуге
XA, XB = .212, 1.032; P = []
for i in range(13): q = .156-.0036*i; P += [(q, 0), (q-.0010, .0016), (q-.0026, .0016)]   # продольные канавки снизу
P = P+[(.108, 0), (.106, .008)]; P = P+[(-y, z) for y, z in reversed(P)]; P += [(-w+.001, .003), (-w, .012)]+arc(-w, -yk, 14)[1:]+[(-yk+.003, zk-.001), (-yk+.0035, .046)]
for i in range(14): y = -.1035+.207*i/13; h = .0021; P += [(y-h, .047), (y-h, top(y)-.0005), (y+h, top(y)-.0005), (y+h, .047)]
P += [(yk-.0035, .046), (yk-.003, zk-.001)]+arc(yk, w, 14)+[(w-.001, .003)]; ext('radiator', P, XA, XB, ALU, 'x', 0, True)
# --- носовая крышка: дно с бортиком, карманы с рёбрами, шесть колпачковых гаек
def nose(d=0.): r = .062-d; X = L-d; W_ = w-d; return [(XB-.012, -W_)]+[(X-.016-r+r*math.cos(a)+.016*(1-(abs(-W_+r+r*math.sin(a))/W_)**2), -W_+r+r*math.sin(a)) for a in [-math.pi/2+math.pi/2*i/10 for i in range(11)]]+[(X-.016+.016*(1-(y/W_)**2), y) for y in [(-W_+r)+(2*W_-2*r)*i/12 for i in range(1, 12)]]+[(X-.016-r+r*math.cos(a)+.016*(1-((W_-r+r*math.sin(a))/W_)**2), W_-r+r*math.sin(a)) for a in [math.pi/2*i/10 for i in range(11)]]+[(XB-.012, W_)]
ext('nose', nose(), -.001, .008, CAP, 'z', .003, True); N0, N1 = nose(), nose(.0028); k = len(N0); ob('nose_rim', [(x, y, z) for q in (N0, N1) for z in (.006, .021) for x, y in q], [(i+a*k, i+1+a*k, i+1+b*k, i+b*k) for i in range(k-1) for a, b in ((0, 1), (2, 3), (1, 3))], CAP)
def band(n, x0, x1, d, th, y=w-.004): A = arc(-y, y, 48, d); ext(n, A+[(a, b-th) for a, b in reversed(A)], x0, x1, CAP, 'x', .0015, True)
band('nose_band', XB-.028, XB+.012, .0015, .012, .128); ext('nose_wall', [(-w+.005, .005)]+arc(-w+.005, w-.005, 40, -.004)+[(w-.005, .005)], XB-.001, XB+.006, CAP)
xn = lambda y: L-.018-.075*(abs(y)/w)**5
for i in range(9): y = -.118+.236*i/8; x1 = xn(y); ob(f'nr{i}', [(x, y+s, z) for s in (-.0014, .0014) for x, z in [(XB+.004, .006), (x1, .006)]+[(x1-(x1-XB-.004)*t, .019+(top(y)-.022)*math.sin(t*math.pi/2)) for t in (0, .15, .3, .5, .75, 1)]], [list(range(8)), list(range(8, 16))]+[(j, (j+1) % 8, 8+(j+1) % 8, 8+j) for j in range(8)], CAP)
for i in range(24): a = i/23; q0, q1 = N1[int(a*(k-1))], nose(.013)[int(a*(k-1))]; ob(f'nt{i}', [(*q0, .006), (*q1, .006), (*q1, .014), (*q0, .019)], [(0, 1, 2, 3)], CAP).modifiers.new('s', 'SOLIDIFY').thickness = .002
for y in (-.137, -.088, -.03, .03, .088, .137): z = top(y)-.014; cyl('nut', (XB+.012, y, z), .0085, .009, STEEL, v=6); bpy.ops.mesh.primitive_uv_sphere_add(radius=.0072, location=(XB+.0185, y, z), segments=20, ring_count=10); o = bpy.context.object; o.scale = (1.25, 1, 1); o.data.materials.append(STEEL); bpy.ops.object.shade_smooth()
# --- хвостовая крышка: накладка с надписью, колодцы под болты, горловина, посадка на трубу 60 мм
hw = lambda x: .0625 if x < .105 else .0625+(w-.0625)*(lambda t: t*t*(3-2*t))(min(1, (x-.105)/.095)); X_ = [0, .004]+[.012+i*.0093 for i in range(22)]; sh = [(x, -hw(x)) for x in X_]; sh += [(x, -y) for x, y in reversed(sh)]
sd = ext('shoulder', sh, -.001, .012, CAP, 'z', .002, True); cut(sd, cyl('c', (.04, 0, -.004), .031, .16, DARK, v=40))
for s in (-1, 1): e = [(x, s*hw(x)) for x in X_]; k = len(e); ob('rim', [(x, y-s*d, z) for d in (0, .0032) for z in (.008, None) for x, y in e for z in [z if z else .03+.02*min(1, max(0, (x-.1)/.09))]], [(i+a*k, i+1+a*k, i+1+b*k, i+b*k) for i in range(k-1) for a, b in ((0, 1), (2, 3), (1, 3))], CAP, 0, True)
bl = box('block', (.066, 0, .032), (.132, .1, .044), CAP, .0015); cut(bl, cyl('c', (.05, 0, -.004), .031, .22, DARK, v=40))
for i in range(3):
    for j in range(5): cut(bl, box('c', (.026+i*.041, -.0395+j*.01975, .052), (.0365, .0172, .036), DARK))
for x in (.03, .102):
    for y in (-.036, .036): cyl('boss', (x, y, .043), .0095, .024, CAP, 'z'); cyl('hole', (x, y, .0552), .0052, .0006, DARK, 'z')
ext('tail_wall', [(-w+.004, .006)]+arc(-w+.004, w-.004, 40, -.003)+[(w-.004, .006)], .178, .2125, CAP, 'x', .002); A = arc(-.108, .108, 30, -.004); ext('tail_step', A+[(.108, .02), (-.108, .02)], .15, .182, CAP, 'x', .005)
for y in (-.081, -.028, .028, .081): cut(bpy.data.objects['tail_step'], cyl('c', (.158, y, top(y)-.010), .0125, .03, DARK)); cut(bpy.data.objects['tail_step'], box('c', (.158, y, top(y)+.006), (.03, .025, .032), DARK)); z = top(y)-.012; cyl('bn', (.170, y, z), .0085, .007, STEEL, v=6); cyl('bs', (.160, y, z), .0044, .022, STEEL)
for y in (-.136, .136): z = top(y)-.012; cyl('bn', (.174, y, z), .0085, .007, STEEL, v=6); cyl('bs', (.164, y, z), .0044, .022, STEEL)
SLOT = mat('slot', '#5d615f', .2, .6); band('plate', .178, .262, .002, .014, .112); pl = bpy.data.objects['plate']
for y in (-.081, -.028, .028, .081): o = ext('slot', rr(.181, .226, y-.0058, y+.0058, .0056), top(y)-.004, top(y)+.0033-abs(y)*.012, SLOT, 'z', .0008)
def text(s, size, loc, rot, ex, m): c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.extrude = ex; c.align_x = c.align_y = 'CENTER'; c.font = bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'); o = bpy.data.objects.new('t_'+s[:4], c); o.location = loc; o.rotation_euler = rot; c.materials.append(m); sc.collection.objects.link(o); return o
text('Blue Carbon', .0135, (.244, 0, T+.0034), (0, 0, -math.pi/2), .0012, mat('logo', '#e4e8e8', .3, .3)); band('logo_frame', .2345, .2535, .0028, .004, .046)
t = bpy.data.objects['t_Blue']; bpy.ops.object.select_all(action='DESELECT'); t.select_set(True); bpy.context.view_layer.objects.active = t; bpy.ops.object.convert(target='MESH'); t = bpy.context.object
for v in t.data.vertices: v.co.z += top(v.co.x)-T   # надпись по дуге корпуса
# --- низ: крышка проводки, гребёнка, ввод провода
ext('driver', [(.125, -.03), (.148, -.03), (.148, .03), (.125, .03)][::-1] and [(.150, -.032), (.126, -.062), (.168, -.118), (.236, -.135), (.236, .135), (.168, .118), (.126, .062), (.150, .032)], -.007, .002, CAP, 'z', .0015); text('BCT-SESM-1.0', .0085, (.196, 0, -.0072), (math.pi, 0, math.pi/2), .0003, DARK)
for x, y in ((.176, .112), (.176, -.112), (.226, .125), (.226, -.125), (.140, .062), (.140, -.062)): cyl('sc', (x, y, -.0075), .0035, .002, STEEL, 'z')
box('comb', (.262, 0, .001), (.004, .24, .016), CAP); [box(f'cm{i}', (.25, -.117+.234*i/12, -.001), (.026, .003, .015), CAP, .0008) for i in range(13)]; box('gland', (.292, 0, -.0125), (.05, .026, .013), CAP, .005)
# --- стекло: общая рамка с винтами и четыре выпуклых модуля по 12 x 10 линз
C0, C1, cw = .274, 1.004, .104; box('bed', ((C0+C1)/2, 0, .006), (C1-C0+.01, .212, .003), PCB); ext('cover', rr(C0, C1, -cw, cw, .024), -.0035, .0015, PC, 'z', .0012); E0, E1 = rr(C0, C1, -cw, cw, .024), rr(C0+.005, C1-.005, -cw+.005, cw-.005, .02); k = len(E0)
ob('lip', [(*p, z) for q in (E0, E1) for p in q for z in (-.0062,)]+[(*p, .002) for p in E0], [(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)]+[(i, (i+1) % k, 2*k+(i+1) % k, 2*k+i) for i in range(k)], RIB)
sx = [(C0+.035+(C1-C0-.07)*i/11, s*(cw-.0055)) for i in range(12) for s in (-1, 1)]+[(x, y) for x in (C0+.0055, C1-.0055) for y in (-.069, -.023, .023, .069)]
for x, y in sx: cyl('eye', (x, y, -.0055), .0052, .004, RIB, 'z', 16); cyl('sc', (x, y, -.0078), .0031, .0014, STEEL, 'z', 12)
me = bpy.data.meshes.new('lens'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=1, matrix=Matrix.Diagonal((.0049, .0062, .0052, 1))); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > .0002], context='VERTS'); [setattr(f, 'smooth', True) for f in bm.faces]; bm.to_mesh(me); bm.free(); me.materials.append(LENS)
ph = bpy.data.meshes.new('ph'); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Diagonal((.0036, .0062, .0012, 1))); bm.to_mesh(ph); bm.free(); ph.materials.append(PH)
pit = (C1-C0-.03)/4
for q in range(4):
    cx = C0+.015+pit*(q+.5); a, b = pit/2-.006, cw-.012; i0, i1 = rr(cx-a, cx+a, -b, b, .016, 12), rr(cx-a+.02, cx+a-.02, -b+.02, b-.02, .003, 12)
    def dense(P, m=4): return [(P[i][0]+(P[(i+1) % len(P)][0]-P[i][0])*j/n_, P[i][1]+(P[(i+1) % len(P)][1]-P[i][1])*j/n_) for i in range(len(P)) for n_ in [44 if i % 13 == 12 else 1] for j in range(n_)]
    U, V = dense(i0), dense(i1); k = len(U); R = lambda i, z: z-(.0011 if i % 2 else 0); ob(f'mod{q}', [(*p, -.0035) for p in U]+[(p[0]*.75+r[0]*.25, p[1]*.75+r[1]*.25, R(i, -.0120)) for i, (p, r) in enumerate(zip(U, V))]+[(*p, R(i, -.0105)) for i, p in enumerate(V)], [(i+s*k, (i+1) % k+s*k, (i+1) % k+(s+1)*k, i+(s+1)*k) for i in range(k) for s in (0, 1)], RIB)
    ext(f'pcb{q}', i1, -.0075, -.0065, PCB, 'z')
    for n, m_, z in (('leds', me, -.0076), ('phos', ph, -.0082)):
        o = bpy.data.objects.new(f'{n}{q}', m_); sc.collection.objects.link(o); dx, dy = (2*a-.054)/11, (2*b-.056)/9; o.location = (cx-5.5*dx, -4.5*dy, z)
        for c_, v in ((12, (dx, 0, 0)), (10, (0, dy, 0))): r = o.modifiers.new('a', 'ARRAY'); r.count = c_; r.use_relative_offset = False; r.use_constant_offset = True; r.constant_offset_displace = v
root = bpy.data.objects.new('lamp', None); sc.collection.objects.link(root); [setattr(o, 'parent', root) for o in sc.collection.objects if o is not root and not o.parent]
bpy.ops.wm.save_as_mainfile(filepath=OUT); print('ok', len(sc.collection.objects), 'деталей')
