---
name: reel-recap-maker
description: Recreate a fast-cut "year recap" reel (like an Instagram reel) from someone's own clips and photos on an Android phone through Termux. Use when the user shares a reference reel and wants the same style made from their footage, wants a reel's frames/cuts/audio analysed, or wants a picker page to choose which clips to keep, drop or feature.
---

# Reel recap maker

Turns a reference reel plus the user's own videos and photos into a matching
montage: same cut timing (so cuts land on the music), a photo-mosaic year title
that fills tile by tile on the beat, "hero" shots with stacked pop-ups, and the
reference audio. Everything renders on the phone with ffmpeg via a Termux MCP
`exec` tool. Previews travel back as small JPEG sheets.

## Ground rules (learned the hard way)

- **Exec calls die at ~30 s.** Never run one long ffmpeg job. Split work into
  small resumable units, run several in parallel inside ONE exec call, each
  wrapped in `timeout -s KILL 25`, and re-call until nothing is pending
  (`run_jobs.py` does this).
- **Background jobs get killed by Android.** Work only inside exec calls.
- **Don't open big images** with the image-read tool (a 1.5 MB PNG crashed the
  server). Make small JPEGs (<400 KB) first.
- **mjpeg needs full-range**: add `format=yuvj420p` before writing a .jpg from video.
- **WhatsApp media** lives in `/storage/emulated/0/Android/media/com.whatsapp/WhatsApp/Media/WhatsApp {Video,Images}/Private/`
  when media visibility is off. Look there, not only in the parent folder.
- WhatsApp shrinks video to ~480×850. Render **720×1280** vertical; full HD just looks soft.
- If the MCP server drops mid-job, the work is resumable: ask the user to restart it
  (`cd ~/termux-mcp && nohup node src/server.js >> server.log 2>&1 &`) and continue.

## Workflow

1. **Analyse the reference** – `scripts/analyze_reference.sh <url> <workdir>`:
   downloads with yt-dlp, prints fps/resolution/frame count, extracts every frame,
   detects cuts (scene score > 0.3), extracts the audio (`audio.m4a`) and makes a
   contact sheet. Read the sheet, then confirm cuts by eye with frame strips:
   pop-ups/overlays score low and are missed by scene detection – count them visually.
   Tell the user: total frames, cut count, pop-up count, clip lengths.
2. **Collect media** – `scripts/collect_whatsapp.sh mark` before the user downloads,
   then `scripts/collect_whatsapp.sh copy <dest>` afterwards. Copies only files newer
   than the mark. Report counts, durations, orientation, and duplicates.
3. **Preview everything** – `scripts/strip.sh <video> <out.png>` makes a 7-frame
   strip per clip with timestamps; tile strips into sheets and read them to pick
   moments (`start` seconds) for each shot.
4. **Optional picker page** – `templates/picker/` is a self-contained page: cards
   cycle Keep → ★ Must use → Drop, videos play as flipbooks, each card shows where
   it appears in the current edit, and "Copy my choices" gives a list to paste back.
   Fill `data.js` (see `data.example.js`) and publish with the media strips.
5. **Plan** – copy `templates/plan.example.json`. `boundaries` are the reference
   cut frames (1-based, last = total frames). `shots` has one entry per gap:
   `{"src":"V32","start":1.7}` (video), `{"src":"I13"}` (photo, slow zoom),
   `{"src":"I71","mode":"grow"}` (photo grows from 40 % to full),
   `{"src":"I13","mode":"end"}` (fade out), or `{"hero":"HERO1"}`. `heroes` define a
   base clip plus pop-ups (frame offset, photo or `"V48:1.0"` video@sec).
   Put the user's must-use items in hero pop-ups, the grow shot, the ending and the
   longest (14–16 frame) slots; group photos make the best pop-ups.
   Landscape videos are framed over a blurred copy of themselves automatically.
6. **Render shots** – `python scripts/make_jobs.py plan.json` → `jobs.json`, then
   repeat `python scripts/run_jobs.py jobs.json 12` until `pending 0`.
   Changing one shot: edit the plan, delete that shot's `.ok`, re-run.
7. **Beat-synced title** – `python scripts/beats.py audio.m4a 7.7` prints onsets and
   the bar/sub-beat grid. Then `python scripts/make_title.py title.json` builds the
   year text (one line) with photo tiles appearing one by one on the sub-beats,
   each digit starting on a bar hit, plus a zoom pulse on each digit.
8. **Assemble** – `scripts/assemble.sh <workdir> <audio> <out.mp4>`: concat (stream
   copy), mux audio, verify the frame count equals the reference.
9. **Check before delivering** – `scripts/contact_sheet.sh <video> <out.jpg> <frames...>`
   and look at it: title, each hero, the grow shot, landscape shots, ending.
   Then tell the user where the file is (e.g. `Download/<project>/final.mp4`) and
   run `termux-media-scan` so it shows in the gallery.

## Interpreting change requests

- Times the user quotes (e.g. "0.14") are player seconds; several items can share
  that second – list them with exact times and ask, or pick the most prominent and
  say which.
- A new pick-list replaces the old one; an item moved from Drop back to Keep is
  allowed again but not forced in.
- Keep a `exclude.txt` of dropped photo ids so the title mosaic skips them too.
