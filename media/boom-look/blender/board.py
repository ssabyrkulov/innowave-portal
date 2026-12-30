"""Кадры раскадровки по SCRIPT-v3: BOOM=fly.npz python board.py PREPDIR LAND.png OUTDIR 1,2 1280x720 SPP"""
import sys, json
from look import *
import points as T
PP, LAND = sys.argv[-6:-4]; L_ = lambda km: np.load(f'{PP}/{km}.npz')
def earth():
    sc = setup('#12161e', sun=3.0, world=.05); m = mat('earth', '#ffffff', .85); n = m.node_tree; i = n.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.abspath(LAND)); n.links.new(i.outputs[0], n.nodes['Principled BSDF'].inputs['Base Color'])
    U, V = 256, 128; v = lambda lo, la, r=1: (r*math.cos(la)*math.cos(lo), r*math.cos(la)*math.sin(lo), r*math.sin(la)); P = [v(2*math.pi*a/U-math.pi, math.pi*b/V-math.pi/2) for b in range(V+1) for a in range(U+1)]; Fc = [(b*(U+1)+a, b*(U+1)+a+1, (b+1)*(U+1)+a+1, (b+1)*(U+1)+a) for b in range(V) for a in range(U)]
    o = mesh('earth', P, Fc, [m]); uv = o.data.uv_layers.new(); uv.data.foreach_set('uv', [c for f_ in Fc for k in f_ for c in ((k % (U+1))/U, (k//(U+1))/V)])
    R = math.radians; K = Vector(v(R(75.9), R(42.6))); S_ = Vector(v(R(-4), R(16))); bpy.data.objects['sun'].rotation_euler = S_.to_track_quat('Z', 'Y').to_euler(); bpy.data.objects['sun'].data.angle = R(3)
    ball(tuple(K*1.004), .013, M.aglow); c = Vector(v(R(48), R(30), 3.7)); camera(sc, tuple(c), (0, 0, 0), 62); return sc, {'kg': tuple(K*1.01)}
def over(night, lit=(0, 1), low=False, red=0):
    sc, lab = whole(night, ex=1., lit=lit)
    if red:
        p = M.pts; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        for d in np.linspace(.6, s[-1]-.6, 36): q = [np.interp(d, s, p[:, i]) for i in range(3)]; box((q[0], q[1], q[2]+.35), (.62, .62, .72), M.red, .04)
    camera(sc, (-13, -66, 60), (3.2, 1.2, 0), 70); return sc, {'k101': lab['k101'], 'k172': lab['k172']}
def lake(lit):
    sc, lab = whole(True, (30, 95), lit=lit, ex=1.); e = np.array(lab['k172']); camera(sc, tuple(e+[9.5, -7.5, 6.6]), tuple(e+[-15, 3.6, -.2]), 50); return sc, {}
pt = lambda km, **k: (lambda r: (r[0], {}))(T.build(L_(km), **k))
hi = lambda z=25, back=58, ty=4, lens=46, o=-.8, ahead=270: (lambda P, wd: (P(-back, wd(0)[0]*o)+[0, 0, z], P(ahead, 6)+[0, 0, ty], lens))
F = {1: earth, 2: lambda: pt(131, mode='none', sky='night', traffic=[(16, 1, None)], view=hi(14, 26, 0, 44)), 3: lambda: over(False, (0, .62)), 4: lambda: over(False, red=1),
 5: lambda: pt(131, mode='first', traffic=False, view=hi(15, 30, 8, 40, .2, 190)), 6: lambda: pt(131, mode='bad', view=hi(25, 58, 4)), 7: lambda: pt(131, view=hi(27, 60, 2, 46, -1.2)),
 8: lambda: pt(141, sky='dusk', view=lambda P, wd: (P(-9.5, 5.6)+[0, 0, 13.9], P(6, -.6)+[0, 0, 10.6], 36), lamps=16), 
 10: lambda: pt(161, sky='night', lamps=60, traffic=[(26, .5, None), (75, 1, None), (62, -1, None), (150, -.5, None)], view=lambda P, wd: (P(-6, 5.2)+[0, 0, 2.6], P(120, 2.6)+[0, 0, 7.5], 34)),
 11: lambda: pt(171, mode='zigzag', sky='night', lamps=40, traffic=[(40, 1, None), (120, -1, None), (210, 1, None)], view=hi(17, 46, 0, 42, -.9, 170)), 12: lambda: lake((0, 0)), 13: lambda: lake((.55, 1)), 14: lambda: over(True), 15: lambda: lake((0, 1))}
def nine(): sc, lab = f5(); camera(sc, (3.4, -12.4, 6.4), (0, 0, 3.35), 72); return sc, lab
F[9] = nine
if __name__ == '__main__':
    run(F)
