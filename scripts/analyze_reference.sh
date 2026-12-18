#!/data/data/com.termux/files/usr/bin/bash
# usage: analyze_reference.sh <reel-url> <workdir>
# Downloads the reel, prints specs, extracts all frames (in 6 s chunks so each
# call stays under the exec limit; re-run until "frames done"), finds cuts and
# extracts the audio. Safe to re-run: finished parts are skipped.
set -e
URL=${1%%\?*}; W=${2:?workdir}; mkdir -p "$W/frames"; cd "$W"
[ -s reel.mp4 ] || timeout -s KILL 27 python -m yt_dlp --no-playlist -f 'bv*+ba/b' --merge-output-format mp4 -o 'reel.%(ext)s' "$URL" >/dev/null
ffprobe -v error -show_entries format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames -of default=nw=1 reel.mp4
FPS=$(ffprobe -v error -select_streams v:0 -show_entries stream=r_frame_rate -of csv=p=0 reel.mp4 | awk -F/ '{printf "%d",$1/$2}')
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 reel.mp4)
N=$((FPS*6)); SEGS=$(awk "BEGIN{print int($DUR/6)+1}")
for s in $(seq 0 $((SEGS-1))); do
  [ -f frames/.done_$s ] && continue
  ( timeout -s KILL 25 ffmpeg -nostdin -v error -y -ss $((s*6)) -i reel.mp4 -map 0:v:0 -frames:v $N -q:v 2 \
      -start_number $((s*N+1)) frames/frame_%04d.jpg && touch frames/.done_$s ) &
done; wait
[ $(ls frames/.done_* | wc -l) -ge $SEGS ] && echo "frames done: $(ls frames/*.jpg | wc -l)" || echo "frames pending: re-run"
[ -s audio.m4a ] || ffmpeg -nostdin -v error -y -i reel.mp4 -vn -c:a copy audio.m4a
# cuts: scene score over the extracted frames (low res, fast)
if [ ! -s cuts.txt ] && [ $(ls frames/.done_* | wc -l) -ge $SEGS ]; then
  timeout -s KILL 25 ffmpeg -nostdin -v error -framerate $FPS -i frames/frame_%04d.jpg \
    -vf "scale=192:-2,select='gt(scene,0)',metadata=print:key=lavfi.scene_score:file=scores.txt" -f null -
  python - "$FPS" <<'PY'
import re,sys
fps=int(sys.argv[1]); t=None; cuts=[]
for l in open('scores.txt'):
    m=re.search(r'pts_time:([\d.]+)',l)
    if m: t=float(m.group(1))
    m=re.search(r'scene_score=([\d.]+)',l)
    if m and float(m.group(1))>0.3: cuts.append(round(t*fps)+1)
out=[c for i,c in enumerate(cuts) if i==0 or c-cuts[i-1]>2]
open('cuts.txt','w').write(' '.join(map(str,out))+'\n'); print(len(out),'cuts:',*out)
PY
fi
