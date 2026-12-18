#!/usr/bin/env python
"""make_title.py title.json -> <out_dir>/title.mp4 : year text on one line, photo tiles appearing one by one.
title.json: {"text":"2026","photos":[paths...],"exclude":[],"out_dir":"title","frames":230,"fps":30,
             "bar_start":0.26,"bar":1.845,"sub":0.2306,"cols":2,"rows":4,"font":"/system/fonts/DroidSans-Bold.ttf"}
Digit d starts at bar_start+d*bar; its tiles appear every `sub` seconds. A zoom pulse hits each digit start."""
import json, os, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageOps
C = json.load(open(sys.argv[1])); W, H = 720, 1280; FPS = C.get("fps", 30); NF = C.get("frames", 230)
OUT = C.get("out_dir", "title"); os.makedirs(OUT, exist_ok=True); TXT = C["text"]; STROKE = 9
FONT = C.get("font", "/system/fonts/DroidSans-Bold.ttf"); size = 320
while True:
    f = ImageFont.truetype(FONT, size); bb = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), TXT, font=f, stroke_width=STROKE)
    if bb[2] - bb[0] <= 620: break
    size -= 4
x0 = (W - (bb[2] - bb[0])) // 2 - bb[0]; y0 = (H - (bb[3] - bb[1])) // 2 - bb[1]
mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).text((x0, y0), TXT, font=f, fill=255, stroke_width=STROKE, stroke_fill=255)
boxes = []
for i, ch in enumerate(TXT):
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).text((x0 + f.getlength(TXT[:i]), y0), ch, font=f, fill=255, stroke_width=STROKE, stroke_fill=255); boxes.append(m.getbbox())
ex = set(C.get("exclude", [])); photos = [p for p in C["photos"] if os.path.basename(p) not in ex]
random.seed(C.get("seed", 26)); random.shuffle(photos)
COLS, ROWS = C.get("cols", 2), C.get("rows", 4); tiles = []
for d, (l, t, r, b) in enumerate(boxes):
    cw, rh = (r - l) / COLS, (b - t) / ROWS
    for ry in range(ROWS):
        for cx in range(COLS):
            tiles.append((d, int(l + cx * cw), int(t + ry * rh), int(l + (cx + 1) * cw) + 1, int(t + (ry + 1) * rh) + 1))
imgs = [ImageOps.fit(ImageOps.exif_transpose(Image.open(photos[k % len(photos)])).convert("RGB"), (r - l, b - t)) for k, (d, l, t, r, b) in enumerate(tiles)]
ev = [int(round((C.get("bar_start", 0.26) + C.get("bar", 1.845) * d + C.get("sub", 0.2306) * (k % (COLS * ROWS))) * FPS)) for k, (d, *_ ) in enumerate(tiles)]
layer = Image.new("RGB", (W, H)); black = Image.new("RGB", (W, H)); last = f"{OUT}/st_000.png"; black.save(last)
lst = open(f"{OUT}/list.txt", "w"); prev = 0
for n, tt in enumerate(sorted(set(ev))):
    lst.write(f"file '{os.path.abspath(last)}'\nduration {(tt-prev)/FPS:.6f}\n")
    for k in range(len(tiles)):
        if ev[k] == tt: layer.paste(imgs[k], tiles[k][1:3])
    last = f"{OUT}/st_{n+1:03d}.png"; Image.composite(layer, black, mask).save(last, compress_level=1); prev = tt
lst.write(f"file '{os.path.abspath(last)}'\nduration {(NF-prev)/FPS:.6f}\nfile '{os.path.abspath(last)}'\n"); lst.close()
starts = sorted({e for k, e in enumerate(ev) if k % (COLS * ROWS) == 0})
Z = "1.0+0.05*n/%d+0.035*(%s)" % (NF, "+".join(f"gte(n,{s})*exp(-(n-{s})/4)" for s in starts))
vf = f"fps={FPS},scale=w='trunc({W}*({Z})/2)*2':h='trunc({H}*({Z})/2)*2':eval=frame,crop={W}:{H},setsar=1,format=yuv420p"
subprocess.run(["timeout", "-s", "KILL", "27", "ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt",
                "-vf", vf, "-frames:v", str(NF), "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-r", str(FPS), "-an", f"{OUT}/title.mp4"], check=True)
print(len(tiles), "tiles, font", size, "-> ", f"{OUT}/title.mp4")
