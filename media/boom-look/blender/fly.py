"""Пролёт одной камерой: макет целиком -> ущелье -> вдоль опор. Одна сцена в метрах.
BOOM=fly.npz python fly.py OUTDIR 0-215 540x960 14   (24 кадра/с; список кадров: a-b или a-b:шаг)"""
import sys
from look import *
FPS, DUR = 24, 9.0; SC, ST = os.environ.get('SCENE', 'real'), float(os.environ.get('START', 760)); EX = float(os.environ.get('EX', 1.35)); Z0 = 1100.
ss = lambda x: (lambda q: q*q*q*(q*(6*q-15)+10))(min(max(x, 0), 1))
def curve_(pts, m):
    cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_resolution = 3; s = cu.splines.new('POLY'); s.points.add(len(pts)-1); s.points.foreach_set('co', np.c_[pts, np.ones(len(pts))].ravel()); cu.materials.append(m)
    o = bpy.data.objects.new('c', cu); bpy.context.collection.objects.link(o); return o
def barrier(r, o0, o1, z0, z1):
    t = np.gradient(r[:, :2], axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.stack([t[:, 1], -t[:, 0]], 1); k = len(r); return mesh('bar', np.vstack([np.c_[r[:, :2]+n*o0, r[:, 2]+z0], np.c_[r[:, :2]+n*o1, r[:, 2]+z1]]).tolist(), [(i, k+i, k+i+1, i+1) for i in range(k-1)], [M.w])
def build():
    sc = setup(sun=2.5, world=.52); x, y, Z = D['x'].copy(), D['y'].copy(), D['Z']; z = (Z-Z0)*EX
    fx, fy, tx, ty = D[SC+'_frame']; lx, ly = D[SC+'_x'], D[SC+'_y']; lz = (D[SC+'_Z']+float(D[SC+'_z0'])-Z0)*EX; r = D[SC+'_road'].copy(); v = D[SC+'_river'].copy()
    for a in (r, v): a[:, 2] = (a[:, 2]+float(D[SC+'_z0'])-Z0)*EX
    G = lambda a, b: (fx+a*ty+b*tx, fy-a*tx+b*ty)          # местные -> общие (x вправо от дороги, y вдоль)
    def bil(X, Y):
        i = np.clip((X-x[0])/60, 0, len(x)-1.001); j = np.clip((Y-y[0])/60, 0, len(y)-1.001); a, b = i.astype(int), j.astype(int); s, t = i-a, j-b
        return (z[b, a]*(1-s)+z[b, a+1]*s)*(1-t)+(z[b+1, a]*(1-s)+z[b+1, a+1]*s)*t
    # местный кусок плавно сходится с общим рельефом у краёв; под ним общий рельеф опущен
    X, Y = np.meshgrid(lx, ly); e = np.minimum(np.minimum(X-lx[0], lx[-1]-X), np.minimum(Y-ly[0], ly[-1]-Y)); w = np.clip(e/160, 0, 1); w = w*w*(3-2*w); lz = lz*w+(bil(*G(X, Y))+3)*(1-w)
    GX, GY = np.meshgrid(x, y); dx, dy = GX-fx, GY-fy; a, b = dx*ty-dy*tx, dx*tx+dy*ty; ins = (a > lx[0]+70) & (a < lx[-1]-70) & (b > ly[0]+70) & (b < ly[-1]-70); lake = (Z < 1609.5) & (GX > D['rx'][-1]-3000)
    f = lake.astype(float); g = np.exp(-np.arange(-9, 10)**2/18.); g /= g.sum()
    for ax in (0, 1): f = np.apply_along_axis(lambda q: np.convolve(np.pad(q, 9, 'edge'), g, 'valid'), ax, f)
    lv = (1609.5-Z0)*EX; q = np.clip(f/.15, 0, 1); z2 = z*(1-q)+(lv+(.5-f)*120)*q; z2 = np.where(ins, z2-260, z2); zb = -1300.
    M.rel = relief('big', '#f3f1ec', '#bdb8ae', 135, 28, .5); M.big_amp = [n for n in M.rel.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY'][-1].inputs[1]; slab(x, y, z2, zb, M.rel, M.side); floor(zb, 600000, 4000, 35)
    xl = D['rx'][-1]-3000; mesh('lake', [(xl, y[0], lv), (x[-1], y[0], lv), (x[-1], y[-1], lv), (xl, y[-1], lv)], [(0, 1, 2, 3)], [M.water])
    near_rel = relief('near', '#f3f1ec', '#b3aea4', 20, 1.1, 0.); M.near_amp = [n for n in near_rel.node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY'][-1].inputs[1]
    [setattr(n.inputs[1], 'default_value', .24) for n in near_rel.node_tree.nodes if n.type == 'MATH' and n.operation == 'GREATER_THAN']
    old = set(bpy.data.objects)
    H, W = lz.shape; i = np.arange(H*W).reshape(H, W); mesh('near', np.stack([X, Y, lz], -1).reshape(-1, 3).tolist(), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4).tolist(), [near_rel])
    rr = r[(r[:, 1] > ly[0]+60) & (r[:, 1] < ly[-1]-60)]; ribbon(rr, -10.6, 10.6, .15, M.road); 
    if SC == 'real':   # узкий бетонный разделитель и железная дорога
        for h0, h1, z0_, z1_ in ((-.32, -.12, .1, .85), (.12, .32, .85, .1)): barrier(rr, h0, h1, z0_, z1_)
        barrier(rr, -.12, .12, .85, .85); q = D['real_rail'].copy(); q[:, 2] = (q[:, 2]+float(D['real_z0'])-Z0)*EX; q = q[(q[:, 1] > ly[0]+60) & (q[:, 1] < ly[-1]-60)]
        M.ball = mat('ballast', '#c9c4ba', .95); M.sl = mat('sleeper', '#8a7f72', .9); M.st = mat('steel', '#5b5f66', .4); ribbon(q, -2.3, 2.3, .35, M.ball); [ribbon(q, a-.07, a+.07, .75, M.st) for a in (-.76, .76)]
        t = np.gradient(q[:, :2], axis=0); L_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q[:, :2], axis=0), axis=1))]; V, F = [], []
        for a in np.arange(ST-200, min(ST+1500, L_[-1]), 1.6):
            p = np.array([np.interp(a, L_, q[:, i]) for i in range(3)]); u = np.array([np.interp(a, L_, t[:, i]) for i in (0, 1)]); u /= np.hypot(*u); n = np.array([u[1], -u[0]]); k = len(V); V += [(*(p[:2]+n*i*1.35+u*j*.22), p[2]+.55) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F.append((k, k+1, k+2, k+3))
        mesh('sl', V, F, [M.sl])
    else: ribbon(rr, -1, 1, .42, M.mark)
    [ribbon(rr, o-.12, o+.12, .2, M.mark) for o in (-10.1, 10.1)]; ribbon(v[(v[:, 1] > ly[0]+90) & (v[:, 1] < ly[-1]-90)], *((-12, 12) if SC == 'in' else (-D['real_half'][(v[:, 1] > ly[0]+90) & (v[:, 1] < ly[-1]-90)][:, None]-2, D['real_half'][(v[:, 1] > ly[0]+90) & (v[:, 1] < ly[-1]-90)][:, None]+2)), 0, M.water)
    at, _, L = path(rr); near_fn(rr)
    def gz(a, b): i = int(np.clip((a-lx[0])/8, 0, W-1)); j = int(np.clip((b-ly[0])/8, 0, H-1)); return lz[j, i]
    dashes(lambda d, o: ((lambda p, a: (p+Vector((0, 0, .1)), a))(*at(d, o))), ST-100, ST+1100); bushes(v, gz, 700, 42, 2600, lo=16)
    c = join(lambda: pole(True, 1.5), 'pole'); poles = [(d, inst(c, *at(d))) for d in range(-300, 2700, 25)]
    q, w2 = join(car, 'car'), join(lambda: car(M.d), 'car2'); cars = []
    for d, o, k, vv in ((60, 5.5, q, 24), (118, 3, w2, 22), (190, 8, q, 25), (330, 5, q, 23), (300, -5.5, q, -24), (470, -8, w2, -23), (640, -4, q, -25), (820, -7, q, -24)): cars.append((d, o, vv, inst(k, (0, 0, 0))))
    root = bpy.data.objects.new('root', None); bpy.context.collection.objects.link(root); root.location = (fx, fy, 0); root.rotation_euler = (0, 0, math.atan2(-tx, ty))
    for o in bpy.data.objects:
        if o not in old and o is not root and o.name in sc.objects and o.parent is None: o.parent = root
    # линия трассы и река целиком: толщина падает вместе с высотой камеры
    T = lambda p: np.array([*G(p[0], p[1]), p[2]])
    rx, ry = D['rx'], D['ry']; hz = np.convolve(np.pad((D['rz']-Z0)*EX, 6, 'edge'), np.ones(13)/13, 'valid'); pts = [np.array([p, q_, max(h, float(bil(np.array(p), np.array(q_))))]) for p, q_, h in zip(rx, ry, hz)]
    loc = np.array([T(p) for p in rr[::4]]); s = lambda p: np.hypot(np.array(pts)[:, 0]-p[0], np.array(pts)[:, 1]-p[1]).argmin(); i0, i1 = s(loc[0]), s(loc[-1]); step = 1 if i0 < i1 else -1; loc = loc[::step]; i0, i1 = sorted((i0, i1)); line = np.array(pts[:i0:6]+list(loc)+pts[i1+1::6]); line[:, 2] += .6
    M.line_ob = curve_(line, M.a); rv = D['river']; k9 = np.ones(9)/9; rv = np.stack([np.convolve(np.pad(rv[:, i], 4, 'edge'), k9, 'valid') for i in (0, 1)], 1)[::3]; M.riv_ob = curve_(np.c_[rv, bil(rv[:, 0], rv[:, 1])], M.water)
    camera(sc, (0, 0, 1), (0, 1, 0), 43); cam = sc.camera; cam.data.clip_start = 1; cam.data.clip_end = 900000; fog(1, 2); fogs = [n for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes if n.type == 'MAP_RANGE']
    sun = bpy.data.objects['sun']; hz_ = lambda P: float(bil(np.array(P[0]), np.array(P[1])))
    # ---- движение
    O_t = np.array([2600., 5500., 0]); O_p = np.array([-17000., -72000., 84000.]); od = O_p-O_t; O_d = np.linalg.norm(od); O_h = math.atan2(-od[0], -od[1]); O_e = math.asin(od[2]/O_d)
    def pose(t):
        sg = ST-60+44*max(0, t-2.2)-0*t; cp = np.array(at(sg, -19)[0])+[0, 0, 31]; tp = np.array(at(sg+290, -2)[0])+[0, 0, 38]; cp, tp = T(cp), T(tp); g = cp-tp; gd = np.linalg.norm(g); gh = math.atan2(-g[0], -g[1]); ge = math.asin(g[2]/gd)
        u = ss((t-.9)/4.6); d = math.exp(math.log(O_d)*(1-u)+math.log(gd)*u); k = (d-gd)/(O_d-gd); uh = ss((t-.9)/3.7); dh = (gh-O_h+math.pi) % (2*math.pi)-math.pi; h = O_h+dh*uh-.05*(1-uh)*(1-t/2) ; el = O_e+(ge-O_e)*ss((t-1.9)/3.6)
        tgt = tp+(O_t-tp)*k; p = tgt+d*np.array([-math.sin(h)*math.cos(el), -math.cos(h)*math.cos(el), math.sin(el)]); return p, tgt, u, d
    def apply(fr):
        t = fr/FPS; sc.frame_set(fr); p, tg, u, d = pose(t); cam.data.lens = 43+(32-43)*u
        for n in fogs: n.inputs[1].default_value = math.exp(math.log(95000)*(1-u)+math.log(500)*u); n.inputs[2].default_value = math.exp(math.log(260000)*(1-u)+math.log(3600)*u)
        q = d/O_d; M.line_ob.data.bevel_depth = max(.13, 100*q); M.line_ob.location.z = 90*q; M.riv_ob.data.bevel_depth = max(.05, 55*q); M.riv_ob.location.z = 20*q-6*u; M.big_amp.default_value = .5*(1-ss((u-.08)/.35)); M.near_amp.default_value = .55*ss((u-.6)/.3)
        sun.rotation_euler = (math.radians(52), 0, math.radians(40)+(((math.radians(-48)+math.atan2(-tx, ty)-math.radians(40)+math.pi) % (2*math.pi))-math.pi)*ss((t-.9)/4.2))
        for dd, o in poles: o.scale = (1, 1, 1) if False else (lambda a: (a**.5, a**.5, a))(max(1e-3, (lambda y_: 1-(1-y_)**3*(math.cos(y_*7)))(min(1, max(0, (t-4.7-max(0, dd-ST-40)/420)/.55)))))
        for dd, off, vv, o in cars: a, b = at(ST+dd+vv*(t-4), off); o.location = a; o.rotation_euler = (0, 0, b+(math.pi if off < 0 else 0))
        return p, d
    e = None   # ключи камеры нужны для смаза
    for fr in range(-1, int(FPS*DUR)+1):
        p, tg, u, d = pose(fr/FPS); q = Vector(tg-p).to_track_quat('-Z', 'Y'); e = q.to_euler('XYZ', e) if e else q.to_euler(); cam.location = p; cam.rotation_euler = e; cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_euler', frame=fr)
    return sc, apply, pose, lambda P: hz_(P)
if __name__ == '__main__':
    out, rng, res, spp = sys.argv[-4:]; os.makedirs(out, exist_ok=True); sc, apply, pose, gnd = build(); cy = sc.cycles
    if rng == 'check':
        for f in range(0, int(FPS*DUR), 6): p, tg, u, d = pose(f/FPS); print(f, 'дальность %.0f, над рельефом %.0f м' % (d, p[2]-gnd(p)))
        sys.exit()
    a, _, st = rng.partition(':'); a, b = map(int, a.split('-')); W, H = map(int, res.split('x')); sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = int(spp); cy.use_denoising = True; cy.max_bounces = 4; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = float(os.environ.get('SHUTTER', .6)); sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.15; sc.render.resolution_x, sc.render.resolution_y = W, H
    for f in range(a, b+1, int(st or 1)):
        if os.path.exists(f'{out}/{f:04d}.png'): continue
        apply(f); cy.seed = f; sc.render.filepath = f'{out}/{f:04d}.png'; bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
