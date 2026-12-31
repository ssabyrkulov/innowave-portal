"""Настоящий рельеф у точки трассы как файл для story.py: BOOM=fly.npz python terrain.py PREPDIR KM OUT.blend"""
import sys, os
PP, KM, OUT_ = sys.argv[-3:]; sys.argv = ['x', PP, KM, 'x.png', '640x360', '1']
from look import *
import points as T
sc = T.build(np.load(f'{PP}/{KM}.npz'), mode='none', sky='day', traffic=False)[0]
for o in list(bpy.data.objects):
    if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('bar') and abs(np.ptp([v.co.z for v in o.data.vertices])) < 0: bpy.data.objects.remove(o)
print({o.name.split('.')[0]: 0 for o in sc.collection.all_objects}.keys(), [m.name for m in bpy.data.materials])
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(OUT_), compress=False)
