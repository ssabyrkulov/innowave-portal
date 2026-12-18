# Реалистичная модель светильника BCT-SESM-1.0 (Blender / Cycles)

`lamp_bct_sesm.py` строит голову светильника по паспорту (`../ref/BCT-SESM-1.0-datasheet.pdf`):
1117,8 × 323,8 × 109,4 мм, оребрённый алюминиевый радиатор, 4 модуля по 120 LED (корпус 5730),
крышка из поликарбоната, прозрачные боковые рейки, хвостовик с хомутом на кронштейн Ø60.
Студия: тёмная циклорама, софтбоксы, Cycles + шумоподавление, AgX.

```bash
pip install bpy            # Blender как модуль Python (3.13)
python lamp_bct_sesm.py --shot hero --res 1920x1080 --samples 64 --out ../out/real/lamp_hero_0.png
python lamp_bct_sesm.py --shot macro --on 1 --out ../out/real/lamp_macro_1.png      # --on 1: LED горят
python lamp_bct_sesm.py --shot turn --res 1280x720 --samples 32 --frames 1-120 --out ../out/real/turn/f####.png
```
Кадры: `hero`, `top`, `bottom`, `side`, `macro`, `turn` (облёт сверху вниз, LED загораются на 70–92 кадре).
`render_real.sh` рендерит всё подряд.

## Разнесённый вид и сборка (240 кадров, 24 кадр/с)
```bash
python lamp_bct_sesm.py --norender --blend base.blend
python make_local.py base.blend anim.py lamp_exploded.blend
python render_exploded.py lamp_exploded.blend ../out/real/exploded/f####.png 1-240   # 1280x720, 32 spp
ffmpeg -framerate 24 -i ../out/real/exploded/f%04d.png -c:v libx264 -crf 18 -pix_fmt yuv420p ../out/real/lamp-exploded.mp4
```
`render_exploded.py` скрывает софтбоксы от камеры и делает циклораму матовой (иначе блики на фоне при ракурсах снизу).
