B=/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell
mkdir -p public/tr/pm
for s in lamp-orbit lamp-macro lamp-explode panel-under panel mast arms hero on span-top span-drive span-side row-dolly row-tele row-low; do
  npx remotion render src/index.jsx PoleModel public/tr/pm/$s.mp4 --props="{\"shot\":\"$s\"}" --gl=angle --browser-executable=$B --concurrency=4 --log=error 2>&1 | grep -iv "webpack\|cache\|memory\|docker\|cgroup\|lower amount" | tail -2
  echo done $s
done
