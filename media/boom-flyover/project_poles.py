"""Считает, где на экране стоят опоры освещения в кадре Earth Studio, и когда каждая загорается.
Выход: poles-<shot>.json для Remotion — на каждый кадр список [x, y, радиус, яркость, x_основания, y_основания].
Камера берётся из той же функции позы, по которой собран .esp (make_shots.py)."""
import json, math, sys
import make_shots as M
SHOT = sys.argv[1] if len(sys.argv) > 1 else 'shot3-km166'
W, H, VFOV = 1920, 1080, 35.0        # Earth Studio по умолчанию: поле зрения 35° по вертикали
SPACING, SIDE, POLE_H = 40, 9, 10    # шаг опор, отступ от оси дороги вправо, высота опоры (м)
WAVE_START, WAVE_SPEED = 1.2, 450    # с какой секунды и с какой скоростью (м/с) бежит волна включения
pose = M.SHOTS[SHOT]
s_start = M.km_s({'shot1-km101': 101.4, 'shot2-km136': 135.7, 'shot3-km166': 165.6}[SHOT])

a, e2 = 6378137.0, 6.69437999014e-3
def ecef(lo, la, h):
    lo, la = math.radians(lo), math.radians(la); n = a/math.sqrt(1-e2*math.sin(la)**2)
    return ((n+h)*math.cos(la)*math.cos(lo), (n+h)*math.cos(la)*math.sin(lo), (n*(1-e2)+h)*math.sin(la))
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
    poles.append(dict(s=s, base=(plo, pla, g), top=(plo, pla, g+POLE_H), on=WAVE_START+max(0, s-s_start)/WAVE_SPEED))
    s += SPACING

f_px = (H/2)/math.tan(math.radians(VFOV/2))
def project(cam, pt):
    lo, la, al, pan, tilt = cam
    E, N, U = enu_basis(lo, la); C = ecef(lo, la, al); P = ecef(*pt)
    d = [p-c for p, c in zip(P, C)]
    e, n, u = dot(d, E), dot(d, N), dot(d, U)
    h, t = math.radians(pan), math.radians(tilt)
    fwd = (math.sin(h)*math.sin(t), math.cos(h)*math.sin(t), -math.cos(t))
    up = (math.sin(h)*math.cos(t), math.cos(h)*math.cos(t), math.sin(t))
    right = (math.cos(h), -math.sin(h), 0)
    v = (e, n, u); z = dot(v, fwd)
    if z <= 1: return None
    return W/2 + f_px*dot(v, right)/z, H/2 - f_px*dot(v, up)/z, z
def visible(cam, pt):
    lo, la, al = cam[:3]
    for k in range(1, 24):
        t = k/24; q = (lo+(pt[0]-lo)*t, la+(pt[1]-la)*t)
        if M.elev(*q) > al+(pt[2]-al)*t + 3: return False
    return True

frames, roads = [], []
for f in range(M.DUR+1):
    cam = pose(f); tsec = f/M.FPS; out = []
    for p in poles:
        lit = min(1, max(0, (tsec-p['on'])/0.25))
        top = project(cam, p['top'])
        if not top: continue
        x, y, z = top
        if not (-100 < x < W+100 and -100 < y < H+100) or z > 6000: continue
        if f % 2 == 0 or not frames or True:
            if not visible(cam, p['top']): continue
        base = project(cam, p['base'])
        out.append([round(x, 1), round(y, 1), round(f_px*POLE_H/z, 2), round(lit, 2),
                    round(base[0], 1) if base else None, round(base[1], 1) if base else None])
        road = []
    for rs in range(int(s_start-300), int(min(s_start+4000, M.cum[-1])), 40):
        lo, la = M.at(rs); hd = M.bearing(M.at(rs-20), M.at(rs+20))
        pr = project(cam, (lo, la, road_ground(lo, la, hd)))
        road.append([round(pr[0]), round(pr[1])] if pr and pr[2] < 6000 else None)
    frames.append(out); roads.append(road)
json.dump({'w': W, 'h': H, 'frames': frames, 'road': roads}, open(f'poles-{SHOT}.json', 'w'), separators=(',', ':'))
print(SHOT, 'опор:', len(poles), 'видно в кадре 0/180/360:', len(frames[0]), len(frames[180]), len(frames[-1]))
