"""Подписи и звук к пролёту: python3 title.py FRAMES OUT.mp4 MUSIC.mp3"""
import sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
src, out, music = sys.argv[1:4]; FPS, N, W, H = 24, 216, 1080, 1920; f = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 80)
INK, SUB = (36, 39, 44), (163, 161, 156)
# (начало, конец, вторая строка с, строка 1, строка 2)
C = [(.25, 2.0, .95, 'Боомское ущелье.', '71 километр дороги.'), (4.5, 6.75, 5.3, 'Слева скала.', 'Справа река.'), (6.85, 9.1, 7.6, 'По краям не встать.', 'Ставим посередине.')]
e = lambda x: 1-(1-min(max(x, 0), 1))**3
def line(im, txt, y, t0, t, col, end):
    a = e((t-t0)/.35); z = 1-e((t-end)/.25)
    if a <= 0 or z <= 0: return
    L = Image.new('RGBA', (W, 110), (0, 0, 0, 0)); ImageDraw.Draw(L).text((W/2, 55+(1-a)*95), txt, font=f, fill=col+(int(255*z),), anchor='mm'); im.alpha_composite(L, (0, y-55))
sr = 44100; n = int(N/FPS*sr); t = np.arange(n)/sr; rng = np.random.default_rng(1); w = rng.standard_normal(n)
# свист пролёта и щелчки, когда встают опоры
sp = np.fft.rfft(w); fr = np.fft.rfftfreq(n, 1/sr); lo = np.fft.irfft(sp*np.exp(-(fr/260)**2), n); hi = np.fft.irfft(sp*np.exp(-((fr-900)/500)**2), n); g = np.exp(-((t-3.1)/.75)**2); snd = .5*g*lo/abs(lo).max()+.28*np.exp(-((t-3.4)/.5)**2)*hi/abs(hi).max()
for k in range(16):
    u = t-(4.85+max(0, k*25-40)/420*1.6); m = u > 0; snd[m] += .16*.86**k*np.sin(2*np.pi*(150*u[m]+30*(1-np.exp(-u[m]*40))))*np.exp(-u[m]*34)
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', src+'/fx.wav'], input=snd.astype(np.float32).tobytes(), check=True)
p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', src+'/fx.wav', '-i', music, '-filter_complex', '[2:a]volume=0.45,afade=t=in:d=0.4,afade=t=out:st=8:d=1[m];[1:a][m]amix=2:normalize=0,alimiter=limit=0.9[a]', '-map', '0:v', '-map', '[a]', '-t', '9', '-c:v', 'libx264', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
for k in range(N):
    im = Image.open(f'{src}/{k:04d}.png').convert('RGBA').resize((W, H), Image.LANCZOS); t_ = k/FPS
    for a, b, c, x, y in C:
        q = e((t_-c)/.3); line(im, x, 236, a, t_, tuple(int(INK[i]+(SUB[i]-INK[i])*q) for i in range(3)), b); line(im, y, 336, c, t_, INK, b)
    p.stdin.write(im.convert('RGB').tobytes())
p.stdin.close(); p.wait()
