"""Ключевые кадры блока «Наш продукт» в белой студии: LAMP=lamp2.blend python product.py OUT.png КАДР [spp] [ШхВ]; кадры: build layers plug xray swap
Внутри батареи 4 элемента (на наклейке 4S, 48/174/171 мм), их место в корпусе показано схематично. Порядок замены блока завод ещё не подтвердил."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); exec(open(HERE+'/kit_real.py').read().split('\nTI = math.radians')[0]); q = open(HERE+'/pole_real.py').read()
RX, RY = map(int, (sys.argv[4] if len(sys.argv) > 4 else '960x540').split('x')); NIGHT = False; SV = 'v1'; ZINC = mat('zinc', '#b9bec2', .34, .7); CONC = WH; exec('def pole('+q.split('\ndef pole(')[1].split('\ndef pack(')[0])   # детали опоры из pole_real.py
def emi(m, c, e): b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = lin(c); b.inputs['Emission Strength'].default_value = e; return m
AMB = emi(mat('amb', '#f08c12', .4), '#ff9310', .85); GOLD = mat('gold', '#e2b04a', .2, 1.)
def ghost(n, c, al, rough=.08): m = mat(n, c, rough); m.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = al; return m
PT = {}
def look(cam, tgt, lens, fstop=0, focus=None):
    cd = bpy.data.cameras.new('c'); cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 24; cd.lens = lens; cd.clip_start = .005; o = bpy.data.objects.new('c', cd); o.location = cam; o.rotation_euler = (Vector(tgt)-Vector(cam)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); sc.camera = o
    if fstop: cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = (Vector(focus or tgt)-Vector(cam)).length
def lights(c, k, e=1.):
    for p, w, z in (((-1.6, -1.8, 2.2), 70, 1.3), ((2.2, .4, 1.5), 34, 1.), ((.3, 2.2, 1.2), 30, .8), ((0, -1.4, -1.6), 12, 1.5)):
        l = bpy.data.lights.new('a', 'AREA'); l.energy = w*k*k*e; l.size = z*k; o = bpy.data.objects.new('a', l); o.location = Vector(c)+Vector(p)*k; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o)
def floor(z, s, step):
    box((0, 0, z-.01*s), (60*s, 60*s, .02*s), mat('floor', '#e9e6df', .8)); g = mat('grid', '#d3cfc6', .8); [(box((i*step, 0, z+.0004*s), (.004*s, 60*s, .0004*s), g), box((0, i*step, z+.0004*s), (60*s, .004*s, .0004*s), g)) for i in range(-25, 26)]
if V == 'build':
    pole(); head1(27); bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.type != 'EMPTY' or o.instance_type == 'COLLECTION' or not o.parent: 
            if o.type == 'EMPTY' and not o.parent and abs(o.rotation_euler[0]-math.radians(27)) < 1e-3: T = o; o.location += Vector((0, -.3, .45))
            continue
        if abs(o.location.z+.078) < 1e-4: o.location.z += .62
        elif abs(o.location.z) < 1e-4 and abs(abs(o.location.x)-.4225) < 1e-4: o.location.z += 1.25
    bpy.context.view_layer.update(); W_ = lambda n: next(o for o in bpy.data.objects if n(o)).matrix_world.translation
    pn = [o.matrix_world.translation.copy() for o in bpy.data.objects if o.type == 'EMPTY' and abs(o.location.z-1.25) < 1e-4]; bt = [o.matrix_world.translation.copy() for o in bpy.data.objects if o.type == 'EMPTY' and abs(o.location.z-.542) < 1e-4]
    mx = lambda P: max(P, key=lambda v: v.x); PT = {'panel': mx(pn)+Vector((.3, 0, .3)), 'bat': mx(bt)+Vector((.1, 0, -.3)), 'fac': (XK+.6, -.55, 12.95), 'beam': (XK, 0, 12.15), 'lamp': (2.2, 0, 11.25)}
    lights((0, 0, 12), 3.2, 1.35); look((5.6, 4.3, 11.6), (-.35, -.6, 12.85), 27)
elif V == 'layers':
    R = empty(None, (0, 0, .95), (math.radians(52), 0, math.radians(0))); p = empty(R); panel(p); GL = ghost('gl', '#dff0f4', .28, .03)
    for o in list(bpy.data.objects):
        if o.parent is p: o.location.z += {'frame': -.52, 'cells': 0, 'bus': 0}.get(o.name.split('.')[0], -.27)
    box((0, 0, .27), (W-.03, 1.182, .004), GL, p); [box((x, y, .27), (a, b, .0055), ghost('ge', '#bfe0e6', .8), p) for x, y, a, b in ((0, .591, W-.03, .004), (0, -.591, W-.03, .004), (.3975, 0, .004, 1.182), (-.3975, 0, .004, 1.182))]
    bpy.context.view_layer.update(); PT = {k: R.matrix_world@Vector((.4, y, z)) for k, y, z in (('glass', .35, .27), ('cells', .2, .01), ('back', .1, -.26), ('frame', -.05, -.52))}
    floor(0, 1, .5); lights((0, 0, .9), 1.5, .5); look((2.35, -1.6, 1.6), (-.36, .0, .93), 34)
elif V == 'plug':
    def turn(P, m, x0, sg, v=64):
        mesh('t', [(x0+sg*x, r*math.cos(2*math.pi*i/v), r*math.sin(2*math.pi*i/v)) for x, r in P for i in range(v)], [(i+a*v, (i+1) % v+a*v, (i+1) % v+(a+1)*v, i+(a+1)*v) for a in range(len(P)-1) for i in range(v)], m); o = sc.collection.objects[-1]; [setattr(f, 'use_smooth', True) for f in o.data.polygons]; b = o.modifiers.new('b', 'BEVEL'); b.width = .0004; b.segments = 2; b.limit_method = 'ANGLE'; b.angle_limit = .6
    BL = mat('blue', '#1c4fc4', .32); YE = mat('yell', '#f2b21c', .35); CB = mat('cab', '#1b1c1f', .5); gap = .011
    ribs = [(x, r) for i in range(7) for x, r in ((.026+i*.0032, .0098), (.0274+i*.0032, .0098), (.0276+i*.0032, .0088), (.029+i*.0032, .0088))]
    turn([(0, 0), (0, .0070), (.004, .0070), (.004, .0112), (.0235, .0112), (.0245, .0098)]+ribs+[(.0500, .0082), (.066, .0056), (.068, 0)], BL, gap, 1); turn([(-.0055, .0035), (-.0055, .0062), (.0045, .0064)], YE, gap, 1); turn([(-.0053, 0), (-.0053, .0060)], mat('in', '#c98a12', .5), gap, 1)
    turn([(.012, 0), (.012, .0074), (0, .0074), (0, .0118), (.0225, .0118), (.0235, .0098)]+[(x-.002, r) for x, r in ribs]+[(.0480, .0082), (.064, .0056), (.066, 0)], BL, -gap, -1); turn([(.0002, .0064), (.0002, .0074), (.011, .0074)], YE, -gap, -1)
    for a in range(4): y, z = .0032*math.cos(a*math.pi/2+.78), .0032*math.sin(a*math.pi/2+.78); tube([(gap-.0052, y, z), (gap-.0125, y, z)], .0008, GOLD)
    tube([(gap+.066, 0, 0), (gap+.10, 0, .001), (gap+.15, .01, .003), (gap+.24, .05, -.002)], .0052, CB); tube([(-gap-.064, 0, 0), (-gap-.10, 0, .001), (-gap-.15, -.012, .004), (-gap-.24, -.05, 0)], .0052, CB)
    [tube([(gap+x, .0, .0006), (gap+x+.0045, 0, .0006)], .0056, AMB) for x in (.078, .088, .098)]
    l = bpy.data.lights.new('gl', 'POINT'); l.energy = .012; l.color = (1, .7, .3); l.shadow_soft_size = .004; o = bpy.data.objects.new('gl', l); o.location = (0, -.004, .003); sc.collection.objects.link(o)
    floor(-.030, .03, .04); lights((0, 0, 0), .16, .5); look((-.030, -.155, .072), (.006, 0, .001), 46, 5.6, (0, -.01, 0)); PT = {'pin': (gap-.009, -.002, .003), 'body': (gap+.014, -.0112, 0)}
elif V == 'xray':
    X = ghost('shell', '#dfe6ea', .20, .06); CE = mat('cell2', '#3c4a5e', .3, .3); TOP = mat('celltop', '#cfd6dc', .3, .6); R = empty(None, (0, 0, .5), (math.radians(62), 0, math.radians(-14)))
    for x, t in ((-.225, 'A'), (.225, 'B')):
        p = empty(R, (x, 0, 0), (0, math.pi, 0)); battery(p, t)
        for o in bpy.data.objects:
            if o.parent is p and o.type == 'MESH' and o.data.materials[0] is WH: o.data.materials[0] = X
            if o.parent is p and (o.type == 'FONT' or o.data and getattr(o.data, 'materials', None) and o.data.materials[0] is LAB): o.hide_render = True
        for i in range(4):
            y = (i-1.5)*.192; box((0, y, 0), (.171, .174, .048), CE, p, .006); f = (1, 1, 1, .45)[i] if t == 'B' else 1; box((0, y-.174*(1-f)/2, -.0255), (.150, .150*f, .003), AMB, p, .0008); [tube([(s*.05, y+.0, -.027), (s*.05, y, -.032)], .010, TOP, p) for s in ()]
            if i < 3: [box((s*.055, y+.096, .0), (.03, .05, .012), GOLD, p, .002) for s in ((-1,) if i % 2 else (1,))]
        box((0, .47, 0), (.2, .1, .006), mat('pcb', '#1f6b4a', .4), p, .001); [box((-.07+k*.035, .47, -.006), (.018, .03, .008), BLK, p) for k in range(5)]
    tube([tuple(R.matrix_basis@Vector(v)) for v in ((-.09, .1, .02), (0, .1, .05), (.09, .1, .02))], .006, AMB); bpy.context.view_layer.update(); PT = {'A': R.matrix_world@Vector((-.225, .60, .05)), 'B': R.matrix_world@Vector((.225, .60, .05)), 'cell': R.matrix_world@Vector((.29, -.1, .03)), 'link': R.matrix_world@Vector((0, .1, .05))}
    floor(-.06, 1, .5); lights((0, 0, .5), 1.4, .42); look((.3, -2.2, 1.15), (-.36, 0, .47), 38)
elif V == 'swap':
    pole(); head1(27); B = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.parent and abs(o.location.z+.078) < 1e-4]; bpy.context.view_layer.update(); b = max(B, key=lambda o: o.matrix_world.translation.x if False else -o.matrix_world.translation.x); a0 = b.matrix_world.translation.copy(); b.location += Vector((-.10, -.35, -.75)); bpy.context.view_layer.update(); PT = {'from': a0, 'to': b.matrix_world.translation.copy()}
    lights((0, 1, 12), 2.4, 1.0); look((1.2, 3.8, 11.5), (-.1, 0, 12.5), 27)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#e4e2dd'); w.node_tree.nodes['Background'].inputs[1].default_value = .62
if V in ('build', 'swap'):   # фон студии без пола
    t = w.node_tree; b1 = t.nodes['Background']; b2 = t.nodes.new('ShaderNodeBackground'); b2.inputs[0].default_value = lin('#dfdcd5'); lp = t.nodes.new('ShaderNodeLightPath'); mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); t.links.new(b1.outputs[0], mx.inputs[1]); t.links.new(b2.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_WORLD').inputs[0])
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 24; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1; sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x, sc.render.resolution_y = RX, RY; sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
from bpy_extras.object_utils import world_to_camera_view as wc
json.dump({k: [round(x, 4) for x in wc(sc, sc.camera, Vector(p))] for k, p in PT.items()}, open(OUT[:-4]+'.json', 'w')); print('ok', V)
