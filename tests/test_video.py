"""動画と字幕を読む道具のテスト。動画は、その場で ffmpeg で作る。"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import colors  # noqa: E402
import compare  # noqa: E402
import split  # noqa: E402
import video  # noqa: E402
from parts import theme  # noqa: E402

AUTO = """WEBVTT

00:00:00.160 --> 00:00:02.000 align:start
 
片方<00:00:00.500><c>は</c><00:00:01.000><c>赤。</c><00:00:01.500><c>もう</c>

00:00:02.000 --> 00:00:02.010 align:start
片方は赤。もう
 

00:00:02.010 --> 00:00:04.000 align:start
片方は赤。もう
片方<00:00:02.500><c>は</c><00:00:03.000><c>青。</c>
"""


def sub(text, ext=".vtt", enc="utf-8"):
    p = os.path.join(tempfile.mkdtemp(), "s" + ext)
    with open(p, "w", encoding=enc) as f:
        f.write(text)
    return p


class Subtitles(unittest.TestCase):
    def test_srt(self):
        r = video.subtitles(sub("1\n00:00:01,000 --> 00:00:02,500\n一行目\n二行目\n\n2\n01:00:03,000 --> 01:00:04,000\nA &amp; B\n", ".srt", "utf-8-sig"))
        self.assertEqual(r, [(1, 2.5, "一行目二行目"), (3603, 3604, "A & B")])

    def test_auto_captions_are_rebuilt_by_sentence(self):
        self.assertEqual([(a, t) for a, _, t in video.subtitles(sub(AUTO))], [(0.16, "片方は赤。"), (1.5, "もう片方は青。")])

    def test_problems_are_explained(self):
        for p, w in ((sub("字幕ではない"), "見つかりません"), (sub("日本語", enc="cp932"), "UTF-8")):
            with self.assertRaises(SystemExit) as e:
                video.subtitles(p)
            self.assertIn(w, str(e.exception))
        with self.assertRaises(SystemExit) as e:
            video.find(tempfile.mkdtemp(), video.VIDEO, "動画")
        self.assertIn("1つだけ", str(e.exception))


@unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg がない")
class Pictures(unittest.TestCase):
    def test_changes_and_cuts_are_found(self):
        # 0〜5秒は暗い画面で、2秒に小さな箱が出る。5秒で明るい画面に切り替わる
        p = os.path.join(tempfile.mkdtemp(), "v.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=0x101820:s=320x180:r=10:d=10", "-vf",
                        "drawbox=x=40:y=40:w=80:h=40:color=orange:t=fill:enable='between(t,2,4.95)',drawbox=color=0xC0D0E0:t=fill:enable='gte(t,5)'", p], check=True)
        shots, cuts, end = split.pick(p)
        near = lambda got, want: self.assertTrue(len(got) == len(want) and all(abs(a - b) <= 0.5 for a, b in zip(got, want)), got)
        near(cuts, [0, 5]); near([t for t, _ in shots], [0, 2, 5]); near([end], [9.5])


class Colors(unittest.TestCase):
    def test_roles_are_filled_and_readable(self):
        found = [("FBF6ED", .6, .7), ("833A2D", .1, .3), ("11897E", .02, .8), ("EE8822", .01, .6), ("1E2837", .01, .7)]
        t = theme.resolve(colors.propose(found))
        self.assertEqual((t["board"], t["txt"]), ("FBF6ED", "1E2837"))          # 映像の色（833A2D）は使わない
        self.assertNotIn("833A2D", str(t)); self.assertGreaterEqual(theme.contrast(t["tones"]["orange"][0], "FBF6ED"), 3.2)
        self.assertEqual(colors.propose([("0A1020", .9, .5), ("FBB251", .01, .9)])["base"], "navy")


class Notes(unittest.TestCase):
    def test_sudden_appearance_is_reported(self):
        st = lambda n: {"t": "0:01", "add": [{}] * n}
        r = compare.sudden([{"title": "あ", "steps": [st(5), st(4)]}, {"title": "い", "steps": [{"t": "0:02"}, st(6)]}])
        self.assertEqual(len(r), 2); self.assertIn("「い」のコマ2", r[1])

    def test_too_many_clicks_are_reported(self):
        steps = lambda auto: [{"t": t * 2, "auto": auto if t % 3 else None} for t in range(20)]
        self.assertEqual(len(compare.busy(steps(None))), 1); self.assertEqual(compare.busy(steps(0.5)), [])

    def test_gaps_and_copies_are_reported(self):
        long = "これはとても長い字幕の文なので、そのまま写すと、道具が知らせてくれるはずです"
        cues = [(0, 5, long), (40, 45, "終わり")]
        r = "".join(compare.notes([{"t": 0, "caption": long}, {"t": 38, "caption": "短い"}], cues))
        self.assertIn("0:00〜0:38", r); self.assertIn("写しが長い", r)
        self.assertEqual(compare.notes([{"t": t, "caption": "短く言う"} for t in (0, 14, 28, 39)], cues), [])


if __name__ == "__main__":
    unittest.main()
