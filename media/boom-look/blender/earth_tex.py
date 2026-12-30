"""Карта суши для глобуса: python3 earth_tex.py land-50m.json OUT.png  (данные Natural Earth из npm-пакета world-atlas)"""
import sys, json
import numpy as np
from PIL import Image, ImageDraw
t = json.load(open(sys.argv[1])); sc, tr = t['transform']['scale'], t['transform']['translate']; arcs = [np.cumsum(np.array(a), 0)*sc+tr for a in t['arcs']]; W, H = 8000, 4000; im = Image.new('RGB', (W, H), '#7fb0bf'); d = ImageDraw.Draw(im)
def polys(g): return sum((polys(x) for x in g['geometries']), []) if g['type'] == 'GeometryCollection' else g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
for poly in polys(t['objects']['land']):
    for n, ring in enumerate(poly):
        p = np.vstack([arcs[i] if i >= 0 else arcs[~i][::-1] for i in ring]); lo = np.degrees(np.unwrap(np.radians(p[:, 0]))); la = p[:, 1]
        if abs(lo[-1]-lo[0]) > 180: lo = np.r_[lo, lo[-1], lo[0]]; la = np.r_[la, -90, -90]   # Антарктида: замкнуть через полюс
        for k in (-360, 0, 360): d.polygon([((a+k+180)/360*W, (90-b)/180*H) for a, b in zip(lo, la)], fill='#f3f1ec' if n == 0 else '#7fb0bf')
im.save(sys.argv[2])
