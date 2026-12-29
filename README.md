# clip-to-shorts

A Claude skill that finds the loudest moments in a long gaming video and turns them into vertical 9:16 clips for YouTube Shorts, TikTok and Instagram Reels.

Everything runs on your own PC with Python 3.9+ and [FFmpeg](https://ffmpeg.org). No uploads, no other dependencies.

## Install

```
git clone https://github.com/GRUPPIKING/clip-to-shorts ~/.claude/skills/clip-to-shorts
```

Then ask Claude: *"Find the best moments in stream.mp4 and make Shorts."*

## Use without Claude

```
python scripts/clip_to_shorts.py find stream.mp4 --count 5 --length 30
python scripts/clip_to_shorts.py export stream.mp4 clip.mp4 --start 125 --length 30 --mode fit
```

`fit` shows the whole picture over a blurred background, `crop` fills the screen with the middle.

## How it works

It measures the loudness of every second and ranks peaks above the recording's typical level. That catches shouting and explosions, not quiet highlights, so the skill has Claude look at a frame of each candidate first.

## Tests

```
python -m unittest discover tests
```

Written with Claude.

## License

MIT
