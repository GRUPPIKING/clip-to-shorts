---
name: clip-to-shorts
description: Find the loudest, most eventful moments in a long gaming video or stream recording and export them as vertical 9:16 clips for YouTube Shorts, TikTok or Instagram Reels, using only local FFmpeg. Use when the user wants highlights, clips or Shorts from a long recording, or wants a 16:9 clip turned into 9:16.
---

# Clip to Shorts

Runs locally with Python 3.9+ and FFmpeg. Never modifies the source video and never overwrites an existing file.

## Steps

1. Check that `ffmpeg` and `ffprobe` are available. If not, tell the user; do not install them without asking.
2. Find candidates. This writes nothing:

   ```
   python scripts/clip_to_shorts.py find "VIDEO" --count 5 --length 30
   ```

   It prints JSON with `start`, `length`, `peak` (seconds) and `score` (dB above the recording's typical loudness).
3. Loudness is only a hint: shouting, explosions and loud music all score high. Look at a frame near each `peak` before recommending a clip:

   ```
   ffmpeg -ss PEAK -i "VIDEO" -frames:v 1 frame.png
   ```

   Drop menus, loading screens and music-only moments. Tell the user which ones you dropped and why.
4. Export the clips the user wants:

   ```
   python scripts/clip_to_shorts.py export "VIDEO" "OUT.mp4" --start 125 --length 30 --mode fit
   ```

   - `fit` (default): the whole picture over a blurred background. Use it when the HUD or the edges matter.
   - `crop`: fills the screen with the middle of the picture. Use it when the action is centred.
5. Look at one frame of each export before saying it is done.

## Limits

- A quiet highlight is not found. Ask the user for timestamps if they remember a moment.
- A recording without an audio track cannot be scored; `export` still works on it.
- Only use footage the user owns or may use.
