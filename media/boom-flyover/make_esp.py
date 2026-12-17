"""Собирает проект Google Earth Studio (.esp) для пролёта км 101→172.
Берёт esp-template.esp (экспорт из Earth Studio с одним кадром) и заполняет ключевые кадры
камеры по маршруту KEYS из make_tour.py. Ключи ставятся каждые STEP кадров по сплайну,
поворот камеры считается так, чтобы она всё время смотрела на цель."""
import json, math, copy, re
src = open('make_tour.py').read()
ns = {}
exec(src.split('# когда загорается')[0], ns)  # dist, bearing, camera, KEYS
KEYS, camera = ns['KEYS'], ns['camera']
FPS, LEAD, STEP = 30, 90, 30
esp = json.load(open('esp-template.esp'))
DUR = esp['settings']['duration']

def cr(p0, p1, p2, p3, t):  # Catmull-Rom
    return 0.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t + (-p0+3*p1-3*p2+p3)*t**3)
def sample(sec):
    ks = KEYS; times = [k[0] for k in ks]
    sec = max(times[0], min(sec, times[-1]))
    i = max(j for j in range(len(ks)-1) if times[j] <= sec) if sec < times[-1] else len(ks)-2
    t = (sec-times[i])/(times[i+1]-times[i])
    idx = [max(i-1, 0), i, i+1, min(i+2, len(ks)-1)]
    out = []
    for part in (1, 2):
        out.append(tuple(cr(*[ks[j][part][d] for j in idx], t) for d in range(3)))
    return out

# План: 0–3 с висим над Кеминым (как в образце), 3–8 с опускаемся и разворачиваемся
# вертикально вниз над км 101, 8–35 с летим строго над дорогой до км 172, дорога идёт вверх по кадру.
at, cum, K0, bearing = ns['at'], ns['cum'], ns['K0'], ns['bearing']
INTRO = camera(*KEYS[0][1:])            # lo, la, al, pan, tilt первого кадра
T_DOWN, ALT, TILT, LOOK = 240, 4500, 0, 6000  # кадр выхода на дорогу, высота над морем, наклон, сглаживание курса (м)
ease = lambda x: x*x*(3-2*x)
def road_heading(s):
    return bearing(at(s-LOOK), at(s+LOOK))
def road_pose(f):
    x = ease((f-T_DOWN)/(DUR-T_DOWN))
    s = K0 + x*(cum[-1]-K0)
    lo, la = at(s)
    return lo, la, ALT, road_heading(s), TILT
def pose(f):
    if f <= LEAD: return INTRO
    if f >= T_DOWN: return road_pose(f)
    x = ease((f-LEAD)/(T_DOWN-LEAD)); a, b = INTRO, road_pose(T_DOWN)
    dp = (b[3]-a[3]+180) % 360 - 180
    return tuple(a[i]+(b[i]-a[i])*x for i in range(3)) + (a[3]+dp*x, a[4]+(b[4]-a[4])*x)

frames = [0] + list(range(LEAD, T_DOWN, 30)) + list(range(T_DOWN, DUR, 15)) + [DUR]
rows, prev_pan = [], None
for f in frames:
    lo, la, al, pan, tilt = pose(f)
    if prev_pan is not None:
        while pan-prev_pan > 180: pan -= 360
        while pan-prev_pan < -180: pan += 360
    prev_pan = pan
    rows.append((f, lo, la, al, pan, tilt))

def find(node, typ):
    if isinstance(node, dict):
        if node.get('type') == typ: return node
        node = node.get('attributes', [])
    if isinstance(node, list):
        for n in node:
            r = find(n, typ)
            if r: return r
scene = esp['scenes'][0]
enc = {
    'longitude': lambda r: (r[1]+180)/(find(scene, 'longitude')['value']['maxValueRange']+180),
    'latitude':  lambda r: (r[2]+90)/180,
    'altitude':  lambda r: (r[3]+500)/(65117481+500),
    'rotationX': lambda r: r[4]/360,  # pan может уходить за 0..360 — так Earth Studio крутит без скачка
    'rotationY': lambda r: r[5]/180,
}
for typ, fn in enc.items():
    a = find(scene, typ)
    a['keyframes'] = [{'time': r[0]/DUR, 'value': fn(r)} for r in rows]
    a['value']['relative'] = fn(rows[0])
    a['inTimeline'] = True
esp['settings']['name'] = scene_name = 'Boom flyover km101-172'
json.dump(esp, open('boom-flyover.esp', 'w'), separators=(',', ':'))
for r in rows: print('%4d  %.5f %.5f %5.0f  pan %6.1f tilt %5.1f' % r)
