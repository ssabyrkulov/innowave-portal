"""Рендер кадров из lamp_exploded.blend в качестве облёта (1280x720, 32 spp, PNG).
python render_exploded.py lamp_exploded.blend ../out/real/exploded/f####.png 1,30,66   или  1-240"""
import sys, bpy
blend, out, spec = sys.argv[-3:]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
# софтбоксы не видны камере напрямую (иначе белые пятна при ракурсах снизу); свет на деталях и отражения не меняются
for ob in sc.objects:
    if ob.type == 'LIGHT': ob.visible_camera = False
# циклорама матовая: глянцевый лак отражал софтбоксы пятнами за светильником
bs = bpy.data.materials['cyc'].node_tree.nodes['Principled BSDF']
bs.inputs['Coat Weight'].default_value = 0.0; bs.inputs['Roughness'].default_value = 0.9
bs.inputs['Base Color'].default_value = (0.0035, 0.0039, 0.0048, 1)  # темнее, чтобы фон остался тёмным без лака
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.cycles.device = 'CPU'; sc.cycles.samples = 32
sc.render.image_settings.file_format = 'PNG'
frames = list(range(int(spec.split('-')[0]), int(spec.split('-')[1]) + 1)) if '-' in spec else [int(x) for x in spec.split(',')]
for f in frames:
    sc.frame_set(f); sc.render.filepath = out.replace('####', f'{f:04d}'); bpy.ops.render.render(write_still=True)
    print('frame', f, flush=True)
