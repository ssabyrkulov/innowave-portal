"""Широкие листы ±450 м: python3 wide.py STRIPS OUT mask|- км... (mask = папка масок воды)"""
import sys; from axis import *; from PIL import ImageDraw
D, OUT, MK, K = sys.argv[1], sys.argv[2], sys.argv[3], [int(k) for k in sys.argv[4:]]; W_ = Image.new('RGB', (len(K)*306, 1016)); d = ImageDraw.Draw(W_)
for i, k in enumerate(K):
    a = np.load(f'{D}/w{k}.npy'); L = len(a)*2
    if MK != '-': m = np.load(f'{MK}/m{k}.npy'); e = m ^ __import__('scipy.ndimage').ndimage.binary_erosion(m, iterations=1); a = a.copy(); a[e] = (255, 0, 160)
    W_.paste(Image.fromarray(a[::-1]).resize((300, L), 1), (i*306, 1016-L)); d.text((i*306+2, 2), f'km {k}', fill='white'); [d.text((i*306+282, 1016-y-6), str(y), fill='yellow') for y in range(100, L, 100)]; [d.text((i*306+(o+450)//3-8, 2), str(o), fill='cyan') for o in (-300, -150, 150, 300)]
W_.save(OUT, quality=90)
