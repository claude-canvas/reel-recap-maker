#!/data/data/com.termux/files/usr/bin/bash
# usage: strip.sh <video> <out.png>  -> 7 frames (4%..97%) labelled "V<id> <sec>", 770x196
f=$1; o=$2; F=${FONT:-/system/fonts/DroidSans-Bold.ttf}
d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
id=$(basename "$f" | sed -E 's/.*WA0*([0-9]+).*/\1/'); tmp=$(mktemp -d); k=0
for p in 0.04 0.2 0.36 0.52 0.68 0.84 0.97; do k=$((k+1)); s=$(awk "BEGIN{printf \"%.1f\", $d*$p}")
  ffmpeg -nostdin -v error -y -ss $s -i "$f" -frames:v 1 -vf "scale=110:196:force_original_aspect_ratio=decrease,pad=110:196:(ow-iw)/2:(oh-ih)/2,drawtext=fontfile=$F:text='V$id $s':x=2:y=2:fontsize=15:fontcolor=yellow:box=1:boxcolor=black" $tmp/$k.png &
done; wait
ffmpeg -nostdin -v error -y -i $tmp/%d.png -vf tile=7x1 -frames:v 1 "$o"; rm -rf $tmp
