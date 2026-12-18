#!/bin/bash
# Кадры out/real/road/<shot>/f####.jpg → public/real/road/<shot>.mp4: апскейл до 1080p и мягкое свечение светильников
cd "$(dirname "$0")/.."; mkdir -p public/real/road
for d in out/real/road/*/; do
  shot=$(basename $d); first=$(ls $d | head -1 | tr -dc 0-9 | sed 's/^0*//'); first=${first:-0}
  ffmpeg -y -loglevel error -framerate 30 -start_number $first -i $d/f%04d.jpg \
    -vf "scale=1920:1080:flags=lanczos,format=gbrp,split[a][b];[b]curves=all='0/0 0.8/0 1/1',gblur=sigma=18[g];[a][g]blend=all_mode=screen,format=yuv420p" \
    -c:v libx264 -crf 18 -preset slow -movflags +faststart public/real/road/$shot.mp4 && echo "$shot $(ls $d | wc -l) frames"
done
