#!/data/data/com.termux/files/usr/bin/bash
# usage: assemble.sh <workdir> <audio> <out.mp4>
# Concats title/title.mp4 + seg/s*.mp4 + seg/zz_end.mp4 (1 black frame), adds audio, prints frame count.
W=$1; A=$2; OUT=$3; cd "$W"
[ -s seg/zz_end.mp4 ] || ffmpeg -nostdin -v error -y -f lavfi -i color=black:s=720x1280:r=30 -frames:v 1 -c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r 30 seg/zz_end.mp4
{ echo "file 'title/title.mp4'"; for f in seg/s[0-9]*.mp4; do echo "file '$f'"; done; echo "file 'seg/zz_end.mp4'"; } > list.txt
timeout -s KILL 15 ffmpeg -nostdin -v error -y -f concat -safe 0 -i list.txt -c copy video_only.mp4
echo "frames: $(ffprobe -v error -count_packets -show_entries stream=nb_read_packets -of csv=p=0 video_only.mp4)"
timeout -s KILL 12 ffmpeg -nostdin -v error -y -i video_only.mp4 -i "$A" -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
ls -la "$OUT"; command -v termux-media-scan >/dev/null && termux-media-scan "$OUT" >/dev/null 2>&1
