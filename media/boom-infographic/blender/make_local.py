"""Локально: открыть base.blend (исходный lamp_bct_sesm.py), разложить детали по группам GRP_*, применить anim.py, сохранить."""
import sys, re
import bpy

src, anim, dst = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=src)
sc = bpy.context.scene
root = bpy.data.objects['lamp']

def key(name):
    b = name.split('.')[0]
    if b in ('frame', 'tail', 'sleeve') or b.startswith('rail'): return 'frame'
    if b == 'rad_base' or re.fullmatch(r'fin\d+', b) or name.startswith('rib'): return 'radiator'
    if b == 'tailcap' or re.fullmatch(r'vent\d', b): return 'tailcap'
    if b == 'clamp': return 'clamp'
    if b == 'bolt': return 'bolts'
    if b == 'arm': return 'arm'
    if b == 'recess': return 'gasket'
    m = re.fullmatch(r'(pcb|frame|leds)(\d)', b)
    if m: return 'module' + m.group(2)
    if b == 'cover': return 'cover'
    if b == 'irsensor': return 'sensor'
    if b == 'screw': return 'screws'
    raise KeyError(name)

groups = {}
for ob in [o for o in sc.objects if o.type == 'MESH' and o.parent is root]:
    k = 'frame' if ob.name == 'frame' else key(ob.name)
    groups.setdefault(k, []).append(ob)
for k, obs in groups.items():
    e = bpy.data.objects.new('GRP_' + k, None); sc.collection.objects.link(e); e.empty_display_size = 0.03; e.parent = root
    for i, ob in enumerate(sorted(obs, key=lambda o: o.name)):
        ob.parent = e
        if k in ('bolts', 'screws'): ob.name = f'{k[:-1]}{i}'
for k in ('pc', 'rail'):
    m = bpy.data.materials[k]
    if hasattr(m, 'use_raytrace_refraction'): m.use_raytrace_refraction = True
ns = {}
exec(compile(open(anim).read(), anim, 'exec'), ns)
print('GROUPS', {k: len(v) for k, v in groups.items()})
print('RESULT', ns['result'])
bpy.ops.wm.save_as_mainfile(filepath=dst)
