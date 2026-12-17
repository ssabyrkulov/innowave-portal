"""Считает, где на экране стоят опоры освещения в кадре Earth Studio, и когда каждая загорается.
Выход: poles-<shot>.json для Remotion — на каждый кадр список [x, y, радиус, яркость, x_основания, y_основания].
Камера берётся из той же функции позы, по которой собран .esp (make_shots.py)."""
import json, math, sys
import make_shots as M
SHOT = sys.argv[1] if len(sys.argv) > 1 else 'shot3-km166'
W, H = 1920, 1080
import os
GES = f"ges-{SHOT}.json"  # экспорт 3D Tracking Data (JSON) из Earth Studio: точная камера на каждый кадр
GES = json.load(open(GES))["cameraFrames"] if os.path.exists(GES) else None
VFOV = GES[0]["fovVertical"] if GES else 20.0
SPACING, SIDE, POLE_H = 25, -2.5, 12    # шаг опор, отступ от оси дороги (0 = по разделительной), высота опоры (м)
ARM, LAMP_H, POOL = 1.5, 11.5, 5.0  # вылет консолей и высота двух светильников, центр светового пятна от оси (м)
INNER, OUTER = 0.8, 10.0            # освещаемая проезжая часть: от разделительной до края, с каждой стороны (м)
PANEL_W, PANEL_H, PANEL_TILT = 2.0, 1.1, 40  # солнечная панель над мачтой, наклон на юг
WAVE_START, WAVE_SPEED = 1.2, 450    # с какой секунды и с какой скоростью (м/с) бежит волна включения
pose = M.SHOTS[SHOT]
s_start = M.km_s({'shot1-km101': 101.4, 'shot2-km136': 135.7, 'shot3-km166': 165.6}[SHOT])

RS = 6371010.0  # Earth Studio считает Землю шаром такого радиуса (проверено по экспорту камеры)
def ecef(lo, la, h):
    lo, la = math.radians(lo), math.radians(la)
    return ((RS+h)*math.cos(la)*math.cos(lo), (RS+h)*math.cos(la)*math.sin(lo), (RS+h)*math.sin(la))
def enu_basis(lo, la):
    lo, la = math.radians(lo), math.radians(la)
    E = (-math.sin(lo), math.cos(lo), 0)
    N = (-math.sin(la)*math.cos(lo), -math.sin(la)*math.sin(lo), math.cos(la))
    U = (math.cos(la)*math.cos(lo), math.cos(la)*math.sin(lo), math.sin(la))
    return E, N, U
dot = lambda p, q: sum(x*y for x, y in zip(p, q))
def road_ground(lo, la, hd):
    """Высота дороги: минимум рельефа поперёк дороги ±40 м (дорога идёт по дну ущелья)."""
    best = 1e9
    for d in (-40, -20, 0, 20, 40):
        p = offset(lo, la, hd+90, d); best = min(best, M.elev(*p))
    return best
def offset(lo, la, hd, d):
    b = math.radians(hd)
    return (lo+math.degrees(d*math.sin(b)/(M.R*math.cos(math.radians(la)))), la+math.degrees(d*math.cos(b)/M.R))

# опоры: от 300 м позади старта до 3 км вперёд от конца кадра
poles = []
s = s_start - 300
while s < s_start + 600 + 3000 and s < M.cum[-1]:
    lo, la = M.at(s); hd = M.bearing(M.at(s-20), M.at(s+20))
    plo, pla = offset(lo, la, hd+90, SIDE); g = road_ground(lo, la, hd)
    lamps = [(*offset(plo, pla, hd+90, k*ARM), g+LAMP_H) for k in (-1, 1)]
    pools = [(*offset(plo, pla, hd+90, k*POOL), g) for k in (-1, 1)]
    # участок дороги, который освещает опора: ±SPACING/2 вдоль, INNER..OUTER поперёк, с обеих сторон
    quads = []
    for k in (-1, 1):
        q = []
        for ds, lat in ((-SPACING/2-2, INNER), (SPACING/2+2, INNER), (SPACING/2+2, OUTER), (-SPACING/2-2, OUTER)):  # +2 м перекрытия, без швов
            clo, cla = M.at(s+ds); h2 = M.bearing(M.at(s+ds-20), M.at(s+ds+20))
            clo, cla = offset(clo, cla, h2+90, SIDE)
            q.append((*offset(clo, cla, h2+90, k*lat), g))
        quads.append(q)
    # панель: центр над мачтой, лицом на юг, северный край выше
    ph = g + POLE_H + 0.6; dn = PANEL_H/2*math.cos(math.radians(PANEL_TILT)); dz = PANEL_H/2*math.sin(math.radians(PANEL_TILT))
    panel = [(*offset(*offset(plo, pla, 90, ex), 0, ny), ph+nz) for ex, ny, nz in
             ((-PANEL_W/2, dn, dz), (PANEL_W/2, dn, dz), (PANEL_W/2, -dn, -dz), (-PANEL_W/2, -dn, -dz))]
    poles.append(dict(s=s, base=(plo, pla, g), top=(plo, pla, g+POLE_H), lamps=lamps, pools=pools, quads=quads, panel=panel,
                      on=WAVE_START+max(0, s-s_start)/WAVE_SPEED))
    s += SPACING

f_px = (H/2)/math.tan(math.radians(VFOV/2))
def rot(ax, a):
    a = math.radians(a); c, s_ = math.cos(a), math.sin(a)
    return {'x': [[1,0,0],[0,c,-s_],[0,s_,c]], 'y': [[c,0,s_],[0,1,0],[-s_,0,c]], 'z': [[c,-s_,0],[s_,c,0],[0,0,1]]}[ax]
def mul(A, B): return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def get_cam(f):
    """Камера кадра f: (позиция ECEF, оси камеры right/down/forward в ECEF, lo, la, alt)."""
    if GES:
        c = GES[min(f, len(GES)-1)]; r = c['rotation']
        Mx = mul(mul(rot('x', r['x']), rot('y', r['y'])), rot('z', r['z']))  # проверено: X вправо, Y вниз, Z вперёд
        axes = [tuple(Mx[i][j] for i in range(3)) for j in range(3)]
        p = c['position']; g = c['coordinate']
        return (p['x'], p['y'], p['z']), axes, g['longitude'], g['latitude'], g['altitude']
    lo, la, al, pan, tilt = pose(f); E, N, U = enu_basis(lo, la); h, t = math.radians(pan), math.radians(tilt)
    comb = lambda a, b, c: tuple(a*e+b*n+c*u for e, n, u in zip(E, N, U))
    fwd = comb(math.sin(h)*math.sin(t), math.cos(h)*math.sin(t), -math.cos(t))
    down = comb(-math.sin(h)*math.cos(t), -math.cos(h)*math.cos(t), -math.sin(t))
    right = comb(math.cos(h), -math.sin(h), 0)
    return ecef(lo, la, al), (right, down, fwd), lo, la, al
def project(cam, pt):
    C, (right, down, fwd) = cam[0], cam[1]
    v = [p-c for p, c in zip(ecef(*pt), C)]; z = dot(v, fwd)
    if z <= 1: return None
    return W/2 + f_px*dot(v, right)/z, H/2 + f_px*dot(v, down)/z, z
def visible(cam, pt):
    lo, la, al = cam[2:5]
    for k in range(1, 24):
        t = k/24; q = (lo+(pt[0]-lo)*t, la+(pt[1]-la)*t)
        if M.elev(*q) > al+(pt[2]-al)*t + 3: return False
    return True

frames, roads = [], []
for f in range(len(GES) if GES else M.DUR+1):
    cam = get_cam(f); tsec = f/M.FPS; out = []
    for p in poles:
        lit = min(1, max(0, (tsec-p['on'])/0.25))
        top = project(cam, p['top'])
        if not top: continue
        x, y, z = top
        if not (-100 < x < W+100 and -100 < y < H+100) or z > 6000: continue
        if not visible(cam, p['top']): continue
        base = project(cam, p['base'])
        pts = lambda L: [project(cam, q) for q in L]
        lp, pp, pan = pts(p['lamps']), pts(p['pools']), pts(p['panel'])
        qd = [pts(q) for q in p['quads']]
        if not base or None in lp + pp + pan or any(None in q for q in qd): continue
        r2 = lambda q: [round(q[0], 1), round(q[1], 1)]
        out.append({'m': [*r2(base), round(x, 1), round(y, 1)], 'k': round(f_px/z, 3), 'on': round(lit, 2), 'd': round(p['s']-s_start),
                    'l': [r2(q) for q in lp], 'p': [r2(q) for q in pp], 'pn': [r2(q) for q in pan],
                    'q': [[r2(v) for v in q] for q in qd]})
    road = []
    for rs in range(int(s_start-300), int(min(s_start+4000, M.cum[-1])), 40):
        lo, la = M.at(rs); hd = M.bearing(M.at(rs-20), M.at(rs+20))
        pr = project(cam, (lo, la, road_ground(lo, la, hd)))
        road.append([round(pr[0]), round(pr[1])] if pr and pr[2] < 6000 else None)
    frames.append(out); roads.append(road)
json.dump({'w': W, 'h': H, 'frames': frames, 'road': roads}, open(f'poles-{SHOT}.json', 'w'), separators=(',', ':'))
print(SHOT, 'опор:', len(poles), 'видно в кадре 0/180/360:', len(frames[0]), len(frames[180]), len(frames[-1]))
