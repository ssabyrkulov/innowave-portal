"""Новые кадры раскадровки по SCRIPT-v4: BOOM=fly.npz LAMP=lamp.blend KG=kg.json python board4.py PREPDIR LAND.png OUTDIR 1,2 1280x720 SPP"""
import json
import board as Bd
from board import *
night = dict(sun=.16, world=.34, sun_rot=(50, 0, -60), sun_col=(.6, .75, 1)); NB = '#12161e'; H_ = {}; STAGE = (0, .09)   # H_: объекты, которые потом двигает anim4.py
def studio(cell=1, **k): sc = setup(**{**dict(sun=2.5, world=.68, sun_rot=(42, 0, -36)), **k}); floor(0, 900, cell, .008*cell**.5); return sc
def clear(name, col, a, emit=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = lin(col); e.inputs[1].default_value = emit; q = t.nodes.new('ShaderNodeBsdfTransparent'); x = t.nodes.new('ShaderNodeMixShader'); x.inputs[0].default_value = a; o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(q.outputs[0], x.inputs[1]); t.links.new(e.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o.inputs[0]); m.cycles.emission_sampling = 'NONE'; return m
def arrow(a, b, r, m):
    a, b = Vector(a), Vector(b); d = (b-a).normalized(); L = (b-a).length; h = min(r*7, L*.5); q = tube([a, b-d*h*.9], r, m); bpy.ops.mesh.primitive_cone_add(radius1=r*2.8, depth=h, location=b-d*h/2, rotation=d.to_track_quat('Z', 'Y').to_euler()); put(bpy.context.object, m); return [o for o in (q or bpy.context.collection.objects[-2], bpy.context.object)]
def pole_h(h, on=True):   # та же опора другой высоты: верх сдвинут, ствол достроен
    def mk(): lathe([(0, 0), (.5, 0), (.45, .28), (.2, .3), (.1625, .34), (.07, h+.4), (0, h+.4)], (0, 0, 0), M.w); arms(h, 1.6); [lamp(sg*1.42, h-.7, sg, on) for sg in (-1, 1)]; solar(h+.72); [box((s*.47, -.02, h+.58), (.56, .3, .1), M.d, .01, (.314, 0, 0)) for s in (-1, 1)]
    return join(mk, f'p{h}')
def spot(pos, tgt, en=2600, size=140, col=(1, .7, .33)): L = bpy.data.lights.new('s', 'SPOT'); L.energy = en; L.spot_size = math.radians(size); L.spot_blend = .7; L.color = col; L.shadow_soft_size = .15; o = bpy.data.objects.new('s', L); o.location = pos; o.rotation_euler = (Vector(tgt)-Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); return o
def flat_road(x0, x1, hw=8.5, md=1.5):
    q = np.c_[np.linspace(x0, x1, 60), np.zeros(60), np.zeros(60)]; ribbon(q, -hw, hw, .03, M.road); [ribbon(q, o-.08, o+.08, .05, M.mark) for o in (-hw+.4, hw-.4)]
    if md: ribbon(q, -md, md, .12, M.mark)
    for x in np.arange(x0, x1, 9):
        for o in ((-(hw+md)/2, (hw+md)/2) if md else (0,)): box((x+1.5, o, .05), (3, .16, .02), M.mark, 0)
def gate():   # ворота на Иссык-Куль: от ущелья к озеру
    sc, lab = whole(False, (40, 150), ex=1.); p = M.pts; camera(sc, tuple(p[0]+np.array([-9, 9, 15])), tuple(p[-1]+np.array([-17, 1, 0])), 40); return sc, {'k101': lab['k101'], 'k172': lab['k172']}
def exploded(): sc, lab = f5(); camera(sc, (3.4, -12.4, 6.4), (0, 0, 3.35), 72); return sc, {**lab, 'ctrl': (0, -.1, 2.6)}
def head():
    sc = setup(sun=1.6, world=.7, sun_rot=(38, 0, -40)); floor(-1.2, 60, .5, .005)
    with bpy.data.libraries.load(os.environ['LAMP']) as (a, b): b.objects = [n for n in a.objects if n not in ('cam', 'cyc', 'key', 'strip_l', 'strip_r', 'top', 'under', 'arm')]
    for o in b.objects: sc.collection.objects.link(o)
    r = bpy.data.objects['lamp']; r.rotation_euler = (math.radians(-62), 0, math.radians(-14)); r.location = (-.55, 0, 0)
    for m in bpy.data.materials:
        if m.name == 'phosphor': n = m.node_tree.nodes['Principled BSDF']; n.inputs['Emission Color'].default_value = lin('#ffc350'); n.inputs['Emission Strength'].default_value = 14
    camera(sc, (.1, -2.6, .55), (0, 0, .02), 125); bpy.context.view_layer.update(); W = lambda p: tuple(r.matrix_world@Vector(p)); return sc, {'led': W((.874, .02, -.01)), 'rad': W((.5, .16, .05)), 'sens': W((.16, 0, -.01))}
def centre():
    return pt(131, view=lambda P, wd: (P(-4, -7.5)+[0, 0, 8.2], P(130, 1)+[0, 0, 6], 40))
def tight():
    G = {}
    def v(P, wd):
        for q in range(0, 1200, 25):   # усиленный участок ограждения вокруг опоры
            for u, w in ((-1.5, .34), (-.75, .5), (0, .58), (.75, .5), (1.5, .34)): H_.setdefault('blk', []).append((q, box(tuple(P(q, 0)+np.array([0, 0, .62])+P(q+u, 0)-P(q, 0)), (w*2, .9, 1.1), M.l, .05, (0, 0, T.REG['A'](q)))))
        a = wd(0)[0]; G.update(l=tuple(P(9, -a-4)+[0, 0, 2.5]), r=tuple(P(14, a+14)+[0, 0, 0]), c=tuple(P(0, 0)+[0, 0, 1.2]), m0=tuple(P(-4, -wd(0)[1])+[0, 0, .9]), m1=tuple(P(-4, wd(0)[1])+[0, 0, .9])); return P(-11.5, -2.1)+[0, 0, 4.6], P(22, 2.2)+[0, 0, 2.4], 29
    sc, _ = T.build(L_(131), view=v, traffic=[(16, 1, None), (62, -.5, None), (40, -1, None)]); return sc, G
def stagger():
    G = {}
    def v(P, wd): G.update({f'p{i}': tuple(P(q, s*(wd(q)[0]+1.2))+[0, 0, 12.4]) for i, (q, s) in enumerate(((25, 1), (50, -1), (75, 1)))}); return P(-22, -9)+[0, 0, 30], P(62, 1.5), 40
    sc, _ = T.build(L_(171), mode='zigzag', sky='dusk', lamps=30, view=v, traffic=[(40, 1, None), (72, -1, None), (120, 1, None)]); return sc, G
def rocks():
    G = {}
    def v(P, wd):
        A = T.REG['A']; c = join(lambda: pole(True, 1.), 'pk'); rnd = random.Random(4)
        for q in [6, 42]+list(range(67, 900, 25)): 
            i_ = inst(c, tuple(P(q, 0)+[0, 0, .25]), A(q)); H_.setdefault('pk', []).append((q, i_, []))
            if q < 260:
                for g in (-1.9, 1.9): z = P(q, g); H_['pk'][-1][2].append((g, spot(tuple(z+[0, 0, 11]), tuple(z), 4200, 158)))
        dep = bpy.context.evaluated_depsgraph_get(); m = mat('rock', '#a08c78', .95)
        for i in range(170):   # осыпь со склона
            u = rnd.random()**.7; o = -wd(24)[0]-u*46; p = P(24+rnd.gauss(0, 3+4*(1-u)), o+rnd.random()*3); hit, loc, *_ = bpy.context.scene.ray_cast(dep, Vector((p[0], p[1], 400)), Vector((0, 0, -1)))
            if hit: s = rnd.uniform(.35, 1.5)*(1.2-.5*u); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=s, location=loc+Vector((0, 0, s*.3)), rotation=(rnd.random()*3, rnd.random()*3, 0)); bpy.context.object.scale = (1, rnd.uniform(.6, 1), rnd.uniform(.5, .9)); put(bpy.context.object, m); H_.setdefault('rock', []).append((bpy.context.object, u, tuple(loc)))
        q = np.array([P(x, 0) for x in np.linspace(16, 32, 20)]); H_['zone'] = ribbon(q, -wd(24)[0], -wd(24)[1], .24, clear('zone', '#d9553b', .55)); G.update(a=tuple(P(6, 0)+[0, 0, .9]), b=tuple(P(42, 0)+[0, 0, .9]), r=tuple(P(24, -wd(24)[0]-9)+[0, 0, 7])); return P(-24, 9)+[0, 0, 19], P(44, -5)+[0, 0, 1], 34
    sc, _ = T.build(L_(131), mode='none', sky='dusk', view=v, traffic=[(62, .5, None), (120, -1, None)]); return sc, G
def heights():
    sc = studio(5); G = {}; lay = clear('pool', '#f5ac00', .42)
    for i, (h, x) in enumerate(((8, -25), (12, 0), (15, 29))):
        i_ = inst(pole_h(h), (x, 0, 0)); R_ = h*.95; bpy.ops.mesh.primitive_circle_add(vertices=96, radius=R_, fill_type='NGON', location=(x, 0, .03+i*.004)); put(bpy.context.object, lay); pl = bpy.context.object
        k = h*h/144; H_.setdefault('h', []).append((h, i_, pl, arrow((x-2.2-3.6*k, 0, h+.9), (x-1.4, 0, h+.9), .09+.05*k, M.red))); inst(join(car, f'c{i}'), (x+4.2, -1, 0), .15); G[f't{h}'] = (x, 0, h+3.2); G[f'b{h}'] = (x, -R_, 0)
    camera(sc, (-6, -96, 17), (2.0, 0, 6.2), 84); return sc, G
def rays():
    sc = setup(NB, **night); floor(-.02, 900, 5, .02, '#1d222b', '#2a303a'); flat_road(-120, 120); c = pole_h(12); r = clear('ray', '#ffb932', .5, 1.1); f = clear('fan', '#ffb932', .1, 1.)
    for x in range(-100, 101, 25):
        inst(c, (x, 0, .1), math.pi/2)
        for g in (-1.9, 1.9): H_.setdefault('sp', []).append((x, spot((x, g, 11.1), (x, g*2.2, 0), 2600, 140)))
    for x in (-25, 0, 25):
        k = 13 if x == 0 else 7
        for u in np.linspace(-12.5, 12.5, k): tube([(x, -1.95, 11.2), (x+u, -5, .06)], .03 if x == 0 else .018, r); H_.setdefault('ray', []).append((x, u, bpy.context.scene.collection.all_objects[-1]))
        H_.setdefault('fan', []).append((x, None)); H_['fan'][-1] = (x, mesh('fan', [(x, -1.95, 11.2), (x-12.5, -5, .06), (x+12.5, -5, .06)], [(0, 1, 2)], [f]))
    q = join(car, 'car'); inst(q, (14, -3.4, .05), -math.pi/2); inst(q, (-30, 6.6, .05), math.pi/2)
    camera(sc, (-7, -47, 11), (0, 0, 4.6), 54); return sc, {'l': (0, -1.95, 11.3), 'a': (-12.5, -5, .06), 'b': (12.5, -5, .06), 'p0': (0, -9.5, 0), 'p1': (25, -9.5, 0)}
def wind():
    sc = setup(sun=2.5, world=.68, sun_rot=(46, 0, -30)); M.gr = mat('ground', '#cfc6b8', .95); M.cc = mat('beton', '#a9adb1', .9); M.an = mat('anchor', '#d9553b', .5)
    H = 26; box((0, H/2, -2.2), (60, H, 4.4), M.gr, 0); box((0, H/2, .01), (60, H, .06), M.w, 0); box((0, .02, -1.35), (1.6, .3, 2.7), M.cc, .02); box((0, .8, -1.35), (1.6, 1.6, 2.7), M.cc, .02)
    [cyl((x, -.18, -.45), .045, 1.1, M.an) for x in (-.28, .28)]; [cyl((x, -.18, .13), .09, .08, M.an) for x in (-.28, .28)]
    H_['wp'] = inst(pole_h(12), (0, .1, .03), 0); b = clear('wind', '#4f9db8', .8, .9); rnd = random.Random(2)
    for i in range(26):
        z = rnd.uniform(5, 15.5); y = rnd.uniform(-1.4, 1.6); near_ = max(0, 1-abs(z-12.4)/1.6); L = []
        for x in np.linspace(-45, 45, 140): d = math.exp(-((x-.6)/2.2)**2); L.append((x, y-(1.3*d*near_ if y < .2 else -1.3*d*near_), z+(1 if z > 12.7 else -1)*1.3*near_*d+.12*math.sin(x*.8+i)))
        tube(L, .022, b); H_.setdefault('wind', []).append(bpy.context.scene.collection.all_objects[-1])
    H_['ar'] = arrow((-6.4, -.6, 12.9), (-1.3, -.6, 12.9), .13, M.red)+arrow((.75, -.5, 9.6), (.75, -.5, .9), .06, M.red); camera(sc, (-5, -40, 9.5), (0, 0, 5.4), 72); fog(60, 150); return sc, {'wind': (-6.4, -.6, 13.2), 'base': (.8, -.2, -1.5), 'anc': (-.28, -.2, -.6), 'st': (.12, 0, 6.2)}
def rivals():
    sc = studio(2); G = {}
    inst(join(lambda: (lathe([(0, 0), (.3, 0), (.13, .1), (.07, 11.6), (0, 11.6)], (0, 0, 0), M.g), tube([(0, 0, 11.3), (.5, 0, 11.7), (2, 0, 11.8)], .05, M.g), lamp(1.7, 11.75, 1, True), tube([*[(x, .3, 9.6-.9*(1-((x+15)/15)**2)) for x in np.linspace(-30, 0, 24)]], .035, M.d), tube([*[(x, 0, 9.3-.9*(1-((x+15)/15)**2)) for x in np.linspace(-30, 0, 24)]], .035, M.d), box((-4.4, 0, 1.3), (2.6, 2.2, 2.6), M.red, .08)), 'net'), (-11, 0, 0)); H_['rv'] = [bpy.context.scene.collection.all_objects[-1]]
    inst(join(lambda: (lathe([(0, 0), (.25, 0), (.1, .1), (.05, 7), (0, 7)], (0, 0, 0), M.g), box((.55, 0, 7.05), (1.3, .5, .09), M.d, .02), box((.55, 0, 7.12), (1.2, .46, .02), M.pv, 0), box((.7, 0, 6.99), (.6, .3, .02), M.aglow, 0)), 'small'), (-1.2, 0, 0)); H_['rv'].append(bpy.context.scene.collection.all_objects[-1])
    H_['rv'].append(inst(pole_h(12), (10.5, 0, 0))); [inst(join(car, f'c{x}'), (x, -2.2, 0), .4) for x in (-7.6, 1.8, 14)]
    for n, x in (('a', -11), ('b', -1.2), ('c', 10.5)): G[n] = (x, -3.5, 0)
    camera(sc, (0, -62, 11), (-.2, 0, 2.2), 98); return sc, G
def stage():
    sc, lab = Bd.over(True, STAGE); p = M.pts; camera(sc, (-13, -66, 60), (3.0, 3.4, 0), 82); n = len(p)
    return sc, {'s1': p[int(.045*n)].tolist(), 's2': p[int(.13*n)].tolist(), 's3': p[int(.22*n)].tolist(), 'k172': lab['k172']}
def cabin():   # вид из машины
    def v(P, wd):
        H_['old'] = set(bpy.data.objects); a = T.REG['A'](0); W_ = lambda x, y, z: tuple(P(y, 0)[k]+(P(y, 5.2)-P(y, 0))[k]*(5.2+x)/5.2 for k in (0, 1))+(P(0, 5.2)[2]+z,); m = mat('dash', '#0b0d11', .6)
        box(W_(0, .95, .88), (2.4, .7, .34), m, .1, (-.25, 0, a)); q = [W_(-.36+.2*math.cos(t), .52+.05*math.sin(t), 1.0+.2*math.sin(t)) for t in np.linspace(0, 2*math.pi, 40)]; tube(q, .018, m); tube([W_(-.56, .52, 1.0), W_(-.16, .52, 1.0)], .016, m)
        for s in (-1, 1): tube([W_(s*.98, .9, .95), W_(s*.72, .35, 1.75)], .05, m)
        box(W_(0, .42, 1.74), (1.7, .5, .06), m, .02, (0, 0, a)); box(W_(.05, .62, 1.6), (.3, .03, .08), m, .02, (0, 0, a)); H_['cab'] = [o for o in bpy.data.objects if o not in H_['old']]; return np.array(W_(-.1, -.35, 1.34)), P(90, 4.4)+[0, 0, 3.6], 32
    sc, _ = T.build(L_(161), sky='night', view=v, lamps=70, traffic=[(60, .5, None), (75, -1, None), (150, -.5, None)]); return sc, {}
def country():
    sc = setup(NB, sun=.5, world=.3, sun_rot=(45, 0, 40), sun_col=(.6, .75, 1)); floor(-.4, 400, 4, .03, '#12161e', '#1c222c'); J = json.load(open(os.environ['KG'])); k = math.cos(math.radians(41.4)); f = lambda p: ((p[0]-74.8)*k*2.2, (p[1]-41.3)*2.2)
    cu = bpy.data.curves.new('kg', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .18; s = cu.splines.new('POLY'); P = [f(p) for p in J['kg']]; s.points.add(len(P)-1); [setattr(s.points[i], 'co', (*p, 0, 1)) for i, p in enumerate(P)]; s.use_cyclic_u = True; o = bpy.data.objects.new('kg', cu); bpy.context.collection.objects.link(o); cu.materials.append(mat('land', '#7b8494', .8)); tube([(*p, .19) for p in P]+[(*P[0], .19)], .012, mat('edge', '#8b95a6', .7))
    R_ = [f(p) for p in J['road']][::12]; tube([(*p, .24) for p in R_], .038, M.aglow); H_['line'] = bpy.context.scene.collection.all_objects[-1]
    for p in R_[::4]: L = bpy.data.lights.new('p', 'POINT'); L.energy = 1.6; L.color = (1, .66, .24); L.shadow_soft_size = .05; q = bpy.data.objects.new('p', L); q.location = (*p, .42); bpy.context.collection.objects.link(q); H_.setdefault('pl', []).append(q)
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1, fill_type='NGON', location=(*f((77.25, 42.43)), .19)); w = bpy.context.object; w.scale = (.86*2.2*k, .22*2.2, 1); w.rotation_euler = (0, 0, .14); put(w, mat('ik', '#31506a', .2))
    m = mat('town', '#ffdc9a', .5, 1.2); C_ = {'Бишкек': (74.59, 42.87), 'Ош': (72.8, 40.53), 'Каракол': (78.39, 42.49)}; [ball((*f(c), .22), .05, m) for c in C_.values()]
    camera(sc, (-1.4, -17, 19), (-.2, .2, 0), 76); return sc, {**{n: (*f(c), .25) for n, c in C_.items()}, 'boom': (*R_[len(R_)//2], .3), 'ik': (*f((77.3, 42.4)), .2)}
F4 = {1: gate, 2: exploded, 3: head, 4: centre, 5: tight, 6: stagger, 7: rocks, 8: heights, 9: rays, 10: wind, 11: rivals, 12: stage, 13: cabin, 14: country}
if __name__ == '__main__':
    run(F4)
