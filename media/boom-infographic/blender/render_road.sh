#!/bin/bash
# Рендер фотореалистичных 3D-вставок дороги для ролика Boom (кадры = from..from+len-1 из src/Video.jsx)
# usage: bash render_road.sh /path/to/lamp.blend
cd "$(dirname "$0")"
LAMP=${1:-/tmp/lamp.blend}; PY=${PY:-python}; OUT=../out/real/road
for spec in panel-under:20-85 arms:10-75 row-dolly:20-109 span-top:42-119 span-side:6-77 span-drive:20-103 row-tele:0-83 row-low:10-75; do
  shot=${spec%%:*}; fr=${spec##*:}; mkdir -p $OUT/$shot
  $PY -W ignore road_scene.py --lamp "$LAMP" --shot $shot --frames $fr --res 960x540 --samples 16 --out $OUT/$shot/f####.jpg > $OUT/$shot.log 2>&1
  echo "$shot done $(ls $OUT/$shot | wc -l)" >> $OUT/render.log
done
echo "all done" >> $OUT/render.log
