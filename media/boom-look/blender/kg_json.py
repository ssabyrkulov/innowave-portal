"""Контур Кыргызстана и трасса для ночной карты: python3 kg_json.py countries-10m.json route-osrm.geojson OUT.json (Natural Earth, OSM)"""
import json, sys
t=json.load(open(sys.argv[1])); sc,tr=t['transform']['scale'],t['transform']['translate']
def arc(i):
    x=y=0; o=[]
    for d in t['arcs'][i if i>=0 else ~i]: x+=d[0]; y+=d[1]; o.append((x*sc[0]+tr[0],y*sc[1]+tr[1]))
    return o if i>=0 else o[::-1]
g=next(g for g in t['objects']['countries']['geometries'] if g.get('id')=='417'); P=g['arcs'] if g['type']=='Polygon' else max(g['arcs'],key=lambda q:sum(len(arc(i)) for i in q[0]))
r=[]
for i in P[0]: r+=arc(i)[(1 if r else 0):]
def find(o):
    if isinstance(o,dict):
        if o.get('type')=='LineString': return o['coordinates']
        o=list(o.values())
    if isinstance(o,list):
        for v in o:
            q=find(v)
            if q: return q
R=find(json.load(open(sys.argv[2]))); print(len(r),len(R),R[0],R[-1]); json.dump(dict(kg=r,road=R),open(sys.argv[3],'w'))
