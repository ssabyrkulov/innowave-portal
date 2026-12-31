"""Голос поверх ролика: python3 voice_mix.py РОЛИК.mp4 ПАПКА_ФРАЗ СДВИГ OUT.mp4   (фразы 000.mp3… со сдвигом номера, места из VOICE-story.md; рядом пишет OUT.voice.mp3)
Паузы внутри фраз ужаты, фраза ускоряется только если не влезает, музыка под голосом тише"""
import sys, re, subprocess, os, numpy as np
FILM, D, OFF, OUT = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]; SR = 44100
def dec(f, ch=1, af='anull'): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-af', af, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, ch).astype(float)
env = lambda x, w=882: np.sqrt(np.convolve(x**2, np.ones(w)/w, 'same'))
def clean(x):   # обрезать края, паузы длиннее 0,3 с ужать до 0,3
    e = env(x); on = e > .06*np.percentile(e, 95); i = np.where(on)[0]; a, b = max(0, i[0]-900), min(len(x), i[-1]+3000); x, on = x[a:b], on[a:b]; P = []; k = 0; M = int(.30*SR)
    while k < len(x):
        j = k
        while j < len(x) and on[j] == on[k]: j += 1
        s = x[k:j]
        if not on[k] and j-k > M and k and j < len(x): h = M//2; f = np.linspace(1, 0, 400); p, q = s[:h].copy(), s[-h:].copy(); p[-400:] *= f; q[:400] *= f[::-1]; s = np.concatenate([p, q])
        P.append(s); k = j
    x = np.concatenate(P); return x/np.sqrt(np.mean(x[env(x) > .02*abs(x).max()]**2))*.12
R = [l.split('|') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'VOICE-story.md')) if re.match(r'\| \d', l)]
T = []
for r in R: m, c = r[1].strip().split(':'); T.append((int(m)*60+float(c.replace(',', '.')), float(r[2].replace(',', '.'))))
m = dec(FILM, 2); n = len(m); V = np.zeros(n); end = 0
for i, (a, w) in enumerate(T):
    x = clean(dec(f'{D}/{OFF+i:03d}.mp3')[:, 0]); lim = a+w+(.25 if i+1 < len(T) else -.6); st = max(a+.08, end+.12); k = max(1.04, len(x)/SR/(lim-st))
    if k > 1.27: print('! тесно', i, round(k, 2))
    k = min(k, 1.3); x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', f'atempo={k:.4f}', '-f', 'f32le', '-'], input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32); j = int(st*SR); x = x[:n-j]; V[j:j+len(x)] += x; end = st+len(x)/SR; print(f'{i:2d} {st:6.2f}-{end:6.2f} x{k:.2f} окно до {a+w:.2f}')
on = np.zeros(n); k = int(.1*SR); g = env(V[::100], 9) > .008
g = np.convolve(g, np.ones(180), 'same') > 0; g = np.convolve(g, np.ones(90)/90, 'same'); duck = np.interp(np.arange(n), np.arange(len(g))*100, 1-.70*g)
Y = m*.8*duck[:, None]+V[:, None]*1.6; w = lambda f, y, c: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', str(c), '-i', '-']+f, input=y.astype(np.float32).tobytes(), check=True)
w(['-b:a', '128k', OUT[:-4]+'.voice.mp3'], V*2, 1)
w(['-i', FILM, '-map', '1:v', '-map', '0:a', '-c:v', 'copy', '-af', 'loudnorm=I=-15:TP=-1.5:LRA=11', '-ar', '44100', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', OUT], Y, 2)
s = V != 0; print('голос громче музыки под ним, дБ:', round(20*np.log10(np.sqrt(np.mean((V[s]*1.6)**2))/np.sqrt(np.mean((m[s]*.8*duck[s][:, None])**2))), 1))
