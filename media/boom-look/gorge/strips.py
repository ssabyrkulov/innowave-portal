"""Снимок, выпрямленный вдоль всей трассы: python3 strips.py TILES OUT НАЧАЛО_КМ КОНЕЦ_КМ -> n###.npy (±150 м, 0,5 м, шаг 1 м) и w###.npy (±450 м, 1,5 м, шаг 2 м) по 1 км"""
import sys; from axis import *
T, OUT, A, B = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); os.makedirs(T, exist_ok=True); os.makedirs(OUT, exist_ok=True); pool = ThreadPoolExecutor(6)
for km in range(A, B):
    if os.path.exists(f'{OUT}/w{km}.npy'): continue
    S = np.arange((km-101)*1000., (km-100)*1000.); S = S[S < s[-1]-2]
    if not len(S): break
    a = np.arange(-150, 150, .5); np.save(f'{OUT}/n{km}.npy', sample(T, W(S[:, None], a[None]), 18, pool)); a = np.arange(-450, 450, 1.5); np.save(f'{OUT}/w{km}.npy', sample(T, W(S[::2][:, None], a[None]), 17, pool)); print(km, flush=True)
