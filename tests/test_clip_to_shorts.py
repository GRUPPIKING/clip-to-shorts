"""Run with: python -m unittest discover tests"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).parents[1] / "scripts" / "clip_to_shorts.py"
sys.path.insert(0, str(SCRIPT.parent))
from clip_to_shorts import pick  # noqa: E402


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)


class Pick(unittest.TestCase):
    def test_clips_do_not_overlap_and_stay_inside(self):
        levels = [-40.0] * 100
        levels[0] = levels[50] = levels[52] = levels[99] = -5.0
        clips = pick(levels, 5, 30)
        starts = sorted(c["start"] for c in clips)
        self.assertEqual(starts, [0, 30, 70])

    def test_even_loudness_has_no_highlight(self):
        self.assertEqual(pick([-20.0] * 60, 5, 10), [])


class EndToEnd(unittest.TestCase):
    def test_finds_loud_moment_and_exports_vertical(self):
        with tempfile.TemporaryDirectory() as tmp:
            video, silent = pathlib.Path(tmp, "in.mp4"), pathlib.Path(tmp, "silent.mp4")
            picture = ["-f", "lavfi", "-i", "testsrc=size=640x360:rate=10:duration=40"]
            tone = "sine=f=440:d=40,volume='if(between(t,25,26),1,0.02)':eval=frame"
            subprocess.run(["ffmpeg", "-v", "error", *picture, "-f", "lavfi", "-i", tone,
                            "-shortest", str(video)], check=True)
            subprocess.run(["ffmpeg", "-v", "error", *picture, str(silent)], check=True)

            found = json.loads(run("find", video, "--count", 1, "--length", 6).stdout)
            self.assertIn(found[0]["peak"], (24, 25, 26))
            self.assertNotEqual(run("find", silent).returncode, 0)

            for source, mode in ((video, "fit"), (video, "crop"), (silent, "fit")):
                out = pathlib.Path(tmp, f"{source.stem}-{mode}.mp4")
                args = ("export", source, out, "--start", found[0]["start"], "--length", 3, "--mode", mode)
                self.assertEqual(run(*args).returncode, 0)
                info = json.loads(subprocess.run(
                    ["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                     "stream=width,height:format=duration", "-of", "json", str(out)],
                    capture_output=True, text=True, check=True).stdout)
                self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (1080, 1920))
                self.assertAlmostEqual(float(info["format"]["duration"]), 3, delta=0.3)
                self.assertNotEqual(run(*args).returncode, 0, "must not overwrite")


if __name__ == "__main__":
    unittest.main()
