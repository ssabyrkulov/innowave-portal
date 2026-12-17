"""Четыре коротких кадра для Google Earth Studio (каждый — отдельный .esp, 12 с):
  shot0 — общий план с высоты на вход в ущелье;
  shot1..3 — низкая «погоня» сверху-сзади над дорогой (км 101, 136, 166).
Высоты рельефа — открытые тайлы AWS Terrain (terrarium), кэш в .dem-cache/."""
import json, math, os, io, copy, urllib.request
from PIL import Image
ns = {}
exec(open('make_tour.py').read().split('# когда загорается')[0], ns)
at, cum, K0, bearing, camera, dist = ns['at'], ns['cum'], ns['K0'], ns['bearing'], ns['camera'], ns['dist']
FPS, DUR = 30, 360
R = 6371008.8

# ---------- рельеф ----------
Z, CACHE, _tiles = 13, os.path.join(os.path.dirname(os.path.abspath(__file__)), '.dem-cache'), {}
def _tile(x, y):
    if (x, y) not in _tiles:
        os.makedirs(CACHE, exist_ok=True); p = f'{CACHE}/{Z}_{x}_{y}.png'
        if not os.path.exists(p):
            urllib.request.urlretrieve(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{x}/{y}.png', p)
        _tiles[(x, y)] = Image.open(p).convert('RGB').load()
    return _tiles[(x, y)]
def elev(lo, la):
    n = 2**Z; fx = (lo+180)/360*n*256
    fy = (1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*n*256
    def px(X, Y):
        r, g, b = _tile(X//256, Y//256)[X % 256, Y % 256]; return r*256+g+b/256-32768
    X, Y = int(fx), int(fy); tx, ty = fx-X, fy-Y
    return (px(X, Y)*(1-tx)*(1-ty) + px(X+1, Y)*tx*(1-ty) + px(X, Y+1)*(1-tx)*ty + px(X+1, Y+1)*tx*ty)

def smooth(s, w=400):
    pts = [at(s+u) for u in range(-w, w+1, 50)]
    return sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)
km_s = lambda km: K0 + (km-101)*1000

# ---------- кадры ----------
def chase(km0, length=600, H=250, BACK=220, AHEAD=650):
    s0 = km_s(km0)
    def pose(f):
        s = s0 + length*f/DUR
        clo, cla = smooth(s-BACK); tlo, tla = smooth(s+AHEAD)
        ground = max(elev(*at(s)), elev(clo, cla))
        return camera((cla, clo, ground+H), (tla, tlo, elev(tlo, tla)))
    return pose
def establish(f):
    x = f/DUR
    a, b = (42.86, 75.60, 6500), (42.835, 75.655, 5600)
    p = tuple(a[i]+(b[i]-a[i])*x for i in range(3))
    return camera(p, (42.76752, 75.77913, 1350))

SHOTS = {'shot0-obshiy': establish, 'shot1-km101': chase(101.4),
         'shot2-km136': chase(135.7), 'shot3-km166': chase(165.6)}

# ---------- проверка: зазор над рельефом и видимость дороги ----------
def check(pose):
    worst_clear, blocked = 1e9, 0
    for f in range(0, DUR+1, 15):
        lo, la, al, pan, tilt = pose(f)
        for dx in (-150, 0, 150):
            for dy in (-150, 0, 150):
                g = elev(lo+math.degrees(dx/(R*math.cos(math.radians(la)))), la+math.degrees(dy/R))
                worst_clear = min(worst_clear, al-g)
        # луч на точку дороги ~400 м впереди по взгляду
        d = (al-elev(lo, la)) * math.tan(math.radians(tilt))
        b = math.radians(pan)
        tl = (lo+math.degrees(d*math.sin(b)/(R*math.cos(math.radians(la)))), la+math.degrees(d*math.cos(b)/R))
        te = elev(*tl)
        for k in range(1, 20):
            t = k/20; p = (lo+(tl[0]-lo)*t, la+(tl[1]-la)*t)
            if elev(*p) > al+(te-al)*t: blocked += 1; break
    return worst_clear, blocked

# ---------- запись .esp ----------
TEMPLATE = json.load(open('esp-template.esp'))
def find(node, typ):
    if isinstance(node, dict):
        if node.get('type') == typ: return node
        node = node.get('attributes', [])
    if isinstance(node, list):
        for n in node:
            r = find(n, typ)
            if r: return r
def write(name, pose, step=15):
    esp = copy.deepcopy(TEMPLATE); sc = esp['scenes'][0]
    esp['settings'].update(name=name, duration=DUR); sc['duration'] = DUR
    esp['playbackManager']['range']['end'] = DUR
    rows, prev = [], None
    for f in list(range(0, DUR, step)) + [DUR]:
        lo, la, al, pan, tilt = pose(f)
        if prev is not None:
            while pan-prev > 180: pan -= 360
            while pan-prev < -180: pan += 360
        prev = pan; rows.append((f, lo, la, al, pan, tilt))
    lonmax = find(sc, 'longitude')['value']['maxValueRange']
    enc = {'longitude': lambda r: (r[1]+180)/(lonmax+180), 'latitude': lambda r: (r[2]+90)/180,
           'altitude': lambda r: (r[3]+500)/(65117481+500), 'rotationX': lambda r: r[4]/360,
           'rotationY': lambda r: r[5]/180}
    for typ, fn in enc.items():
        a = find(sc, typ); a['keyframes'] = [{'time': r[0]/DUR, 'value': fn(r)} for r in rows]
        a['value']['relative'] = fn(rows[0]); a['inTimeline'] = True
    os.makedirs('shots', exist_ok=True)
    json.dump(esp, open(f'shots/{name}.esp', 'w'), separators=(',', ':'))
    return rows

if __name__ == '__main__':
    for name, pose in SHOTS.items():
        rows = write(name, pose)
        clr, blk = check(pose)
        pans = [r[4] for r in rows]
        print(f'{name}: alt {rows[0][3]:.0f}→{rows[-1][3]:.0f} м, tilt {rows[0][5]:.0f}°, pan {pans[0]:.0f}→{pans[-1]:.0f}, '
              f'мин. зазор над рельефом {clr:.0f} м, закрытых кадров {blk}')
