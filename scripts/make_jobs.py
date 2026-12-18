#!/usr/bin/env python
"""make_jobs.py plan.json -> jobs.json (one ffmpeg command per shot).

Shot entries (one per gap between consecutive `boundaries`):
  {"src":"V32","start":1.7}          video clip from 1.7 s (landscape -> framed over blur)
  {"src":"I13"}                      photo with slow zoom (landscape -> framed over blur)
  {"src":"I71","mode":"grow"}        photo grows 40%->100% over 8 frames on a blurred copy
  {"src":"I13","mode":"end"}         photo framed over blur, fades out over the last 10 frames
  {"hero":"HERO1"}                   base clip + stacked pop-ups, defined in "heroes"
"""
import glob, json, os, subprocess, sys

P = json.load(open(sys.argv[1]))
W, H = P.get("size", [720, 1280]); FPS = P.get("fps", 30)
OUT = os.path.expanduser(P.get("out_dir", "seg")); os.makedirs(OUT, exist_ok=True)
DIRS = P["media_dirs"]; PAT = P.get("id_glob", {"V": "VID-*-WA{n:04d}.*", "I": "IMG-*-WA{n:04d}.*"})
POS = P.get("popup_positions", [[330, 110], [40, 390], [350, 670], [50, 950]])
PW = P.get("popup_width", 340)
ENC = f"-c:v libx264 -preset veryfast -crf 19 -pix_fmt yuv420p -r {FPS} -an -movflags +faststart"
VF = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,unsharp=5:5:0.5"
BLUR = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=20:2,eq=brightness=-0.08"

def src(k):
    for d in DIRS:
        hit = glob.glob(os.path.join(d, PAT[k[0]].format(n=int(k[1:]))))
        if hit: return hit[0]
    raise SystemExit(f"media {k} not found in {DIRS}")

def is_land(p):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split(",")
    return int(o[0]) > int(o[1])

B = P["boundaries"]; S = P["shots"]
assert len(S) == len(B) - 1, f"{len(S)} shots for {len(B)-1} gaps"
jobs = []
for i, sh in enumerate(S):
    N = B[i + 1] - B[i]; out = f"{OUT}/s{i+1:03d}.mp4"
    if "hero" in sh:
        h = P["heroes"][sh["hero"]]
        ins = f'-ss {h["start"]} -i "{src(h["src"])}"'; fc = f"[0:v]{VF}[v0]"; last = "v0"
        for j, (fr, pk) in enumerate(h["popups"]):
            if ":" in pk:
                pid, pss = pk.split(":"); ins += f' -ss {pss} -i "{src(pid)}"'
            else:
                ins += f' -loop 1 -framerate {FPS} -i "{src(pk)}"'
            x, y = POS[j % len(POS)]
            fc += (f";[{j+1}:v]fps={FPS},scale={PW}:-2,pad=iw+10:ih+10:5:5:white,setsar=1[p{j}]"
                   f";[{last}][p{j}]overlay={x}:{y}:enable=gte(n\\,{fr}):eof_action=pass[o{j}]"); last = f"o{j}"
        cmd = f'ffmpeg -nostdin -v error -y {ins} -filter_complex "{fc}" -map "[{last}]" -frames:v {N} {ENC} {out}'
    else:
        k = sh["src"]; p = src(k); mode = sh.get("mode")
        if k[0] == "V":
            if is_land(p):
                fc = f"[0:v]fps={FPS},split[a][b];[a]{BLUR}[bg];[b]scale={int(W*1.25)}:-2,crop={W}:ih,unsharp=5:5:0.5[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1"
                cmd = f'ffmpeg -nostdin -v error -y -ss {sh["start"]} -i "{p}" -filter_complex "{fc}" -frames:v {N} {ENC} {out}'
            else:
                cmd = f'ffmpeg -nostdin -v error -y -ss {sh["start"]} -i "{p}" -vf "{VF}" -frames:v {N} {ENC} {out}'
        elif mode in ("grow", "end") or is_land(p):
            fgw = f"{W}*min(1\\,0.4+0.6*n/8)" if mode == "grow" else f"{W}*(1.0+0.10*n/{N})"
            fade = f",fade=t=out:start_frame={N-10}:nb_frames=10" if mode == "end" else ""
            fc = f"[0:v]split[a][b];[a]{BLUR}[bg];[b]scale=w='{fgw}':h=-2:eval=frame[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1{fade}"
            cmd = f'ffmpeg -nostdin -v error -y -loop 1 -framerate {FPS} -i "{p}" -filter_complex "{fc}" -frames:v {N} {ENC} {out}'
        else:
            z = f"(1.0+0.08*n/{N})"
            fc = f"[0:v]scale=w='{int(W*1.1)}*{z}':h='{int(H*1.1)}*{z}':eval=frame:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
            cmd = f'ffmpeg -nostdin -v error -y -loop 1 -framerate {FPS} -i "{p}" -filter_complex "{fc}" -frames:v {N} {ENC} {out}'
    jobs.append([out, N, cmd])
json.dump(jobs, open(P.get("jobs_file", "jobs.json"), "w"), indent=0)
print(len(jobs), "jobs")
