#!/data/data/com.termux/files/usr/bin/bash
# usage: contact_sheet.sh <video> <out.jpg> <frame> [frame...]   (1-based frame numbers, 30 fps)
V=$1; O=$2; shift 2; T=$(mktemp -d); i=0; FPS=${FPS:-30}
for f in "$@"; do i=$((i+1)); ffmpeg -nostdin -v error -y -ss $(awk "BEGIN{print ($f-1)/$FPS+0.001}") -i "$V" -frames:v 1 -vf scale=130:-2 $T/$(printf %02d $i).png & [ $((i%8)) = 0 ] && wait; done; wait
C=$(( i<9 ? i : 9 )); R=$(( (i+C-1)/C ))
ffmpeg -nostdin -v error -y -i $T/%02d.png -vf tile=${C}x${R},format=yuvj420p -frames:v 1 -q:v 5 "$O"; rm -rf $T; ls -la "$O"
