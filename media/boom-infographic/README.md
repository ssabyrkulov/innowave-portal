# Боомское ущелье: инфографика с озвучкой

Ролик для презентации министру по проекту автономного солнечного освещения
Боомского ущелья (км 101 — км 172). Цифры взяты из презентации
«Boom_prezentaciya_proekta_3.pdf».

- `out/boom-infographic-v5.mp4` — актуальная версия: как v4, но в первой 3D-вставке вместо двух статичных кадров «Устройство» — разнесённый вид и сборка светильника (`public/real/lamp-exploded.mp4`, 10 с).
- `out/boom-infographic-v4.mp4` — все 3D-вставки фотореалистичные (Blender/Cycles): светильник и сцена дороги в ущелье (`public/real/road/`, `blender/road_scene.py`).
- `out/boom-infographic-v3.mp4` — как v2, но в первой 3D-вставке фотореалистичный светильник.
- `out/boom-infographic-v2.mp4` — предыдущая версия, 2:05: озвучка ускорена в 1,35 раза (`public/fast/`),
  добавлены 4 вставки с 3D-моделью опоры по паспорту BCT-SESM-1.0 (`src/PoleModel.jsx`, рендеры в `public/tr/pm/`).
- `out/boom-infographic-final.mp4` — первая версия, 2:09.
- `src/Video.jsx` — 8 сцен анимации (Remotion), длительности в объекте `D`,
  привязка анимации к словам диктора через `T(секунды)`.
- `public/s1.mp3 … s8.mp3` — озвучка по сценам (ElevenLabs, голос Maximus).
- `public/music.mp3` — фоновая музыка (ElevenLabs Music), 132 с.

## Пересборка

```bash
npm install
npx remotion render src/index.jsx Boom out/boom-infographic-voice.mp4
```

Наложение музыки ровным уровнем (без приглушения под голосом):

```bash
ffmpeg -i out/boom-infographic-voice.mp4 -i public/music.mp3 -filter_complex "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[v];[1:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:129.17,volume=0.14,afade=t=in:d=2,afade=t=out:st=124.2:d=5[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.9[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k out/boom-infographic-final.mp4
```

Если сменилась озвучка сцены: замените `public/sN.mp3`, поправьте длительность
сцены в `D` (15 кадров до голоса + длина голоса + ~30 кадров паузы) и моменты `T(...)`.
