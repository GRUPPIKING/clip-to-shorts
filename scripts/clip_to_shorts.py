#!/usr/bin/env python3
"""Find loud moments in a long video and export them as vertical 9:16 clips."""
import argparse
import array
import json
import math
import os
import statistics
import subprocess
import sys

RATE = 8000
SILENCE_DB = -90.0
FILTERS = {
    "fit": (
        "[0:v]split[a][b];"
        "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];"
        "[b]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]"
    ),
    "crop": "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[v]",
}


def loudness(video):
    """Return one RMS level in dB for every second of audio."""
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", video, "-map", "0:a:0",
           "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"]
    levels = []
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        while chunk := proc.stdout.read(RATE * 2):
            samples = array.array("h", chunk[: len(chunk) // 2 * 2])
            if not samples:
                break
            if sys.byteorder == "big":
                samples.byteswap()
            rms = math.sqrt(sum(s * s for s in samples) / len(samples))
            levels.append(20 * math.log10(rms / 32768) if rms else SILENCE_DB)
    if proc.returncode or not levels:
        raise SystemExit("Could not read audio from this video (no audio track, or a damaged file).")
    return levels


def pick(levels, count, length):
    """Choose the loudest seconds whose clips do not overlap."""
    typical = statistics.median(levels)
    last_start = max(0, len(levels) - length)
    clips = []
    for peak in sorted(range(len(levels)), key=lambda i: -levels[i]):
        if len(clips) == count or levels[peak] <= typical:
            break
        # Two thirds of the clip before the peak, so the build-up is kept.
        start = min(max(0, peak - length * 2 // 3), last_start)
        if all(abs(start - c["start"]) >= length for c in clips):
            clips.append({"start": start, "length": min(length, len(levels)),
                          "peak": peak, "score": round(levels[peak] - typical, 1)})
    return clips


def export(video, out, start, length, mode):
    if os.path.exists(out):
        raise SystemExit(f"{out} already exists; choose another name.")
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-ss", str(start), "-i", video, "-t", str(length),
           "-filter_complex", FILTERS[mode], "-map", "[v]", "-map", "0:a:0?",
           "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
    if subprocess.run(cmd).returncode:
        raise SystemExit("FFmpeg could not export this clip.")


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def not_negative(value):
    number = float(value)
    if not 0 <= number < math.inf:
        raise argparse.ArgumentTypeError("must be 0 or more")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    f = sub.add_parser("find", help="print the loudest moments as JSON")
    f.add_argument("video")
    f.add_argument("--count", type=positive, default=5)
    f.add_argument("--length", type=positive, default=30, help="clip length in seconds")
    e = sub.add_parser("export", help="write one vertical clip")
    e.add_argument("video")
    e.add_argument("out")
    e.add_argument("--start", type=not_negative, required=True, help="seconds")
    e.add_argument("--length", type=positive, default=30, help="seconds")
    e.add_argument("--mode", choices=FILTERS, default="fit")
    args = parser.parse_args()
    if not os.path.isfile(args.video):
        raise SystemExit(f"No such file: {args.video}")
    if args.command == "find":
        print(json.dumps(pick(loudness(args.video), args.count, args.length), indent=2))
    else:
        export(args.video, args.out, args.start, args.length, args.mode)
        print(args.out)


if __name__ == "__main__":
    main()
