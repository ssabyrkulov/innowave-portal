"""Черновой ролик по SCRIPT-v3, кусок целиком: BOOM=fly.npz python anim.py PREPDIR LAND.png TIME.json OUT SEG WxH SPP FPS A/N
SEG: A Земля, B ночь, C макет днём, D км 131, E км 141, F опора, G км 161, H км 171, I озеро и финал. A/N: доля кадров для параллельного счёта."""
import sys, json
PP, LAND, TJ, OUT, SEG, RES, SPP, FPS, PART = sys.argv[-9:]; sys.argv = ['x', PP, LAND, OUT, '1', RES, SPP]
from look import *
import points as T, board as Bd
TM = {int(k): v for k, v in json.load(open(TJ)).items()}; FPS = int(FPS); XF = .3; t0 = lambda k: TM[k][0]; t1 = lambda k: TM[k][1]
ss = lambda x: (lambda q: q*q*(3-2*q))(min(max(x, 0.), 1.)); pr = lambda t, a, b: ss((t-a)/(b-a)); lp = lambda a, b, u: a+(b-a)*u
RANGE = dict(A=(1, 1), B=(2, 2), C=(3, 4), D=(5, 7), E=(8, 8), F=(9, 9), G=(10, 10), H=(11, 11), I=(12, 15)); DIVE = 1.5
def span(s): a, b = t0(RANGE[s][0]), t1(RANGE[s][1]); return (a+DIVE if s == 'D' else a)-XF, (b+DIVE if s == 'C' else b)+(XF if s != 'I' else 0)
def spline(K, t):
    """плавный путь через ключи (t, значения)"""
    X = np.array([k[0] for k in K], float); V = np.array([np.concatenate([np.atleast_1d(np.array(v, float)) for v in k[1:]]) for k in K]); t = min(max(t, X[0]), X[-1]); i = min(int(np.searchsorted(X, t, 'right'))-1, len(X)-2)
    m = lambda j: (V[min(j+1, len(X)-1)]-V[max(j-1, 0)])/(X[min(j+1, len(X)-1)]-X[max(j-1, 0)]); h = X[i+1]-X[i]; u = (t-X[i])/h
    return (2*u**3-3*u*u+1)*V[i]+(u**3-2*u*u+u)*h*m(i)+(-2*u**3+3*u*u)*V[i+1]+(u**3-u*u)*h*m(i+1)
def look_at(sc, c, g, lens): o = sc.camera; o.location = c; o.rotation_euler = (Vector(g)-Vector(c)).to_track_quat('-Z', 'Y').to_euler(); o.data.lens = lens
def fly(sc, K, t): v = spline(K, t); P = T.REG['P']; look_at(sc, P(v[0], v[1])+[0, 0, v[2]], P(v[3], v[4])+[0, 0, v[5]], v[6])
def sky(sc, a, b, u):
    D_ = dict(bg=BG, sun_col=(1, .97, .92)); A, B = {**D_, **T.SKY[a]}, {**D_, **T.SKY[b]}; mix = lambda x, y: tuple(np.array(x)*(1-u)+np.array(y)*u); L = bpy.data.objects['sun']; L.data.energy = lp(A['sun'], B['sun'], u); L.data.color = mix(A['sun_col'], B['sun_col']); L.rotation_euler = [math.radians(v) for v in mix(A['sun_rot'], B['sun_rot'])]
    c = mix(lin(A['bg']), lin(B['bg']))
    for n in sc.world.node_tree.nodes:
        if n.type == 'BACKGROUND': n.inputs[0].default_value = c
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = lp(A['world'], B['world'], u)
    for m in bpy.data.materials:
        for n in m.node_tree.nodes if m.use_nodes else ():
            if n.type == 'EMISSION': n.inputs[0].default_value = c
def grow(o, x): x = min(max(x, 0), 1); o.hide_render = x <= .001; e = 1-(1-x)**3*math.cos(x*6); o.scale = (min(1, e+.15),)*2+(max(e, .001),)
def cars(t, sp=22):
    P, A, wd = (T.REG[k] for k in ('P', 'A', 'wd'))
    for v, lane, o in T.REG['cars']:
        w = v+math.copysign(sp*(1.08 if abs(lane) < 1 else 1), lane)*t; a, b = wd(w); y = math.copysign(b+(a-b)*(.75 if abs(lane) == 1 else .27) if b > .3 else a*.48, lane); o.location = P(w, y)+[0, 0, .12]; o.rotation_euler = (0, 0, A(w)+(math.pi if lane < 0 else 0))
def A():
    sc, _ = Bd.earth(); R = math.radians; v = lambda lo, la, r=1.: np.array((r*math.cos(la)*math.cos(lo), r*math.cos(la)*math.sin(lo), r*math.sin(la))); s = bpy.data.objects['sun']; a, b = span('A'); dot = [o for o in sc.objects if o.name.startswith('Sphere')]; [setattr(o, 'visible_shadow', False) for o in dot]
    def f(t):
        u = (t-a)/(b-a); s.rotation_euler = Vector(v(R(lp(75, -26, ss(u))), R(14))).to_track_quat('Z', 'Y').to_euler(); z = ss((u-.35)/.65); c = v(R(lp(28, 74, ss(u*1.05))), R(lp(20, 40, ss(u))), lp(4.1, 1.75, z)); look_at(sc, c, v(R(75.9), R(42.6))*.97*z, 62)
        for o in dot: o.scale = (lp(1, .45, z)*(1+.25*math.sin(t*7)),)*3
    return sc, f
def B():
    sc, _ = T.build(Bd.L_(131), mode='none', sky='night', traffic=[(0, 1, None)]); a, b = span('B')
    def f(t): d = t-a; cars(d, 20); fly(sc, [(a, -48, 0, 22, 90, 2, 0, 40), (b, 12, 1, 11, 150, 3, 0, 44)], t)
    return sc, f
def over(night): sc, lab = whole(night, ex=1.); return sc
def C():
    sc = over(False); p = M.pts; L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; bx = []; a, b = span('C'); s4 = t0(4); tube(p.tolist(), .045, M.g)
    for d in np.linspace(.6, L[-1]-.6, 36): q = [np.interp(d, L, p[:, i]) for i in range(3)]; bx.append(box((q[0], q[1], q[2]+.35), (.62, .62, .72), M.red, .04))
    M.day_ob.data.bevel_factor_mapping_end = 'SPLINE'; k = np.array([np.interp(30.2, L, p[:, i]) for i in range(3)]); q = np.array([np.interp(31.6, L, p[:, i]) for i in range(3)])-k; q /= np.linalg.norm(q); e = t0(5)
    def f(t):
        sky(sc, 'night', 'day', pr(t, a, a+1.7)); M.day_ob.data.bevel_factor_end = max(.001, ss((t-a-.9)/2.9))
        for i, o in enumerate(bx): x = min(max((t-s4-1.1-i*.055)/.3, 0), 1)*(1-ss((t-e+.15-i*.006)/.4)); o.scale = (max(x*(1+.5*math.sin(math.pi*x)), .001),)*3; o.hide_render = x < .01
        v = spline([(a, -19, -58, 66, 2, 1, 0, 66), (s4, -11, -64, 60, 3, 1.2, 0, 70), (e, -2, -62, 52, 3, 1.5, 0, 70)], t); g = pr(t, e-.1, b+.35)
        if g > 0: c1 = k-q*3.2+[0, 0, 2.6]; r0 = v[:3]-v[3:6]; r1 = c1-k; n = np.exp(lp(np.log(np.linalg.norm(r0)), np.log(np.linalg.norm(r1)), g)); dr = lp(r0/np.linalg.norm(r0), r1/np.linalg.norm(r1), g); tg = lp(v[3:6], k, ss(g*1.8)); v = np.r_[tg+dr/np.linalg.norm(dr)*n, tg, lp(70, 44, g)]
        look_at(sc, v[:3], v[3:6], v[6])
    return sc, f
def D_():
    sc, _ = T.build(Bd.L_(131), mode='anim'); a, b = span('D'); G = T.REG; P, wd = G['P'], G['wd']; first = next(o for v, s, o in G['edge'] if v == 25 and s == 1); rise = t0(5)+2.6; s6, v6, s7, v7 = t0(6), TM[6][2], t0(7), TM[7][2]
    red_l, red_r, mg = v6+1.7, v6+2.7, v7+.1
    def f(t):
        cars(t-a)
        for v, s, o in G['edge']: x = (t-rise)/.7 if o is first else (t-v6-.2-max(v, 0)/420)/.6; grow(o, 0 if t > (red_l if s < 0 else red_r)+max(v, 0)/900 else x)
        for v, s, o in G['red']: bad = t > (red_l if s < 0 else red_r)+max(v, 0)/900; m = ss((t-mg-max(v, 0)/500)/.8); o.hide_render = not bad or m >= .98; o.location = P(v, s*(wd(v)[0]+1.2)*(1-m))
        for v, _, o in G['mid']: grow(o, (t-mg-.62-max(v, 0)/500)/.5)
        fly(sc, [(a, -640, -30, 430, 420, 0, 0, 40), (a+1.5, -210, -14, 105, 330, 2, 0, 42), (rise+.2, -34, 1, 17, 170, 4, 7, 41), (s6+.6, -50, -7, 24, 240, 5, 3, 44), (s7, -26, -8, 22, 250, 5, 2, 44), (mg+2.2, -4, -7, 8.5, 120, 2, 6, 42), (b, 58, -6.5, 7.5, 200, 2, 6.5, 42)], t)
    return sc, f
def E():
    sc, _ = T.build(Bd.L_(141), lamps=22, sky='dusk', traffic=True); a, b = span('E'); L = T.REG['lamps']; on = a+(b-a)*.5
    def f(t):
        u = pr(t, a+.3, a+2.6); w = pr(t, a+2.6, b); sky(sc, 'day', 'dusk', u) if w <= 0 else sky(sc, 'dusk', 'night', w*.75); cars(t-a, 14)
        for v, o in L: o.data.energy = 2600*pr(t, on+max(v, 0)/600, on+.15+max(v, 0)/600)
        M.aglow.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = lp(.15, 1.12, pr(t, on, on+.3))
        fly(sc, [(a, -120, -10, 34, 160, 6, 4, 42), (a+2.4, -22, 7, 19, 40, 0, 8, 38), (b, -8.6, 5, 13.7, 5, -.5, 10.9, 37)], t)
    return sc, f
def Fz():
    sc, _ = f5(); bpy.context.view_layer.update(); a, b = span('F'); pan, bat, tie = [], [], []
    for o in sc.objects:
        if o.type not in ('MESH', 'CURVE'): continue
        z = np.array([(o.matrix_world@Vector(c))[:] for c in o.bound_box]); zc, h, r = z[:, 2].mean(), np.ptp(z[:, 2]), np.ptp(z[:, 0])
        if r > 50: continue
        if h > .6 and r < .05: tie.append(o)
        elif zc > 4.1: pan.append((o, o.location.z))
        elif 3.15 < zc < 3.6 and r < .8: bat.append((o, o.location.z))
    chg = [ball((0, 0, 0), .045, M.aglow) for _ in range(12)]; camera(sc, (0, -12, 5), (0, 0, 3), 60)
    def f(t):
        u = ss((t-a-.7)/1.2)*(1-ss((t-b+1.3)/1.0))
        for o, z in pan: o.location.z = z-1.72*(1-u)
        for o, z in bat: o.location.z = z-.72*(1-u)
        for o in tie: o.hide_render = u < .97
        for i, o in enumerate(chg):
            q = (t*.55+i/12) % 1; s = -1 if i % 2 else 1; o.hide_render = u < .97
            if q < .4: o.location = (s*.5, 0, lp(4.45, 3.45, q/.4))
            elif q < .55: o.location = (0, 0, lp(3.2, 2.35, (q-.4)/.15))
            else: k = (q-.55)/.45; o.location = (s*lp(.1, 1.7, k), -.05, lp(1.6, 2.36, min(1, k*1.5)))
        h = lp(-.32, .42, (t-a)/(b-a)); z = lp(3.0, 3.35, u); look_at(sc, (12.6*math.sin(h), -12.6*math.cos(h), 6.2), (0, 0, z), lp(92, 84, u))
    return sc, f
def Gg():
    sc, _ = T.build(Bd.L_(161), sky='night', lamps=66, traffic=[(34, .5, None), (92, 1, None), (190, -1, None), (330, -.5, None), (420, -1, None), (170, .5, None)]); a, b = span('G'); P = T.REG['P']
    def f(t): v = 25*(t-a); cars(t-a, 25); u = pr(t, a, a+1.4); z = pr(t, b-1.5, b+.3); look_at(sc, P(v-6, 5.2)+[0, 0, lp(9, 2.5, u)+10*z], P(v+120, 2.6)+[0, 0, 7.5-6*z], 34)
    return sc, f
def Hh():
    T.SKY['night'] = {**T.SKY['night'], 'world': .5}; sc, _ = T.build(Bd.L_(171), mode='zigzag', sky='night', lamps=44, traffic=[(40, 1, None), (190, -1, None), (150, 1, None), (330, -1, None)]); a, b = span('H'); off = b-XF-.55
    def f(t):
        cars(t-a, 14)
        for v, s, o in T.REG['zig']: grow(o, (t-a-.9-max(v, 0)/260)/.6)
        for v, o in T.REG['lamps']: o.data.energy = 3300*pr(t, a+1.4+max(v, 0)/260, a+1.55+max(v, 0)/260)*(t < off+(500-max(v, 0))/1100)
        fly(sc, [(a, -80, -5, 20, 90, 0, 0, 40), (a+(b-a)*.55, -30, -5, 17, 160, 2, 0, 42), (b, 20, -4, 32, 420, 70, 0, 42)], t)
    return sc, f
def I():
    sc = over(True); L = [o for o in sc.objects if o.type == 'LIGHT' and o.data.type == 'POINT']; n = len(L); e = np.array(M.pts[-1]); C_ = M.lit_ob.data; C_.bevel_factor_mapping_start = C_.bevel_factor_mapping_end = 'SPLINE'; go = TM[13][0]+.25; dur = t1(13)-go+.5; E0 = [o.data.energy for o in L]
    def f(t):
        u = 1-ss((t-go)/dur) if t > go else 1.; M.lit_ob.hide_render = u >= .999; C_.bevel_factor_start = max(0, min(.999, u)); C_.bevel_factor_end = 1
        for i, o in enumerate(L): o.data.energy = E0[i]*min(1, max(0, (i/n-u)*25)); o.hide_render = i/n < u
        a, s13, s14, z = t0(12)-XF, t0(13), t0(14), t1(15); v = spline([(a, e+[7.5, -5, 3.6], e+[-8, 3.4, .2], 48), (s13+.3, e+[8.6, -6.4, 5.4], e+[-13, 3.6, 0], 50), (s14, (4, -40, 34), (6, 1, 0), 56), (s14+3.2, (-10, -63, 58), (3.2, 2.5, 0), 64), (z, (-17, -68, 56), (3.2, 3.6, 0), 68)], t); look_at(sc, v[:3], v[3:6], v[6])
    return sc, f
if __name__ == '__main__':
    sc, f = dict(A=A, B=B, C=C, D=D_, E=E, F=Fz, G=Gg, H=Hh, I=I)[SEG](); a, b = span(SEG); W, H = map(int, RES.split('x')); cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = int(SPP); cy.use_denoising = True; cy.max_bounces = 3; sc.render.use_persistent_data = True; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = -.15; sc.render.resolution_x, sc.render.resolution_y = W, H; os.makedirs(OUT, exist_ok=True); i0, i1 = max(0, math.ceil(a*FPS)), int(b*FPS); ids = list(range(i0, i1+1)); test = PART.startswith('at')
    if test: ids = [i0+round((i1-i0)*float(q)) for q in PART[2:].split(',')]
    else: p, n = map(int, PART.split('/')); ids = ids[p*len(ids)//n:(p+1)*len(ids)//n]
    import time; t_ = time.time()
    for k, i in enumerate(ids):
        o = f'{OUT}/{SEG}{k}.png' if test else f'{OUT}/{SEG}{i:04d}.png'
        if os.path.exists(o) and not test: continue
        f(i/FPS); sc.render.filepath = o; bpy.ops.render.render(write_still=True)
    print('ok', SEG, len(ids), 'кадров', round((time.time()-t_)/max(1, len(ids)), 2), 'с/кадр', flush=True)
