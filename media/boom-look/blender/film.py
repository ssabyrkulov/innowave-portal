"""Ролик-презентация светильника, 3D-кадры: LAMP=lamp2.blend BOOM=boom.npz python film.py ПАПКА СЦЕНА SPP ШхВ НАЧАЛО КОНЕЦ ШАГ
Сцены (24 кадра/с): tower panel battery plug lamp turn night. Для каждого кадра рядом кладётся .json с точками для подписей.
Слои панели, место элементов в батарее и разбор светильника показаны условно: чертежей завода нет. Поворотная траверса — наше предложение."""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); DIR, SC, SPP_, RES, A, B_, ST = sys.argv[1:8]; T_ = {'tower': 18, 'panel': 10, 'battery': 10, 'plug': 5, 'lamp': 14, 'turn': 7, 'night': 12}; FPS = 24
sys.argv = ['x', DIR+'/x.png', {'panel': 'layers', 'battery': 'xray', 'plug': 'plug', 'night': 'final'}.get(SC, SC), SPP_, RES]
def ez(t, a, b): x = min(max((t-a)/(b-a), 0), 1); return x*x*x*(x*(6*x-15)+10)
def out(t, a, b): x = min(max((t-a)/(b-a), 0), 1); return 1-(1-x)**4   # быстро влетает, мягко садится
def K(keys, t):   # плавная кривая через ключи: время + числа подряд
    P = [[k[0]]+[c for v in k[1:] for c in (v if isinstance(v, (tuple, list)) else (v,))] for k in keys]; t = min(max(t, P[0][0]), P[-1][0]); i = max(j for j in range(len(P)-1) if P[j][0] <= t); p, q = P[i], P[i+1]; h = q[0]-p[0]; x = (t-p[0])/h
    def m(j, c): return 0 if j in (0, len(P)-1) else (P[j+1][c]-P[j-1][c])/(P[j+1][0]-P[j-1][0])
    return [(2*x**3-3*x*x+1)*p[c]+(x**3-2*x*x+x)*h*m(i, c)+(3*x*x-2*x**3)*q[c]+(x**3-x*x)*h*m(i+1, c) for c in range(1, len(p))]
PTS = lambda t: {}
psrc = open(HERE+'/product.py').read()
if SC != 'night':
    exec(psrc.split("\nif V == 'build':")[0].replace("__file__", "HERE+'/x'")); branch = lambda v: psrc.split(f"elif V == '{v}':\n")[1].split('\nelif V ==')[0]; import textwrap
    def new(fn): old = set(bpy.data.objects); fn(); return [o for o in bpy.data.objects if o not in old]
    def group(objs, name='g'):
        E = bpy.data.objects.new(name, None); sc.collection.objects.link(E)
        for o in objs:
            if o.parent is None: o.parent = E
        return E
    def hide(E, h): [setattr(o, 'hide_render', h) for o in [E]+list(E.children_recursive)]
    def al(m, v): m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = v
    def world(c='#dfdcd5'):
        w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; b1 = t.nodes['Background']; b1.inputs[0].default_value = lin('#e4e2dd'); b1.inputs[1].default_value = .62; b2 = t.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = lin(c); lp = t.nodes.new('ShaderNodeLightPath'); mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); t.links.new(b1.outputs[0], mx.inputs[1]); t.links.new(b2.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_WORLD').inputs[0]); return b1, b2
    def fog(m, d0, d1, c='#dfdcd5'):   # пол растворяется вдали в фоне
        t = m.node_tree; b = t.nodes['Principled BSDF']; o = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL'); g = t.nodes.new('ShaderNodeNewGeometry'); l = t.nodes.new('ShaderNodeVectorMath'); l.operation = 'LENGTH'; t.links.new(g.outputs['Position'], l.inputs[0]); r = t.nodes.new('ShaderNodeMapRange'); r.inputs[1].default_value = d0; r.inputs[2].default_value = d1; r.interpolation_type = 'SMOOTHSTEP'; t.links.new(l.outputs['Value'], r.inputs[0]); tr = t.nodes.new('ShaderNodeBsdfTransparent'); mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(r.outputs[0], mx.inputs[0]); t.links.new(b.outputs[0], mx.inputs[1]); t.links.new(tr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], o.inputs[0])
    def sunl(e, d=(.5, -.7, .9)): l = bpy.data.lights.new('sun', 'SUN'); l.energy = e; l.angle = .06; o = bpy.data.objects.new('sun', l); o.rotation_euler = (-Vector(d)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); return o
    def floorf(z, s, step, r0, r1): floor(z, s, step); [fog(bpy.data.materials[n], r0, r1) for n in ('floor', 'grid')]
    look((1, 1, 1), (0, 0, 0), 35); CAM = sc.camera
    def aim(v): c, g, L = v[:3], v[3:6], v[6]; CAM.location = c; CAM.rotation_euler = (Vector(g)-Vector(c)).to_track_quat('-Z', 'Y').to_euler(); CAM.data.lens = L
    def parts():   # опора, две лампы, голова по отдельности
        P = new(pole); lamp = [[], []]; rest = []
        for o in P:
            if o.type == 'EMPTY' and o.instance_type == 'COLLECTION': lamp[o.location.x > 0].append(o)
            elif o.type == 'CURVE' and len(o.data.splines[0].points) == 5: lamp[o.data.splines[0].points[2].co.x > 0].append(o)
            elif o.type == 'CURVE' and abs(o.data.splines[0].points[0].co.z-9.6) < .01: lamp[o.data.splines[0].points[0].co.x > 0].append(o)
            elif o.name in sc.collection.objects: rest.append(o)
        return group(rest, 'mast'), [group(l, 'lampg') for l in lamp], group(new(lambda: (swivel(12.03), head1(27))), 'head')
if SC == 'tower':
    M, LG, H = parts(); floorf(0, 2, 1, 6, 20); world(); lights((0, 0, 12), 3.2, .55); sunl(1.7); kits = [o for o in H.children_recursive if o.type == 'EMPTY']; pn = sorted([o for o in kits if abs(o.location.z) < 1e-4 and abs(abs(o.location.x)-.4225) < 1e-4], key=lambda o: o.matrix_world.translation.x); bt = [o for o in kits if abs(o.location.z+.078) < 1e-4]; bpy.context.view_layer.update(); [q.sort(key=lambda o: o.matrix_world.translation.x) for q in (pn, bt)]
    KEY = [(0, (1.5, -1.8, .75), (0, 0, .5), 30), (3, (2.2, -1.5, 2.3), (0, 0, 1.9), 30), (6.5, (3.6, 1.6, 7.9), (0, 0, 8.4), 30), (9, (4.6, 4.3, 11.2), (0, 0, 12.0), 28), (12, (6.3, 1.2, 12.7), (0, 0, 12.2), 28), (15, (4.3, -6.0, 14.6), (0, 0, 12.1), 28), (17.3, (7.5, -13, 10.5), (-1.2, 0, 8.6), 27), (20, (8.5, -19.5, 3.4), (-2.6, 0, 6.2), 27)]
    def apply(t):
        t = t if t < 2 else 2+(t-2)*1.8 if t < 4.5 else t+2; aim(K(KEY, t)); a = out(t, 7.6, 9.0); H.location.z = 3*(1-a); hide(H, t < 7.6)
        for i, g in enumerate(LG): a = out(t, 9.0+i*.25, 10.4+i*.25); g.location = ((1-a)*(3 if i else -3), 0, 0); hide(g, t < 9.0+i*.25)
        for i, o in enumerate(bt): s = 10.3+i*.32; a = out(t, s, s+1.2); o.location.z = -.078-1.5*(1-a); hide(o, t < s)
        for i, o in enumerate(pn): s = 12.0+i*.36; a = out(t, s, s+1.3); o.location.z = 1.9*(1-a); hide(o, t < s)
    PTS = lambda t: dict(base=(.28, 0, .4), mid=(.15, 0, 1.6), trav=(.5, -.06, 12.15), lamp=(2.3, 0, 11.25), bat=bt[3].matrix_world.translation, pan=pn[3].matrix_world@Vector((.2, .2, .02)), g=(0, 0, 0), top=(0, 0, 12), l2=(2.3, 0, 11.25))
elif SC == 'panel':
    exec(textwrap.dedent(branch('layers'))); aim_ = None; sc.camera = CAM; world(); [fog(bpy.data.materials[n], .9, 3.6) for n in ('floor', 'grid')]; base = {o: o.location.z for o in bpy.data.objects if o.parent is p}
    p2 = empty(R); panel(p2); box((0, 0, .0175), (W-.03, 1.182, .001), GL, p2); l = bpy.data.lights.new('sw', 'AREA'); l.shape = 'RECTANGLE'; l.size = .25; l.size_y = 3; l.energy = 45; sw = bpy.data.objects.new('sw', l); sc.collection.objects.link(sw)
    KEY = [(0, (.75, -.75, 1.25), (.12, -.1, .85), 34), (2.4, (1.9, -1.5, 1.65), (-.1, 0, .95), 34), (5.6, (2.5, -1.15, 1.45), (-.3, 0, .93), 34), (7.4, (1.1, -2.5, 1.9), (.3, 0, .9), 34), (10, (-.1, -2.75, 1.75), (.1, 0, .93), 34)]
    def apply(t):
        k = ez(t, 1.5, 3.0)*(1-ez(t, 5.8, 7.0)); [setattr(o.location, 'z', z*k) for o, z in base.items()]; al(GL, .04+.24*k); GLB = .27*(1-k)-.0175*(1-k)
        for o in base:
            if base[o] == 0 and o.data.materials and o.data.materials[0].name.startswith('g'): o.location.z = -GLB
        a = out(t, 7.0, 8.4); p2.location = (W+.02+2.4*(1-a), 0, 0); hide(p2, t < 7.0); sw.location = (-2.2+4.6*ez(t, 7.8, 9.8)+(-3 if t < 7.6 else 0), -.6, 2.3); sw.rotation_euler = (Vector((sw.location.x*.6, 0, .95))-sw.location).to_track_quat('-Z', 'X').to_euler(); aim(K(KEY, t))
    PTS = lambda t: {k: R.matrix_world@Vector((.4, y, z)) for k, y, z in (('glass', .35, .27), ('cells', .2, .01), ('back', .1, -.26), ('frame', -.05, -.52))}|dict(c=R.matrix_world@Vector((.4225, .65, 0)))
elif SC == 'battery':
    exec(textwrap.dedent(branch('xray')).replace('(0, math.pi, 0)', '(math.pi, 0, 0)')); sc.camera = CAM; world(); [fog(bpy.data.materials[n], .9, 3.6) for n in ('floor', 'grid')]; INKS = {o.data.materials[0] for o in bpy.data.objects if o.type == 'FONT'}|{LAB}; cells = []
    for o in bpy.data.objects:
        if o.type == 'FONT' or (o.type == 'MESH' and o.data.materials[0] is LAB): o.hide_render = False
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.data.materials[0] is AMB and o.parent]:
        P = o.parent; ys = [v.co.y for v in o.data.vertices]; i = round((sum(ys)/8)/.192+1.5); bpy.data.objects.remove(o); y = (i-1.5)*.192; q = box((0, 0, 0), (.150, 1, .003), AMB, P); q['y'] = y; cells.append((q, P.location.x, i))
    cells.sort(key=lambda c: (c[1], -c[2])); link = next(o for o in bpy.data.objects if o.type == 'CURVE' and o.data.materials[0] is AMB and not o.parent); INK_, LAB_ = INK, LAB; n0 = R.matrix_basis.to_3x3()@Vector((0, 0, 1)); s0 = R.matrix_basis@Vector((-.225, -.30, .05)); s1 = tuple(s0+n0*.62+Vector((.10, 0, .02))); s0 = tuple(s0)
    KEY = [(0, s1, s0, 36), (2.2, (-.75, -1.55, 1.15), (-.1, 0, .6), 36), (4.6, (-.35, -2.15, 1.25), (-.22, 0, .5), 38), (7.6, (.55, -2.15, 1.05), (-.34, 0, .47), 38), (10, (.9, -1.95, 1.0), (-.34, 0, .47), 37)]
    def apply(t):
        k = ez(t, 2.2, 3.4); al(X, 1-.8*k); [al(m, 1-k) for m in INKS]
        for j, (q, _, i) in enumerate(cells): f = ez(t, 3.6+j*.5, 4.3+j*.5); q.scale.y = max(.150*f, .0005); q.location = (0, q['y']+.075*(1-f), -.0255); q.hide_render = f <= 0
        link.hide_render = t < 5.6; aim(K(KEY, t))
elif SC == 'plug':
    body = textwrap.dedent(branch('plug')); i = body.index('l = bpy.data.lights.new'); obj = new(lambda: exec(body[:i], globals())); exec(body[i:]); sc.camera = CAM; world(); [fog(bpy.data.materials[n], .08, .32) for n in ('floor', 'grid')]; bpy.context.view_layer.update()
    mx = lambda o: sum(Vector(c).x for c in o.bound_box)/8; GR_, GL_ = group([o for o in obj if mx(o) > 0]), group([o for o in obj if mx(o) <= 0]); gl = bpy.data.objects['gl']
    KEY = [(0, (.06, -.13, .075), (.012, 0, .001), 44), (2.6, (-.02, -.165, .07), (.004, 0, .001), 46), (5, (-.10, -.17, .085), (0, 0, .001), 42)]
    def apply(t):
        d = .055*(1-out(t, .2, 1.4))+.011*(1-ez(t, 1.9, 2.25))-.0002; GR_.location.x = d-.011+.0; GL_.location.x = -d+.011; e = max(0, 1-abs(t-2.5)/.5); gl.data.energy = .012+.10*e; aim(K(KEY, t)); CAM.data.dof.use_dof = True; CAM.data.dof.aperture_fstop = 7; CAM.data.dof.focus_distance = (Vector((0, -.01, 0))-CAM.location).length; emi(AMB, '#ff9310', .5+3*e+.8*ez(t, 2.2, 3))
    PTS = lambda t: dict(c=(0, 0, .012))
elif SC == 'lamp':
    with bpy.data.libraries.load(os.environ['LAMP']) as (a, b): b.objects = list(a.objects)
    skip = {'cam', 'cyc', 'key', 'strip_l', 'strip_r', 'top', 'under', 'arm'}; Q = [o for o in b.objects if o and o.name.split('.')[0] not in skip]; [sc.collection.objects.link(o) for o in Q]; root = next(o for o in Q if o.name.split('.')[0] == 'lamp'); root.location = (-.56, 0, 1.2); PHM = next(m for m in bpy.data.materials if m.name.startswith('phosphor')); PHM.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = lin('#ffd7a0'); bpy.context.view_layer.update(); nm = lambda o: o.name.split('.')[0]; OFF = {}
    for o in Q:
        n = nm(o); c = sum((o.matrix_local@Vector(c) for c in o.bound_box), Vector())/8
        if o is root or n == 'bed': continue
        OFF[o] = (o.location.copy(), Vector((0, 0, .30)) if n == 'radiator' else Vector((0, 0, -.09)) if n[:3] in ('pcb', 'pho') else Vector((0, 0, -.17)) if n[:4] == 'leds' else Vector((0, 0, -.27)) if n in ('cover', 'lip', 'eye') or n[:3] == 'mod' or (n == 'sc' and c.x > .27) else Vector((.26, 0, 0)) if c.x > 1.0 else Vector((-.26, 0, 0)))
    floorf(0, 1, .25, 1.4, 5); W1, W2 = world(); lights((0, 0, 1.2), 1.5, .42); LS = [(o.data, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT']; l = bpy.data.lights.new('beam', 'AREA'); l.shape = 'RECTANGLE'; l.size = .7; l.size_y = .2; l.color = (1, .84, .62); l.spread = math.radians(150); q = bpy.data.objects.new('beam', l); q.location = (.08, 0, 1.17); q.visible_camera = False; sc.collection.objects.link(q); BM = l; FM = [bpy.data.materials['floor'], bpy.data.materials['grid']]
    KEY = [(0, (-.75, -.42, 1.62), (-.28, 0, 1.28), 40), (2.8, (.55, -1.25, 1.75), (0, 0, 1.22), 36), (3.9, (1.15, -1.45, 1.95), (0, 0, 1.17), 37), (6.2, (.35, -1.75, 1.75), (0, 0, 1.17), 37), (8.4, (.75, -1.35, .72), (0, 0, 1.17), 36), (10.4, (.3, -1.5, .62), (0, 0, 1.12), 34), (14, (-.9, -3.1, .93), (0, 0, .70), 31)]
    def apply(t):
        k = ez(t, 2.6, 4.0)*(1-ez(t, 6.4, 7.8)); [setattr(o, 'location', p+v*k) for o, (p, v) in OFF.items()]; d = ez(t, 8.4, 9.5); W1.inputs[1].default_value = .62*(1-d)+.035*d; W2.inputs[1].default_value = 1-.985*d; [setattr(a, 'energy', e*(1-.955*d)) for a, e in LS]
        on = ez(t, 9.6, 9.72)*(.35 if 9.75 < t < 9.9 else 1); PHM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 9*on; BM.energy = 26*on; aim(K(KEY, t))
    PTS = lambda t: {n: root.matrix_world@(Vector(p)+Vector(v)*ez(t, 2.6, 4.0)*(1-ez(t, 6.4, 7.8))) for n, p, v in (('rad', (.75, -.15, .05), (0, 0, .30)), ('led', (.85, -.07, -.007), (0, 0, -.09)), ('len', (.9, -.07, -.01), (0, 0, -.17)), ('cov', (.98, -.10, -.004), (0, 0, -.27)))}
elif SC == 'turn':
    M, LG, H = parts(); world(); lights((0, 0, 12), 3.2, .5); sunl(2.6, (.25, -.75, .75)); LAND = mat('land', '#e6e1d7', .95); ROAD = mat('road', '#74777b', .9); PAINT = mat('paint', '#ffffff', .6); r = 10; ring([(r, -.6), (r, -.02), (0, -.02)], LAND, 96); RD = [sc.collection.objects[-1]]
    def seg(a, b, z, m, y0=None, y1=None):
        X_ = [a+(b-a)*i/24 for i in range(25)]; e = [math.sqrt(max(r*r-x*x, 0)) for x in X_]; RD.append(mesh('s', [(x, -q if y0 is None else y0, z) for x, q in zip(X_, e)]+[(x, q if y1 is None else y1, z) for x, q in zip(X_, e)], [(i, i+1, i+26, i+25) for i in range(24)], m))
    for g in (-1, 1): seg(g*1.5, g*8.25, 0, ROAD); seg(g*1.62, g*1.76, .015, PAINT); seg(g*8.0, g*8.14, .015, PAINT); [seg(g*4.8, g*4.94, .015, PAINT, y, y+2) for y in range(-8, 8, 4)]
    seg(-1.5, 1.5, .06, CONC); G = group(RD+[M]+LG, 'road'); mesh('arr', [(-.3, -10.4, .1), (.3, -10.4, .1), (.3, -12, .1), (.95, -12, .1), (0, -13.8, .1), (-.95, -12, .1), (-.3, -12, .1)], [tuple(range(7))], AMB)
    KEY = [(0, (8, -18, 19.5), (0, -3.6, 4.3), 24.5), (3.5, (10, -18.5, 18.5), (0, -3.6, 4.3), 24.5), (7, (11.5, -18, 17), (0, -3.4, 4.4), 24.5)]
    def apply(t): G.rotation_euler = (0, 0, math.radians(58*ez(t, .7, 3.0)-100*ez(t, 3.4, 6.2))); aim(K(KEY, t))
    PTS = lambda t: dict(s=(0, -13.9, .1), h=(1.2, -.6, 12.9))
elif SC == 'night':
    import numpy as np
    s_ = open(HERE+'/pole_real.py').read().replace('__file__', "HERE+'/x'").replace('; bpy.ops.render.render(write_still=True)', '').split('\nfrom bpy_extras')[0]; exec(s_); CAM = sc.camera
    mc = bpy.data.collections['mast']; sp = [o for o in mc.objects if o.name.startswith('sp')]; [mc.objects.unlink(o) for o in sp]; bpy.context.view_layer.update(); LI = []
    for o in [o for o in sc.collection.objects if o.instance_type == 'COLLECTION' and o.instance_collection is mc]:
        for q in sp: l = q.data.copy(); n = bpy.data.objects.new('sq', l); n.matrix_world = o.matrix_basis@q.matrix_basis; n.visible_camera = False; sc.collection.objects.link(n); LI.append((l, o.location.y, l.energy))
    ph = next(m for m in bpy.data.materials if m.name.startswith('phosphor')); t_ = ph.node_tree; oi = t_.nodes.new('ShaderNodeObjectInfo'); sx = t_.nodes.new('ShaderNodeSeparateXYZ'); mr = t_.nodes.new('ShaderNodeMapRange'); t_.links.new(oi.outputs['Location'], sx.inputs[0]); t_.links.new(sx.outputs[1], mr.inputs[0]); mr.inputs[3].default_value = 26; mr.inputs[4].default_value = 0; t_.links.new(mr.outputs[0], t_.nodes['Principled BSDF'].inputs['Emission Strength'])
    KEY = [(0, (6.5, -13, 3.0), (-1.5, 26, 9.0), 26), (4, (7.6, -4, 6.5), (-2, 40, 7.5), 26), (8, (9.5, 14, 17), (-3, 75, 5), 26), (12, (8, 34, 34), (-8, 130, 4), 26)]
    def apply(t):
        w_ = -40+760*(ez(t, 1.6, 7.5)*.75+.25*max(0, min(1, (t-1.6)/5.9))); mr.inputs[1].default_value = w_; mr.inputs[2].default_value = w_+14; [setattr(l, 'energy', e*min(1, max(0, (w_+14-y)/14))) for l, y, e in LI]; v = K(KEY, t); CAM.location = v[:3]; CAM.rotation_euler = (Vector(v[3:6])-Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); CAM.data.lens = v[6]
        g = ez(t, 0, 7); sc.view_settings.exposure = 2.1-.35*g; bg.inputs[1].default_value = .34-.14*g
sc.render.engine = 'CYCLES'; c = sc.cycles; c.samples = int(SPP_); c.use_denoising = True; c.denoising_quality = 'FAST'; c.max_bounces = 6; c.transparent_max_bounces = 20; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.caustics_reflective = c.caustics_refractive = False; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = RX, RY
if SC != 'night': sc.view_settings.view_transform = 'Standard'
from bpy_extras.object_utils import world_to_camera_view as wc
import time
SHIFT = {'tower': lambda t: -.12*ez(t, 5, 7)-.12*ez(t, 12, 14), 'turn': lambda t: -.26, 'panel': lambda t: -.2, 'battery': lambda t: -.2+.1*ez(t, 2.4, 4.4), 'lamp': lambda t: -.17*(1-ez(t, 7.6, 9.4))}.get(SC, lambda t: 0)   # сдвиг кадра вправо: слева место под заголовок
for f in range(int(A), min(int(B_), T_[SC]*FPS), int(ST)):
    o = f'{DIR}/{SC}_{f:04d}'
    if os.path.exists(o+'.json'): continue
    t0 = time.time(); apply(f/FPS); sc.camera.data.shift_x = SHIFT(f/FPS); bpy.context.view_layer.update(); sc.render.filepath = o+'.png'; bpy.ops.render.render(write_still=True); json.dump({k: [round(q, 5) for q in wc(sc, sc.camera, Vector(p))] for k, p in PTS(f/FPS).items()}, open(o+'.json', 'w')); print('кадр', SC, f, round(time.time()-t0, 1), flush=True)
