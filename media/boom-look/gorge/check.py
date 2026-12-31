"""Числовая проверка квадратов: стыки, ступеньки воды, дорога над водой. python3 check.py DATA"""
import sys; from axis import *; D = sys.argv[1]; L = dict(np.load(D+'/line.npz')); N = {tuple(t): dict(np.load(f'{D}/near/{t[0]}_{t[1]}.npz')) for t in L['near']}; e = []; w = []; st = []
for (i, j), d in N.items():
    for (a, b), x, y in (((i+1, j), np.s_[:, -1], np.s_[:, 0]), ((i, j+1), np.s_[-1], np.s_[0])):
        if (a, b) in N: q = N[(a, b)]; k = (d['sd'][x] < 9); e.append((np.abs(d['Z'][x]-q['Z'][y]).max(), (i, j))); w.append((np.abs(d['L'][x]-q['L'][y])[k].max() if k.any() else 0, (i, j)))
    m = d['sd'] < 9
    for ax in (0, 1): g = np.abs(np.diff(d['L'], axis=ax)); mm = m[1:] & m[:-1] if ax == 0 else m[:, 1:] & m[:, :-1]; st.append((g[mm].max() if mm.any() else 0, (i, j)))
print('квадратов', len(N), 'пустых значений', sum(int(np.isnan(d['Z']).sum()) for d in N.values())); print('стык земли, м', sorted(e)[-3:]); print('стык воды', sorted(w)[-3:]); print('ступенька воды на 5 м', sorted(st)[-6:], 'больше 0,5 м:', sum(a > .5 for a, _ in st))
