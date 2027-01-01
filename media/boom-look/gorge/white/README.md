# Белый объясняющий пролёт над всей трассой
Свет и тени рельефа считаются заранее (`bake.py`), кадры рисует three.js в Chromium без видеокарты: около 4 кадров Full HD в секунду на 4 ядрах.
Тексты, остановки и скорость камеры: `story.js`. Сцена, подписи, камера: `app.js`. Места под опоры: `../schema.npz`, `../place.npz`.
```
python3 bake.py DATA W && python3 objects.py DATA .. W     # DATA из ../tiles.py, W: рабочая папка с этими же файлами и three.module.js (three 0.170)
python3 -c "import numpy as np;d=np.load('W/g20.npz');np.r_[np.float32(d['x0']),np.float32(d['y0']),d['Z'].astype('f4').ravel()].tofile('W/g20.bin')"
node W/shot.js W/t 30 0 1 25,91.5          # отдельные кадры по секундам
for k in 0 1 2 3; do node W/shot.js W/fr 30 $k 4 & done; wait
python3 music.py W/music.wav
ffmpeg -framerate 30 -i W/fr/%05d.jpg -i W/music.wav -c:v libx264 -crf 19 -pix_fmt yuv420p -c:a aac -shortest out.mp4
```
Опоры стоят через 25 м там, где край дороги не красный; на красных местах их нет. Мост показан насыпью: его конструкции на снимке не видно.
