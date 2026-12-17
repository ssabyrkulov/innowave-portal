P=/tmp/claude-0/s/888223475182/scratchpad/bvenv/bin/python
O=../out/real
for a in "hero 0" "top 0" "bottom 0" "bottom 1" "macro 1" "side 0"; do set -- $a
  $P lamp_bct_sesm.py --shot $1 --on $2 --res 1920x1080 --samples 64 --out $O/lamp_$1_$2.png >/dev/null 2>&1; echo still $1 $2; done
mkdir -p $O/turn
$P lamp_bct_sesm.py --shot turn --res 1280x720 --samples 32 --frames 1-120 --out $O/turn/f####.png >/dev/null 2>&1
echo turn done
