"""Проба: то же место макетом и с настоящим снимком. BOOM=fly.npz TEX=папка из photo_tex.py python photo_look.py PREPDIR KM OUT.png ШxВ SPP белый|фото ВИД"""
import sys, os, json
PP, KM, OUT_, RES, SPP, KIND, VIEW = sys.argv[1:]; sys.argv = ['x', PP, KM, 'x.png', RES, SPP]
from look import *
import points as T
VW = dict(low=lambda P, wd: (P(-45, 4.6)+[0, 0, 5.5], P(160, -3)+[0, 0, 9], 26), high=lambda P, wd: (P(-140, 60)+[0, 0, 75], P(230, -8)+[0, 0, 0], 28))
sc, _ = T.build(np.load(f'{PP}/{KM}.npz'), mode='mid', sky='day', view=VW[VIEW])
if KIND == 'фото':
    B = json.load(open(f"{os.environ['TEX']}/{KM}_tex.json"))
    def tex(t, k, ext='EXTEND'):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f"{os.environ['TEX']}/{KM}_{k}.jpg", check_existing=True); n.extension = ext; g = t.nodes.new('ShaderNodeNewGeometry'); p = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Position'], p.inputs[0]); c = t.nodes.new('ShaderNodeCombineXYZ'); x0, y0, w, h = B[k]
        t.links.new(math_(t, 'DIVIDE', math_(t, 'SUBTRACT', p.outputs[0], x0), w), c.inputs[0]); t.links.new(math_(t, 'DIVIDE', math_(t, 'SUBTRACT', p.outputs[1], y0), h), c.inputs[1]); t.links.new(c.outputs[0], n.inputs[0]); return n.outputs[0], p
    def noise(t, sc_, det=8): n = t.nodes.new('ShaderNodeTexNoise'); g = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(g.outputs['Position'], n.inputs['Vector']); n.inputs['Scale'].default_value = sc_; n.inputs['Detail'].default_value = det; return n.outputs[0]
    def mixc(t, f, a, b, bl='MIX'):
        m = t.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = bl; 
        for v, i in ((f, 0), (a, 6), (b, 7)):
            if hasattr(v, 'links') or not isinstance(v, (int, float, tuple)): t.links.new(v, m.inputs[i])
            else: m.inputs[i].default_value = v
        return m.outputs[2]
    def photo(m, gain, bump, rough=.95, strat=False):
        t = m.node_tree; b = t.nodes['Principled BSDF']; near, p = tex(t, 'near'); far, _ = tex(t, 'far'); x0, y0, w, h = B['near']
        e = math_(t, 'MINIMUM', math_(t, 'MINIMUM', math_(t, 'SUBTRACT', p.outputs[0], x0), math_(t, 'SUBTRACT', x0+w, p.outputs[0])), math_(t, 'MINIMUM', math_(t, 'SUBTRACT', p.outputs[1], y0), math_(t, 'SUBTRACT', y0+h, p.outputs[1]))); f = math_(t, 'MINIMUM', math_(t, 'MAXIMUM', math_(t, 'DIVIDE', e, 80), 0), 1); c = mixc(t, f, far, near)
        n1, n2 = noise(t, 1.6), noise(t, .12, 12); k = math_(t, 'ADD', .55, math_(t, 'ADD', math_(t, 'MULTIPLY', n1, .45), math_(t, 'MULTIPLY', n2, .45))); kc = t.nodes.new('ShaderNodeCombineColor'); [t.links.new(math_(t, 'MULTIPLY', k, v), kc.inputs[i]) for i, v in enumerate(gain)]; c = mixc(t, 1., c, kc.outputs[0], 'MULTIPLY'); t.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
        lum = t.nodes.new('ShaderNodeRGBToBW'); t.links.new(near, lum.inputs[0]); bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 1.; t.links.new(math_(t, 'ADD', math_(t, 'MULTIPLY', lum.outputs[0], 5), math_(t, 'ADD', math_(t, 'MULTIPLY', n2, 3.), math_(t, 'MULTIPLY', n1, .25))), bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    photo(M.rel, (2.1, 1.95, 1.75), .55); photo(M.road, (.62, .64, .68), .05, .8); photo(M.ball, (1.5, 1.4, 1.3), .3)
    # деревья: зернистая зелень
    for m, c in ((M.green, '#3f5a22'), (M.sl, '#5a4a3c'), (M.w, '#b9bdc0')): t = m.node_tree; b = t.nodes['Principled BSDF']; [t.links.remove(l) for l in b.inputs['Base Color'].links]; b.inputs['Base Color'].default_value = lin(c)
    t = M.green.node_tree; bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .8; t.links.new(noise(t, 2.2), bp.inputs['Height']); t.links.new(bp.outputs[0], t.nodes['Principled BSDF'].inputs['Normal'])
    t = M.water.node_tree; b = t.nodes['Principled BSDF']; c, _ = tex(t, 'near'); t.links.new(mixc(t, 1., c, (1.5, 1.6, 1.6, 1), 'MULTIPLY'), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .22; bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .4; t.links.new(noise(t, .7), bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    # бетонный разделитель, небо, солнце с жёсткой тенью
    for o in bpy.data.objects:
        if o.name.startswith('bar') and o.type == 'MESH': o.data.materials[0] = mat('beton', '#a7a39a', .9)
    W = sc.world.node_tree; bg = next(n for n in W.nodes if n.type == 'BACKGROUND'); sk = W.nodes.new('ShaderNodeTexSky'); sk.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in [e.identifier for e in sk.bl_rna.properties['sky_type'].enum_items] else 'NISHITA'; sk.sun_disc = False; sk.sun_elevation = math.radians(42); sk.sun_rotation = math.radians(150); [W.links.remove(l) for l in bg.inputs[0].links]; W.links.new(sk.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = .11
    for o in W.nodes:
        if o.type == 'OUTPUT_WORLD': W.links.new(bg.outputs[0], o.inputs[0])
    for l in bpy.data.lights:
        if l.type == 'SUN': l.energy = 3.6; l.angle = .009; l.color = (1, .93, .82)
        elif l.type == 'AREA': l.energy = 0
    for m in bpy.data.materials:   # дымка под цвет неба, а не белая
        if m.use_nodes: [setattr(n.inputs[0], 'default_value', (.50, .60, .72, 1)) for n in m.node_tree.nodes if n.type == 'EMISSION' and n.outputs[0].links and n.outputs[0].links[0].to_node.type == 'MIX_SHADER']; [setattr(n.inputs[4], 'default_value', .75) for n in m.node_tree.nodes if n.type == 'MAP_RANGE']; [setattr(n.inputs[2], 'default_value', 14000) for n in m.node_tree.nodes if n.type == 'MAP_RANGE']
W, H = map(int, RES.split('x')); cy = sc.cycles; sc.render.engine = 'CYCLES'; cy.device = 'CPU'; cy.samples = int(SPP); cy.use_denoising = True; cy.max_bounces = 4; sc.render.threads_mode = 'FIXED'; sc.render.threads = 1
sc.view_settings.view_transform = 'AgX' if KIND == 'фото' else 'Standard'; sc.view_settings.exposure = .3 if KIND == 'фото' else -.15; sc.render.resolution_x, sc.render.resolution_y = W, H; sc.render.filepath = OUT_; import time; t0 = time.time(); bpy.ops.render.render(write_still=True); print('ok', KIND, VIEW, round(time.time()-t0), 'с')
