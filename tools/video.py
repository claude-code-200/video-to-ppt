"""動画と字幕の読み込み。split.py と compare.py が使う。動画を取りに行く機能は、ここにも入れない。"""
import functools
import html
import os
import re
import shutil
import subprocess

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from preview import FONT

VIDEO, SUB = (".mp4", ".webm", ".mkv", ".mov", ".m4v"), (".vtt", ".srt")
FPS = 2                    # 1秒に見るコマ数
W, H = 640, 360


def find(folder, exts, what):
    hit = sorted(f for f in os.listdir(folder) if f.lower().endswith(exts) and not f.startswith("."))
    if len(hit) != 1:
        raise SystemExit(f"{folder} に、{what}（{'、'.join(exts)}）を1つだけ置いてください（いま {len(hit)} 個）")
    return os.path.join(folder, hit[0])


def clock(t):
    return f"{int(t) // 60}:{int(t) % 60:02d}"


def _sec(s):
    v = 0
    for p in s.replace(",", ".").split(":"):
        v = v * 60 + float(p)
    return v


def subtitles(path):
    """[(始まり, 終わり, 文)] を返す。自動字幕（語ごとに時間が付き、前の行が重なる形）は、文ごとに組み直す。"""
    try:
        with open(path, encoding="utf-8-sig") as f:
            txt = f.read()
    except UnicodeDecodeError:
        raise SystemExit("字幕を読めません。文字コードを UTF-8 にしてください") from None
    clean = lambda l: html.unescape(re.sub(r"<[^>]+>", "", l)).strip()
    join = lambda a, b: a + (" " if a and b and ord(a[-1]) < 128 and ord(b[0]) < 128 else "") + b
    auto, cues, words, recent = "<c>" in txt, [], [], []
    for block in re.split(r"\n\n+", txt):          # 自動字幕には空白だけの行があるので、空の行だけで区切る
        ls = block.split("\n"); k = next((i for i, l in enumerate(ls) if "-->" in l), None)
        if k is None:
            continue
        a, b = [_sec(x) for x in re.findall(r"(?:\d+:)?\d+:\d+[.,]\d+", ls[k])[:2]]
        lines = [l for l in ls[k + 1:] if clean(l)]
        if not auto:
            if lines:
                cues.append((a, b, functools.reduce(join, map(clean, lines))))
            continue
        for l in lines:
            if clean(l) not in recent:
                t = a
                for x in re.split(r"<((?:\d+:)?\d+:\d+\.\d+)>", l):
                    if re.fullmatch(r"[\d:.]+", x) and ":" in x:
                        t = _sec(x)
                    elif clean(x):
                        words.append((t, clean(x)))
        recent = [clean(l) for l in lines] or recent
    for (t, w), nxt in zip(words, words[1:] + [(None, "")]):
        if cues and not done:
            cues[-1] = (cues[-1][0], t, join(cues[-1][2], w))
        else:
            cues.append((t, t, w))
        # 句点があれば文の終わり。句点のない字幕では、間が空くか、長くなったら区切る
        done = w[-1] in "。？！?!" or nxt[0] is None or nxt[0] - t > 1.5 or t - cues[-1][0] > 12
    if not cues:
        raise SystemExit("字幕の中に、時間と文の組が見つかりません")
    return cues


def frames(path, start=0, end=None, fps=FPS, size=(W, H)):
    """(秒, 画像) を順に返す。"""
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg が見つかりません。先に入れてください（Mac なら brew install ffmpeg）")
    w, h = size
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-ss", str(start)] + (["-t", str(end - start)] if end else []) + [
        "-i", path, "-an", "-vf", f"fps={fps}:round=down:start_time=0,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = w * h * 3; i = 0
    try:
        while len(b := p.stdout.read(n)) == n:
            yield start + i / fps, Image.frombytes("RGB", (w, h), b); i += 1
    finally:
        p.stdout.close(); p.wait()
    if not i:
        raise SystemExit("動画から画面を取り出せませんでした")


def small(im):
    return im.convert("L").resize((64, 36), Image.Resampling.BOX)


def moved(a, b):
    """変わった場所の広さ（0〜1）。"""
    return ImageStat.Stat(ImageChops.difference(a, b).point(lambda v: 255 if v > 12 else 0)).mean[0] / 255


def shade(a, b):
    """画面全体の変わり方の大きさ。場面の切り替わりで大きくなる。"""
    return ImageStat.Stat(ImageChops.difference(a, b)).mean[0]


def sheet(cells, cols, path):
    """[(札, 画像)] を並べて、1枚の画像にする。"""
    w, h = cells[0][1].size; bar = 26; f = ImageFont.truetype(FONT[1], 17) if FONT else ImageFont.load_default(17)
    im = Image.new("RGB", (cols * (w + 6), -(-len(cells) // cols) * (h + bar + 6)), "white"); d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(cells):
        x, y = i % cols * (w + 6), i // cols * (h + bar + 6)
        d.text((x + 4, y + 1), t, font=f, fill="black"); im.paste(c, (x, y + bar))
    im.save(path, quality=88)
    return path
