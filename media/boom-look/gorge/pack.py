"""Сводит разметку в один файл: python3 pack.py road.npz rail.npz MASKDIR trace.npz"""
import sys; from axis import *; from scipy import ndimage as ndi
r, q, M, OUT = np.load(sys.argv[1]), np.load(sys.argv[2]), sys.argv[3], sys.argv[4]; S = np.arange(-600., s[-1]-5, 5.); g = ndi.gaussian_filter1d
c = np.interp(S, r['s'], g(r['c'], 3)); h = np.interp(S, r['s'], g(ndi.median_filter(r['h'], 9), 5)); md = np.interp(S, *zip((-600, .5), (9000, .5), (10000, 1), (19000, .6), (19600, .5), (19680, 0), (20440, 0), (20500, .5), (31000, .7), (34000, 1.4), (67600, 1.5), (67680, 0), (71000, 0)))
K = sorted(int(f[1:-4]) for f in os.listdir(M) if f[0] == 'm'); m = np.concatenate([np.load(f'{M}/m{k}.npy') for k in K]); P = np.load(f'{M}/river.npy'); np.savez_compressed(OUT, s=S, c=c, h=h, md=md, rs=q['s'], ro=q['o'], path=P, water=np.packbits(m, axis=1), wshape=m.shape); print(m.shape, os.path.getsize(OUT)//1024, 'КБ')
j = np.sign(P[:, 1]-np.interp(P[:, 0], S, c)); print('мосты через реку, км:', (101+P[1:][j[1:] != j[:-1], 0]/1000).round(2))
