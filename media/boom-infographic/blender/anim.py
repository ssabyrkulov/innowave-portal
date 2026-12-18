import math
import bpy
from mathutils import Vector

# Разнесённый вид и анимация сборки BCT-SESM-1.0.
# Двигаются только пустышки GRP_*; сами детали, материалы и свет не меняются.
# В кадрах 1 и 206..240 все группы стоят в нуле, то есть светильник собран как в исходном скрипте.
sc = bpy.context.scene
sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 240

OFF = {  # смещение узла в разнесённом виде, м
    'bolts': (0, 0, 0.34), 'clamp': (0, 0, 0.22), 'tailcap': (0, 0, 0.40), 'radiator': (0, 0, 0.22),
    'arm': (-0.20, 0, 0), 'gasket': (0, 0, -0.13), 'sensor': (0, 0, -0.20),
    'module0': (-0.045, 0, -0.28), 'module1': (-0.015, 0, -0.28), 'module2': (0.015, 0, -0.28), 'module3': (0.045, 0, -0.28),
    'cover': (0, 0, -0.43), 'screws': (0, 0, -0.55),
}
EXP = {  # кадр начала разлёта (длится 24 кадра), внешние слои первыми
    'screws': 12, 'bolts': 12, 'cover': 14, 'tailcap': 14, 'arm': 16, 'clamp': 16,
    'module0': 16, 'module1': 17, 'module2': 18, 'module3': 19, 'radiator': 18, 'gasket': 20, 'sensor': 20,
}
ASM = {  # сборка: (начало, конец), в порядке реального монтажа
    'arm': (84, 104), 'radiator': (98, 120), 'tailcap': (114, 134), 'clamp': (128, 144), 'bolts': (140, 154),
    'gasket': (152, 168), 'sensor': (160, 174),
    'module0': (166, 182), 'module1': (170, 186), 'module2': (174, 190), 'module3': (178, 194),
    'cover': (188, 204), 'screws': (200, 212),
}
for key, off in OFF.items():
    e = bpy.data.objects['GRP_' + key]
    e['explode_offset'] = [float(v) for v in off]
    s = EXP[key]; a0, a1 = ASM[key]
    for f, v in ((1, (0, 0, 0)), (s, (0, 0, 0)), (s + 24, off), (a0, off), (a1, (0, 0, 0)), (240, (0, 0, 0))):
        e.location = v; e.keyframe_insert('location', frame=f)

# светодиоды загораются после сборки (та же кривая включения, что в облёте)
pb = bpy.data.materials['phosphor'].node_tree.nodes['Principled BSDF']
for f, v in ((1, 0), (214, 0), (216, 90), (217, 10), (220, 60), (232, 140), (240, 140)):
    pb.inputs['Emission Strength'].default_value = v
    pb.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)

# камера: слежение за целью, облёт по сплайну
cam = bpy.data.objects['cam']
tg = bpy.data.objects.get('cam_target') or bpy.data.objects.new('cam_target', None)
if tg.name not in sc.collection.objects: sc.collection.objects.link(tg)
tg.empty_display_size = 0.05
for c in list(cam.constraints): cam.constraints.remove(c)
con = cam.constraints.new('TRACK_TO'); con.target = tg; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
cam.data.lens = 62; cam.data.dof.use_dof = True; cam.data.dof.focus_object = tg; cam.data.dof.aperture_fstop = 11

# кадр: азимут, возвышение (град), дистанция (м), цель x, цель z
CAM = [
    (1,   -118, 30, 2.70, 0.50, 0.02),
    (12,  -116, 29, 2.70, 0.50, 0.02),
    (48,   -92,  9, 4.00, 0.47, -0.03),
    (84,   -80, 12, 3.90, 0.47, -0.03),
    (120,  -68, 24, 3.20, 0.50, 0.02),
    (150,  -72, 10, 2.90, 0.52, -0.02),
    (178,  -82, -12, 2.70, 0.56, -0.05),
    (206,  -76, -21, 2.20, 0.60, 0.00),
    (240,  -64, -22, 1.95, 0.60, 0.00),
]
def spline(f):
    n = len(CAM)
    i = max(k for k in range(n) if CAM[k][0] <= f); i = min(i, n - 2)
    p0, p1, p2, p3 = CAM[max(i - 1, 0)], CAM[i], CAM[i + 1], CAM[min(i + 2, n - 1)]
    t = (f - p1[0])/(p2[0] - p1[0]); out = []
    for j in range(1, 6):
        # Катмулл-Ром с касательными по реальным интервалам кадров
        m1 = (p2[j] - p0[j])/max(p2[0] - p0[0], 1)*(p2[0] - p1[0])
        m2 = (p3[j] - p1[j])/max(p3[0] - p1[0], 1)*(p2[0] - p1[0])
        h00 = 2*t**3 - 3*t**2 + 1; h10 = t**3 - 2*t**2 + t; h01 = -2*t**3 + 3*t**2; h11 = t**3 - t**2
        out.append(h00*p1[j] + h10*m1 + h01*p2[j] + h11*m2)
    return out
frames = sorted(set(list(range(1, 241, 3)) + [240]))
for f in frames:
    az, el, r, tx, tz = spline(f)
    az, el = math.radians(az), math.radians(el)
    tg.location = (tx, 0, tz); tg.keyframe_insert('location', frame=f)
    cam.location = (tx + r*math.cos(el)*math.cos(az), r*math.cos(el)*math.sin(az), tz + r*math.sin(el))
    cam.keyframe_insert('location', frame=f)

for name, f in (('assembled', 1), ('explode', 12), ('exploded', 48), ('assembly_start', 84), ('assembled_again', 212), ('led_on', 216)):
    m = sc.timeline_markers.get(name) or sc.timeline_markers.new(name)
    m.frame = f

# проверка: положения групп в ключевых кадрах
chk = {}
for f in (1, 66, 240):
    sc.frame_set(f); bpy.context.view_layer.update()
    chk[f] = {
        'max_group_offset_mm': round(max(bpy.data.objects['GRP_' + k].matrix_world.translation.length for k in OFF)*1000, 3),
        'cam': [round(v, 3) for v in cam.matrix_world.translation],
    }
zmin = 9
for f in range(1, 241, 4):
    sc.frame_set(f); zmin = min(zmin, cam.matrix_world.translation.z)
sc.frame_set(240)
result = {'check': chk, 'cam_min_z': round(zmin, 3), 'frames': [sc.frame_start, sc.frame_end], 'fps': sc.render.fps,
          'led_final': pb.inputs['Emission Strength'].default_value}
