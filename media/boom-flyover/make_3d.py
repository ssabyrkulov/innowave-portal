"""Данные для стилизованной 3D-сцены (Remotion + three.js) того же места и с той же камерой, что кадр Earth Studio.
Всё в локальной системе ENU (метры: x — восток, y — вверх, z — на юг), Земля — шар как у Earth Studio.
Выход: scene3d-<shot>.json — сетка рельефа, лента дороги, опоры, камера на каждый кадр."""
import json, math, sys
import make_shots as M
SHOT = sys.argv[1] if len(sys.argv) > 1 else 'shot3-km166'
import os
GES = json.load(open(f'ges-{SHOT}.json'))['cameraFrames'] if os.path.exists(f'ges-{SHOT}.json') else None
RS = 6371010.0
KM = SHOT.startswith('km')   # km118 и т. п. — сцена для кадров без камеры (камера задаётся в Remotion)
BIG = SHOT == 'gorge-high' or KM
S0 = M.km_s(float(SHOT[2:])) if KM else M.km_s({'shot1-km101': 101.4, 'shot2-km136': 135.7, 'shot3-km166': 165.6, 'gorge-high': 125.0}[SHOT])
# высокий пролёт над ущельем: 15 с, км 121 → 129, камера на 3600 м над морем, сзади-сверху
GORGE = dict(frames=451, s_from=-4000, s_to=4000, alt=3600, back=2600, ahead=7000, up=600, smooth=1200)  # взгляд почти к горизонту — хребты в дымке
def ecef(lo, la, h):
    lo, la = math.radians(lo), math.radians(la)
    return ((RS+h)*math.cos(la)*math.cos(lo), (RS+h)*math.cos(la)*math.sin(lo), (RS+h)*math.sin(la))
LO0, LA0 = M.at(S0); H0 = M.elev(LO0, LA0); O = ecef(LO0, LA0, H0)
l0, p0 = math.radians(LO0), math.radians(LA0)
E = (-math.sin(l0), math.cos(l0), 0)
N = (-math.sin(p0)*math.cos(l0), -math.sin(p0)*math.sin(l0), math.cos(p0))
U = (math.cos(p0)*math.cos(l0), math.cos(p0)*math.sin(l0), math.sin(p0))
dot = lambda a, b: sum(x*y for x, y in zip(a, b))
def local_vec(v):  # ECEF-вектор → three.js (x=E, y=U, z=-N)
    return (dot(v, E), dot(v, U), -dot(v, N))
def local(lo, la, h):
    return local_vec([a-b for a, b in zip(ecef(lo, la, h), O)])
def off(lo, la, hd, d):
    b = math.radians(hd)
    return (lo+math.degrees(d*math.sin(b)/(M.R*math.cos(math.radians(la)))), la+math.degrees(d*math.cos(b)/M.R))
R1 = lambda v: [round(x, 1) for x in v]

# рельеф: сетка вокруг дороги, шаг STEP м, от -W до +W поперёк и вдоль (по востоку/северу)
STEP, HALF = ((40, 12000) if SHOT == 'gorge-high' else (40, 9000)) if BIG else (60, 9000)
n = 2*HALF//STEP + 1
pos = []
for j in range(n):
    for i in range(n):
        e, nn = -HALF + i*STEP, -HALF + j*STEP
        lo = LO0 + math.degrees(e/(M.R*math.cos(p0))); la = LA0 + math.degrees(nn/M.R)
        pos += R1(local(lo, la, M.elev(lo, la)))
# дальний пояс гор (грубее, тайлы z11) — чтобы до горизонта были хребты в дымке; на 8 м ниже, ближняя сетка поверх
outer, on = [], 0
if BIG:
    OST, OH = 250, 40000; on = 2*OH//OST + 1
    M.Z = 11; M._tiles.clear()
    for j in range(on):
        for i in range(on):
            e, nn = -OH + i*OST, -OH + j*OST
            lo = LO0 + math.degrees(e/(M.R*math.cos(p0))); la = LA0 + math.degrees(nn/M.R)
            inside = abs(e) < HALF-400 and abs(nn) < HALF-400   # под ближней сеткой — утопить, чтобы не протыкал долины
            outer += [round(v) for v in local(lo, la, M.elev(lo, la) - (400 if inside else 8))]
    M.Z = 13; M._tiles.clear()
# дорога: лента шириной 22 м, от -1 до +12 км
road, dist = [], []
for s in range(int(max(S0-(6000 if BIG else 1000), M.K0)), int(min(S0+(7000 if KM else 16000), M.cum[-1])), 20):
    lo, la = M.at(s); hd = M.bearing(M.at(s-20), M.at(s+20)); lo, la = off(lo, la, hd+90, -2.5)
    g = min(M.elev(*off(lo, la, hd+90, d)) for d in (-40, -20, 0, 20, 40))
    for d in (-11, 11):
        road += R1(local(*off(lo, la, hd+90, d), g+0.6))
    dist.append(round(s-S0))
# врезка дороги в рельеф: полка 30 м, дальше откос 45°, чтобы склоны сетки не закрывали дорогу
for k in range(len(road)//6):
    cx, cy, cz = [(road[6*k+i] + road[6*k+3+i])/2 for i in range(3)]
    ci, cj = round((cx+HALF)/STEP), round((-cz+HALF)/STEP)
    for j in range(cj-3, cj+4):
        for i in range(ci-3, ci+4):
            if not (0 <= i < n and 0 <= j < n): continue
            v = 3*(j*n+i); d = math.hypot(pos[v]-cx, pos[v+2]-cz)
            if d < 120: pos[v+1] = min(pos[v+1], round(cy - 1.5 + max(0, d-30), 1))
# опоры каждые 25 м
poles = []
for s in range(int(max(S0-(6000 if BIG else 1000), M.K0)), int(min(S0+(7000 if KM else 16000), M.cum[-1])), 25):
    lo, la = M.at(s); hd = M.bearing(M.at(s-20), M.at(s+20)); lo, la = off(lo, la, hd+90, -2.5)
    g = min(M.elev(*off(lo, la, hd+90, d)) for d in (-40, -20, 0, 20, 40))
    poles.append(R1(local(lo, la, g)) + [round(hd, 1), round(s-S0)])
# камера: позиция и оси (right, down, forward) из экспорта Earth Studio
def rot(ax, a):
    a = math.radians(a); c, s_ = math.cos(a), math.sin(a)
    return {'x': [[1,0,0],[0,c,-s_],[0,s_,c]], 'y': [[c,0,s_],[0,1,0],[-s_,0,c]], 'z': [[c,-s_,0],[s_,c,0],[0,0,1]]}[ax]
mul = lambda A, B: [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
cams = []
if KM:
    pass
elif GES:
    for c in GES:
        r = c['rotation']; Mx = mul(mul(rot('x', r['x']), rot('y', r['y'])), rot('z', r['z']))
        ax = [local_vec([Mx[i][j] for i in range(3)]) for j in range(3)]
        p = c['position']
        cams.append(R1(local_vec([p['x']-O[0], p['y']-O[1], p['z']-O[2]])) + [round(v, 5) for a in ax for v in a])
else:  # нет экспорта Earth Studio — камера из той же функции позы, что в .esp
    if SHOT == 'gorge-high':
        G = GORGE
        def sm(s):
            pts = [M.at(s+u) for u in range(-G['smooth'], G['smooth']+1, 100)]
            return sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)
        ease = lambda x: x*x*(3-2*x)
        def pose(f):
            x = f/(G['frames']-1); s = S0 + G['s_from'] + (G['s_to']-G['s_from'])*(0.15*ease(x) + 0.85*x)
            clo, cla = sm(s-G['back']); tlo, tla = sm(s+G['ahead'])
            return M.camera((cla, clo, G['alt']), (tla, tlo, M.elev(tlo, tla) + G['up']))
        NF = G['frames']
    else:
        pose = M.SHOTS[SHOT]; NF = M.DUR+1
    for f in range(NF):
        lo, la, al, pan, tilt = pose(f); h, t = math.radians(pan), math.radians(tilt)
        l1, p1 = math.radians(lo), math.radians(la)
        E1 = (-math.sin(l1), math.cos(l1), 0); N1 = (-math.sin(p1)*math.cos(l1), -math.sin(p1)*math.sin(l1), math.cos(p1))
        U1 = (math.cos(p1)*math.cos(l1), math.cos(p1)*math.sin(l1), math.sin(p1))
        comb = lambda a, b, c: tuple(a*e+b*n_+c*u for e, n_, u in zip(E1, N1, U1))
        fwd = comb(math.sin(h)*math.sin(t), math.cos(h)*math.sin(t), -math.cos(t))
        down = comb(-math.sin(h)*math.cos(t), -math.cos(h)*math.cos(t), -math.sin(t))
        right = comb(math.cos(h), -math.sin(h), 0)
        C = ecef(lo, la, al)
        cams.append(R1(local_vec([a-b for a, b in zip(C, O)])) + [round(v, 5) for a in (right, down, fwd) for v in local_vec(a)])
json.dump({'grid': n, 'terrain': pos, 'ogrid': on, 'outer': outer, 'h0': round(H0, 1), 'road': road, 'roadDist': dist, 'poles': poles, 'cams': cams,
           'fov': GES[0]['fovVertical'] if GES else 20}, open(f'scene3d-{SHOT}.json', 'w'), separators=(',', ':'))
print('сетка', n, 'x', n, 'опор', len(poles), 'кадров', len(cams))
