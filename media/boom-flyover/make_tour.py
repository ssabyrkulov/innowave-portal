"""Собирает KML-тур для Google Earth Pro: пролёт км 101→172 с загорающейся трассой."""
import json, math
R = 6371008.8
c = json.load(open('route-osrm.geojson'))['geometry']['coordinates']
def dist(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0]-a[0]); dp = la2-la1
    h = math.sin(dp/2)**2 + math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2
    return 2*R*math.asin(math.sqrt(h))
cum = [0.0]
for i in range(1, len(c)): cum.append(cum[-1] + dist(c[i-1], c[i]))
K0 = 8388.0  # кольцо после Кемина = км 101
def at(s):
    s = max(0, min(s, cum[-1]))
    for i in range(1, len(c)):
        if cum[i] >= s:
            t = (s-cum[i-1]) / max(cum[i]-cum[i-1], 1e-9)
            return (c[i-1][0]+t*(c[i][0]-c[i-1][0]), c[i-1][1]+t*(c[i][1]-c[i-1][1]))
def seg(km):  # точки трассы от км до км+1
    s0, s1 = K0+(km-101)*1000, min(K0+(km-100)*1000, cum[-1])
    pts = [at(s0)] + [tuple(p) for p, s in zip(c, cum) if s0 < s < s1] + [at(s1)]
    return ' '.join(f'{x:.6f},{y:.6f},0' for x, y in pts)
kmpt = lambda km: at(K0+(km-101)*1000)

def bearing(a, b):
    la1, la2 = math.radians(a[1]), math.radians(b[1]); dl = math.radians(b[0]-a[0])
    y = math.sin(dl)*math.cos(la2); x = math.cos(la1)*math.sin(la2)-math.sin(la1)*math.cos(la2)*math.cos(dl)
    return (math.degrees(math.atan2(y, x))+360) % 360
def camera(pos, tgt):
    (la, lo, al), (tla, tlo, tal) = pos, tgt
    h = dist((lo, la), (tlo, tla))
    tilt = math.degrees(math.atan2(h, al-tal))
    return lo, la, al, bearing((lo, la), (tlo, tla)), tilt

# время (с), позиция камеры (шир, долг, высота), цель (шир, долг, высота)
KEYS = [
    (0,  (42.86000, 75.60000, 6500), (42.76752, 75.77913, 1350)),
    (6,  (42.77760, 75.74510, 3500), (42.75283, 75.82933, 1400)),
    (12, (42.72270, 75.85770, 3500), (42.67839, 75.89352, 1480)),  # км 116
    (18, (42.62460, 75.80740, 3500), (42.55810, 75.81954, 1530)),  # км 133
    (24, (42.47070, 75.90490, 3500), (42.46289, 76.00952, 1600)),  # км 156
    (32, (42.50000, 76.05000, 4500), (42.45000, 76.55000, 1607)),
]
# когда загорается км (с от начала пролёта)
LIGHT = [(101, 2), (106, 6), (120, 11), (140, 17), (165, 23), (172, 26)]
def light_time(km):
    for (k0, t0), (k1, t1) in zip(LIGHT, LIGHT[1:]):
        if k0 <= km <= k1: return t0 + (t1-t0)*(km-k0)/(k1-k0)
    return LIGHT[-1][1]
LEAD = 3.0  # секунды неподвижного кадра в начале, пока грузятся снимки

def cam_xml(k):
    lo, la, al, hd, tl = camera(k[1], k[2])
    return (f'<Camera><longitude>{lo:.6f}</longitude><latitude>{la:.6f}</latitude>'
            f'<altitude>{al:.0f}</altitude><heading>{hd:.2f}</heading><tilt>{tl:.2f}</tilt>'
            f'<roll>0</roll><altitudeMode>absolute</altitudeMode></Camera>')

segs, updates = [], []
for km in range(101, 172):
    segs.append(f'<Placemark id="s{km}"><visibility>0</visibility><styleUrl>#lit</styleUrl>'
                f'<LineString><tessellate>1</tessellate><coordinates>{seg(km)}</coordinates></LineString></Placemark>')
    segs.append(f'<Placemark id="g{km}"><visibility>0</visibility><styleUrl>#glow</styleUrl>'
                f'<LineString><tessellate>1</tessellate><coordinates>{seg(km)}</coordinates></LineString></Placemark>')
    t = LEAD + light_time(km)
    updates.append(f'<gx:AnimatedUpdate><gx:delayedStart>{t:.2f}</gx:delayedStart><Update><targetHref/><Change>'
                   f'<Placemark targetId="s{km}"><visibility>1</visibility></Placemark>'
                   f'<Placemark targetId="g{km}"><visibility>1</visibility></Placemark></Change></Update></gx:AnimatedUpdate>')
LABELS = [(101, 'км 101 · кольцо после Кемина'), (120, 'км 120'), (136, 'км 136 · селевая зона'),
          (150, 'км 150'), (172, 'км 172 · Балыкчы')]
for km, name in LABELS:
    x, y = kmpt(km)
    segs.append(f'<Placemark id="l{km}"><name>{name}</name><visibility>0</visibility><styleUrl>#label</styleUrl>'
                f'<Point><coordinates>{x:.6f},{y:.6f},0</coordinates></Point></Placemark>')
    t = LEAD + light_time(km) + 0.3
    updates.append(f'<gx:AnimatedUpdate><gx:delayedStart>{t:.2f}</gx:delayedStart><Update><targetHref/><Change>'
                   f'<Placemark targetId="l{km}"><visibility>1</visibility></Placemark></Change></Update></gx:AnimatedUpdate>')

play = [f'<gx:FlyTo><gx:duration>0.1</gx:duration><gx:flyToMode>bounce</gx:flyToMode>{cam_xml(KEYS[0])}</gx:FlyTo>']
play += updates
play.append(f'<gx:Wait><gx:duration>{LEAD}</gx:duration></gx:Wait>')
for prev, k in zip(KEYS, KEYS[1:]):
    play.append(f'<gx:FlyTo><gx:duration>{k[0]-prev[0]}</gx:duration><gx:flyToMode>smooth</gx:flyToMode>{cam_xml(k)}</gx:FlyTo>')
play.append('<gx:Wait><gx:duration>3</gx:duration></gx:Wait>')

kml = f'''<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2" xmlns:gx="http://www.google.com/kml/ext/2.2">
<Document><name>Боом · пролёт км 101–172</name><open>1</open>
<Style id="lit"><LineStyle><color>ff30c8ff</color><width>5</width></LineStyle></Style>
<Style id="glow"><LineStyle><color>6030c8ff</color><width>16</width></LineStyle></Style>
<Style id="label"><IconStyle><color>ff30c8ff</color><scale>0.9</scale>
<Icon><href>http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon></IconStyle>
<LabelStyle><color>ffffffff</color><scale>1.3</scale></LabelStyle></Style>
<gx:Tour><name>Пролёт над Боомом (запускать этот тур)</name><gx:Playlist>
{chr(10).join(play)}
</gx:Playlist></gx:Tour>
<Folder><name>Трасса</name>
{chr(10).join(segs)}
</Folder>
</Document></kml>'''
open('boom-flyover-tour.kml', 'w').write(kml)
for k in KEYS:
    print(k[0], ['%.1f' % v for v in camera(k[1], k[2])[3:]])
