#!/bin/bash
# плавность: bash smooth.sh КАДРЫ ИМЯ FPS OUT  — достраивает промежуточные кадры до 24 в секунду
mkdir -p "$4/$2"; n=$(ls "$1" | grep -E "^$2[0-9]{4}\.png$" | head -1 | sed -E "s/^$2([0-9]{4}).*/\1/"); ffmpeg -y -loglevel error -framerate "$3" -start_number "$((10#$n))" -i "$1/$2%04d.png" -vf "minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none" -threads 1 -q:v 2 "$4/$2/%05d.jpg"; echo "$((10#$n)) $3" > "$4/$2/start"
