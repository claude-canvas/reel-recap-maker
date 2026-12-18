# reel-recap-maker

A Claude skill for recreating a fast-cut "year recap" reel from your own clips and
photos, rendered on an Android phone (Termux + ffmpeg) through a Termux MCP server.

- Analyses a reference reel: frames, cut timing, pop-ups, audio
- Collects new WhatsApp downloads into a project folder
- Picker page: Keep / ★ Must use / Drop for every clip and photo
- Renders shots on the reference's beat-matched cut frames, with hero shots and stacked pop-ups
- Photo-mosaic year title that fills tile by tile on the music's sub-beats
- Resumable rendering that survives the ~30 s exec limit

Start with `SKILL.md`. Requires on the phone: `ffmpeg`, `python` with `numpy` and
`Pillow`, `yt-dlp` (`pip install yt-dlp`), and `termux-api` for `termux-media-scan`.
