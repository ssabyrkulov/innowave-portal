"""Движение новых сцен длинной версии (SCRIPT-v4): BOOM= LAMP= KG= python anim4.py PREPDIR LAND.png TIME.json OUT SEG WxH SPP FPS A/N
Сцены, которых здесь нет, берутся из черновика v1 (anim.py). Рядом с кадром пишется SEGnnnn.json: места подписей."""
import sys
ARGV = sys.argv[-9:]
import anim as An
from anim import *
import board4 as B4
H_ = B4.H_; REG = T.REG; OUT, SEG, RES, SPP, FPS, PART = ARGV[3:]; FPS = int(FPS)
DUR = dict(gate=12.5, head=15.5, tight=18.5, stagger=12, rocks=13.5, heights=14.5, rays=25.5, dec=18.5, wind=18.5, rivals=15.5, stage=12, cabin=8, country=6.5, final=9.5)
def cam(sc, K): return lambda t: (lambda v: look_at(sc, v[:3], v[3:6], v[6]))(spline(K, t))
def flyP(sc, K): return lambda t: fly(sc, K, t)
curve = lambda o, a, b: (setattr(o.data, 'bevel_factor_start', min(max(a, 0), .999)), setattr(o.data, 'bevel_factor_end', min(max(b, .001), 1)))
def show(L, on): [setattr(o, 'hide_render', not on) for o in L]
def gate():
    sc, G = B4.gate(); p = M.pts; M.day_ob.data.bevel_factor_mapping_end = 'SPLINE'; c = cam(sc, [(0, p[0]+[-11, 11, 17], p[-1]+[-17, 1, 0], 40), (7, p[0]+[-5, 5, 10], p[-1]+[-14, 1, 0], 40), (12.5, p[0]+[6, 1, 8], p[-1]+[-8, 1, 0], 42)]); return sc, lambda t: (c(t), curve(M.day_ob, 0, ss(t/8))), G
def head():   # с надписи Blue Carbon -> переворот -> модули загораются -> снова надпись (слова о гарантии)
    sc, G = B4.head(); r = bpy.data.objects['lamp']; n = bpy.data.materials['phosphor'].node_tree.nodes['Principled BSDF']; bpy.context.view_layer.update(); L = Vector((.735, .03, -.012)); R = math.radians
    for p, e, z in (((-1.6, -1.2, 1.5), 22, .5), ((1.5, -.4, 1.7), 17, .35), ((.2, -2.2, -.6), 12, 1.2)): l = bpy.data.lights.new('ar', 'AREA'); l.energy = e; l.size = z; o = bpy.data.objects.new('ar', l); o.location = p; o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False; sc.collection.objects.link(o)
    K = [(0, 90, 0, .235, .1, 0, -.98, 1.0, 235), (1.7, 84, 2, .27, .09, .0, -1.2, 1.15, 165), (4.0, -16, -62, .56, .03, .2, -2.95, .62, 150), (11.3, 14, -58, .56, .03, 0, -2.6, .5, 150), (13.3, 84, 2, .27, .09, .04, -1.2, 1.15, 175), (15.5, 90, 0, .238, .1, 0, -.98, 1.0, 225)]
    def f(t):
        i = max(k for k in range(len(K)-1) if K[k][0] <= max(t, 0)); a, b = K[i], K[i+1]; u = (t-a[0])/(b[0]-a[0]); u = ss(u) if i in (1, 3) else min(max(u, 0), 1); v = [lp(x, y, u) for x, y in zip(a[1:], b[1:])]
        r.rotation_euler = (R(v[1]), 0, R(v[0])); r.location = -(r.rotation_euler.to_matrix()@Vector((v[2], 0, v[3]))); n.inputs['Emission Strength'].default_value = 3.2*pr(t, 3.4, 4.6); look_at(sc, (v[4], v[5], v[6]), (0, 0, 0), v[7]); bpy.context.view_layer.update(); G['led'] = tuple(r.matrix_world@L)
    return sc, f, G
def tight():
    sc, G = B4.tight(); c = flyP(sc, [(0, -34, -2.5, 17, 60, 1, 0, 32), (6.5, -15, -2.3, 6.5, 24, 2, 2, 29), (18.5, -10.5, -2.4, 4.2, 22, 2.4, 2.4, 29)])
    def f(t): An.cars(t*.9, 14); c(t); [grow(o, (t-8.2-max(v, 0)/260)/.8) for v, _, o in REG['mid']]; [setattr(o, 'hide_render', t < 7.4+q/260) for q, o in H_['blk']]
    return sc, f, G
def stagger():
    sc, G = B4.stagger(); c = flyP(sc, [(0, -30, -9, 32, 60, 1.5, 0, 40), (12, 8, -7, 25, 95, 1.5, 0, 40)])
    def f(t): An.cars(t, 12); c(t); [grow(o, (t-2.2-max(v, 0)/38)/.6) for v, _, o in REG['zig']]; [setattr(o.data, 'energy', 2600*pr(t, 2.7+max(v, 0)/38, 2.9+max(v, 0)/38)) for v, o in REG['lamps']]
    return sc, f, G
def rocks():
    sc, G = B4.rocks(); P, A, wd = REG['P'], REG['A'], REG['wd']; dep = bpy.context.evaluated_depsgraph_get(); rel = bpy.data.objects['rel'].evaluated_get(dep); R_ = []; rnd = random.Random(7); c = flyP(sc, [(0, -34, 9, 24, 44, -5, 1, 34), (13.5, -20, 8.5, 17, 44, -5, 1, 34)])
    hz = lambda x, y: (lambda h: h[1].z if h[0] else None)(rel.ray_cast(Vector((x, y, 900)), Vector((0, 0, -1))))
    for o, u, loc in H_['rock']:
        q = P(24, -wd(24)[0]-2); d = Vector((loc[0]-q[0], loc[1]-q[1])); d = d/d.length if d.length > 1 else Vector((-1, 0)); W_ = []
        for s in np.linspace(70, 0, 15): x, y = loc[0]+d.x*s, loc[1]+d.y*s; W_.append((x, y, (hz(x, y) or loc[2])+.4))
        R_.append((o, np.array(W_), rnd.uniform(0, 1.6)+1.2*u, tuple(o.rotation_euler)))
    pk = next(k for k in H_['pk'] if k[0] == 42)
    def f(t):
        An.cars(t, 0); c(t); H_['zone'].hide_render = t < 4.2
        for o, W_, d, r in R_: x = min(max((t-.6-d)/2.6, 0), 1)**1.6*14; i = min(int(x), 13); o.location = W_[i]+(W_[i+1]-W_[i])*(x-i); o.rotation_euler = (r[0]+(14-x)*.9, r[1], r[2]); o.hide_render = t < .6+d
        v = lp(24, 42, pr(t, 6, 8)); q = P(v, 0); pk[1].location = q+[0, 0, .25]; pk[1].rotation_euler = (0, 0, A(v)); [setattr(o, 'location', P(v, g)+[0, 0, 11]) for g, o in pk[2]]; [setattr(o.data, 'energy', 4200*pr(t, 7.8, 8.4)) for _, o in pk[2]]
    return sc, f, G
def heights():
    sc, G = B4.heights(); at = {8: 1.6, 15: 5.4, 12: 9.4}; G['t0'] = at; Z = lambda H: 36*96/H; c = cam(sc, [(0, (-24, -96, 13), (-18, 0, 4.2), Z(15.5)), (4.6, (-20, -96, 13), (-18, 0, 4.2), Z(14.5)), (6.2, (12, -96, 15), (23, 0, 6.6), Z(25)), (8.6, (16, -96, 15), (23, 0, 6.6), Z(24)), (10.4, (0, -96, 17), (4.2, 0, 5.4), Z(35)), (14.5, (6, -96, 18), (4.2, 0, 5.4), Z(34.5))])
    def f(t):
        c(t)
        for h, i, pl, ar in H_['h']: u = t-at[h]; grow(i, u/.8); s = pr(u, .7, 1.7); pl.scale = (max(s, .001),)*3; pl.hide_render = s < .01; show(ar, u > 1.8)
    return sc, f, {k: v for k, v in G.items() if k != 't0'}
def rays():
    sc, G = B4.rays(); c = cam(sc, [(0, (-5, -15, 11.5), (0, -1.5, 10.6), 48), (3.5, (-4, -24, 10), (0, 0, 7.5), 50), (9, (-7, -47, 11), (0, 0, 4.6), 54), (25.5, (6, -47, 10), (0, 0, 4.6), 54)])
    def f(t):
        c(t); on = lambda x: 1.2 if x == 0 else 8.8
        for x, o in H_['sp']: o.data.energy = 2600*pr(t, on(x), on(x)+.6)
        for x, u, o in H_['ray']: s = pr(t, on(x)+.3+abs(u)*.12, on(x)+1.+abs(u)*.12); o.hide_render = bool(s < .01); curve(o, 0, float(s))
        for x, o in H_['fan']: o.hide_render = t < on(x)+2.6
    return sc, f, G
def dec():
    An.TM[8] = [0, DUR['dec'], .3]; An.XF = 0; sc, f = An.E(); return sc, f, {}
def wind():
    sc, G = B4.wind(); c = cam(sc, [(0, (-6, -22, 13), (0, 0, 11.6), 66), (5, (-5, -24, 12), (0, 0, 11), 66), (10, (-5, -40, 9.5), (0, 0, 5.4), 72), (18.5, (3, -40, 8), (0, 0, 5.0), 74)]); [setattr(o.data, a, 'SPLINE') for o in H_['wind'] for a in ('bevel_factor_mapping_start', 'bevel_factor_mapping_end')]
    def f(t):
        c(t); H_['wp'].rotation_euler = (0, .006+.007*math.sin(t*5), 0); show(H_['ar'][:2], t > 2.5); show(H_['ar'][2:], t > 8.5)
        for i, o in enumerate(H_['wind']): s = (t*.42+i*.381) % 1.35-.35; curve(o, s, s+.35); o.hide_render = s > .97 or s < -.34
    return sc, f, G
def rivals():
    sc, G = B4.rivals(); c = cam(sc, [(0, (-16, -62, 9), (-11, 0, 4.0), 108), (3.6, (-12, -62, 9.5), (-10, 0, 3.8), 106), (6, (-3, -62, 10.5), (0, 0, 3.0), 88), (15.5, (5, -62, 12), (0, 0, 3.0), 88)]); return sc, lambda t: (c(t), [grow(o, (t-a)/.8) for o, a in zip(H_['rv'], (-2, 4.8, 9.2))]), G
def stage():
    B4.STAGE = (0, 1); sc, G = B4.stage(); L = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'POINT']; n = len(L); C_ = M.lit_ob; C_.data.bevel_factor_mapping_end = 'SPLINE'; c = cam(sc, [(0, (-19, -40, 42), (-6, 9, 0), 82), (5, (-13, -66, 60), (3, 3.4, 0), 82), (12, (-7, -66, 58), (3, 3.4, 0), 82)])
    def f(t):
        c(t); u = .09*pr(t, 1.2, 1.7)+sum((1-.09)/8*pr(t, 5+k*.75, 5.35+k*.75) for k in range(8)); C_.hide_render = u < .002; curve(C_, 0, u); [setattr(o, 'hide_render', i/n > u) for i, o in enumerate(L)]
    return sc, f, G
def cabin():
    sc, G = B4.cabin(); warm(1.5); bpy.context.view_layer.update(); P, A = REG['P'], REG['A']; C_ = H_['cab']+[sc.camera]; W0 = [o.matrix_world.copy() for o in C_]; from mathutils import Matrix as Mx; o0 = Vector(P(0, 5.2)); a0 = A(0)
    def f(t):
        An.cars(t, 21); v = 21*t; X = Mx.Translation(Vector(P(v, 5.2)))@Mx.Rotation(A(v)-a0, 4, 'Z')@Mx.Translation(-o0)
        for o, w in zip(C_, W0): o.matrix_world = X@w
    return sc, f, G
def country():
    sc, G = B4.country(); L = H_['pl']; n = len(L); H_['line'].data.bevel_factor_mapping_end = 'SPLINE'; b = Vector(G['boom']); c = cam(sc, [(0, b+Vector((-.6, -4.5, 5)), b, 76), (6.5, (-1.4, -17, 19), (-.2, .2, 0), 76)])
    def f(t): c(t); u = pr(t, .5, 2.4); curve(H_['line'], 1-u, 1); H_['line'].hide_render = bool(u < .01); [setattr(o, 'hide_render', i/n < 1-u) for i, o in enumerate(L)]
    H_['line'].data.bevel_factor_mapping_start = 'SPLINE'; return sc, f, G
def warm(k): [(setattr(o.data, 'energy', o.data.energy*k), setattr(o.data, 'color', (1, .58, .2))) for _, o in REG['lamps']]
def final():   # последний кадр: пролёт над горящей дорогой в ущелье
    sc, _ = T.build(B4.L_(131), sky='dusk', lamps=100, traffic=[(60, 1, None), (150, -1, None), (230, .5, None), (340, -.5, None)]); warm(2.3)
    c = flyP(sc, [(0, -44, 5.5, 13, 70, 1.5, 4, 36), (4.5, -40, 7, 24, 100, 2, 2, 37), (9.5, -34, 9, 38, 170, 3, 0, 38)]); return sc, lambda t: (An.cars(t, 18), c(t)), {}
if __name__ == '__main__':
    import time; sc, f, G = globals()[SEG](); W, H = map(int, RES.split('x')); cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = int(SPP); cy.use_denoising = True; cy.max_bounces = 3; cy.transparent_max_bounces = 10; sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.15; sc.render.resolution_x, sc.render.resolution_y = W, H; os.makedirs(OUT, exist_ok=True); N = int(DUR[SEG]*FPS); ids = list(range(N)); test = PART.startswith('at')
    if test: ids = [round((N-1)*float(q)) for q in PART[2:].split(',')]
    else: p, n = map(int, PART.split('/')); ids = ids[p*N//n:(p+1)*N//n]
    from bpy_extras.object_utils import world_to_camera_view as wv; t_ = time.time()
    for k, i in enumerate(ids):
        o = f'{OUT}/{SEG}{k}' if test else f'{OUT}/{SEG}{i:04d}'
        if os.path.exists(o+'.png') and not test: continue
        f(i/FPS); bpy.context.view_layer.update(); json.dump({n: [round(v, 4) for v in wv(sc, sc.camera, Vector(p))[:2]] for n, p in G.items()}, open(o+'.json', 'w')); sc.render.filepath = o+'.png'; bpy.ops.render.render(write_still=True)
    print('ok', SEG, len(ids), 'кадров', round((time.time()-t_)/max(1, len(ids)), 2), 'с/кадр', flush=True)
